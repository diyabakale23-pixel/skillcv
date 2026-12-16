"""Structured resume content shared by the builder, uploads, ATS checker, skill-gap analyzer and export.

Everything here is derived from what the user typed (or what the parser extracted and the user
confirmed). There is no sample data anywhere in this module.
"""
import re
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

TEMPLATES = ["classic", "modern", "corporate", "technical", "creative"]

Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
Medium = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]
Url = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2048)]
Long = Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)]
Tags = Annotated[list[Short], Field(max_length=60)]


class _M(BaseModel):
    model_config = ConfigDict(extra="ignore")


class Personal(_M):
    full_name: Short = ""
    email: Short = ""
    phone: Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)] = ""
    location: Short = ""
    linkedin: Url = ""
    github: Url = ""
    portfolio: Url = ""


class Professional(_M):
    job_title: Short = ""
    summary: Long = ""
    objective: Long = ""


class Education(_M):
    degree: Short = ""
    specialization: Short = ""
    institution: Short = ""
    start_year: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4)] = ""
    end_year: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4)] = ""
    grade: Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)] = ""


class Experience(_M):
    company: Short = ""
    title: Short = ""
    employment_type: Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)] = ""
    start_date: Annotated[str, StringConstraints(strip_whitespace=True, max_length=20)] = ""
    end_date: Annotated[str, StringConstraints(strip_whitespace=True, max_length=20)] = ""
    current: bool = False
    responsibilities: Annotated[str, StringConstraints(strip_whitespace=True, max_length=6000)] = ""
    achievements: Annotated[str, StringConstraints(strip_whitespace=True, max_length=6000)] = ""


class Skills(_M):
    languages: Tags = []
    frameworks: Tags = []
    databases: Tags = []
    tools: Tags = []
    other: Tags = []


class Project(_M):
    title: Short = ""
    description: Long = ""
    technologies: Tags = []
    url: Url = ""
    github: Url = ""


class Certification(_M):
    name: Short = ""
    issuer: Short = ""
    issue_date: Annotated[str, StringConstraints(strip_whitespace=True, max_length=20)] = ""
    url: Url = ""


class Additional(_M):
    achievements: Tags = []
    awards: Tags = []
    workshops: Tags = []
    internships: Tags = []
    languages_known: Tags = []
    extracurricular: Tags = []


class ResumeContent(_M):
    personal: Personal = Field(default_factory=Personal)
    professional: Professional = Field(default_factory=Professional)
    education: Annotated[list[Education], Field(max_length=20)] = []
    experience: Annotated[list[Experience], Field(max_length=30)] = []
    skills: Skills = Field(default_factory=Skills)
    soft_skills: Tags = []
    projects: Annotated[list[Project], Field(max_length=30)] = []
    certifications: Annotated[list[Certification], Field(max_length=40)] = []
    additional: Additional = Field(default_factory=Additional)


def empty_content() -> dict:
    return ResumeContent().model_dump()


# ---------------------------------------------------------------- validation
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")
PHONE_RE = re.compile(r"^[+()\d][\d\s().\-]{5,}$")
URL_RE = re.compile(r"^https?://[^\s/$.?#][^\s]*$", re.I)


def valid_url(value: str) -> bool:
    return bool(URL_RE.match(value))


def validate_content(c: ResumeContent) -> list[str]:
    """Human-readable problems. Empty list = OK. Empty optional fields are never a problem."""
    errs: list[str] = []
    p = c.personal
    if p.email and not EMAIL_RE.match(p.email):
        errs.append("Enter a valid email address.")
    if p.phone and not PHONE_RE.match(p.phone):
        errs.append("Enter a valid phone number (digits, spaces, +, -, brackets).")
    for label, value in (("LinkedIn", p.linkedin), ("GitHub", p.github), ("Portfolio", p.portfolio)):
        if value and not valid_url(value):
            errs.append(f"{label} URL must start with http:// or https://.")
    for i, e in enumerate(c.education, 1):
        for label, y in (("start year", e.start_year), ("graduation year", e.end_year)):
            if y and not (y.isdigit() and 1950 <= int(y) <= 2100):
                errs.append(f"Education {i}: enter a valid {label} (e.g. 2024).")
        if e.start_year.isdigit() and e.end_year.isdigit() and int(e.end_year) < int(e.start_year):
            errs.append(f"Education {i}: graduation year can't be before the start year.")
    for i, x in enumerate(c.experience, 1):
        if bool(x.company) != bool(x.title):
            errs.append(f"Experience {i}: enter both a company and a job title (or remove the entry).")
    for i, pr in enumerate(c.projects, 1):
        if (pr.description or pr.technologies or pr.url or pr.github) and not pr.title:
            errs.append(f"Project {i}: enter a project title (or remove the entry).")
        for label, value in (("project URL", pr.url), ("GitHub URL", pr.github)):
            if value and not valid_url(value):
                errs.append(f"Project {i}: {label} must start with http:// or https://.")
    for i, ce in enumerate(c.certifications, 1):
        if (ce.issuer or ce.url or ce.issue_date) and not ce.name:
            errs.append(f"Certification {i}: enter the certification name (or remove the entry).")
        if ce.url and not valid_url(ce.url):
            errs.append(f"Certification {i}: credential URL must start with http:// or https://.")
    return errs


# ---------------------------------------------------------------- helpers
def all_skills(c: ResumeContent | dict) -> list[str]:
    """Every technical + soft skill the user listed (project technologies included), de-duplicated."""
    c = c if isinstance(c, ResumeContent) else ResumeContent.model_validate(c)
    out: list[str] = []
    seen: set[str] = set()
    pools = [c.skills.languages, c.skills.frameworks, c.skills.databases, c.skills.tools, c.skills.other, c.soft_skills]
    pools += [p.technologies for p in c.projects]
    for pool in pools:
        for s in pool:
            k = s.strip().lower()
            if k and k not in seen:
                seen.add(k)
                out.append(s.strip())
    return out


def bullet_lines(text: str) -> list[str]:
    """Split a free-text field into individual bullet lines (leading bullet marks removed)."""
    lines = []
    for raw in re.split(r"[\r\n]+", text or ""):
        line = re.sub(r"^\s*(?:[-*\u2022\u25cf\u25aa\u25e6\u2013>]+|\d+[.)])\s*", "", raw).strip()
        if line:
            lines.append(line)
    return lines


def content_to_text(c: ResumeContent | dict) -> str:
    """Plain text of the resume, the way an ATS would read it (also used for keyword matching)."""
    c = c if isinstance(c, ResumeContent) else ResumeContent.model_validate(c)
    out: list[str] = []
    p, pr = c.personal, c.professional
    out += [x for x in (p.full_name, pr.job_title, p.email, p.phone, p.location, p.linkedin, p.github, p.portfolio) if x]
    if pr.summary:
        out += ["SUMMARY", pr.summary]
    if pr.objective:
        out += ["CAREER OBJECTIVE", pr.objective]
    if c.experience:
        out.append("EXPERIENCE")
        for x in c.experience:
            dates = " - ".join(d for d in (x.start_date, "Present" if x.current else x.end_date) if d)
            out.append(" | ".join(v for v in (x.title, x.company, x.employment_type, dates) if v))
            out += [f"- {b}" for b in bullet_lines(x.responsibilities)] + [f"- {b}" for b in bullet_lines(x.achievements)]
    if c.education:
        out.append("EDUCATION")
        for e in c.education:
            yrs = " - ".join(y for y in (e.start_year, e.end_year) if y)
            out.append(" | ".join(v for v in (e.degree, e.specialization, e.institution, yrs, e.grade) if v))
    sk = c.skills
    groups = [("Programming languages", sk.languages), ("Frameworks", sk.frameworks), ("Databases", sk.databases),
              ("Developer tools", sk.tools), ("Other technical skills", sk.other), ("Soft skills", c.soft_skills)]
    if any(g[1] for g in groups):
        out.append("SKILLS")
        out += [f"{name}: {', '.join(vals)}" for name, vals in groups if vals]
    if c.projects:
        out.append("PROJECTS")
        for pj in c.projects:
            out.append(pj.title)
            out += [f"- {b}" for b in bullet_lines(pj.description)]
            if pj.technologies:
                out.append("Technologies: " + ", ".join(pj.technologies))
    if c.certifications:
        out.append("CERTIFICATIONS")
        out += [" | ".join(v for v in (ce.name, ce.issuer, ce.issue_date) if v) for ce in c.certifications]
    ad = c.additional
    for title, vals in (("ACHIEVEMENTS", ad.achievements), ("AWARDS", ad.awards), ("WORKSHOPS", ad.workshops),
                        ("INTERNSHIPS", ad.internships), ("LANGUAGES", ad.languages_known), ("EXTRACURRICULAR", ad.extracurricular)):
        if vals:
            out += [title] + [f"- {v}" for v in vals]
    return "\n".join(out)


def is_blank(c: ResumeContent | dict) -> bool:
    c = c if isinstance(c, ResumeContent) else ResumeContent.model_validate(c)
    return not content_to_text(c).strip()


# ---------------------------------------------------------------- completion indicator
def completion(c: ResumeContent | dict) -> dict:
    """Which important sections are filled in. Optional sections are listed but never required."""
    c = c if isinstance(c, ResumeContent) else ResumeContent.model_validate(c)
    p = c.personal
    has_skills = bool(all_skills(c)) and bool(c.skills.languages or c.skills.frameworks or c.skills.databases or c.skills.tools or c.skills.other)
    items = [
        ("contact", "Contact details", bool(p.full_name and p.email), False, "Add your full name and email so recruiters can reach you."),
        ("title", "Target job title", bool(c.professional.job_title), False, "State the role you are applying for."),
        ("summary", "Professional summary", bool(c.professional.summary), False, "Write 2-4 sentences about your strengths and goals."),
        ("education", "Education", any(e.degree or e.institution for e in c.education), False, "Add your degree and institution."),
        ("skills", "Technical skills", has_skills, False, "List the technical skills you actually have."),
        ("experience", "Work experience", any(x.company and x.title for x in c.experience), True, "No experience yet? Projects and internships can fill this gap."),
        ("projects", "Projects", any(pj.title for pj in c.projects), True, "Projects show practical skills, especially if you are a fresher."),
        ("certifications", "Certifications", any(ce.name for ce in c.certifications), True, "Optional: add certifications you hold."),
    ]
    core = [i for i in items if not i[3]]
    done_core = sum(1 for i in core if i[2])
    return {
        "percent": round(100 * done_core / len(core)),
        "sections": [{"key": k, "label": lbl, "done": d, "optional": o, "tip": "" if d else tip} for k, lbl, d, o, tip in items],
    }


# ---------------------------------------------------------------- legacy rows
def content_from_legacy(full_name: str, job_title: str, email: str, summary: str, experience: str, skills: str) -> dict:
    """Convert a row saved by the old 3-textbox builder. Nothing is invented: unknown fields stay empty."""
    c = ResumeContent()
    c.personal.full_name, c.personal.email = full_name or "", email or ""
    c.professional.job_title, c.professional.summary = job_title or "", summary or ""
    if (experience or "").strip():
        c.experience = [Experience(responsibilities=experience.strip())]
    c.skills.other = [s.strip() for s in re.split(r"[,;\n]", skills or "") if s.strip()][:60]
    return c.model_dump()


def legacy_columns(c: ResumeContent) -> dict:
    """Values for the original resumes columns so older tools reading them still see something real."""
    blocks = []
    for x in c.experience:
        if x.title or x.company:
            blocks.append(f"{x.title}, {x.company}\n" + "\n".join(f"\u2022 {b}" for b in bullet_lines(x.responsibilities) + bullet_lines(x.achievements)))
        elif x.responsibilities:  # entry converted from the old free-text box: keep the text as typed
            blocks.append(x.responsibilities)
    exp = "\n".join(blocks)
    return dict(full_name=c.personal.full_name[:120], job_title=c.professional.job_title[:120], email=c.personal.email[:254],
                summary=c.professional.summary, experience=exp, skills=", ".join(all_skills(c))[:2000])


# ---------------------------------------------------------------- version diff
def _flatten(value, prefix="") -> dict[str, str]:
    out: dict[str, str] = {}
    if isinstance(value, dict):
        for k, v in value.items():
            out.update(_flatten(v, f"{prefix}.{k}" if prefix else k))
    elif isinstance(value, list):
        if all(isinstance(v, (str, int, float, bool)) for v in value):
            out[prefix] = ", ".join(str(v) for v in value)
        else:
            for i, v in enumerate(value, 1):
                out.update(_flatten(v, f"{prefix}[{i}]"))
    else:
        out[prefix] = "" if value is None else str(value)
    return out


def diff_snapshots(a: dict, b: dict) -> list[dict]:
    """Field-level differences between two snapshots (a = older/base, b = newer/target)."""
    fa, fb = _flatten(a), _flatten(b)
    changes = []
    for key in sorted(set(fa) | set(fb)):
        before, after = fa.get(key, ""), fb.get(key, "")
        if before != after:
            changes.append({"field": key, "before": before, "after": after})
    return changes
