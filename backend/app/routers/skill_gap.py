from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import ai, skillgap
from ..common import ms
from ..database import get_db
from ..deps import current_user
from ..models import ResumeUpload, SkillGapReport, User
from ..resume_schema import ResumeContent, all_skills, content_to_text
from ..skills_data import ROLE_SUGGESTIONS, canonical, find_skills
from .resumes import content_of, owned_resume

router = APIRouter(prefix="/api/skill-gap", tags=["skill gap"])


class SkillIn(BaseModel):
    name: str = Field(max_length=80)
    level: str = Field(default="", max_length=20)


class AnalyzeIn(BaseModel):
    role: str = Field(max_length=160)
    resume_id: str | None = None
    upload_id: str | None = None
    skills: list[SkillIn] = Field(default_factory=list, max_length=80)
    experience_level: str = Field(default="", max_length=20)
    job_description: str = Field(default="", max_length=20000)
    mode: str = "ai"  # "ai" | "rules"


def summary(r: SkillGapReport) -> dict:
    res = r.result or {}
    return {"id": r.id, "role": r.role, "mode": r.mode, "matchPercent": r.match_percent, "experienceLevel": r.experience_level,
            "matched": len(res.get("matched", [])), "improve": len(res.get("improve", [])), "missing": len(res.get("missing", [])), "createdAt": ms(r.created_at)}


def owned_report(db: Session, user: User, rid: str) -> SkillGapReport:
    r = db.get(SkillGapReport, rid)
    if r is None or r.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found.")
    return r


@router.get("/roles")
def suggestions():
    """Optional suggestions for the role field. Nothing is ever selected automatically."""
    return {"suggestions": ROLE_SUGGESTIONS}


@router.post("/analyze", status_code=status.HTTP_201_CREATED)
def analyze(body: AnalyzeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    role = skillgap.clean_role(body.role)
    if not role:
        raise HTTPException(422, "Enter the job role you are aiming for.")
    if body.mode not in ("ai", "rules"):
        raise HTTPException(422, "Mode must be 'ai' or 'rules'.")
    level = body.experience_level.strip().lower()
    if level and level not in skillgap.EXPERIENCE_LEVELS:
        raise HTTPException(422, "Choose a valid experience level or leave it empty.")

    resume_id, skills, resume_text = None, [s.model_dump() for s in body.skills], ""
    if body.resume_id and body.upload_id:
        raise HTTPException(422, "Choose either a saved resume or an uploaded file, not both.")
    if body.resume_id:
        r = owned_resume(db, user, body.resume_id)
        resume_id = r.id
        skills += [{"name": n, "level": ""} for n in all_skills(content_of(r))]
        resume_text = content_to_text(content_of(r))
    elif body.upload_id:
        u = db.get(ResumeUpload, body.upload_id)
        if u is None or u.user_id != user.id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Uploaded resume not found.")
        skills += [{"name": n, "level": ""} for n in all_skills(ResumeContent.model_validate(u.parsed or {}))]
        resume_text = u.extracted_text or ""
    # Skills the resume itself names in experience/project text count too (evidence from the user's own words).
    named = [n for n in find_skills(resume_text) if n.lower() not in {canonical(s["name"]).lower() for s in skills}]
    skills += [{"name": n, "level": ""} for n in named]
    if named:
        notes_extra = [f"Also counted {len(named)} skill(s) your resume mentions in its experience/projects text: {', '.join(named[:12])}{'…' if len(named) > 12 else ''}."]
    else:
        notes_extra = []
    user_skills = skillgap.normalise_user_skills(skills)
    if not user_skills:
        raise HTTPException(422, "Add at least one skill, or choose a resume that lists skills. Nothing is assumed about your skills.")
    display = sorted({canonical(s["name"]) for s in skills if s["name"].strip()}, key=str.lower)
    jd = body.job_description.strip()
    notes: list[str] = list(notes_extra)

    if body.mode == "ai":
        ai.check_rate_limit(user.id)
        reqs = ai.ai_requirements(role, level, jd)  # raises AiError (missing key, rate limit, ...)
        guides = {r["skill"]: r["guide"] for r in reqs}
        cmp = skillgap.compare(reqs, user_skills)
        gaps = [i["skill"] for i in cmp["items"] if i["status"] != "matched"]
        have = [i["matched_with"] for i in cmp["items"] if i["matched_with"]]
        plan = None
        try:
            plan = ai.ai_plan(role, level, have, gaps)
        except ai.AiError as e:
            notes.append(f"The AI learning plan could not be generated: {e.message}")
        result = skillgap.build_result(role, level, reqs, user_skills, "ai", guides=guides, plan=plan, notes=notes, existing=display)
    else:
        catalog = skillgap.resolve_catalog_role(role)
        if catalog:
            reqs = skillgap.requirements_from_catalog(catalog)
            if jd:
                reqs = skillgap.merge_job_description(reqs, jd)
                notes.append("Skills named in your job description were added to the built-in requirements.")
            if catalog.lower() != role.lower():
                notes.append(f"Matched your role to the built-in “{catalog}” requirements.")
        elif jd:
            reqs = skillgap.requirements_from_text(jd)
            notes.append("Requirements were extracted from your job description by keyword matching.")
        else:
            raise HTTPException(422, f"There are no built-in requirements for “{role}”. Paste a job description to extract them, or switch to AI analysis (needs configuration).")
        if not reqs:
            raise HTTPException(422, "No recognised skills were found in the job description. Try AI analysis or a more detailed description.")
        result = skillgap.build_result(role, level, reqs, user_skills, "rule-based", notes=notes, existing=display)

    report = SkillGapReport(user_id=user.id, resume_id=resume_id, role=role[:160], experience_level=level, mode=result["mode"],
                            match_percent=result["match_percent"], input_skills=display, result=result)
    db.add(report)
    db.commit()
    return {**summary(report), "result": result}


@router.get("/reports")
def list_reports(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [summary(r) for r in db.scalars(select(SkillGapReport).where(SkillGapReport.user_id == user.id).order_by(SkillGapReport.created_at.desc()))]


@router.get("/reports/{report_id}")
def get_report(report_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = owned_report(db, user, report_id)
    return {**summary(r), "result": r.result}


@router.delete("/reports/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(report_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(owned_report(db, user, report_id))
    db.commit()
