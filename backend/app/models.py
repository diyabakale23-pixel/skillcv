import uuid
from datetime import date, datetime, timezone

from sqlalchemy import JSON, BigInteger, Boolean, Date, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


# MySQL's plain DATETIME has 1-second resolution, which makes "newest first" ordering ambiguous
# for files uploaded in the same second. DATETIME(6) keeps microseconds.
Timestamp = DateTime().with_variant(mysql.DATETIME(fsp=6), "mysql", "mariadb")


# MySQL TEXT holds 64 KB; extracted resume text and report JSON can be larger.
LongText = Text().with_variant(mysql.LONGTEXT(), "mysql", "mariadb")
LongJSON = JSON  # MySQL JSON (MariaDB maps it to LONGTEXT) is large enough for reports and snapshots


def new_id() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    location: Mapped[str] = mapped_column(String(120), default="")
    target_role: Mapped[str] = mapped_column(String(120), default="")
    email_notifications: Mapped[bool] = mapped_column(Boolean, default=True)
    ai_suggestions: Mapped[bool] = mapped_column(Boolean, default=True)
    weekly_report: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)

    documents: Mapped[list["Document"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    resumes: Mapped[list["Resume"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    resume_uploads: Mapped[list["ResumeUpload"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    ats_reports: Mapped[list["AtsReport"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    skill_reports: Mapped[list["SkillGapReport"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    job_descriptions: Mapped[list["JobDescription"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    learning_items: Mapped[list["LearningProgress"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    custom_templates: Mapped[list["CustomTemplate"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Document(Base):
    """A certificate or academic marks card, with its file stored on disk."""

    __tablename__ = "documents"
    __table_args__ = (Index("ix_documents_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(200))
    organization: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(40))
    issue_date: Mapped[date] = mapped_column(Date)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    credential_id: Mapped[str] = mapped_column(String(200), default="")
    verification_url: Mapped[str] = mapped_column(String(2048), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    academic_type: Mapped[str] = mapped_column(String(60), default="")
    academic_year: Mapped[str] = mapped_column(String(30), default="")
    semester: Mapped[str] = mapped_column(String(2), default="")
    in_resume: Mapped[bool] = mapped_column(Boolean, default=False)

    original_filename: Mapped[str] = mapped_column(String(255))
    stored_name: Mapped[str] = mapped_column(String(80))
    mime_type: Mapped[str] = mapped_column(String(100))  # .docx's MIME type alone is 71 characters
    size_bytes: Mapped[int] = mapped_column(BigInteger)

    created_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship(back_populates="documents")


class Resume(Base):
    """A resume created in the Resume Builder.

    `content` holds the structured resume (see resume_schema.ResumeContent). The original
    full_name/job_title/email/summary/experience/skills columns are kept so databases created
    by earlier versions keep working; they are refreshed from `content` on every save, and rows
    that predate `content` are converted on read (see resume_schema.content_from_legacy).
    """

    __tablename__ = "resumes"
    __table_args__ = (Index("ix_resumes_user_updated", "user_id", "updated_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    label: Mapped[str] = mapped_column(String(160), default="")  # the user's name for this resume, e.g. "Data Analyst resume"
    target_role: Mapped[str] = mapped_column(String(120), default="")
    template: Mapped[str] = mapped_column(String(30), default="classic")
    content: Mapped[dict | None] = mapped_column(LongJSON, nullable=True)
    source_upload_id: Mapped[str | None] = mapped_column(ForeignKey("resume_uploads.id", ondelete="SET NULL"), nullable=True)
    # legacy columns (kept for backwards compatibility)
    full_name: Mapped[str] = mapped_column(String(120), default="")
    job_title: Mapped[str] = mapped_column(String(120), default="")
    email: Mapped[str] = mapped_column(String(254), default="")
    summary: Mapped[str] = mapped_column(Text, default="")
    experience: Mapped[str] = mapped_column(Text, default="")
    skills: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship(back_populates="resumes")
    versions: Mapped[list["ResumeVersion"]] = relationship(back_populates="resume", cascade="all, delete-orphan")


class CustomTemplate(Base):
    """A resume layout designed by the user (font, colours, section order). The five built-in templates are code, not rows,
    so they can never be changed or removed by this table."""

    __tablename__ = "custom_templates"
    __table_args__ = (Index("ix_custom_templates_user", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: "c-" + uuid.uuid4().hex[:16])  # fits resumes.template VARCHAR(30)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(60))
    description: Mapped[str] = mapped_column(String(200), default="")
    style: Mapped[dict] = mapped_column(JSON)  # {serif, align, accent, heading, nameSize, order}
    created_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship(back_populates="custom_templates")


class ResumeVersion(Base):
    """A snapshot of a resume (taken automatically before each content change, or manually)."""

    __tablename__ = "resume_versions"
    __table_args__ = (Index("ix_resume_versions_resume", "resume_id", "version_no"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    resume_id: Mapped[str] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    version_no: Mapped[int] = mapped_column(Integer)
    label: Mapped[str] = mapped_column(String(160), default="")
    snapshot: Mapped[dict] = mapped_column(LongJSON)  # {label, target_role, template, content}
    created_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)

    resume: Mapped[Resume] = relationship(back_populates="versions")


class ResumeUpload(Base):
    """A PDF/DOCX resume the user uploaded from the Upload Resume page."""

    __tablename__ = "resume_uploads"
    __table_args__ = (Index("ix_resume_uploads_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    original_filename: Mapped[str] = mapped_column(String(255))
    stored_name: Mapped[str] = mapped_column(String(80))
    mime_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    extracted_text: Mapped[str] = mapped_column(LongText, default="")
    parsed: Mapped[dict | None] = mapped_column(LongJSON, nullable=True)  # best-effort ResumeContent
    parse_notes: Mapped[list | None] = mapped_column(JSON, nullable=True)  # things the parser could not find
    created_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)

    user: Mapped[User] = relationship(back_populates="resume_uploads")


class JobDescription(Base):
    """A job description the user saved in the Job Tracker."""

    __tablename__ = "job_descriptions"
    __table_args__ = (Index("ix_job_descriptions_user_updated", "user_id", "updated_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(160))
    company: Mapped[str] = mapped_column(String(160), default="")
    url: Mapped[str] = mapped_column(String(2048), default="")
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="saved")  # saved|applied|interview|offer|rejected
    resume_id: Mapped[str | None] = mapped_column(ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship(back_populates="job_descriptions")


class AtsReport(Base):
    """A saved ATS compatibility analysis (resume text vs. a job description)."""

    __tablename__ = "ats_reports"
    __table_args__ = (Index("ix_ats_reports_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    resume_id: Mapped[str | None] = mapped_column(ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True)
    upload_id: Mapped[str | None] = mapped_column(ForeignKey("resume_uploads.id", ondelete="SET NULL"), nullable=True)
    job_description_id: Mapped[str | None] = mapped_column(ForeignKey("job_descriptions.id", ondelete="SET NULL"), nullable=True)
    resume_label: Mapped[str] = mapped_column(String(200), default="")  # kept even if the resume is later deleted
    job_title: Mapped[str] = mapped_column(String(160))
    job_description: Mapped[str] = mapped_column(Text)
    score: Mapped[int] = mapped_column(Integer)
    result: Mapped[dict] = mapped_column(LongJSON)
    created_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)

    user: Mapped[User] = relationship(back_populates="ats_reports")


class SkillGapReport(Base):
    """A saved skill-gap analysis for one target role."""

    __tablename__ = "skill_gap_reports"
    __table_args__ = (Index("ix_skill_gap_reports_user_created", "user_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    resume_id: Mapped[str | None] = mapped_column(ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True)
    role: Mapped[str] = mapped_column(String(160))
    experience_level: Mapped[str] = mapped_column(String(20), default="")
    mode: Mapped[str] = mapped_column(String(20))  # "ai" | "rule-based"
    match_percent: Mapped[int] = mapped_column(Integer)
    input_skills: Mapped[list] = mapped_column(JSON)
    result: Mapped[dict] = mapped_column(LongJSON)
    created_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)

    user: Mapped[User] = relationship(back_populates="skill_reports")


class LearningProgress(Base):
    """The user's own learning status for a skill they chose to work on."""

    __tablename__ = "learning_progress"
    __table_args__ = (UniqueConstraint("user_id", "skill", "role", name="uq_learning_user_skill_role"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    skill: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(160), default="")
    status: Mapped[str] = mapped_column(String(20), default="in_progress")  # in_progress | completed
    done_items: Mapped[list | None] = mapped_column(JSON, nullable=True)  # learning activities the user ticked off
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(Timestamp, default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship(back_populates="learning_items")
