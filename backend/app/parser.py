"""Extract text from uploaded PDF/DOCX resumes and make a best-effort structured guess.

Parsing free-form resumes is inherently unreliable. This parser is conservative: when it is not
sure about a field it leaves it EMPTY rather than guessing, and it reports which sections it could
not find so the UI can ask the user to verify everything. It never invents information.
"""
import io
import re

from .resume_schema import (Certification, Education, Experience, Project, ResumeContent, bullet_lines)
from .skills_data import canonical, skill_category

MAX_TEXT_CHARS = 200_000


class ExtractionError(ValueError):
    pass


# ---------------------------------------------------------------- text extraction
def extract_pdf_text(data: bytes) -> str:
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ExtractionError("This PDF is password-protected, so its text can't be read.")
        pages = [(page.extract_text() or "") for page in reader.pages[:15]]
    except ExtractionError:
        raise
    except Exception:  # pypdf can raise many types on damaged/hostile files
        raise ExtractionError("This PDF could not be read. It may be damaged.") from None
    return "\n".join(pages)


MAX_DOCX_UNCOMPRESSED = 50 * 1024 * 1024


def extract_docx_text(data: bytes) -> str:
    import zipfile

    import docx

    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:  # refuse "zip bombs" before parsing anything
            if sum(i.file_size for i in z.infolist()) > MAX_DOCX_UNCOMPRESSED:
                raise ExtractionError("This DOCX file expands to an unreasonable size and was rejected.")
        document = docx.Document(io.BytesIO(data))
        lines = [p.text for p in document.paragraphs]
        for table in document.tables:  # many templates put sections/skills in tables
            for row in table.rows:
                seen = set()
                for cell in row.cells:
                    if id(cell._tc) in seen:
                        continue
                    seen.add(id(cell._tc))
                    lines.append(cell.text)
    except ExtractionError:
        raise
    except Exception:  # BadZipFile, PackageNotFoundError, KeyError, ... on damaged files
        raise ExtractionError("This DOCX file could not be read. It may be damaged.") from None
    return "\n".join(lines)


def clean_text(text: str) -> str:
    text = text.replace("\x00", "").replace("\u00a0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()[:MAX_TEXT_CHARS]


def extract_text(data: bytes, ext: str) -> str:
    raw = extract_pdf_text(data) if ext == "pdf" else extract_docx_text(data)
    return clean_text(raw)


# ---------------------------------------------------------------- section detection
SECTION_WORDS = {
    "summary": ["summary", "professional summary", "profile", "career summary", "about me", "about", "professional profile"],
    "objective": ["objective", "career objective", "objectives"],
    "experience": ["experience", "work experience", "professional experience", "employment", "employment history", "work history", "internships", "internship"],
    "education": ["education", "academic background", "academics", "educational qualifications", "education and qualifications", "qualifications"],
    "skills": ["skills", "technical skills", "key skills", "core competencies", "skills and tools", "technologies", "tech stack", "technical proficiencies", "soft skills"],
    "projects": ["projects", "personal projects", "academic projects", "key projects", "project work", "notable projects"],
    "certifications": ["certifications", "certificates", "licenses and certifications", "courses", "certifications and courses", "training"],
    "achievements": ["achievements", "awards", "awards and achievements", "honors", "accomplishments", "honours", "extracurricular", "extracurricular activities", "activities"],
    "languages": ["languages", "languages known"],
    "workshops": ["workshops"],
}
_HEAD = {w: k for k, ws in SECTION_WORDS.items() for w in ws}


def heading_key(line: str) -> str | None:
    s = re.sub(r"[^a-z& ]", " ", line.lower()).replace("&", "and")
    s = re.sub(r"\s+", " ", s).strip()
    if not s or len(s) > 40 or len(line) > 50:
        return None
    return _HEAD.get(s)


def split_sections(text: str) -> tuple[list[str], dict[str, list[str]]]:
    header: list[str] = []
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        key = heading_key(line) if line else None
        if key:
            current = key
            sections.setdefault(key, [])
            continue
        (sections.setdefault(current, []) if current else header).append(line)
    return header, sections


# ---------------------------------------------------------------- field patterns
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<![\d])(?:\+?\d{1,3}[\s\-.]?)?(?:\(?\d{2,5}\)?[\s\-.]?)?\d{3,5}[\s\-.]?\d{4,5}(?![\d])")
URL = re.compile(r"(?:https?://|www\.)[^\s,;|)]+|(?:linkedin\.com|github\.com)/[^\s,;|)]+", re.I)
YEAR = re.compile(r"\b(19[89]\d|20[0-4]\d)\b")
MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
DATE_RANGE = re.compile(
    rf"((?:{MONTH}\.?\s+)?(?:19|20)\d{{2}})\s*(?:-|\u2013|\u2014|to)\s*((?:{MONTH}\.?\s+)?(?:(?:19|20)\d{{2}})|present|current|ongoing|now)", re.I)
GRADE = re.compile(r"(?:cgpa|gpa|percentage|grade|score)\s*[:\-]?\s*(\d{1,3}(?:\.\d{1,2})?\s*(?:/\s*\d{1,2}(?:\.\d)?|%)?)|(\d{1,3}(?:\.\d{1,2})?\s*%)|(\d(?:\.\d{1,2})?\s*/\s*(?:4|5|10)(?:\.0)?)", re.I)
DEGREE = re.compile(r"\b(b\.?\s?tech|b\.?\s?e\.?|b\.?\s?sc|b\.?\s?com|b\.?\s?c\.?a|b\.?\s?a\b|m\.?\s?tech|m\.?\s?e\.?|m\.?\s?sc|m\.?\s?c\.?a|m\.?\s?b\.?\s?a|b\.?\s?b\.?\s?a|ph\.?\s?d|bachelor[^,\n]*|master[^,\n]*|diploma[^,\n]*|pu\s?c|puc|higher secondary|secondary school|intermediate|12th|10th|ssc|hsc|class (?:x|xii|10|12))\b", re.I)
INSTITUTION = re.compile(r"\b(university|college|institute|school|academy|polytechnic|iit|nit|vit|bits)\b", re.I)
EMPLOY_TYPES = ["full-time", "part-time", "internship", "contract", "freelance"]


def _clean_url(u: str) -> str:
    u = u.rstrip(".,;)")
    return u if u.lower().startswith("http") else "https://" + u


def _is_contactish(line: str) -> bool:
    return bool(EMAIL.search(line) or URL.search(line) or (PHONE.search(line) and sum(c.isdigit() for c in line) >= 8))


NOT_NAME_WORDS = {"resume", "curriculum", "vitae", "cv", "profile", "summary", "objective", "skills", "education", "experience", "contact", "address", "details",
                  "engineer", "developer", "analyst", "designer", "student", "manager", "intern", "fresher", "consultant", "scientist", "architect", "personal", "information"}


def parse_header(header: list[str], full_text: str, c: ResumeContent, found: dict) -> None:
    head_text = "\n".join(header) if header else full_text[:600]
    scope = head_text if EMAIL.search(head_text) else full_text[:1500]
    if m := EMAIL.search(scope):
        c.personal.email = m.group(0)
    for m in PHONE.finditer(scope):
        digits = re.sub(r"\D", "", m.group(0))
        if 10 <= len(digits) <= 13 and not YEAR.fullmatch(m.group(0).strip()):
            c.personal.phone = m.group(0).strip()
            break
    for m in URL.finditer(full_text[:2500]):
        u = _clean_url(m.group(0))
        low = u.lower()
        if "linkedin.com" in low and not c.personal.linkedin:
            c.personal.linkedin = u
        elif "github.com" in low and not c.personal.github:
            c.personal.github = u
    # name: first short alphabetic line that is not contact info or a section heading
    for line in (header or full_text.splitlines()[:8]):
        line = line.strip()
        if not line or _is_contactish(line) or heading_key(line):
            continue
        words = line.replace(",", " ").split()
        if any(w.lower().strip(".") in NOT_NAME_WORDS for w in words):
            continue
        if 2 <= len(words) <= 4 and all(re.fullmatch(r"[A-Za-z][A-Za-z.'\-]*", w) for w in words) and len(line) <= 40:
            c.personal.full_name = " ".join(w if w.isupper() is False else w.title() for w in words)
            break


def _blocks(lines: list[str]) -> list[list[str]]:
    blocks: list[list[str]] = [[]]
    for line in lines:
        if not line.strip():
            if blocks[-1]:
                blocks.append([])
        else:
            blocks[-1].append(line.strip())
    return [b for b in blocks if b]


def parse_education(lines: list[str]) -> list[Education]:
    entries: list[Education] = []
    for block in _blocks(lines):
        # a block may hold several degrees one after another; split when a new degree keyword starts a line
        groups: list[list[str]] = []
        for line in block:
            if DEGREE.search(line) and (not groups or any(DEGREE.search(l) for l in groups[-1])):
                groups.append([line])
            elif groups:
                groups[-1].append(line)
            else:
                groups.append([line])
        for g in groups:
            joined = " ".join(g)
            e = Education()
            segments = [seg.strip() for line in g for seg in re.split(r"\s*[|,\u2013\u2014]\s*|\s+-\s+", line) if seg.strip()]
            segments = [re.sub(rf"\(?{YEAR.pattern}.*$|\(.*?\)|(?:cgpa|gpa|percentage|grade).*$", "", seg, flags=re.I).strip(" ,-|") for seg in segments]
            segments = [seg for seg in segments if seg]
            deg = next((seg for seg in segments if DEGREE.search(seg) and not INSTITUTION.search(seg)), "") or next((seg for seg in segments if DEGREE.search(seg)), "")
            if deg:
                m = re.match(r"^(.*?)\s+in\s+(.+)$", deg, re.I)
                if m and len(m.group(1)) <= 60:
                    e.degree, e.specialization = m.group(1).strip()[:200], m.group(2).strip()[:200]
                else:
                    e.degree = deg[:200]
            inst = next((seg for seg in segments if INSTITUTION.search(seg) and seg != deg), "")
            e.institution = inst[:200]
            years = YEAR.findall(joined)
            if len(years) >= 2:
                e.start_year, e.end_year = years[0], years[1]
            elif len(years) == 1:
                e.end_year = years[0]
            if gm := GRADE.search(joined):
                e.grade = next(x for x in gm.groups() if x).strip()
            if e.degree or e.institution:
                entries.append(e)
    return entries[:10]


def parse_experience(lines: list[str]) -> list[Experience]:
    entries: list[Experience] = []
    cur: Experience | None = None
    pending_title = ""
    for line in lines:
        if not line.strip():
            continue
        dm = DATE_RANGE.search(line)
        is_bullet = bool(re.match(r"^\s*[-*\u2022\u25cf\u25aa\u2013>]", line))
        if dm and not is_bullet:
            cur = Experience(start_date=dm.group(1).strip(), end_date="" if re.fullmatch(r"present|current|ongoing|now", dm.group(2), re.I) else dm.group(2).strip())
            cur.current = bool(re.fullmatch(r"present|current|ongoing|now", dm.group(2), re.I))
            head = (line[:dm.start()] + " " + line[dm.end():]).strip(" |,-\u2013\u2014()")
            head = head or pending_title
            parts = [p.strip() for p in re.split(r"\s+(?:\||\u2013|\u2014|-|@|at)\s+|,\s+", head) if p.strip()]
            if len(parts) >= 2:
                cur.title, cur.company = parts[0][:200], parts[1][:200]
            elif parts:
                cur.title = parts[0][:200]
            for t in EMPLOY_TYPES:
                if t in line.lower():
                    cur.employment_type = t.title()
            entries.append(cur)
            pending_title = ""
        elif cur is not None and (is_bullet or len(line) > 60 or cur.responsibilities):
            cur.responsibilities = (cur.responsibilities + "\n" + re.sub(r"^\s*[-*\u2022\u25cf\u25aa\u2013>]+\s*", "", line)).strip()
        elif cur is not None and not (cur.company and cur.title):
            if not cur.company:
                cur.company = line[:200]
            elif not cur.title:
                cur.title = line[:200]
        else:
            pending_title = line
    if not entries and any(l.strip() for l in lines):
        # could not recognise entry boundaries: keep the text, invent nothing
        entries = [Experience(responsibilities="\n".join(l for l in lines if l.strip())[:6000])]
    return entries[:15]


def parse_skills(lines: list[str], c: ResumeContent) -> None:
    buckets = {"language": c.skills.languages, "framework": c.skills.frameworks, "database": c.skills.databases, "tool": c.skills.tools}
    seen: set[str] = set()
    for line in lines:
        label, _, rest = line.partition(":")
        body = rest if rest and len(label) < 40 else line
        soft_line = "soft" in label.lower()
        for raw in re.split(r"[,;|\u2022\u25cf\u25aa/]|\s{2,}|\s-\s", body):
            s = re.sub(r"^[-*\u2022\u25cf\u25aa>\s]+|[\s.]+$", "", raw)
            if not s or len(s) > 40 or len(s.split()) > 4:
                continue
            canon = canonical(s)
            key = canon.lower()
            if key in seen:
                continue
            seen.add(key)
            cat = skill_category(canon)
            if soft_line or cat == "soft":
                c.soft_skills.append(canon)
            else:
                buckets.get(cat, c.skills.other).append(canon)


def parse_projects(lines: list[str]) -> list[Project]:
    projects: list[Project] = []
    for block in _blocks(lines):
        title = re.sub(r"^[-*\u2022\u25cf\u25aa>\s]+", "", block[0]).strip()
        if not title or len(title) > 120:
            continue
        p = Project(title=re.split(r"\s+[|\u2013\u2014]\s+|\s+-\s+", title)[0][:200])
        rest = []
        for line in block[1:]:
            tm = re.match(r"^(?:technologies|tech stack|tools|built with|stack)\s*(?:used)?\s*[:\-]\s*(.+)$", line, re.I)
            if tm:
                p.technologies = [canonical(t.strip()) for t in re.split(r"[,;|/]", tm.group(1)) if t.strip()][:30]
            else:
                rest.append(line)
        for m in URL.finditer("\n".join(block)):
            u = _clean_url(m.group(0))
            if "github.com" in u.lower() and not p.github:
                p.github = u
            elif not p.url:
                p.url = u
        p.description = "\n".join(rest)[:5000]
        projects.append(p)
    # a single-line-per-project section parses as many one-line blocks; that is fine
    return projects[:15]


def parse_certifications(lines: list[str]) -> list[Certification]:
    out = []
    for line in lines:
        name = re.sub(r"^[-*\u2022\u25cf\u25aa>\s]+", "", line).strip()
        if not name or len(name) > 200:
            continue
        cert = Certification(name=name)
        parts = [p.strip() for p in re.split(r"\s+[|\u2013\u2014-]\s+", name)]
        if len(parts) >= 2:
            cert.name, cert.issuer = parts[0][:200], re.sub(rf"\s*\(?{YEAR.pattern}\)?\s*$", "", parts[1]).strip()[:200]
        if ym := YEAR.search(name):
            cert.issue_date = ym.group(0)
        out.append(cert)
    return out[:30]


def parse_resume_text(text: str) -> tuple[ResumeContent, list[str]]:
    """Returns (best-effort content, notes about what could not be found)."""
    c = ResumeContent()
    notes: list[str] = []
    header, sections = split_sections(text)
    found: dict = {}
    parse_header(header, text, c, found)
    if not c.personal.full_name:
        notes.append("Could not find your name.")
    if not c.personal.email:
        notes.append("Could not find an email address.")
    if not c.personal.phone:
        notes.append("Could not find a phone number.")
    if s := sections.get("summary"):
        c.professional.summary = " ".join(l for l in s if l)[:5000]
    if s := sections.get("objective"):
        c.professional.objective = " ".join(l for l in s if l)[:5000]
    for key, label, fn in (("education", "Education", lambda l: setattr(c, "education", parse_education(l))),
                           ("experience", "Work experience", lambda l: setattr(c, "experience", parse_experience(l))),
                           ("projects", "Projects", lambda l: setattr(c, "projects", parse_projects(l))),
                           ("certifications", "Certifications", lambda l: setattr(c, "certifications", parse_certifications(l)))):
        if sections.get(key):
            fn(sections[key])
        else:
            notes.append(f"No {label.lower()} section was recognised.")
    if sections.get("skills"):
        parse_skills(sections["skills"], c)
    else:
        notes.append("No skills section was recognised.")
    if not c.professional.summary:
        notes.append("No summary section was recognised.")
    if sections.get("achievements"):
        c.additional.achievements = bullet_lines("\n".join(sections["achievements"]))[:30]
    if sections.get("languages"):
        c.additional.languages_known = [x.strip() for l in sections["languages"] for x in re.split(r"[,;|]", l) if x.strip()][:20]
    if sections.get("workshops"):
        c.additional.workshops = bullet_lines("\n".join(sections["workshops"]))[:20]
    return c, notes


# ---------------------------------------------------------------- is this document a resume at all?
INVALID_RESUME_MESSAGE = "Invalid Document! Please upload a valid resume."

# Heading families (several headings can mean the same thing). Only text on short heading-like lines counts.
_FAMILY = {"summary": "summary", "objective": "summary", "experience": "experience", "education": "education", "skills": "skills", "projects": "projects",
           "certifications": "certifications", "achievements": "achievements", "languages": "languages", "workshops": "workshops"}
_CORE = {"experience", "education", "skills", "projects"}
# Words that appear in running text of a resume (used only when headings are not detectable, e.g. unusual layouts)
_BODY_WORDS = {
    "experience": re.compile(r"\b(work(ed|ing)? experience|professional experience|internship|employment|responsible for|developed|managed)\b", re.I),
    "education": re.compile(r"\b(b\.?\s?tech|b\.?e\b|b\.?sc|m\.?sc|m\.?tech|mba|bachelor|master|university|college|cgpa|gpa)\b", re.I),
    "skills": re.compile(r"\b(skills|proficient|technologies|languages\s*:|frameworks|tools\s*:)\b", re.I),
    "projects": re.compile(r"\b(projects?|built|implemented|github)\b", re.I),
}
# Phrases that identify other kinds of documents. A real resume may mention one of these once (e.g. in a certifications list),
# so they only reject a document that also lacks resume structure.
_OTHER_DOC = re.compile(
    r"marks\s*card|mark\s*sheet|marksheet|statement of marks|grade (?:card|sheet)|report card|hall ticket|admit card|marks obtained|maximum marks|"
    r"register(?:ed)? (?:no|number)|roll (?:no|number)|\bsgpa\b|"
    r"this is to certify|hereby certif|is hereby awarded|certificate of (?:completion|participation|achievement|appreciation|excellence|merit|internship)|certificate (?:no|number)|"
    r"identity card|\bid card\b|aadhaar|aadhar|voter id|passport (?:no|number)|driving licen[cs]e|permanent account number|date of expiry|valid (?:up ?to|until)|"
    r"\binvoice\b|bill to|purchase order|receipt (?:no|number)|bank statement|account statement|terms and conditions|table of contents|"
    r"job description|we are (?:hiring|looking for)|apply (?:now|today)|equal opportunity employer|about the company", re.I)
_DATE_RANGE_ANY = DATE_RANGE


def looks_like_resume(text: str) -> bool:
    """Decide from the CONTENT (never the file name or extension) whether a document is a resume/CV.

    A resume has several of the standard sections (Education, Skills, Experience, Projects, ...) as headings,
    usually with contact details. Marks cards, certificates, ID cards, invoices and random PDFs do not.
    """
    words = len(text.split())
    if words < 40:
        return False
    found = {_FAMILY[k] for line in text.splitlines() if (k := heading_key(line.strip())) in _FAMILY}
    core = found & _CORE
    contact = sum(bool(x) for x in (EMAIL.search(text), any(len(re.sub(r"\D", "", m.group(0))) >= 10 for m in PHONE.finditer(text)), re.search(r"linkedin\.com|github\.com", text, re.I)))
    other = len(set(m.group(0).lower() for m in _OTHER_DOC.finditer(text)))
    if (other >= 1 and len(found) < 3) or (other >= 2 and len(found) < 4):
        return False
    dated = bool(_DATE_RANGE_ANY.search(text) or len(YEAR.findall(text)) >= 2)
    if (len(core) >= 2 and (contact >= 1 or len(found) >= 3 or dated)) or len(found) >= 4:
        return True
    # No usable headings: accept only strong resume-like prose (several resume topics + contact details + dated roles/education)
    topics = sum(bool(p.search(text)) for p in _BODY_WORDS.values())
    return other == 0 and words >= 80 and contact >= 1 and topics >= 3 and dated
