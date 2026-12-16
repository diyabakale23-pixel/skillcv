from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import exporter
from ..common import ms
from ..database import get_db
from ..deps import current_user
from ..models import Resume, ResumeUpload, ResumeVersion, User
from ..resume_schema import (TEMPLATES, ResumeContent, completion, content_from_legacy, diff_snapshots, legacy_columns,
                             validate_content)
from ..schemas import ExportIn, ResumeIn, ResumeOut, VersionIn
from .templates import find_custom, template_is_available

router = APIRouter(prefix="/api", tags=["resumes"])
MAX_VERSIONS = 30


# ---------------------------------------------------------------- helpers
def content_of(r: Resume) -> dict:
    """Structured content; rows saved by the old builder are converted on the fly (nothing invented)."""
    if r.content:
        return ResumeContent.model_validate(r.content).model_dump()
    return content_from_legacy(r.full_name, r.job_title, r.email, r.summary, r.experience, r.skills)


def resume_out(r: Resume, db: Session) -> ResumeOut:
    content = content_of(r)
    n = db.scalar(select(func.count()).select_from(ResumeVersion).where(ResumeVersion.resume_id == r.id)) or 0
    return ResumeOut(
        id=r.id, label=r.label or r.job_title or "Untitled resume", targetRole=r.target_role or r.job_title, template=r.template or "classic",
        content=content, completion=completion(content), versionCount=n, createdAt=ms(r.created_at), updatedAt=ms(r.updated_at),
        name=r.full_name, title=r.job_title, email=r.email, summary=r.summary, experience=r.experience, skills=r.skills,
    )


def owned_resume(db: Session, user: User, resume_id: str) -> Resume:
    r = db.get(Resume, resume_id)
    if r is None or r.user_id != user.id:  # 404, so another user's id looks the same as a missing one
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Resume not found.")
    return r


def parse_body(body: ResumeIn, db: Session, user: User) -> tuple[ResumeContent, dict]:
    if body.content is not None:
        try:
            content = ResumeContent.model_validate(body.content)
        except ValidationError as e:
            first = e.errors()[0]
            raise HTTPException(422, f"Invalid resume data ({'.'.join(str(x) for x in first['loc'])}: {first['msg']}).") from None
    else:  # legacy body
        content = ResumeContent.model_validate(content_from_legacy(body.name or "", body.title or "", body.email or "", body.summary or "", body.experience or "", body.skills or ""))
    errors = validate_content(content)
    if errors:
        raise HTTPException(422, " ".join(errors[:4]))
    if not template_is_available(db, user, body.template):
        raise HTTPException(422, "Choose one of the available templates.")
    label = body.label.strip() or content.professional.job_title or body.target_role.strip() or "Untitled resume"
    return content, dict(label=label[:160], target_role=(body.target_role.strip() or content.professional.job_title)[:120], template=body.template)


def snapshot_of(r: Resume) -> dict:
    return {"label": r.label, "target_role": r.target_role, "template": r.template, "content": content_of(r)}


def add_version(db: Session, r: Resume, user: User, label: str = "") -> ResumeVersion:
    last = db.scalar(select(func.max(ResumeVersion.version_no)).where(ResumeVersion.resume_id == r.id)) or 0
    v = ResumeVersion(resume_id=r.id, user_id=user.id, version_no=last + 1, label=label[:160], snapshot=snapshot_of(r))
    db.add(v)
    db.flush()
    old = db.scalars(select(ResumeVersion).where(ResumeVersion.resume_id == r.id).order_by(ResumeVersion.version_no.desc()).offset(MAX_VERSIONS)).all()
    for o in old:
        db.delete(o)
    return v


def apply(r: Resume, content: ResumeContent, meta: dict) -> None:
    r.label, r.target_role, r.template = meta["label"], meta["target_role"], meta["template"]
    r.content = content.model_dump()
    for k, v in legacy_columns(content).items():
        setattr(r, k, v)


def check_upload(db: Session, user: User, upload_id: str | None) -> str | None:
    if not upload_id:
        return None
    u = db.get(ResumeUpload, upload_id)
    if u is None or u.user_id != user.id:
        raise HTTPException(422, "The uploaded file you referenced was not found.")
    return u.id


# ---------------------------------------------------------------- CRUD
@router.get("/resumes", response_model=list[ResumeOut])
def list_resumes(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Resume).where(Resume.user_id == user.id).order_by(Resume.updated_at.desc()))
    return [resume_out(r, db) for r in rows]


@router.post("/resumes", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
def create_resume(body: ResumeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    content, meta = parse_body(body, db, user)
    r = Resume(user_id=user.id, source_upload_id=check_upload(db, user, body.source_upload_id))
    apply(r, content, meta)
    db.add(r)
    db.commit()
    return resume_out(r, db)


@router.get("/resumes/{resume_id}", response_model=ResumeOut)
def get_resume(resume_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return resume_out(owned_resume(db, user, resume_id), db)


@router.put("/resumes/{resume_id}", response_model=ResumeOut)
def update_resume(resume_id: str, body: ResumeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = owned_resume(db, user, resume_id)
    content, meta = parse_body(body, db, user)
    changed = snapshot_of(r) != {**meta, "content": content.model_dump()}
    if changed:
        add_version(db, r, user, "Automatic snapshot before edit")
    apply(r, content, meta)
    db.commit()
    return resume_out(r, db)


@router.delete("/resumes/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(resume_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(owned_resume(db, user, resume_id))
    db.commit()


@router.post("/resumes/{resume_id}/duplicate", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
def duplicate_resume(resume_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Start a new resume (e.g. for another job role) from an existing one. The original is untouched."""
    src = owned_resume(db, user, resume_id)
    r = Resume(user_id=user.id)
    apply(r, ResumeContent.model_validate(content_of(src)), dict(label=f"Copy of {src.label or 'resume'}"[:160], target_role=src.target_role, template=src.template or "classic"))
    db.add(r)
    db.commit()
    return resume_out(r, db)


# ---------------------------------------------------------------- versions
def version_out(v: ResumeVersion) -> dict:
    return {"id": v.id, "versionNo": v.version_no, "label": v.label, "createdAt": ms(v.created_at)}


def owned_version(db: Session, user: User, r: Resume, version_id: str) -> ResumeVersion:
    v = db.get(ResumeVersion, version_id)
    if v is None or v.resume_id != r.id or v.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Version not found.")
    return v


@router.get("/resumes/{resume_id}/versions")
def list_versions(resume_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = owned_resume(db, user, resume_id)
    rows = db.scalars(select(ResumeVersion).where(ResumeVersion.resume_id == r.id).order_by(ResumeVersion.version_no.desc()))
    return [version_out(v) for v in rows]


@router.post("/resumes/{resume_id}/versions", status_code=status.HTTP_201_CREATED)
def save_version(resume_id: str, body: VersionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Manually snapshot the resume as currently saved."""
    r = owned_resume(db, user, resume_id)
    v = add_version(db, r, user, body.label.strip() or "Saved version")
    db.commit()
    return version_out(v)


@router.get("/resumes/{resume_id}/versions/{version_id}")
def get_version(resume_id: str, version_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    v = owned_version(db, user, owned_resume(db, user, resume_id), version_id)
    return {**version_out(v), "snapshot": v.snapshot}


@router.get("/resumes/{resume_id}/compare")
def compare_versions(resume_id: str, a: str, b: str = "current", user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Field-level differences. `a` and `b` are version ids or the word 'current'."""
    r = owned_resume(db, user, resume_id)
    snap = lambda ref: snapshot_of(r) if ref == "current" else owned_version(db, user, r, ref).snapshot
    return {"changes": diff_snapshots(snap(a), snap(b))}


@router.post("/resumes/{resume_id}/versions/{version_id}/restore", response_model=ResumeOut)
def restore_version(resume_id: str, version_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Restoring first snapshots the current state, so nothing is ever lost."""
    r = owned_resume(db, user, resume_id)
    v = owned_version(db, user, r, version_id)
    snap = v.snapshot
    content = ResumeContent.model_validate(snap.get("content") or {})
    add_version(db, r, user, "Automatic snapshot before restore")
    apply(r, content, dict(label=snap.get("label") or r.label, target_role=snap.get("target_role") or "", template=snap.get("template") if template_is_available(db, user, snap.get("template") or "") else "classic"))
    db.commit()
    return resume_out(r, db)


# ---------------------------------------------------------------- export
MIME = {"pdf": "application/pdf", "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}


@router.post("/resume-export")
def export_resume(body: ExportIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Render the content you send (saved or not) as PDF/DOCX in the chosen template."""
    if body.format not in MIME:
        raise HTTPException(422, "Format must be pdf or docx.")
    custom = find_custom(db, user, body.template)
    if body.template not in TEMPLATES and custom is None:
        raise HTTPException(422, "Choose one of the available templates.")
    style = exporter.style_from_custom(custom.name, custom.style) if custom else None
    try:
        content = ResumeContent.model_validate(body.content)
    except ValidationError:
        raise HTTPException(422, "The resume data is invalid.") from None
    errors = validate_content(content)
    if errors:
        raise HTTPException(422, " ".join(errors[:4]))
    if not any(exporter.sections(content).values()) and not content.personal.full_name:
        raise HTTPException(422, "The resume is empty. Add some information before exporting.")
    data = exporter.render_pdf(content, body.template, style) if body.format == "pdf" else exporter.render_docx(content, body.template, style)
    return Response(data, media_type=MIME[body.format], headers={
        "Content-Disposition": f'attachment; filename="{exporter.safe_filename(content, body.format)}"', "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})
