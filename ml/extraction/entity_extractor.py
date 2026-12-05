"""Evidence-based skill extraction. Never fabricates skills: every skill returned is backed by a text span."""
import re
from typing import List, Dict, Any, Tuple, Optional
from ml.extraction.skill_taxonomy import TAXONOMY, category_for, SkillDef
from ml.extraction import resume_structure as rs

_LB = r"(?<![A-Za-z0-9_+#.])"
_LA = r"(?![A-Za-z0-9_]|[+#]|\.[A-Za-z0-9])"
_DELIMS = ",;|•·/()"


def _compile() -> List[Tuple[SkillDef, str, "re.Pattern", bool]]:
    out = []
    for sd in TAXONOMY.values():
        for text, cs, ctx in sd.aliases:
            pat = re.compile(_LB + re.escape(text) + _LA, 0 if cs else re.I)
            out.append((sd, text, pat, ctx))
    return out


_PATTERNS = _compile()
SECTION_SOURCE = {
    "experience": "EXPERIENCE", "projects": "PROJECT", "certifications": "CERTIFICATION",
    "education": "EDUCATION", "achievements": "RESUME_TEXT", "skills": "RESUME_TEXT", "summary": "RESUME_TEXT"
}


def _list_context_ok(line: str, m: "re.Match", section: str) -> bool:
    before = line[:m.start()].rstrip()
    after = line[m.end():].lstrip()
    delimited = (not before or before[-1] in _DELIMS + ":") and (not after or after[0] in _DELIMS)
    many = sum(line.count(d) for d in ",;|•·") >= 2
    return delimited and (section == "skills" or many)


RE_PREFERRED = re.compile(r"(nice to have|preferred|good to have|bonus|plus|desirable|optional)")
RE_REQUIRED = re.compile(r"(requirements|required|must have|qualifications|what you.?ll need|responsibilities|skills)")
RE_LINE_PREF = re.compile(r"(nice to have|preferred|good to have|bonus|a plus|desirable)")


def _detect_heading_mode(low: str, length: int, current_mode: str) -> str:
    if length < 80:
        if RE_PREFERRED.search(low):
            return "preferred"
        if RE_REQUIRED.search(low):
            return "required"
    return current_mode


def _assign_skill_bucket(sk: Dict[str, Any], line: str, line_mode: str, required: dict, preferred: dict) -> None:
    name = sk["name"]
    bucket = preferred if line_mode == "preferred" else required
    if name not in required and name not in preferred:
        bucket[name] = {"category": sk["category"], "line": line}
    elif name in preferred and line_mode == "required":
        required[name] = preferred.pop(name)


def _snippet_for_mention(m: Dict[str, Any], applied: list, certs: list, confidence: float) -> Dict[str, Any]:
    src = SECTION_SOURCE.get(m["section"], "RESUME_TEXT")
    if m in applied and src == "RESUME_TEXT":
        src = "EXPERIENCE"
    strong = bool(m in applied or m in certs)
    conf = round(confidence if strong else min(confidence, 0.6), 2)
    return {"text": m["line"][:260], "section": m["section"], "source_type": src, "confidence": conf}


def _extract_jd_skills(text: str):
    required, preferred = {}, {}
    mode = "required"
    for raw in text.splitlines():
        line = rs.clean_line(raw)
        if not line:
            continue
        low = line.lower()
        mode = _detect_heading_mode(low, len(line), mode)
        line_mode = "preferred" if RE_LINE_PREF.search(low) else mode
        for sk in EntityExtractor.extract_from_lines([("skills", line)]):
            _assign_skill_bucket(sk, line, line_mode, required, preferred)
    return required, preferred


def _extract_experience_years(text: str) -> Optional[float]:
    yrs = []
    for m in re.finditer(r"(\d{1,2})\s*\+?\s*(?:years?|yrs?)", text, re.I):
        yrs.append(float(m.group(1)))
    return min(yrs) if yrs else None


def _guess_jd_title(text: str) -> str:
    for l in text.splitlines():
        cl = rs.clean_line(l)
        if cl and len(l) < 80:
            return cl
    return ""


class EntityExtractor:
    @staticmethod
    def extract_from_lines(labeled: List[Tuple[str, str]]) -> List[Dict[str, Any]]:
        found: Dict[str, Dict[str, Any]] = {}
        for section, line in labeled:
            seen_here = set()
            for sd, alias, pat, ctx in _PATTERNS:
                if sd.name in seen_here:
                    continue
                m = pat.search(line)
                if not m:
                    continue
                if ctx and not _list_context_ok(line, m, section):
                    continue
                seen_here.add(sd.name)
                rec = found.setdefault(sd.name, {"name": sd.name, "category": sd.category, "mentions": []})
                rec["mentions"].append({"section": section, "line": line, "alias": alias})
        return [EntityExtractor._score(r) for r in found.values()]

    @staticmethod
    def _max_years(ms: List[Dict[str, Any]]) -> float:
        years = 0.0
        for m in ms:
            yr = re.search(r"(\d{1,2})\s*\+?\s*(?:years?|yrs?)", m["line"], re.I)
            if yr:
                years = max(years, float(yr.group(1)))
            return years
        return years

    @staticmethod
    def _confidence_and_proficiency(n_listed: int, n_app: int, has_cert: bool, years: float) -> Tuple[float, float]:
        if n_app == 0 and not has_cert:
            return 0.55, 0.40 + min(n_listed, 3) * 0.03
        confidence = min(0.95, 0.70 + 0.08 * min(n_app - 1 if n_app else 0, 3) + (0.15 if has_cert else 0))
        proficiency = 0.38 + 0.12 * min(n_app, 3) + 0.04 * min(n_listed, 5) + 0.04 * min(years, 5) + (0.08 if has_cert else 0)
        return confidence, proficiency

    @staticmethod
    def _evidence_snippets(ms, applied, certs, confidence: float) -> List[Dict[str, Any]]:
        """Applied mentions first, then listed ones, de-duplicated, at most three."""
        ordered = applied + certs + [m for m in ms if m not in applied and m not in certs]
        snippets, seen = [], set()
        for m in ordered:
            key = m["line"].lower()
            if key in seen:
                continue
            seen.add(key)
            snippets.append(_snippet_for_mention(m, applied, certs, confidence))
            if len(snippets) >= 3:
                break
        return snippets

    @staticmethod
    def _score(rec: Dict[str, Any]) -> Dict[str, Any]:
        ms = rec["mentions"]
        applied = [m for m in ms if m["section"] in ("experience", "projects") or rs.ACTION_VERBS.search(m["line"])]
        certs = [m for m in ms if m["section"] == "certifications"]
        years = EntityExtractor._max_years(ms)
        confidence, proficiency = EntityExtractor._confidence_and_proficiency(len(ms), len(applied), bool(certs), years)
        return {"name": rec["name"], "category": rec["category"], "confidence": round(confidence, 2),
                "proficiency": round(min(0.9, proficiency), 2), "years": years or None, "mention_count": len(ms),
                "applied_count": len(applied), "evidence": EntityExtractor._evidence_snippets(ms, applied, certs, confidence)}

    # ---- backwards compatible helpers -------------------------------------------------
    @staticmethod
    def extract_entities(text: str) -> Dict[str, Any]:
        sk = EntityExtractor.extract_from_lines(rs.label_lines(text))
        names = sorted(s["name"] for s in sk)
        return {"skills": names, "technologies": names}

    @staticmethod
    def get_skill_category(skill_name: str) -> str:
        return category_for(skill_name)

    @staticmethod
    def parse_experience_blocks(text: str):
        return rs.parse_experience([l for _, l in rs.label_lines(text)])

    @staticmethod
    def parse_education_blocks(text: str):
        return rs.parse_education([l for _, l in rs.label_lines(text)])

    # ---- job description analysis -----------------------------------------------------
    @staticmethod
    def analyze_job_description(text: str) -> Dict[str, Any]:
        """Extract required / preferred skills, years of experience and a title guess from a JD."""
        required, preferred = _extract_jd_skills(text)
        return {
            "required": required,
            "preferred": preferred,
            "experience_years": _extract_experience_years(text),
            "title_guess": _guess_jd_title(text)
        }
