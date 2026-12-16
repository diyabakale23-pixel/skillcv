from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..common import ms
from ..database import get_db
from ..deps import current_user
from ..models import LearningProgress, User

router = APIRouter(prefix="/api/learning", tags=["learning"])
STATUSES = ("in_progress", "completed")


class ProgressIn(BaseModel):
    skill: str = Field(min_length=1, max_length=120)
    role: str = Field(default="", max_length=160)
    status: str = "in_progress"
    done_items: list[str] = Field(default_factory=list, max_length=40)
    notes: str = Field(default="", max_length=2000)


def out(p: LearningProgress) -> dict:
    return {"id": p.id, "skill": p.skill, "role": p.role, "status": p.status, "doneItems": p.done_items or [], "notes": p.notes, "updatedAt": ms(p.updated_at)}


@router.get("")
def list_progress(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [out(p) for p in db.scalars(select(LearningProgress).where(LearningProgress.user_id == user.id).order_by(LearningProgress.updated_at.desc()))]


@router.put("")
def upsert(body: ProgressIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Record the user's own learning status for a skill. Only the user changes this; it is never inferred."""
    if body.status not in STATUSES:
        raise HTTPException(422, "Status must be in_progress or completed.")
    skill, role = body.skill.strip(), body.role.strip()
    p = db.scalar(select(LearningProgress).where(LearningProgress.user_id == user.id, LearningProgress.skill == skill, LearningProgress.role == role))
    if p is None:
        p = LearningProgress(user_id=user.id, skill=skill, role=role)
        db.add(p)
    p.status, p.done_items, p.notes = body.status, [i.strip()[:200] for i in body.done_items if i.strip()], body.notes.strip()
    db.commit()
    return out(p)


@router.delete("/{progress_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove(progress_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.get(LearningProgress, progress_id)
    if p is None or p.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found.")
    db.delete(p)
    db.commit()
