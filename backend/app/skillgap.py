"""Skill-gap matching.

Requirements come from one of three places: the built-in role catalogue (rule-based), a pasted job
description (rule-based, via the skill taxonomy) or the AI (see ai.ai_requirements). The comparison
with the user's skills is ALWAYS done here, in code, so match percentages are never AI guesses.

Scoring (documented, shown in the UI):
  weights  critical = 3, important = 2, nice-to-have = 1
  a required skill the user has            -> full weight
  a skill the user has but self-rated "beginner" (only if they supplied a level) -> half weight ("to improve")
  a required skill the user lacks          -> 0
  match % = earned weight / total weight
"""
import re

from .skills_data import ROLE_CATALOG, canonical, find_skills, learning_guide, match_role

WEIGHT = {"critical": 3, "important": 2, "nice": 1}
LEVELS = ["beginner", "intermediate", "advanced"]
EXPERIENCE_LEVELS = ["student", "entry", "mid", "senior"]
IMPORTANCE_ORDER = {"critical": 0, "important": 1, "nice": 2}


def normalise_user_skills(skills: list[dict]) -> dict[str, str]:
    """[{name, level?}] -> {canonical_lower: level or ''} (level only if the user chose one)."""
    out: dict[str, str] = {}
    for s in skills:
        name = (s.get("name") or "").strip()
        if not name:
            continue
        lvl = (s.get("level") or "").strip().lower()
        out[canonical(name).lower()] = lvl if lvl in LEVELS else ""
    return out


def requirements_from_catalog(role: str) -> list[dict]:
    spec = ROLE_CATALOG[role]
    return [{"skill": r["skill"], "importance": r["importance"], "any_of": list(r["any_of"]), "source": "catalogue"} for r in spec["skills"]]


def requirements_from_text(jd: str) -> list[dict]:
    counts = find_skills(jd)
    out = []
    for skill, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        out.append({"skill": skill, "importance": "critical" if n >= 3 else ("important" if n == 2 else "nice"), "any_of": [skill], "source": "job description"})
    return out


def merge_job_description(reqs: list[dict], jd: str) -> list[dict]:
    """Add skills named in the job description that the catalogue role doesn't already cover."""
    have = {a.lower() for r in reqs for a in r["any_of"]}
    for r in requirements_from_text(jd):
        if r["skill"].lower() not in have:
            r["importance"] = "important"
            reqs.append(r)
    return reqs


def compare(reqs: list[dict], user: dict[str, str]) -> dict:
    items = []
    total = earned = 0.0
    for r in reqs:
        w = WEIGHT.get(r["importance"], 2)
        hit = next((a for a in r["any_of"] if canonical(a).lower() in user), None)
        level = user.get(canonical(hit).lower(), "") if hit else ""
        if hit and level == "beginner" and r["importance"] in ("critical", "important"):
            status, got = "improve", 0.5 * w
        elif hit:
            status, got = "matched", float(w)
        else:
            status, got = "missing", 0.0
        total += w
        earned += got
        items.append({**r, "status": status, "matched_with": hit, "level": level})
    return {"items": items, "percent": round(100 * earned / total) if total else 0}


def _guide(item: dict, ai_guide: dict | None) -> dict:
    g = ai_guide or learning_guide(item["skill"]) or (learning_guide(item["any_of"][0]) if item["any_of"] else None)
    if g:
        return {**g, "source": "ai" if ai_guide else "catalogue"}
    return {"why": "", "topics": [], "exercises": [], "project": "", "resources": [], "source": "none"}


def build_result(role: str, level: str, reqs: list[dict], user_skills: dict[str, str], mode: str,
                 guides: dict[str, dict] | None = None, plan: dict | None = None, notes: list[str] | None = None,
                 existing: list[str] | None = None) -> dict:
    cmp = compare(reqs, user_skills)
    items = cmp["items"]
    guides = guides or {}
    matched = [i for i in items if i["status"] == "matched"]
    improve = [i for i in items if i["status"] == "improve"]
    missing = [i for i in items if i["status"] == "missing"]
    # Skills worth learning: gaps first by importance, then skills to improve
    todo = sorted(missing, key=lambda i: IMPORTANCE_ORDER.get(i["importance"], 1)) + sorted(improve, key=lambda i: IMPORTANCE_ORDER.get(i["importance"], 1))
    roadmap = []
    for n, i in enumerate(todo, 1):
        g = _guide(i, guides.get(i["skill"]))
        roadmap.append({"priority": n, "skill": i["skill"], "status": i["status"], "importance": i["importance"],
                        "alternatives": [a for a in i["any_of"] if a != i["skill"]][:6], **g})
    recommended = [{"skill": i["skill"], "importance": i["importance"]} for i in missing if i["importance"] == "nice"]
    projects = [{"skill": r["skill"], "idea": r["project"]} for r in roadmap if r["project"]][:5]
    result = {
        "mode": mode, "role": role, "experience_level": level,
        "method": ("AI-generated role requirements; matching and percentages computed by SkillCV." if mode == "ai"
                   else "Rule-based analysis using SkillCV's built-in role catalogue / job-description keyword matching (no AI)."),
        "match_percent": cmp["percent"],
        "scoring": "Critical skills count 3, important 2, nice-to-have 1. Skills you rated 'beginner' count half. Your self-rated levels are used only where you provided them.",
        "existing_skills": existing if existing is not None else sorted(user_skills),
        "levels": {k: v for k, v in user_skills.items() if v},
        "required": items,
        "matched": [i["skill"] for i in matched],
        "improve": [i["skill"] for i in improve],
        "missing": [i["skill"] for i in missing],
        "recommended": recommended,
        "roadmap": roadmap,
        "suggested_projects": projects,
        "plan": plan,
        "notes": notes or [],
    }
    return result


def resolve_catalog_role(role: str) -> str | None:
    return match_role(role)


def clean_role(role: str) -> str:
    return re.sub(r"\s+", " ", role).strip()
