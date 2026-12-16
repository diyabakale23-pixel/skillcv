"""Backend-only AI client (Anthropic Messages API over httpx).

* The API key is read from the environment (ANTHROPIC_API_KEY) and never leaves the server.
* Only the minimum text needed for a task is sent; emails, phone numbers and URLs are redacted.
* Every failure becomes an AiError with a clear message the UI shows. Nothing is faked: if the key
  is missing or the provider fails, the caller gets an error, not a made-up answer.
"""
import json
import re
import time
from collections import defaultdict, deque

import httpx

from .config import get_settings
from .skills_data import find_skills

API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"

_transport: httpx.BaseTransport | None = None  # tests inject a mock transport here
_sleep = time.sleep


class AiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def is_configured() -> bool:
    return bool(get_settings().anthropic_api_key.strip())


def status() -> dict:
    s = get_settings()
    return {"configured": is_configured(), "model": s.ai_model if is_configured() else None,
            "message": "" if is_configured() else "AI features are not configured. Set ANTHROPIC_API_KEY in backend/.env and restart the API."}


# ------------------------------------------------------------------ privacy helpers
_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_URL = re.compile(r"(?:https?://|www\.)\S+", re.I)
_PHONE = re.compile(r"(?<!\d)(?:\+?\d[\d\s().\-]{8,}\d)(?!\d)")


def redact(text: str) -> str:
    return _PHONE.sub("[phone]", _URL.sub("[link]", _EMAIL.sub("[email]", text)))


# ------------------------------------------------------------------ per-user rate limit
_calls: dict[str, deque] = defaultdict(deque)


def check_rate_limit(user_id: str) -> None:
    limit = get_settings().ai_requests_per_hour
    now = time.time()
    q = _calls[user_id]
    while q and now - q[0] > 3600:
        q.popleft()
    if len(q) >= limit:
        raise AiError(429, "ai_rate_limited", f"You have reached the limit of {limit} AI requests per hour. Please try again later.")
    q.append(now)


def reset_rate_limits() -> None:
    _calls.clear()


# ------------------------------------------------------------------ core call
def _extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except json.JSONDecodeError:
                pass
    raise AiError(502, "ai_bad_response", "The AI returned a response in an unexpected format. Please try again.")


def complete_json(system: str, user: str, max_tokens: int = 2500) -> dict:
    s = get_settings()
    if not is_configured():
        raise AiError(503, "ai_not_configured", "AI features are not configured. Set ANTHROPIC_API_KEY in backend/.env and restart the API.")
    payload = {"model": s.ai_model, "max_tokens": max_tokens, "system": system, "messages": [{"role": "user", "content": user}]}
    headers = {"x-api-key": s.anthropic_api_key, "anthropic-version": API_VERSION, "content-type": "application/json"}
    resp = None
    for attempt in range(2):
        try:
            with httpx.Client(timeout=s.ai_timeout_seconds, transport=_transport) as client:
                resp = client.post(API_URL, headers=headers, json=payload)
        except httpx.TimeoutException:
            raise AiError(504, "ai_timeout", "The AI service took too long to respond. Please try again.") from None
        except httpx.HTTPError:
            raise AiError(503, "ai_unreachable", "Could not reach the AI service. Check the server's internet connection.") from None
        if resp.status_code in (429, 500, 502, 503, 529) and attempt == 0:
            try:
                wait = min(float(resp.headers.get("retry-after", "1")), 5.0)
            except ValueError:
                wait = 1.0
            _sleep(wait)
            continue
        break
    assert resp is not None
    code = resp.status_code
    if code in (401, 403):
        raise AiError(502, "ai_auth", "The AI provider rejected the configured API key. Check ANTHROPIC_API_KEY in backend/.env.")
    if code == 429:
        raise AiError(429, "ai_rate_limited", "The AI service is rate-limited right now. Please try again in a minute.")
    if code >= 500:
        raise AiError(502, "ai_unavailable", "The AI service is temporarily unavailable. Please try again later.")
    if code >= 400:
        detail = ""
        try:
            detail = str(resp.json().get("error", {}).get("message", ""))[:200]
        except Exception:
            pass
        raise AiError(502, "ai_request_rejected", f"The AI provider rejected the request. {detail}".strip())
    try:
        blocks = resp.json().get("content", [])
        text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
    except Exception:
        raise AiError(502, "ai_bad_response", "The AI returned an unreadable response.") from None
    return _extract_json(text)


# ------------------------------------------------------------------ resume improvement
SECTIONS = {
    "summary": "a professional summary",
    "objective": "a career objective",
    "experience": "work-experience bullet points",
    "project": "a project description",
    "achievements": "achievement statements",
    "skills": "a skills list (reorder and group only)",
}

IMPROVE_SYSTEM = """You are a careful resume editor. You improve the wording of text the user wrote.
HARD RULES:
- Use ONLY facts present in the user's original text. Never invent or imply employers, job titles, dates, numbers, percentages, metrics, tools, technologies, certifications, degrees, awards or results.
- If the original has no numbers, do not add any. If a bullet lacks a result, do not make one up; instead ask the user for it in "missing_info_questions".
- Keep the same meaning and the same level of seniority. Do not exaggerate.
- Use concise, ATS-friendly resume style: strong action verbs, no first-person pronouns, no tables or special symbols.
- For a skills list: only reorder, group or normalise names that are already listed. Do not add skills.
Respond with ONLY a JSON object: {"improved": string, "changes": [string], "missing_info_questions": [string]}.
"changes" explains, in plain words, what you changed and why."""


def improve(section: str, text: str, job_title: str = "", target_role_context: str = "") -> dict:
    original = text.strip()
    user = (f"Section type: {SECTIONS[section]}\n"
            + (f"Target job title: {redact(job_title)}\n" if job_title else "")
            + (f"Job description keywords to prefer ONLY where they truthfully apply: {redact(target_role_context)[:600]}\n" if target_role_context else "")
            + f"\nOriginal text:\n\"\"\"\n{redact(original)}\n\"\"\"")
    data = complete_json(IMPROVE_SYSTEM, user, max_tokens=1500)
    improved = str(data.get("improved", "")).strip()
    if not improved:
        raise AiError(502, "ai_bad_response", "The AI did not return improved text. Please try again.")
    changes = [str(c) for c in (data.get("changes") or []) if str(c).strip()][:10]
    questions = [str(q) for q in (data.get("missing_info_questions") or []) if str(q).strip()][:6]
    return {"original": original, "improved": improved, "changes": changes, "missing_info_questions": questions,
            "warnings": fabrication_warnings(original, improved)}


_NUM = re.compile(r"\d[\d,.]*\s*%?")


def fabrication_warnings(original: str, improved: str) -> list[str]:
    """Cheap, deterministic check for things the AI may have added. Flags; never silently fixes."""
    warns = []
    norm = lambda s: re.sub(r"[\s,]", "", s).rstrip(".")
    orig_nums = {norm(n) for n in _NUM.findall(original)}
    new_nums = sorted({n.strip() for n in _NUM.findall(improved) if norm(n) not in orig_nums})
    if new_nums:
        warns.append(f"The improved text contains numbers that are not in your original: {', '.join(new_nums)}. Remove them unless they are true.")
    added = sorted(set(find_skills(improved)) - set(find_skills(original)))
    if added:
        warns.append(f"The improved text mentions skills/tools not in your original: {', '.join(added)}. Remove them unless you really used them.")
    return warns


# ------------------------------------------------------------------ skill-gap analysis
REQUIREMENTS_SYSTEM = """You are a career-skills analyst. Given a target job role (and optionally a job description), list the skills a candidate typically needs for that role and give a short learning guide for each.
Rules:
- Base the list on the role (and the job description if provided). Do not assume anything about a specific candidate.
- 8 to 16 skills. importance is one of: "critical", "important", "nice".
- "aliases" are other common names for the same skill (e.g. "JS" for "JavaScript"); if several tools are interchangeable (React / Angular / Vue) list them as aliases of one skill entry.
- Do NOT include URLs. For "resources" give only the name and type of well-known resources (e.g. "Official Python tutorial", "type": "documentation").
- Keep text short and practical.
Respond with ONLY JSON:
{"skills":[{"skill":string,"importance":"critical|important|nice","aliases":[string],"why":string,"topics":[string],"exercises":[string],"project":string,"resources":[{"title":string,"type":string}]}]}"""

PLAN_SYSTEM = """You are a learning coach. The user lists the skills they already have and the skills they are missing for a target role. Write a short, realistic, ordered learning plan using ONLY the missing skills given. Do not claim the user has any skill that is not listed. No URLs.
Respond with ONLY JSON: {"summary": string, "steps":[{"focus": string, "skills":[string], "activities":[string], "outcome": string}]}. At most 6 steps."""

_IMPORTANCE = {"critical", "important", "nice"}


def _strs(v, n=8) -> list[str]:
    return [str(x).strip()[:200] for x in (v or []) if str(x).strip()][:n] if isinstance(v, list) else []


def ai_requirements(role: str, level: str, jd: str) -> list[dict]:
    user = f"Target role: {redact(role)}\n" + (f"Experience level: {level}\n" if level else "") + (f"Job description:\n\"\"\"\n{redact(jd)[:5000]}\n\"\"\"" if jd else "")
    data = complete_json(REQUIREMENTS_SYSTEM, user, max_tokens=4000)
    out = []
    for item in (data.get("skills") or [])[:20]:
        if not isinstance(item, dict) or not str(item.get("skill", "")).strip():
            continue
        name = str(item["skill"]).strip()[:80]
        imp = str(item.get("importance", "important")).lower()
        out.append({
            "skill": name, "importance": imp if imp in _IMPORTANCE else "important",
            "any_of": [name] + _strs(item.get("aliases"), 8),
            "guide": {"why": str(item.get("why", ""))[:400], "topics": _strs(item.get("topics")), "exercises": _strs(item.get("exercises"), 5),
                      "project": str(item.get("project", ""))[:300],
                      "resources": [{"title": str(r.get("title", ""))[:120], "url": "", "type": str(r.get("type", ""))[:40]} for r in (item.get("resources") or []) if isinstance(r, dict) and r.get("title")][:3]},
        })
    if not out:
        raise AiError(502, "ai_bad_response", "The AI did not return any skills for this role. Please try again.")
    return out


def ai_plan(role: str, level: str, have: list[str], missing: list[str]) -> dict | None:
    if not missing:
        return None
    user = (f"Target role: {redact(role)}\nExperience level: {level or 'not stated'}\n"
            f"Skills the user already has: {', '.join(have[:40]) or 'none listed'}\nMissing skills: {', '.join(missing[:20])}")
    data = complete_json(PLAN_SYSTEM, user, max_tokens=1800)
    steps = []
    for st in (data.get("steps") or [])[:6]:
        if isinstance(st, dict) and st.get("focus"):
            steps.append({"focus": str(st["focus"])[:160], "skills": _strs(st.get("skills"), 6), "activities": _strs(st.get("activities"), 6), "outcome": str(st.get("outcome", ""))[:240]})
    return {"summary": str(data.get("summary", ""))[:600], "steps": steps} if steps else None
