from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..common import ms
from ..database import get_db
from ..deps import current_user
from ..models import AtsReport, Document, JobDescription, LearningProgress, Resume, ResumeUpload, SkillGapReport, User
from ..resume_schema import completion
from .resumes import content_of

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard")
def dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Everything here is read from the signed-in user's own rows. A new account gets zeros and nulls."""
    uid = user.id
    count = lambda model: db.scalar(select(func.count()).select_from(model).where(model.user_id == uid)) or 0
    resumes = db.scalars(select(Resume).where(Resume.user_id == uid).order_by(Resume.updated_at.desc())).all()
    uploads = db.scalars(select(ResumeUpload).where(ResumeUpload.user_id == uid).order_by(ResumeUpload.created_at.desc())).all()
    ats = db.scalars(select(AtsReport).where(AtsReport.user_id == uid).order_by(AtsReport.created_at.desc())).all()
    gaps = db.scalars(select(SkillGapReport).where(SkillGapReport.user_id == uid).order_by(SkillGapReport.created_at.desc())).all()
    docs = db.scalars(select(Document).where(Document.user_id == uid).order_by(Document.created_at.desc()).limit(5)).all()

    recent = resumes[0] if resumes else None
    scores = [a.score for a in ats]
    latest_gap = gaps[0] if gaps else None
    gap_res = (latest_gap.result or {}) if latest_gap else {}

    activity = (
        [{"type": "resume", "title": f"Updated resume “{r.label or r.job_title or 'Untitled'}”" if r.updated_at > r.created_at else f"Created resume “{r.label or r.job_title or 'Untitled'}”", "at": ms(r.updated_at), "id": r.id} for r in resumes[:6]]
        + [{"type": "upload", "title": f"Uploaded {u.original_filename}", "at": ms(u.created_at), "id": u.id} for u in uploads[:6]]
        + [{"type": "document", "title": f"Added document “{d.name}”", "at": ms(d.created_at), "id": d.id} for d in docs]
        + [{"type": "ats", "title": f"ATS check for “{a.job_title}”: {a.score}/100", "at": ms(a.created_at), "id": a.id} for a in ats[:6]]
        + [{"type": "skills", "title": f"Skill-gap analysis for “{g.role}”: {g.match_percent}% match", "at": ms(g.created_at), "id": g.id} for g in gaps[:6]]
    )
    activity.sort(key=lambda a: a["at"], reverse=True)

    learning = db.scalars(select(LearningProgress).where(LearningProgress.user_id == uid)).all()
    return {
        "user": {"name": user.name, "targetRole": user.target_role},
        "resumes": {
            "created": len(resumes), "uploaded": len(uploads), "documents": count(Document), "jobs": count(JobDescription),
            "recent": {"id": recent.id, "label": recent.label or recent.job_title or "Untitled resume", "updatedAt": ms(recent.updated_at), "completion": completion(content_of(recent))["percent"]} if recent else None,
        },
        "ats": {
            "count": len(ats),
            "latest": {"id": ats[0].id, "score": ats[0].score, "jobTitle": ats[0].job_title, "createdAt": ms(ats[0].created_at)} if ats else None,
            "average": round(sum(scores) / len(scores)) if len(scores) >= 2 else None,  # an average of one report is not meaningful
            "history": [{"score": a.score, "createdAt": ms(a.created_at)} for a in reversed(ats[:10])],
        },
        "skills": {
            "count": len(gaps),
            "latest": {"id": latest_gap.id, "role": latest_gap.role, "matchPercent": latest_gap.match_percent, "mode": latest_gap.mode,
                       "matched": len(gap_res.get("matched", [])), "improve": len(gap_res.get("improve", [])), "missing": len(gap_res.get("missing", [])),
                       "createdAt": ms(latest_gap.created_at)} if latest_gap else None,
            "learning": {"inProgress": sum(1 for p in learning if p.status == "in_progress"), "completed": sum(1 for p in learning if p.status == "completed")},
        },
        "activity": activity[:8],
    }
