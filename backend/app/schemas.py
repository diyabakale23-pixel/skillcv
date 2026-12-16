from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class ApiModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


# ---------- auth / user ----------
class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Enter your name.")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class UserOut(ApiModel):
    id: str
    name: str
    email: str
    location: str
    target_role: str
    created_at: datetime


class ProfileIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    location: str = Field(default="", max_length=120)
    target_role: str = Field(default="", max_length=120)


class SettingsOut(ApiModel):
    email_notifications: bool
    ai_suggestions: bool
    weekly_report: bool


class SettingsIn(BaseModel):
    email_notifications: bool
    ai_suggestions: bool
    weekly_report: bool


class DeleteAccountIn(BaseModel):
    password: str = Field(min_length=1, max_length=72)


# ---------- documents ----------
class DocumentDetailsIn(BaseModel):
    """Same fields as DocumentDetails in src/lib/documents.ts (camelCase on the wire)."""

    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(max_length=200)
    organization: str = Field(max_length=200)
    category: str
    issue_date: str = Field(alias="issueDate", default="")
    expiry_date: str = Field(alias="expiryDate", default="")
    credential_id: str = Field(alias="credentialId", default="", max_length=200)
    verification_url: str = Field(alias="verificationUrl", default="", max_length=2048)
    description: str = Field(default="", max_length=3000)
    academic_type: str = Field(alias="academicType", default="")
    academic_year: str = Field(alias="academicYear", default="", max_length=30)
    semester: str = Field(default="", max_length=2)


class DocumentOut(BaseModel):
    model_config = ConfigDict(populate_by_name=True, from_attributes=True)

    id: str
    name: str
    organization: str
    category: str
    issueDate: str
    expiryDate: str
    credentialId: str
    verificationUrl: str
    description: str
    academicType: str
    academicYear: str
    semester: str
    inResume: bool
    fileName: str
    fileType: str
    fileSize: int
    url: str
    createdAt: int  # epoch milliseconds


class CertificationSelectionIn(BaseModel):
    selected: bool


# ---------- resumes ----------
class ResumeIn(BaseModel):
    """New-style body: label, target_role, template, content. The old 3-textbox body
    (name/title/email/summary/experience/skills) is still accepted and converted."""

    model_config = ConfigDict(populate_by_name=True)

    label: str = Field(default="", max_length=160)
    target_role: str = Field(default="", max_length=120)
    template: str = Field(default="classic", max_length=30)
    content: dict | None = None
    source_upload_id: str | None = None
    # legacy
    name: str | None = Field(default=None, max_length=120)
    title: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=254)
    summary: str | None = Field(default=None, max_length=5000)
    experience: str | None = Field(default=None, max_length=20000)
    skills: str | None = Field(default=None, max_length=2000)


class ResumeOut(BaseModel):
    id: str
    label: str
    targetRole: str
    template: str
    content: dict
    completion: dict
    versionCount: int
    createdAt: int
    updatedAt: int
    # legacy fields kept for older clients
    name: str
    title: str
    email: str
    summary: str
    experience: str
    skills: str


class ResumeUploadOut(BaseModel):
    id: str
    fileName: str
    fileSize: int
    createdAt: int
    fileType: str = ""
    textLength: int = 0
    hasText: bool = False


class ResumeUploadDetail(ResumeUploadOut):
    parsed: dict
    notes: list[str]
    extractedText: str


class ExportIn(BaseModel):
    content: dict
    template: str = "classic"
    format: str = "pdf"


class VersionIn(BaseModel):
    label: str = Field(default="", max_length=160)


# ---------- custom resume templates ----------
SECTION_KEYS = ("summary", "experience", "education", "skills", "projects", "certifications", "additional")


class TemplateStyle(BaseModel):
    serif: bool = False
    align: Literal["left", "center"] = "left"
    accent: str = Field(default="#0F766E", pattern=r"^#[0-9A-Fa-f]{6}$")
    heading: Literal["rule", "plain", "caps"] = "rule"
    nameSize: int = Field(default=28, ge=22, le=36)
    order: list[str] = Field(default_factory=lambda: list(SECTION_KEYS))

    @field_validator("order")
    @classmethod
    def _order_is_every_section_once(cls, v: list[str]) -> list[str]:
        if sorted(v) != sorted(SECTION_KEYS):
            raise ValueError("Section order must list each section exactly once.")
        return v


class TemplateIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    description: str = Field(default="", max_length=200)
    style: TemplateStyle


class TemplateOut(BaseModel):
    id: str
    name: str
    description: str
    style: TemplateStyle
    createdAt: int
    updatedAt: int
