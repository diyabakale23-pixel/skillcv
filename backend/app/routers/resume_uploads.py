from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..common import ms
from ..config import get_settings
from ..database import get_db
from ..deps import current_user
from ..models import ResumeUpload, User
from ..parser import INVALID_RESUME_MESSAGE, ExtractionError, extract_text, looks_like_resume, parse_resume_text
from ..schemas import ResumeUploadDetail, ResumeUploadOut
from ..storage import delete_file, path_for, save_bytes
from ..validation import RESUME_MIME, ValidationFailure, check_file, safe_display_name

router = APIRouter(prefix="/api/resume-uploads", tags=["resume uploads"])
KIND = "resumes"


def out(u: ResumeUpload) -> ResumeUploadOut:
    return ResumeUploadOut(id=u.id, fileName=u.original_filename, fileSize=u.size_bytes, createdAt=ms(u.created_at), fileType=u.mime_type,
                           textLength=len(u.extracted_text or ""), hasText=bool((u.extracted_text or "").strip()))


def detail(u: ResumeUpload) -> ResumeUploadDetail:
    return ResumeUploadDetail(**out(u).model_dump(), parsed=u.parsed or {}, notes=u.parse_notes or [], extractedText=u.extracted_text or "")


def owned_upload(db: Session, user: User, upload_id: str) -> ResumeUpload:
    u = db.get(ResumeUpload, upload_id)
    if u is None or u.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Uploaded resume not found.")
    return u


@router.get("", response_model=list[ResumeUploadOut])
def list_uploads(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(ResumeUpload).where(ResumeUpload.user_id == user.id).order_by(ResumeUpload.created_at.desc()))
    return [out(u) for u in rows]


@router.post("", response_model=ResumeUploadDetail, status_code=status.HTTP_201_CREATED)
async def upload_resume(file: UploadFile = File(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    limit = get_settings().max_resume_upload_bytes
    data = await file.read(limit + 1)
    filename = safe_display_name(file.filename or "resume")
    try:
        ext, mime = check_file(filename, file.content_type, data, RESUME_MIME, limit, "PDF and DOCX")
    except ValidationFailure as e:
        raise HTTPException(422, str(e)) from None
    try:
        text = extract_text(data, ext)
    except ExtractionError as e:
        raise HTTPException(422, str(e)) from None
    # The content decides, not the file name or type: marks cards, certificates, ID cards and random documents are not resumes.
    if not text.strip():
        raise HTTPException(422, f"{INVALID_RESUME_MESSAGE} No readable text was found in this file (scanned images are not supported).")
    if not looks_like_resume(text):
        raise HTTPException(422, INVALID_RESUME_MESSAGE)
    parsed, notes = parse_resume_text(text)
    stored = save_bytes(KIND, data, ext)
    row = ResumeUpload(user_id=user.id, original_filename=filename, stored_name=stored, mime_type=mime, size_bytes=len(data),
                       extracted_text=text, parsed=parsed.model_dump() if parsed else None, parse_notes=notes)
    db.add(row)
    try:
        db.commit()
    except Exception:
        db.rollback()
        delete_file(KIND, stored)
        raise
    return detail(row)


@router.get("/{upload_id}", response_model=ResumeUploadDetail)
def get_upload(upload_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return detail(owned_upload(db, user, upload_id))


@router.get("/{upload_id}/file")
def download_upload(upload_id: str, download: bool = True, user: User = Depends(current_user), db: Session = Depends(get_db)):
    u = owned_upload(db, user, upload_id)
    path = path_for(KIND, u.stored_name)
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "The file is missing from storage.")
    return FileResponse(path, media_type=u.mime_type, filename=u.original_filename,
                        content_disposition_type="attachment" if download else "inline",
                        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-cache"})


@router.delete("/{upload_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_upload(upload_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    u = owned_upload(db, user, upload_id)
    stored = u.stored_name
    db.delete(u)
    db.commit()
    delete_file(KIND, stored)
