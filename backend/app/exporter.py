"""Resume export to PDF (ReportLab) and DOCX (python-docx).

Output is a single-column, text-based document (no tables, images or text boxes) so ATS software
and screen readers can read it. Every value comes from the content the user supplied.
"""
import io
import os
import re
from xml.sax.saxutils import escape

from .resume_schema import ResumeContent, bullet_lines

# name, font family, bold, italic, accent, header alignment, heading style, name size, section order
TEMPLATE_STYLES = {
    "classic":   dict(label="Classic Professional", font="Times-Roman", bold="Times-Bold", italic="Times-Italic", accent="#111111", align="center", heading="rule", name=20, body=10.5,
                      order=["summary", "experience", "education", "skills", "projects", "certifications", "additional"]),
    "modern":    dict(label="Modern Minimal", font="Helvetica", bold="Helvetica-Bold", italic="Helvetica-Oblique", accent="#0F766E", align="left", heading="plain", name=22, body=10,
                      order=["summary", "experience", "projects", "skills", "education", "certifications", "additional"]),
    "corporate": dict(label="Corporate", font="Helvetica", bold="Helvetica-Bold", italic="Helvetica-Oblique", accent="#142B4A", align="left", heading="rule", name=20, body=10,
                      order=["summary", "experience", "education", "skills", "certifications", "projects", "additional"]),
    "technical": dict(label="Technical Developer", font="Helvetica", bold="Helvetica-Bold", italic="Helvetica-Oblique", accent="#0F766E", align="left", heading="caps", name=20, body=9.8,
                      order=["summary", "skills", "projects", "experience", "education", "certifications", "additional"]),
    "creative":  dict(label="Creative Professional", font="Helvetica", bold="Helvetica-Bold", italic="Helvetica-Oblique", accent="#0D9488", align="left", heading="rule", name=26, body=10,
                      order=["summary", "projects", "experience", "skills", "education", "certifications", "additional"]),
}

_UNICODE_FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/Library/Fonts/Arial Unicode.ttf", "C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf"]
_UNICODE_BOLD = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf"]


def style_from_custom(name: str, s: dict) -> dict:
    """Turn a saved custom template into the same style dict the built-in templates use."""
    serif = bool(s.get("serif"))
    return dict(label=name, font="Times-Roman" if serif else "Helvetica", bold="Times-Bold" if serif else "Helvetica-Bold",
                italic="Times-Italic" if serif else "Helvetica-Oblique", accent=s["accent"], align=s["align"], heading=s["heading"],
                name=round(s["nameSize"] * 0.77), body=10.5 if serif else 10, order=list(s["order"]))


def _links(c: ResumeContent) -> list[tuple[str, str]]:
    p = c.personal
    return [(lbl, u) for lbl, u in (("LinkedIn", p.linkedin), ("GitHub", p.github), ("Portfolio", p.portfolio)) if u]


def _contact_parts(c: ResumeContent) -> list[str]:
    p = c.personal
    return [x for x in (p.email, p.phone, p.location) if x]


def _dates(a: str, b: str, current: bool = False) -> str:
    return " – ".join(x for x in (a, "Present" if current else b) if x)


def sections(c: ResumeContent) -> dict[str, bool]:
    ad = c.additional
    return {
        "summary": bool(c.professional.summary or c.professional.objective),
        "experience": any(x.company or x.title for x in c.experience),
        "education": any(e.degree or e.institution for e in c.education),
        "skills": bool(c.skills.languages or c.skills.frameworks or c.skills.databases or c.skills.tools or c.skills.other or c.soft_skills),
        "projects": any(p.title for p in c.projects),
        "certifications": any(x.name for x in c.certifications),
        "additional": any((ad.achievements, ad.awards, ad.workshops, ad.internships, ad.languages_known, ad.extracurricular)),
    }


def skill_groups(c: ResumeContent) -> list[tuple[str, list[str]]]:
    s = c.skills
    return [(n, v) for n, v in (("Programming languages", s.languages), ("Frameworks", s.frameworks), ("Databases", s.databases),
                                ("Developer tools", s.tools), ("Other technical skills", s.other), ("Soft skills", c.soft_skills)) if v]


def additional_groups(c: ResumeContent) -> list[tuple[str, list[str]]]:
    a = c.additional
    return [(n, v) for n, v in (("Achievements", a.achievements), ("Awards", a.awards), ("Workshops", a.workshops), ("Internships", a.internships),
                                ("Languages known", a.languages_known), ("Extracurricular activities", a.extracurricular)) if v]


def safe_filename(c: ResumeContent, ext: str) -> str:
    base = re.sub(r"[^A-Za-z0-9]+", "_", c.personal.full_name).strip("_") or "Resume"
    return f"{base[:60]}_Resume.{ext}"


# ====================================================================== PDF
def _needs_unicode(text: str) -> bool:
    try:
        text.encode("cp1252")
        return False
    except UnicodeEncodeError:
        return True


def render_pdf(c: ResumeContent, template: str, style: dict | None = None) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import HRFlowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer

    st = style or TEMPLATE_STYLES.get(template, TEMPLATE_STYLES["classic"])
    from .resume_schema import content_to_text
    font, bold, italic = st["font"], st["bold"], st["italic"]
    if _needs_unicode(content_to_text(c)):
        reg = next((p for p in _UNICODE_FONTS if os.path.exists(p)), None)
        if reg:
            pdfmetrics.registerFont(TTFont("SkillCVUni", reg))
            bpath = next((p for p in _UNICODE_BOLD if os.path.exists(p)), reg)
            pdfmetrics.registerFont(TTFont("SkillCVUni-Bold", bpath))
            pdfmetrics.registerFontFamily("SkillCVUni", normal="SkillCVUni", bold="SkillCVUni-Bold", italic="SkillCVUni", boldItalic="SkillCVUni-Bold")
            font, bold, italic = "SkillCVUni", "SkillCVUni-Bold", "SkillCVUni"
    uni = font == "SkillCVUni"

    def t(s: str) -> str:
        s = s if uni else s.encode("cp1252", "replace").decode("cp1252")
        return escape(s)

    accent = colors.HexColor(st["accent"])
    body = st["body"]
    base = ParagraphStyle("base", fontName=font, fontSize=body, leading=body * 1.38, textColor=colors.HexColor("#1F2937"))
    al = TA_CENTER if st["align"] == "center" else TA_LEFT
    name_s = ParagraphStyle("name", parent=base, fontName=bold, fontSize=st["name"], leading=st["name"] * 1.15, alignment=al, textColor=accent if template != "classic" else colors.black)
    head_s = ParagraphStyle("headline", parent=base, fontSize=body + 1.5, alignment=al, textColor=colors.HexColor("#374151"))
    contact_s = ParagraphStyle("contact", parent=base, fontSize=body - 0.5, alignment=al, textColor=colors.HexColor("#4B5563"))
    sec_s = ParagraphStyle("sec", parent=base, fontName=bold, fontSize=body + 0.5, leading=body * 1.4, textColor=accent, spaceBefore=9, spaceAfter=2)
    item_s = ParagraphStyle("item", parent=base, fontName=font, spaceBefore=4)
    bullet_s = ParagraphStyle("bullet", parent=base, leftIndent=11, bulletIndent=1, spaceBefore=0.5)
    small_s = ParagraphStyle("small", parent=base, textColor=colors.HexColor("#4B5563"), fontSize=body - 0.5)

    story: list = []
    p, pr = c.personal, c.professional
    if p.full_name:
        story.append(Paragraph(t(p.full_name), name_s))
    if pr.job_title:
        story.append(Paragraph(t(pr.job_title), head_s))
    parts = [t(x) for x in _contact_parts(c)]
    parts += [f'<a href="{escape(u, {chr(34): "&quot;"})}" color="{st["accent"]}">{t(lbl)}: {t(u)}</a>' for lbl, u in _links(c)]
    if parts:
        story.append(Paragraph("  |  ".join(parts), contact_s))
    if st["heading"] == "rule" and (p.full_name or parts):
        story.append(Spacer(1, 3))
        story.append(HRFlowable(width="100%", thickness=1.2 if template != "classic" else 0.8, color=accent, spaceAfter=2))

    def heading(title: str):
        label = title.upper() if st["heading"] in ("caps", "rule", "plain") else title
        items = [Paragraph(t(label), sec_s)]
        if st["heading"] == "rule":
            items.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#9CA3AF"), spaceAfter=3))
        return items

    def bullets(text: str):
        return [Paragraph(t(b), bullet_s, bulletText="•") for b in bullet_lines(text)]

    present = sections(c)
    builders = {}

    def b_summary():
        out = heading("Summary") if pr.summary else []
        if pr.summary:
            out.append(Paragraph(t(pr.summary), base))
        if pr.objective:
            out += heading("Career Objective") + [Paragraph(t(pr.objective), base)]
        return out

    def b_experience():
        out = heading("Experience")
        for x in c.experience:
            if not (x.company or x.title):
                continue
            line = f"<b>{t(x.title)}</b>" + (f", {t(x.company)}" if x.company else "")
            if x.employment_type:
                line += f" ({t(x.employment_type)})"
            block = [Paragraph(line, item_s)]
            d = _dates(x.start_date, x.end_date, x.current)
            if d:
                block.append(Paragraph(f"<i>{t(d)}</i>", small_s))
            block += bullets(x.responsibilities)
            if x.achievements.strip():
                block.append(Paragraph("<i>Key achievements</i>", small_s))
                block += bullets(x.achievements)
            out.append(KeepTogether(block[:3]))
            out += block[3:]
        return out

    def b_education():
        out = heading("Education")
        for e in c.education:
            if not (e.degree or e.institution):
                continue
            deg = ", ".join(v for v in (e.degree, e.specialization) if v)
            line = (f"<b>{t(deg)}</b>" if deg else "") + (f"{' — ' if deg else ''}{t(e.institution)}" if e.institution else "")
            out.append(Paragraph(line, item_s))
            meta = "  |  ".join(v for v in (_dates(e.start_year, e.end_year), f"CGPA/Percentage: {e.grade}" if e.grade else "") if v)
            if meta:
                out.append(Paragraph(t(meta), small_s))
        return out

    def b_skills():
        out = heading("Skills")
        for name, vals in skill_groups(c):
            out.append(Paragraph(f"<b>{t(name)}:</b> {t(', '.join(vals))}", ParagraphStyle("sk", parent=base, spaceBefore=1)))
        return out

    def b_projects():
        out = heading("Projects")
        for pj in c.projects:
            if not pj.title:
                continue
            links = "  ".join(f'<a href="{escape(u, {chr(34): "&quot;"})}" color="{st["accent"]}">{lbl}</a>' for lbl, u in (("Project", pj.url), ("GitHub", pj.github)) if u)
            block = [Paragraph(f"<b>{t(pj.title)}</b>" + (f"  —  {links}" if links else ""), item_s)]
            block += bullets(pj.description)
            if pj.technologies:
                block.append(Paragraph(f"<i>Technologies:</i> {t(', '.join(pj.technologies))}", small_s))
            out.append(KeepTogether(block[:2]))
            out += block[2:]
        return out

    def b_certs():
        out = heading("Certifications")
        for ce in c.certifications:
            if not ce.name:
                continue
            line = f"<b>{t(ce.name)}</b>" + (f" — {t(ce.issuer)}" if ce.issuer else "") + (f" ({t(ce.issue_date)})" if ce.issue_date else "")
            if ce.url:
                line += f' <a href="{escape(ce.url, {chr(34): "&quot;"})}" color="{st["accent"]}">Credential</a>'
            out.append(Paragraph(line, ParagraphStyle("ce", parent=base, spaceBefore=2)))
        return out

    def b_additional():
        out = heading("Additional Information")
        for name, vals in additional_groups(c):
            out.append(Paragraph(f"<b>{t(name)}</b>", ParagraphStyle("ad", parent=base, spaceBefore=3)))
            out += [Paragraph(t(v), bullet_s, bulletText="•") for v in vals]
        return out

    builders = {"summary": b_summary, "experience": b_experience, "education": b_education, "skills": b_skills,
                "projects": b_projects, "certifications": b_certs, "additional": b_additional}
    for key in st["order"]:
        if present.get(key):
            story += builders[key]()
    if not story:
        story.append(Paragraph("(This resume is empty.)", base))

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title=f"{p.full_name} Resume".strip(), author=p.full_name or "")
    doc.build(story)
    return buf.getvalue()


# ====================================================================== DOCX
def render_docx(c: ResumeContent, template: str, style: dict | None = None) -> bytes:
    import docx
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Mm, Pt, RGBColor

    st = style or TEMPLATE_STYLES.get(template, TEMPLATE_STYLES["classic"])
    face = "Times New Roman" if st["font"].startswith("Times") else "Calibri"
    rgb = RGBColor.from_string(st["accent"].lstrip("#").upper())
    d = docx.Document()
    sec = d.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin = sec.right_margin = Mm(18)
    sec.top_margin = sec.bottom_margin = Mm(16)
    normal = d.styles["Normal"]
    normal.font.name, normal.font.size = face, Pt(st["body"])
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), face)
    normal.paragraph_format.space_after = Pt(1)
    center = st["align"] == "center"

    def para(text="", bold=False, italic=False, size=None, color=None, align=None, after=None, before=None):
        p_ = d.add_paragraph()
        if text:
            r = p_.add_run(text)
            r.bold, r.italic = bold, italic
            if size:
                r.font.size = Pt(size)
            if color is not None:
                r.font.color.rgb = color
        if align is not None:
            p_.alignment = align
        if after is not None:
            p_.paragraph_format.space_after = Pt(after)
        if before is not None:
            p_.paragraph_format.space_before = Pt(before)
        return p_

    def rule(p_):
        pPr = p_._p.get_or_add_pPr()
        b = OxmlElement("w:pBdr")
        bt = OxmlElement("w:bottom")
        for k, v in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "9CA3AF")):
            bt.set(qn(k), v)
        b.append(bt)
        pPr.append(b)

    def head(title):
        h = para(title.upper() if st["heading"] != "plain" or True else title, bold=True, size=st["body"] + 0.5, color=rgb, before=8, after=2)
        if st["heading"] == "rule":
            rule(h)

    def bullet(text):
        p_ = d.add_paragraph(style="List Bullet")
        p_.add_run(text)
        p_.paragraph_format.space_after = Pt(0)

    al = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
    p, pr = c.personal, c.professional
    if p.full_name:
        para(p.full_name, bold=True, size=st["name"], color=rgb if template != "classic" else None, align=al, after=0)
    if pr.job_title:
        para(pr.job_title, size=st["body"] + 1.5, align=al, after=0)
    contact = _contact_parts(c) + [f"{lbl}: {u}" for lbl, u in _links(c)]
    if contact:
        para("  |  ".join(contact), size=st["body"] - 0.5, align=al)

    present = sections(c)
    for key in st["order"]:
        if not present.get(key):
            continue
        if key == "summary":
            if pr.summary:
                head("Summary")
                para(pr.summary)
            if pr.objective:
                head("Career Objective")
                para(pr.objective)
        elif key == "experience":
            head("Experience")
            for x in c.experience:
                if not (x.company or x.title):
                    continue
                p_ = para(before=3)
                r = p_.add_run(x.title)
                r.bold = True
                p_.add_run((", " + x.company if x.company else "") + (f" ({x.employment_type})" if x.employment_type else ""))
                if dt := _dates(x.start_date, x.end_date, x.current):
                    para(dt, italic=True, size=st["body"] - 0.5)
                for b in bullet_lines(x.responsibilities):
                    bullet(b)
                if x.achievements.strip():
                    para("Key achievements", italic=True, size=st["body"] - 0.5)
                    for b in bullet_lines(x.achievements):
                        bullet(b)
        elif key == "education":
            head("Education")
            for e in c.education:
                if not (e.degree or e.institution):
                    continue
                p_ = para(before=3)
                deg = ", ".join(v for v in (e.degree, e.specialization) if v)
                if deg:
                    p_.add_run(deg).bold = True
                if e.institution:
                    p_.add_run((" — " if deg else "") + e.institution)
                meta = "  |  ".join(v for v in (_dates(e.start_year, e.end_year), f"CGPA/Percentage: {e.grade}" if e.grade else "") if v)
                if meta:
                    para(meta, size=st["body"] - 0.5)
        elif key == "skills":
            head("Skills")
            for name, vals in skill_groups(c):
                p_ = para()
                p_.add_run(name + ": ").bold = True
                p_.add_run(", ".join(vals))
        elif key == "projects":
            head("Projects")
            for pj in c.projects:
                if not pj.title:
                    continue
                p_ = para(before=3)
                p_.add_run(pj.title).bold = True
                extra = "  ".join(f"{lbl}: {u}" for lbl, u in (("Project", pj.url), ("GitHub", pj.github)) if u)
                if extra:
                    p_.add_run("  —  " + extra)
                for b in bullet_lines(pj.description):
                    bullet(b)
                if pj.technologies:
                    para("Technologies: " + ", ".join(pj.technologies), italic=True, size=st["body"] - 0.5)
        elif key == "certifications":
            head("Certifications")
            for ce in c.certifications:
                if not ce.name:
                    continue
                p_ = para()
                p_.add_run(ce.name).bold = True
                p_.add_run((f" — {ce.issuer}" if ce.issuer else "") + (f" ({ce.issue_date})" if ce.issue_date else "") + (f"  {ce.url}" if ce.url else ""))
        elif key == "additional":
            head("Additional Information")
            for name, vals in additional_groups(c):
                para(name, bold=True, before=3)
                for v in vals:
                    bullet(v)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()
