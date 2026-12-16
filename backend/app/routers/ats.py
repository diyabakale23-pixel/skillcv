from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import ats as engine
from ..common import ms
from ..database import get_db
from ..deps import current_user
from ..models import AtsReport, JobDescription, ResumeUpload, User
from ..resume_schema import content_to_text
from .resumes import content_of, owned_resume

router = APIRouter(prefix="/api/ats", tags=["ats"])


class AnalyzeIn(BaseModel):
    resume_id: str | None = None
    upload_id: str | None = None
    job_description: str = Field(default="", max_length=20000)
    job_description_id: str | None = None
    job_title: str = Field(default="", max_length=160)


def summary(r: AtsReport) -> dict:
    return {"id": r.id, "score": r.score, "jobTitle": r.job_title, "resumeLabel": r.resume_label, "resumeId": r.resume_id,
            "uploadId": r.upload_id, "jobDescriptionId": r.job_description_id, "createdAt": ms(r.created_at), "label": (r.result or {}).get("label", "")}


def full(r: AtsReport) -> dict:
    return {**summary(r), "jobDescription": r.job_description, "result": r.result}


def owned_report(db: Session, user: User, rid: str) -> AtsReport:
    r = db.get(AtsReport, rid)
    if r is None or r.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found.")
    return r


@router.post("/analyze", status_code=status.HTTP_201_CREATED)
def analyze(body: AnalyzeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if bool(body.resume_id) == bool(body.upload_id):
        raise HTTPException(422, "Choose one resume: a saved resume or an uploaded file.")
    jd_row = None
    jd_text, title = body.job_description.strip(), body.job_title.strip()
    if body.job_description_id:
        jd_row = db.get(JobDescription, body.job_description_id)
        if jd_row is None or jd_row.user_id != user.id:
            raise HTTPException(422, "The saved job description was not found.")
        jd_text = jd_text or jd_row.description
        title = title or jd_row.title
    if not jd_text:
        raise HTTPException(422, "Paste the job description to analyse against.")
    if not title:
        raise HTTPException(422, "Enter the target job title.")

    resume_id = upload_id = None
    if body.resume_id:
        r = owned_resume(db, user, body.resume_id)
        text, label, resume_id = content_to_text(content_of(r)), r.label or r.job_title or "Untitled resume", r.id
    else:
        u = db.get(ResumeUpload, body.upload_id)
        if u is None or u.user_id != user.id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Uploaded resume not found.")
        text, label, upload_id = u.extracted_text or "", u.original_filename, u.id
    try:
        result = engine.analyze(text, jd_text, title)
    except ValueError as e:
        raise HTTPException(422, str(e)) from None
    report = AtsReport(user_id=user.id, resume_id=resume_id, upload_id=upload_id, job_description_id=jd_row.id if jd_row else None,
                       resume_label=label[:200], job_title=title, job_description=jd_text, score=result["score"], result=result)
    if jd_row and resume_id and not jd_row.resume_id:
        jd_row.resume_id = resume_id
    db.add(report)
    db.commit()
    return full(report)


@router.get("/reports")
def list_reports(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [summary(r) for r in db.scalars(select(AtsReport).where(AtsReport.user_id == user.id).order_by(AtsReport.created_at.desc()))]


@router.get("/reports/{report_id}")
def get_report(report_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return full(owned_report(db, user, report_id))


@router.delete("/reports/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(report_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(owned_report(db, user, report_id))
    db.commit()
