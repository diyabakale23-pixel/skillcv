"""Custom resume templates: layouts the user designs and can then use in the builder, preview and PDF/DOCX export.

The five built-in templates live in code (resume_schema.TEMPLATES / exporter.TEMPLATE_STYLES) and are not affected by anything here.
"""
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from ..common import ms
from ..database import get_db
from ..deps import current_user
from ..models import CustomTemplate, Resume, User
from ..resume_schema import TEMPLATES
from ..schemas import TemplateIn, TemplateOut

router = APIRouter(prefix="/api/templates", tags=["templates"])
MAX_CUSTOM_TEMPLATES = 20


def out(t: CustomTemplate) -> TemplateOut:
    return TemplateOut(id=t.id, name=t.name, description=t.description or "", style=t.style, createdAt=ms(t.created_at), updatedAt=ms(t.updated_at))


def owned_template(db: Session, user: User, template_id: str) -> CustomTemplate:
    t = db.get(CustomTemplate, template_id)
    if t is None or t.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Template not found.")
    return t


def find_custom(db: Session, user: User, template_id: str) -> CustomTemplate | None:
    """The user's own custom template with this id, or None (also None for built-in ids and other people's templates)."""
    if template_id in TEMPLATES:
        return None
    t = db.get(CustomTemplate, template_id)
    return t if t is not None and t.user_id == user.id else None


def template_is_available(db: Session, user: User, template_id: str) -> bool:
    return template_id in TEMPLATES or find_custom(db, user, template_id) is not None


@router.get("", response_model=list[TemplateOut])
def list_templates(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(CustomTemplate).where(CustomTemplate.user_id == user.id).order_by(CustomTemplate.created_at, CustomTemplate.id))
    return [out(t) for t in rows]


@router.post("", response_model=TemplateOut, status_code=status.HTTP_201_CREATED)
def create_template(body: TemplateIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    count = db.scalar(select(func.count()).select_from(CustomTemplate).where(CustomTemplate.user_id == user.id)) or 0
    if count >= MAX_CUSTOM_TEMPLATES:
        raise HTTPException(422, f"You can keep up to {MAX_CUSTOM_TEMPLATES} custom templates. Delete one to add another.")
    t = CustomTemplate(user_id=user.id, name=body.name.strip(), description=body.description.strip(), style=body.style.model_dump())
    if not t.name:
        raise HTTPException(422, "Give the template a name.")
    db.add(t)
    db.commit()
    return out(t)


@router.put("/{template_id}", response_model=TemplateOut)
def update_template(template_id: str, body: TemplateIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    t = owned_template(db, user, template_id)
    name = body.name.strip()
    if not name:
        raise HTTPException(422, "Give the template a name.")
    t.name, t.description, t.style = name, body.description.strip(), body.style.model_dump()
    db.commit()
    return out(t)


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_template(template_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Resumes that used this template fall back to Classic Professional, so none is left pointing at a missing layout."""
    t = owned_template(db, user, template_id)
    db.execute(update(Resume).where(Resume.user_id == user.id, Resume.template == t.id).values(template="classic"))
    db.delete(t)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
