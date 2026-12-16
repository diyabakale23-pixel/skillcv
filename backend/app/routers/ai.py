from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .. import ai
from ..deps import current_user
from ..models import User

router = APIRouter(prefix="/api/ai", tags=["ai"])


class ImproveIn(BaseModel):
    section: Literal["summary", "objective", "experience", "project", "achievements", "skills"]
    text: str = Field(max_length=6000)
    job_title: str = Field(default="", max_length=160)
    job_keywords: str = Field(default="", max_length=800)


@router.get("/status")
def ai_status(user: User = Depends(current_user)):
    """Whether AI features are configured. Never returns the key."""
    return ai.status()


@router.post("/improve")
def improve(body: ImproveIn, user: User = Depends(current_user)):
    if len(body.text.strip()) < 10:
        raise HTTPException(422, "Write a little more first. There isn't enough text to improve.")
    ai.check_rate_limit(user.id)
    return ai.improve(body.section, body.text, body.job_title, body.job_keywords)
