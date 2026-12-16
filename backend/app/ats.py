"""Rule-based ATS compatibility analysis.

NOT AI and NOT the score of any real employer's ATS. It is a transparent checklist: every point of
the score comes from one of the criteria below, and the breakdown is returned with the result.

  Keyword match ........ 30  share of the job description's keywords found in the resume
  Skills match ......... 20  share of the job description's recognised skills found in the resume
  Job-title alignment .. 10  how many words of the target title appear in the resume
  Resume sections ...... 20  contact, summary, education, experience/projects, skills present
  Formatting/readability 10  length, recognisable headings, bullets, no giant paragraphs
  Content strength ..... 10  bullets that start with action verbs / contain measurable results

Criteria that cannot apply (e.g. the job description names no recognised skills) are left out and
the score is rescaled over the criteria that do apply, so a missing input never gives a free score.
"""
import re
from collections import Counter

from .parser import DATE_RANGE, EMAIL, PHONE, heading_key, split_sections
from .skills_data import TAXONOMY, find_skills

MIN_RESUME_WORDS = 40
MIN_JD_WORDS = 25

STOPWORDS = set("""a about above after again all also am an and any are as at be because been before being below between both but by can could did do does doing down during each few for from further had has have having he her here hers him his how i if in into is it its just me more most my no nor not of off on once only or other our ours out over own same she should so some such than that the their theirs them then there these they this those through to too under until up very was we were what when where which while who whom why will with would you your yours
able ability across additional also applicants apply approximately aspects assist based best build business candidate candidates career City company contribute core could create current day define deliver demonstrated department description design develop developing development drive duties easily effective effectively employer employees ensure environment equal equivalent essential etc excellent experience experienced expected familiarity following full good great help high highly including including join keep knowledge lead like location looking make making manage may meet need needs new offer one opportunity opportunities part participate perform plus position preferred prior provide qualifications related relevant required requirements responsibilities responsible role roles seeking skills solid strong support take team teams their time together understanding use using variety various view want well within without work working years year yrs you'll we're you're""".split())
GENERIC = {"job", "jobs", "title", "company", "team", "work", "role", "years", "must", "will", "etc", "per", "new", "like", "get", "set", "day", "end", "way", "area", "areas", "level", "range", "type", "salary", "benefits", "paid", "time", "hours", "week", "month", "apply", "email", "form", "link", "present", "presenting", "every", "across", "findings", "insights", "weekly", "daily", "analyse", "analyze", "analysing", "analyzing", "stakeholders", "tasks", "task"}

ACTION_VERBS = set("""achieved administered analyzed analysed architected automated built collaborated completed configured contributed coordinated created customized debugged decreased delivered deployed designed developed directed documented drove engineered enhanced established evaluated executed expanded facilitated generated guided identified implemented improved increased initiated integrated introduced launched led maintained managed mentored migrated modernized monitored negotiated optimized organized orchestrated oversaw owned performed planned presented produced programmed proposed provided published reduced refactored released researched resolved restructured reviewed scaled secured shipped simplified solved spearheaded streamlined supervised supported tested trained transformed troubleshot upgraded validated wrote conducted trained taught organised organized volunteered participated assisted prepared cleaned visualized modelled modeled forecasted""".split())

LIMITATIONS = [
    "This is a rule-based estimate from keyword and structure checks. It is not the score of any employer's ATS and does not guarantee interview outcomes.",
    "Keyword matching is literal: synonyms the tool doesn't know may be counted as missing, and a keyword can be present without you having real depth in it.",
    "Visual layout (columns, tables, images, fonts) cannot be fully checked from text. Use a single-column, text-based resume to be safe.",
    "Only add a missing keyword if it honestly describes your skills or experience.",
]


def _stem(w: str) -> str:
    w = w.lower()
    for suf in ("ations", "ation", "ments", "ment", "ing", "ies", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)] + ("y" if suf == "ies" else "")
    return w


def _tokens(text: str) -> list[str]:
    return re.findall(r"[A-Za-z][A-Za-z0-9+#.\-]*[A-Za-z0-9+#]|[A-Za-z]", text)


def _words(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text))


def jd_terms(jd: str, skip: set[str], limit: int = 15) -> list[tuple[str, int]]:
    """Frequent non-skill terms from the job description (single words and two-word phrases)."""
    toks = [t.lower() for t in _tokens(jd)]
    uni = Counter(t for t in toks if len(t) > 2 and t not in STOPWORDS and t not in GENERIC and not t.isdigit())
    bi = Counter()
    for a, b in zip(toks, toks[1:]):
        if a not in STOPWORDS and b not in STOPWORDS and a not in GENERIC and b not in GENERIC and len(a) > 2 and len(b) > 2:
            bi[f"{a} {b}"] += 1
    chosen: list[tuple[str, int]] = []
    for phrase, n in bi.most_common(20):
        if n >= 2 and not any(p in skip for p in phrase.split()):
            chosen.append((phrase, n))
        if len(chosen) >= 4:
            break
    covered = {w for p, _ in chosen for w in p.split()}
    for t, n in uni.most_common(60):
        if n >= 2 and t not in skip and t not in covered and not any(t in s.lower().split() for s in skip):
            chosen.append((t, n))
        if len(chosen) >= limit:
            break
    return chosen


def _in_text(term: str, text_low: str, stems: set[str]) -> bool:
    if " " in term:
        return term in text_low or all(_stem(w) in stems for w in term.split())
    return _stem(term) in stems


def _bullets(text: str) -> list[str]:
    out = []
    for line in text.splitlines():
        m = re.match(r"^\s*(?:[-*\u2022\u25cf\u25aa\u25e6\u2013>]+|\d+[.)])\s+(.*\S)", line)
        if m:
            out.append(m.group(1).strip())
    return out


def _first_word(b: str) -> str:
    m = re.match(r"[A-Za-z]+", b)
    return m.group(0).lower() if m else ""


def analyze(resume_text: str, jd: str, job_title: str) -> dict:
    rw, jw = _words(resume_text), _words(jd)
    if rw < MIN_RESUME_WORDS:
        raise ValueError(f"The resume has too little text to analyse ({rw} words). Add content or choose a different resume.")
    if jw < MIN_JD_WORDS:
        raise ValueError(f"The job description is too short to analyse ({jw} words). Paste the full job description.")

    text_low = resume_text.lower()
    stems = {_stem(t) for t in _tokens(resume_text)}
    resume_skills = find_skills(resume_text)

    # ---- keywords
    jd_skill_counts = find_skills(jd)
    skill_alias_words = {w for s in jd_skill_counts for a in TAXONOMY[s]["aliases"] for w in a.split()}
    skip = {w for w in skill_alias_words} | {_stem(w) for w in re.findall(r"[a-z]+", job_title.lower())}
    terms = jd_terms(jd, skip)
    keywords = [{"term": s, "type": "skill", "count": n, "found": s in resume_skills} for s, n in sorted(jd_skill_counts.items(), key=lambda kv: -kv[1])]
    keywords += [{"term": t, "type": "term", "count": n, "found": _in_text(t, text_low, stems)} for t, n in terms]
    total_w = sum(2 if k["type"] == "skill" else 1 for k in keywords)
    got_w = sum((2 if k["type"] == "skill" else 1) for k in keywords if k["found"])
    kw_pct = round(100 * got_w / total_w) if total_w else 0
    matched = [k for k in keywords if k["found"]]
    missing = [k for k in keywords if not k["found"]]

    # ---- skills
    req = list(jd_skill_counts)
    skills_matched = [s for s in req if s in resume_skills]
    skills_missing = [s for s in req if s not in resume_skills]

    # ---- job title alignment
    title_words = [w for w in re.findall(r"[a-z+#]+", job_title.lower()) if w not in STOPWORDS and len(w) > 1]
    t_found = [w for w in title_words if _stem(w) in stems]
    title_ratio = 1.0 if job_title.lower().strip() in text_low else (len(t_found) / len(title_words) if title_words else 0)

    # ---- sections (detected from text so builder resumes and uploaded resumes are treated alike)
    header, sections = split_sections(resume_text)
    has = lambda key: bool([l for l in sections.get(key, []) if l.strip()])
    has_email = bool(EMAIL.search(resume_text))
    has_phone = any(10 <= len(re.sub(r"\D", "", m.group(0))) <= 13 for m in PHONE.finditer(resume_text[:2500]))
    has_exp, has_proj = has("experience"), has("projects")
    sec = [("Contact: email", 3, has_email), ("Contact: phone", 2, has_phone), ("Summary", 3, has("summary") or has("objective")),
           ("Education", 4, has("education")), ("Skills", 3, has("skills"))]
    sec_earned = sum(p for _, p, ok in sec if ok)
    exp_pts = 5 if has_exp else (3 if has_proj else 0)
    sec_earned += exp_pts
    sec_max = sum(p for _, p, _ in sec) + 5

    # ---- formatting / readability
    heads = sum(1 for l in resume_text.splitlines() if heading_key(l.strip()))
    bullets = _bullets(resume_text)
    long_lines = [l for l in resume_text.splitlines() if _words(l) > 60]
    fmt = [("Reasonable length (200-1000 words)", 3 if 200 <= rw <= 1000 else (1 if 120 <= rw < 200 or 1000 < rw <= 1400 else 0)),
           ("Recognisable section headings (3+)", 3 if heads >= 3 else (1 if heads >= 1 else 0)),
           ("Uses bullet points", 2 if len(bullets) >= 3 else 0),
           ("No very long paragraphs", 2 if not long_lines else 0)]
    fmt_earned = sum(p for _, p in fmt)

    # ---- content strength
    strong = [b for b in bullets if _first_word(b) in ACTION_VERBS]
    quant = [b for b in bullets if re.search(r"\d", b)]
    weak = [b for b in bullets if _first_word(b) not in ACTION_VERBS]
    av_ratio = len(strong) / len(bullets) if bullets else 0
    q_ratio = len(quant) / len(bullets) if bullets else 0
    cs_earned = round(5 * min(av_ratio / 0.6, 1)) + round(5 * min(q_ratio / 0.25, 1))

    comps = [
        {"key": "keywords", "label": "Keyword match", "max": 30, "earned": round(30 * kw_pct / 100), "applicable": bool(keywords),
         "detail": f"{len(matched)} of {len(keywords)} job-description keywords found ({kw_pct}% weighted; skills count double)."},
        {"key": "skills", "label": "Skills match", "max": 20, "earned": round(20 * len(skills_matched) / len(req)) if req else 0, "applicable": bool(req),
         "detail": f"{len(skills_matched)} of {len(req)} recognised skills from the job description are in your resume." if req else "No recognised skills were found in the job description, so this criterion was skipped."},
        {"key": "title", "label": "Job-title alignment", "max": 10, "earned": round(10 * title_ratio), "applicable": bool(title_words),
         "detail": f"{len(t_found)} of {len(title_words)} words of “{job_title}” appear in your resume." if title_words else "No target title words to compare."},
        {"key": "sections", "label": "Resume sections", "max": sec_max, "earned": sec_earned, "applicable": True,
         "detail": "Checks contact details, summary, education, experience (or projects) and skills."},
        {"key": "format", "label": "Formatting & readability", "max": 10, "earned": fmt_earned, "applicable": True,
         "detail": "; ".join(f"{n}: {'yes' if p else 'no'}" for n, p in fmt)},
        {"key": "content", "label": "Content strength", "max": 10, "earned": cs_earned, "applicable": True,
         "detail": (f"{len(strong)} of {len(bullets)} bullets start with an action verb; {len(quant)} contain a number." if bullets else "No bullet points were found to evaluate.")},
    ]
    applicable = [c for c in comps if c["applicable"]]
    score = round(100 * sum(c["earned"] for c in applicable) / sum(c["max"] for c in applicable))

    # ---- quality overview
    def st(ok, partial=False):
        return "good" if ok else ("warning" if partial else "missing")
    quality = [
        {"section": "Contact information", "status": st(has_email and has_phone, has_email or has_phone),
         "message": "Email and phone found." if has_email and has_phone else "Add " + " and ".join(x for x, ok in (("an email address", has_email), ("a phone number", has_phone)) if not ok) + "."},
        {"section": "Professional summary", "status": st(has("summary") or has("objective")), "message": "Summary found." if has("summary") or has("objective") else "No summary found. Add 2-4 sentences tailored to the role."},
        {"section": "Education", "status": st(has("education")), "message": "Education section found." if has("education") else "No education section found."},
        {"section": "Work experience", "status": st(has_exp, has_proj), "message": "Experience section found." if has_exp else ("No work experience section; your projects will carry more weight." if has_proj else "No experience or projects found.")},
        {"section": "Projects", "status": st(has_proj), "message": "Projects found." if has_proj else "No projects section. Projects are valuable if you have little work experience."},
        {"section": "Skills", "status": st(has("skills")), "message": "Skills section found." if has("skills") else "No skills section found. ATS systems look for one."},
        {"section": "Certifications", "status": "good" if has("certifications") else "optional", "message": "Certifications found." if has("certifications") else "Optional: add certifications you hold."},
        {"section": "Formatting and readability", "status": st(fmt_earned >= 8, fmt_earned >= 5), "message": "Length, headings and bullets look fine." if fmt_earned >= 8 else "Could improve: " + "; ".join(n.lower() for n, pts in fmt if not pts) + "."},
    ]

    # ---- suggestions (all derived from the findings above)
    sug: list[dict] = []
    add = lambda cat, pri, text: sug.append({"category": cat, "priority": pri, "text": text})
    if skills_missing:
        add("Keywords", "high", f"The job description mentions {', '.join(skills_missing[:8])} but your resume doesn't. If you genuinely have these skills, add them to your skills section and show them in experience or project bullets.")
    miss_terms = [k["term"] for k in missing if k["type"] == "term"][:6]
    if miss_terms:
        add("Keywords", "medium", f"Frequent job-description terms not found in your resume: {', '.join(miss_terms)}. Use the same wording where it accurately describes your work.")
    if not has_email or not has_phone:
        add("Contact", "high", "Add a visible email address and phone number at the top of the resume.")
    if not (has("summary") or has("objective")):
        add("Content", "medium", "Add a short professional summary that names your target role and strongest relevant skills.")
    elif (sw := _words(" ".join(sections.get("summary", []) or sections.get("objective", [])))) and (sw < 20 or sw > 110):
        add("Clarity", "low", f"Your summary is {sw} words. Aim for roughly 30-80 words.")
    if not has_exp and not has_proj:
        add("Content", "high", "Add work experience, internships or projects. ATS and recruiters need evidence of what you have done.")
    if bullets and av_ratio < 0.6:
        examples = [f"“{b[:90]}{'…' if len(b) > 90 else ''}”" for b in weak[:3]]
        add("Bullet points", "medium", "Start bullets with a strong action verb (e.g. Built, Led, Improved, Automated). Consider rewording: " + "; ".join(examples) + ".")
    if bullets and q_ratio < 0.25:
        add("Bullet points", "medium", "Few bullets contain numbers. Where it is true, add measurable results (users, % improvement, time saved, size of data). Don't estimate or invent figures.")
    if not bullets and (has_exp or has_proj):
        add("Formatting", "medium", "Use bullet points for responsibilities and achievements so they are easy to scan.")
    long_bullets = [b for b in bullets if _words(b) > 30]
    if long_bullets:
        add("Clarity", "low", f"{len(long_bullets)} bullet(s) are longer than 30 words. Split them so each makes one clear point.")
    if long_lines:
        add("Formatting", "low", "Some paragraphs are very long. Break them into short lines or bullets.")
    if rw < 200:
        add("Content", "medium", f"The resume is short ({rw} words). Add more detail about relevant projects, skills and results.")
    elif rw > 1000:
        add("Clarity", "low", f"The resume is long ({rw} words). Keep it focused on what is relevant to this job.")
    if title_words and title_ratio < 0.6:
        add("Keywords", "medium", f"The target title “{job_title}” barely appears in your resume. If it describes the role you seek, use it in your headline or summary.")

    label = "Strong match" if score >= 75 else ("Needs improvement" if score >= 50 else "Weak match")
    return {
        "method": "Rule-based keyword and structure analysis (no AI).",
        "score": score, "label": label, "job_title": job_title,
        "components": comps,
        "keywords": {"matched": matched, "missing": missing, "match_percent": kw_pct, "total": len(keywords)},
        "skills": {"required": req, "matched": skills_matched, "missing": skills_missing, "in_resume": sorted(resume_skills)},
        "quality": quality, "suggestions": sug,
        "stats": {"resume_words": rw, "job_description_words": jw, "bullets": len(bullets), "action_verb_bullets": len(strong), "quantified_bullets": len(quant)},
        "limitations": LIMITATIONS,
    }
