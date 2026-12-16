from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..common import ms
from ..database import get_db
from ..deps import current_user
from ..models import AtsReport, JobDescription, User
from ..validation import safe_http_url
from .ats import summary as ats_summary
from .resumes import owned_resume

router = APIRouter(prefix="/api/jobs", tags=["job tracker"])
STATUSES = ("saved", "applied", "interview", "offer", "rejected")


class JobIn(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    company: str = Field(default="", max_length=160)
    url: str = Field(default="", max_length=2048)
    description: str = Field(min_length=1, max_length=20000)
    status: str = "saved"
    resume_id: str | None = None


def out(j: JobDescription, with_text: bool = False) -> dict:
    d = {"id": j.id, "title": j.title, "company": j.company, "url": j.url, "status": j.status, "resumeId": j.resume_id, "createdAt": ms(j.created_at), "updatedAt": ms(j.updated_at)}
    return {**d, "description": j.description} if with_text else d


def owned(db: Session, user: User, jid: str) -> JobDescription:
    j = db.get(JobDescription, jid)
    if j is None or j.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Job description not found.")
    return j


def fill(j: JobDescription, body: JobIn, db: Session, user: User) -> None:
    if body.status not in STATUSES:
        raise HTTPException(422, "Choose a valid status.")
    if body.url.strip() and not safe_http_url(body.url.strip()):
        raise HTTPException(422, "Enter a valid http:// or https:// job link.")
    if not body.title.strip() or not body.description.strip():
        raise HTTPException(422, "Enter the job title and paste the description.")
    if body.resume_id:
        owned_resume(db, user, body.resume_id)  # 404 if it isn't theirs
    j.title, j.company, j.url = body.title.strip(), body.company.strip(), body.url.strip()
    j.description, j.status, j.resume_id = body.description.strip(), body.status, body.resume_id or None


@router.get("")
def list_jobs(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [out(j) for j in db.scalars(select(JobDescription).where(JobDescription.user_id == user.id).order_by(JobDescription.updated_at.desc()))]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_job(body: JobIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    j = JobDescription(user_id=user.id)
    fill(j, body, db, user)
    db.add(j)
    db.commit()
    return out(j, True)


@router.get("/{job_id}")
def get_job(job_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    j = owned(db, user, job_id)
    reports = db.scalars(select(AtsReport).where(AtsReport.job_description_id == j.id, AtsReport.user_id == user.id).order_by(AtsReport.created_at.desc()))
    return {**out(j, True), "reports": [ats_summary(r) for r in reports]}


@router.put("/{job_id}")
def update_job(job_id: str, body: JobIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    j = owned(db, user, job_id)
    fill(j, body, db, user)
    db.commit()
    return out(j, True)


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job(job_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(owned(db, user, job_id))
    db.commit()
