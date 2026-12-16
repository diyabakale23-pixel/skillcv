import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..deps import current_user
from ..models import AtsReport, CustomTemplate, Document, JobDescription, LearningProgress, Resume, ResumeUpload, SkillGapReport, User
from ..schemas import (
    DeleteAccountIn,
    LoginIn,
    ProfileIn,
    RegisterIn,
    SettingsIn,
    SettingsOut,
    UserOut,
)
from ..security import create_session_token, hash_password, verify_password
from ..storage import delete_file

router = APIRouter(prefix="/api", tags=["auth"])


# ---- login throttle: 8 failures per 15 minutes per (email, client IP). In-memory: per process only.
_fails: dict[str, deque] = defaultdict(deque)
FAIL_LIMIT, FAIL_WINDOW = 8, 900


def _throttle_key(request: Request, email: str) -> str:
    return f"{email.lower()}|{request.client.host if request.client else '?'}"


def _check_throttle(key: str) -> None:
    q, now = _fails[key], time.time()
    while q and now - q[0] > FAIL_WINDOW:
        q.popleft()
    if len(q) >= FAIL_LIMIT:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many failed sign-in attempts. Please wait 15 minutes and try again.")


def reset_throttle() -> None:
    _fails.clear()


def _set_cookie(response: Response, user_id: str) -> None:
    s = get_settings()
    response.set_cookie(
        s.cookie_name,
        create_session_token(user_id),
        max_age=s.session_days * 86400,
        httponly=True,
        secure=s.cookie_secure,
        samesite="lax",
        path="/",
    )


@router.post("/auth/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, response: Response, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.")
    user = User(name=body.name, email=email, password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # two requests racing on the same email
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.") from None
    _set_cookie(response, user.id)
    return user


@router.post("/auth/login", response_model=UserOut)
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    key = _throttle_key(request, body.email)
    _check_throttle(key)
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not verify_password(body.password, user.password_hash if user else None) or user is None:
        _fails[key].append(time.time())
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.")
    _set_cookie(response, user.id)
    return user


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response):
    response.delete_cookie(get_settings().cookie_name, path="/")


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user


@router.put("/users/me", response_model=UserOut)
def update_profile(body: ProfileIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    name = body.name.strip()
    if not name:
        raise HTTPException(422, "Enter your name.")
    user.name, user.location, user.target_role = name, body.location.strip(), body.target_role.strip()
    db.commit()
    return user


@router.get("/users/me/settings", response_model=SettingsOut)
def get_settings_(user: User = Depends(current_user)):
    return user


@router.put("/users/me/settings", response_model=SettingsOut)
def put_settings(body: SettingsIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.email_notifications = body.email_notifications
    user.ai_suggestions = body.ai_suggestions
    user.weekly_report = body.weekly_report
    db.commit()
    return user


@router.post("/users/me/delete", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(body: DeleteAccountIn, response: Response, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """POST (not DELETE) because it carries the password confirmation in the body."""
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Password is incorrect.")
    files = [("documents", d.stored_name) for d in user.documents] + [("resumes", r.stored_name) for r in user.resume_uploads]
    db.delete(user)
    db.commit()
    for kind, name in files:
        delete_file(kind, name)
    response.delete_cookie(get_settings().cookie_name, path="/")


# ---------------------------------------------------------------- account changes
class PasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=8, max_length=72)


class EmailIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


@router.put("/users/me/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(body: PasswordIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Your current password is incorrect.")
    if body.current_password == body.new_password:
        raise HTTPException(422, "Choose a new password that is different from the current one.")
    user.password_hash = hash_password(body.new_password)
    db.commit()


@router.put("/users/me/email", response_model=UserOut)
def change_email(body: EmailIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Needs the current password so a hijacked session can't silently take over the account."""
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Password is incorrect.")
    email = body.email.lower()
    if email != user.email and db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.")
    user.email = email
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.") from None
    return user


@router.post("/users/me/delete-data", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_data(body: DeleteAccountIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Erase everything the user created (resumes, uploads, documents, reports, jobs, progress) but keep the account."""
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Password is incorrect.")
    files = [("documents", d.stored_name) for d in user.documents] + [("resumes", r.stored_name) for r in user.resume_uploads]
    for model in (AtsReport, SkillGapReport, LearningProgress, JobDescription, Resume, ResumeUpload, Document, CustomTemplate):
        for row in db.scalars(select(model).where(model.user_id == user.id)):
            db.delete(row)
    db.commit()
    for kind, name in files:
        delete_file(kind, name)
