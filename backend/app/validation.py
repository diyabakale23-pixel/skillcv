"""Server-side file and metadata validation. Mirrors src/lib/documents.ts so the
browser checks are never the only line of defence."""
import zipfile
from datetime import date
from io import BytesIO
from urllib.parse import urlparse

DOCUMENT_CATEGORIES = [
    "Academic Marks Cards",
    "Skill Certificates",
    "Internship Certificates",
    "Workshop Certificates",
    "Hackathon Certificates",
    "Other Achievements",
]
ACADEMIC_TYPES = [
    "10th marks card",
    "12th / PUC marks card",
    "Diploma marks card",
    "Engineering semester marks card",
    "Consolidated marks card",
    "Other academic document",
]
ENGINEERING_SEMESTER = "Engineering semester marks card"

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
DOC_MIME = {
    "pdf": "application/pdf",
    "doc": "application/msword",
    "docx": DOCX_MIME,
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
}
DOC_LABEL = "PDF, DOC, DOCX, JPG, JPEG and PNG"
# Only these can be shown inside the browser; Word files are always served as downloads.
PREVIEWABLE_MIME = {"application/pdf", "image/png", "image/jpeg"}
MIME_ALIASES = {
    "application/pdf": {"application/x-pdf", "application/acrobat", "application/vnd.pdf", "text/pdf"},
    "image/jpeg": {"image/jpg", "image/pjpeg"},
    "image/png": {"image/x-png"},
    "application/msword": {"application/vnd.ms-word", "application/x-msword", "application/doc", "application/vnd.msword"},
    # Some browsers/OSes label a .docx as a generic zip; the contents are verified below anyway.
    DOCX_MIME: {"application/zip", "application/x-zip-compressed", "application/vnd.ms-word.document.12"},
}
RESUME_MIME = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


class ValidationFailure(ValueError):
    pass


def extension(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def safe_display_name(filename: str) -> str:
    """Strip any path and control characters; the stored file never uses this name."""
    name = filename.replace("\\", "/").rsplit("/", 1)[-1]
    name = "".join(ch for ch in name if ch.isprintable()).strip()
    return name[:255] or "file"


def signature_ok(data: bytes, ext: str) -> bool:
    if ext == "pdf":
        return data.startswith(b"%PDF-")
    if ext == "png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in ("jpg", "jpeg"):
        return data.startswith(b"\xff\xd8\xff")
    if ext == "doc":
        # Legacy Word = OLE2 compound file that contains a "WordDocument" stream
        return data.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1") and "WordDocument".encode("utf-16-le") in data
    if ext == "docx":
        # DOCX = ZIP container holding word/document.xml (names only; nothing is decompressed)
        if not data.startswith(b"PK\x03\x04"):
            return False
        try:
            names = set(zipfile.ZipFile(BytesIO(data)).namelist())
        except (zipfile.BadZipFile, OSError):
            return False
        return "[Content_Types].xml" in names and "word/document.xml" in names
    return False


def check_file(filename: str, content_type: str | None, data: bytes, allowed: dict[str, str], max_bytes: int, label: str) -> tuple[str, str]:
    """Returns (extension, canonical_mime). Raises ValidationFailure."""
    ext = extension(filename)
    if ext not in allowed:
        raise ValidationFailure(f"Only {label} files are supported.")
    mime = allowed[ext]
    accepted = {mime, "application/octet-stream", *MIME_ALIASES.get(mime, ())}
    if content_type and content_type.split(";")[0].strip().lower() not in accepted:
        raise ValidationFailure("The file type does not match its extension.")
    if not data:
        raise ValidationFailure("This file is empty.")
    if len(data) > max_bytes:
        raise ValidationFailure(f"Each file must be {max_bytes // (1024 * 1024)} MB or smaller.")
    if not signature_ok(data, ext):
        raise ValidationFailure("The file contents do not match a supported format.")
    return ext, mime


def parse_date(value: str, field: str, required: bool) -> date | None:
    value = (value or "").strip()
    if not value:
        if required:
            raise ValidationFailure(f"Choose an {field}.")
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValidationFailure(f"Enter a valid {field}.") from None


def safe_http_url(value: str) -> str | None:
    try:
        u = urlparse(value)
    except ValueError:
        return None
    if u.scheme in ("http", "https") and u.netloc:
        return value
    return None
