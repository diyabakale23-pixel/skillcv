from datetime import timezone
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import ValidationError
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..deps import current_user
from ..models import Document, User
from ..schemas import CertificationSelectionIn, DocumentDetailsIn, DocumentOut
from ..storage import delete_file, path_for, save_bytes
from ..validation import (
    ACADEMIC_TYPES,
    DOC_LABEL,
    DOC_MIME,
    DOCUMENT_CATEGORIES,
    ENGINEERING_SEMESTER,
    PREVIEWABLE_MIME,
    ValidationFailure,
    check_file,
    parse_date,
    safe_display_name,
    safe_http_url,
)

router = APIRouter(prefix="/api/documents", tags=["documents"])
KIND = "documents"
ACADEMIC = "Academic Marks Cards"


def to_out(d: Document) -> DocumentOut:
    return DocumentOut(
        id=d.id,
        name=d.name,
        organization=d.organization,
        category=d.category,
        issueDate=d.issue_date.isoformat(),
        expiryDate=d.expiry_date.isoformat() if d.expiry_date else "",
        credentialId=d.credential_id,
        verificationUrl=d.verification_url,
        description=d.description,
        academicType=d.academic_type,
        academicYear=d.academic_year,
        semester=d.semester,
        inResume=d.in_resume,
        fileName=d.original_filename,
        fileType=d.mime_type,
        fileSize=d.size_bytes,
        url=f"/api/documents/{d.id}/file",
        createdAt=int(d.created_at.replace(tzinfo=timezone.utc).timestamp() * 1000),
    )


def normalize_details(d: DocumentDetailsIn) -> dict:
    """Server-side twin of detailsError() in src/lib/documents.ts. Returns column values."""
    try:
        name, org = d.name.strip(), d.organization.strip()
        if not name:
            raise ValidationFailure("Enter a document name.")
        if not org:
            raise ValidationFailure("Enter the issuing organization.")
        if d.category not in DOCUMENT_CATEGORIES:
            raise ValidationFailure("Choose a valid category.")
        issue = parse_date(d.issue_date, "issue date", required=True)
        expiry = parse_date(d.expiry_date, "expiry date", required=False)
        if expiry and issue and expiry < issue:
            raise ValidationFailure("Expiry date cannot be before the issue date.")
        url = d.verification_url.strip()
        if url and not safe_http_url(url):
            raise ValidationFailure("Enter a valid http:// or https:// verification URL.")

        academic_type = academic_year = semester = ""
        if d.category == ACADEMIC:
            academic_type = d.academic_type or "10th marks card"
            if academic_type not in ACADEMIC_TYPES:
                raise ValidationFailure("Choose a valid academic document type.")
            academic_year = d.academic_year.strip()
            if academic_type == ENGINEERING_SEMESTER:
                semester = d.semester
                if not academic_year or semester not in {str(i) for i in range(1, 9)}:
                    raise ValidationFailure("Enter the academic year and semester.")
    except ValidationFailure as e:
        raise HTTPException(422, str(e)) from None
    return dict(
        name=name,
        organization=org,
        category=d.category,
        issue_date=issue,
        expiry_date=expiry,
        credential_id=d.credential_id.strip(),
        verification_url=url,
        description=d.description.strip(),
        academic_type=academic_type,
        academic_year=academic_year,
        semester=semester,
    )


def owned(db: Session, user: User, doc_id: str) -> Document:
    doc = db.get(Document, doc_id)
    # 404 (not 403) so IDs belonging to other users are indistinguishable from missing ones.
    if doc is None or doc.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found.")
    return doc


@router.get("", response_model=list[DocumentOut])
def list_documents(
    q: str = "",
    category: str = "all",
    sort: Literal["newest", "oldest"] = "newest",
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    stmt = select(Document).where(Document.user_id == user.id)
    if category != "all":
        stmt = stmt.where(Document.category == category)
    term = q.strip()
    if term:
        cols = (Document.name, Document.organization, Document.credential_id, Document.academic_year, Document.semester, Document.academic_type)
        stmt = stmt.where(or_(*(c.icontains(term, autoescape=True) for c in cols)))
    stmt = stmt.order_by(Document.created_at.asc() if sort == "oldest" else Document.created_at.desc(), Document.id)
    return [to_out(d) for d in db.scalars(stmt)]


@router.post("", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def create_document(
    file: UploadFile = File(...),
    name: str = Form(""),
    organization: str = Form(""),
    category: str = Form("Skill Certificates"),
    issueDate: str = Form(""),
    expiryDate: str = Form(""),
    credentialId: str = Form(""),
    verificationUrl: str = Form(""),
    description: str = Form(""),
    academicType: str = Form(""),
    academicYear: str = Form(""),
    semester: str = Form(""),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    try:
        details = DocumentDetailsIn(
            name=name, organization=organization, category=category, issueDate=issueDate, expiryDate=expiryDate,
            credentialId=credentialId, verificationUrl=verificationUrl, description=description,
            academicType=academicType, academicYear=academicYear, semester=semester,
        )
    except ValidationError:
        raise HTTPException(422, "One of the fields is too long.") from None
    values = normalize_details(details)

    limit = get_settings().max_document_bytes
    data = await file.read(limit + 1)  # never buffer more than the limit
    filename = safe_display_name(file.filename or "file")
    try:
        ext, mime = check_file(filename, file.content_type, data, DOC_MIME, limit, DOC_LABEL)
    except ValidationFailure as e:
        raise HTTPException(422, str(e)) from None

    stored = save_bytes(KIND, data, ext)
    doc = Document(user_id=user.id, original_filename=filename, stored_name=stored, mime_type=mime, size_bytes=len(data), **values)
    db.add(doc)
    try:
        db.commit()
    except Exception:
        db.rollback()
        delete_file(KIND, stored)
        raise
    return to_out(doc)


@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(doc_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return to_out(owned(db, user, doc_id))


@router.put("/{doc_id}", response_model=DocumentOut)
def update_document(doc_id: str, body: DocumentDetailsIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    doc = owned(db, user, doc_id)
    for key, value in normalize_details(body).items():
        setattr(doc, key, value)
    if doc.category == ACADEMIC:
        doc.in_resume = False  # academic documents can never be resume certifications
    db.commit()
    return to_out(doc)


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(doc_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    doc = owned(db, user, doc_id)
    stored = doc.stored_name
    db.delete(doc)
    db.commit()
    delete_file(KIND, stored)


@router.put("/{doc_id}/certification", response_model=DocumentOut)
def set_certification(doc_id: str, body: CertificationSelectionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Opt a certificate in/out of the resume. Nothing is ever added automatically."""
    doc = owned(db, user, doc_id)
    if body.selected and doc.category == ACADEMIC:
        raise HTTPException(422, "Academic marks cards can't be added as certifications.")
    doc.in_resume = body.selected
    db.commit()
    return to_out(doc)


@router.get("/{doc_id}/file")
def get_file(doc_id: str, download: bool = False, user: User = Depends(current_user), db: Session = Depends(get_db)):
    doc = owned(db, user, doc_id)
    path = path_for(KIND, doc.stored_name)
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "The file is missing from storage.")
    return FileResponse(
        path,
        media_type=doc.mime_type,
        filename=doc.original_filename,
        # Word files can't be rendered by a browser, so they are always delivered as downloads.
        content_disposition_type="inline" if (not download and doc.mime_type in PREVIEWABLE_MIME) else "attachment",
        headers={
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-cache",
            # The app previews PDFs in an <iframe> on the same origin; the global DENY would blank it.
            "X-Frame-Options": "SAMEORIGIN",
        },
    )
