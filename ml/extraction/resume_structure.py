"""Deterministic resume structuring: sections, contact, experience, education, projects."""
import re
from datetime import datetime
from typing import List, Tuple, Dict, Any, Optional

SECTION_SYNONYMS: Dict[str, List[str]] = {
    "summary": ["summary", "professional summary", "career summary", "objective", "career objective", "profile", "professional profile", "about me", "about", "executive summary"],
    "education": ["education", "academic background", "academics", "qualifications", "academic qualifications", "educational qualifications", "education and training"],
    "experience": ["experience", "work experience", "professional experience", "employment", "employment history", "work history", "career history", "internships", "internship experience", "professional background"],
    "projects": ["projects", "personal projects", "academic projects", "key projects", "project experience", "selected projects", "portfolio"],
    "skills": ["skills", "technical skills", "key skills", "core skills", "core competencies", "technologies", "tech stack", "expertise", "areas of expertise", "proficiencies", "skills and tools", "tools and technologies", "technical proficiency"],
    "certifications": ["certifications", "certificates", "licenses", "licenses and certifications", "credentials", "courses", "training", "courses and certifications"],
    "achievements": ["achievements", "awards", "honors", "honours", "accomplishments", "awards and achievements", "extracurricular", "extracurricular activities", "activities"],
    "publications": ["publications", "papers", "research", "patents"],
    "languages": ["languages", "spoken languages", "language proficiency"],
    "contact": ["contact", "contact information", "personal details", "personal information"],
    "references": ["references"],
}
_HEAD = {}
for _sec, _names in SECTION_SYNONYMS.items():
    for _n in _names:
        _HEAD[_n] = _sec

INLINE_SKILLS = re.compile(
    r"^(?:programming\s+languages|languages\s*(?:&|and)\s*frameworks|technical\s+skills|key\s+skills|skills|technologies|tools|frameworks|databases|libraries|platforms|cloud|core\s+competencies)\s*[:\-–]\s*(.+)$",
    re.I)
BULLET = re.compile(r"^[\s•·▪■◦●○*\-–—>»✓✔]+")
MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?"
DATE_RANGE = re.compile(
    rf"((?:{MONTH}\s*,?\s*)?(?:19|20)\d{{2}})\s*(?:-|–|—|to|until)\s*((?:{MONTH}\s*,?\s*)?(?:(?:19|20)\d{{2}})|present|current|now|till\s+date|ongoing)",
    re.I)
ROLE_WORDS = ["engineer", "developer", "architect", "manager", "intern", "analyst", "scientist", "consultant", "lead", "director",
              "administrator", "assistant", "designer", "specialist", "officer", "executive", "associate", "coordinator", "trainee",
              "programmer", "tester", "technician", "head", "supervisor", "teacher", "professor", "researcher", "founder", "freelance"]
DEGREE_WORDS = re.compile(
    r"\b(bachelor|master|b\.?\s?tech|m\.?\s?tech|b\.?\s?e\.?|m\.?\s?e\.?|b\.?\s?sc|m\.?\s?sc|bca|mca|b\.?\s?com|m\.?\s?com|b\.?\s?a\.?|m\.?\s?a\.?|mba|ph\.?\s?d|doctorate|diploma|associate degree|high school|higher secondary|secondary school|hsc|sslc|ssc|intermediate)\b", re.I)
INSTITUTION = re.compile(r"\b(university|college|institute|school|academy|polytechnic|iit|nit|vit|iiit)\b", re.I)
ACTION_VERBS = re.compile(r"\b(built|developed|designed|implemented|deployed|created|led|architected|optimi[sz]ed|automated|migrated|integrated|engineered|maintained|managed|launched|improved|reduced|increased|analy[sz]ed|trained|delivered|wrote|configured|tested|debugged)\b", re.I)


def clean_line(line: str) -> str:
    return BULLET.sub("", line.replace("\u00a0", " ")).strip()


def normalize_heading(line: str) -> str:
    return re.sub(r"[^a-z& ]", "", line.lower().replace("&", " and ")).strip()


def _is_heading_match(stripped: str, norm: str, words: list) -> bool:
    return bool(stripped and len(stripped) <= 45 and 0 < len(words) <= 5 and norm in _HEAD)


def _check_colon_heading(stripped: str):
    m = re.match(r"^([A-Za-z &]{4,35}):\s*(.+)$", stripped)
    if m and normalize_heading(m.group(1)) in _HEAD:
        sec = _HEAD[normalize_heading(m.group(1))]
        return sec, (sec, m.group(2).strip())
    return None


def _detect_line_section(stripped: str, norm: str, current: str) -> Tuple[str, Optional[Tuple[str, str]]]:
    words = norm.split()
    inline = INLINE_SKILLS.match(stripped)
    if inline and len(stripped) > 12:
        return "skills", ("skills", inline.group(1).strip())
    if _is_heading_match(stripped, norm, words):
        return _HEAD[norm], None
    colon_res = _check_colon_heading(stripped)
    if colon_res:
        return colon_res
    return current, (current, stripped)


def label_lines(text: str) -> List[Tuple[str, str]]:
    """Return [(section, line)] for every non-empty line. Default section is 'header' until a heading is found."""
    out: List[Tuple[str, str]] = []
    current = "header"
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        stripped = clean_line(line)
        current, entry = _detect_line_section(stripped, normalize_heading(stripped), current)
        if entry:
            out.append(entry)
    return out


_NOT_NAME_WORDS = ["resume", "curriculum", "vitae", "street", "road", "engineer", "developer", "manager"]
_PHONE_RE = re.compile(r"(?<!\d)(\+?\d[\d\s().-]{8,17}\d)(?!\d)")
_YEAR_RANGE_RE = re.compile(r"(19|20)\d{2}\s*[-–]\s*(19|20)\d{2}")


def _first_match(pattern: str, text: str, flags: int = 0) -> Optional[str]:
    m = re.search(pattern, text, flags)
    return m.group(0) if m else None


def _is_phone(candidate: str) -> bool:
    digits = re.sub(r"\D", "", candidate)
    return 10 <= len(digits) <= 13 and not _YEAR_RANGE_RE.search(candidate)


def _find_phone(text: str) -> Optional[str]:
    for m in _PHONE_RE.finditer(text):
        if _is_phone(m.group(1)):
            return m.group(1).strip()
    return None


def _is_invalid_name_line(line: str, words: List[str]) -> bool:
    if "@" in line or normalize_heading(line) in _HEAD:
        return True
    low = line.lower()
    return any(x in low for x in _NOT_NAME_WORDS) or not any(len(x) > 1 for x in words)


def _name_from_line(line: str) -> Optional[str]:
    cand = re.sub(r"[^A-Za-z.' -]", " ", line).strip()
    words = cand.split()
    if not (2 <= len(words) <= 4 and len(line) <= 40):
        return None
    if _is_invalid_name_line(line, words):
        return None
    return cand.title() if cand.isupper() else cand


def _find_name(text: str) -> Optional[str]:
    for line in [l.strip() for l in text.splitlines() if l.strip()][:6]:
        name = _name_from_line(line)
        if name:
            return name
    return None


def extract_contact(text: str, fallback_name: str = "") -> Dict[str, Optional[str]]:
    return {"name": _find_name(text) or fallback_name or None,
            "email": _first_match(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", text),
            "phone": _find_phone(text),
            "linkedin": _first_match(r"(?:https?://)?(?:www\.)?linkedin\.com/(?:in|pub)/[\w\-%]+", text, re.I),
            "github": _first_match(r"(?:https?://)?(?:www\.)?github\.com/[\w\-]+", text, re.I)}


def _parse_date(s: str, end: bool = False) -> Optional[Tuple[int, int]]:
    s = s.strip().lower()
    if re.match(r"present|current|now|till|ongoing", s):
        n = datetime.now()
        return n.year, n.month
    y = re.search(r"(19|20)\d{2}", s)
    if not y:
        return None
    mon = re.search(r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", s)
    months = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
    m = months.index(mon.group(1)) + 1 if mon else (12 if end else 1)
    return int(y.group(0)), m


def _extract_entry_span(e: Dict[str, Any]) -> Optional[Tuple[int, int]]:
    r = e.get("_range")
    if not r:
        return None
    a = _parse_date(r[0])
    b = _parse_date(r[1], True)
    if a and b:
        s, t = a[0] * 12 + a[1], b[0] * 12 + b[1]
        if t >= s:
            return s, t
    return None


def _merge_spans(spans: List[Tuple[int, int]]) -> List[List[int]]:
    if not spans:
        return []
    spans.sort()
    merged = [list(spans[0])]
    for s, t in spans[1:]:
        if s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], t)
        else:
            merged.append([s, t])
    return merged


def total_experience_years(entries: List[Dict[str, Any]]) -> float:
    raw_spans = [_extract_entry_span(e) for e in entries]
    spans = [s for s in raw_spans if s is not None]
    if not spans:
        return 0.0
    merged = _merge_spans(spans)
    return round(sum(t - s for s, t in merged) / 12.0, 1)


def _is_entry_header(ln: str, dm) -> bool:
    is_role = any(w in ln.lower() for w in ROLE_WORDS) and len(ln) < 110 and not ACTION_VERBS.match(ln)
    return bool((dm or is_role) and len(ln) < 130 and not ln.endswith("."))


def _is_company_line(cur: Optional[Dict[str, Any]], dm) -> bool:
    """A header-like line directly after a role/date line (and before any description) names the company."""
    return bool(cur and not dm and not cur["description"] and (cur.get("_range") or cur["role"]))


def _extract_role_and_company(parts: List[str]) -> Tuple[str, str]:
    role = next((p for p in parts if any(w in p.lower() for w in ROLE_WORDS)), parts[0] if parts else "")
    company = next((p for p in parts if p != role), "")
    return role, company


def _new_entry(ln: str, dm) -> Dict[str, Any]:
    head = DATE_RANGE.sub("", ln).strip(" ,|-–—()")
    parts = [p.strip() for p in re.split(r"\s+(?:at|@)\s+|\s*[|•·–—]\s*|\s-\s|,\s*", head) if p.strip()]
    role, company = _extract_role_and_company(parts)
    return {
        "role": role, "company": company, "duration": dm.group(0) if dm else "", "description": "",
        "_range": (dm.group(1), dm.group(2)) if dm else None
    }


def _extend_entry(cur: Dict[str, Any], ln: str) -> None:
    m = DATE_RANGE.search(ln)
    if m and not cur["_range"]:
        cur["_range"] = (m.group(1), m.group(2))
        cur["duration"] = m.group(0)
    else:
        cur["description"] = (cur["description"] + " " + ln).strip()


def parse_experience(lines: List[str]) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    cur: Optional[Dict[str, Any]] = None
    for ln in lines:
        dm = DATE_RANGE.search(ln)
        if _is_entry_header(ln, dm):
            if _is_company_line(cur, dm):
                cur["company"] = cur["company"] or ln
                continue
            cur = _new_entry(ln, dm)
            entries.append(cur)
        elif cur is not None:
            _extend_entry(cur, ln)
    return [e for e in entries if e["role"]]


def _handle_institution_line(ln: str, cur: Optional[Dict[str, Any]], year_str: str, out: List[Dict[str, Any]]) -> Dict[str, Any]:
    inst_clean = re.sub(r"[\s,|–-]*(?:19|20)\d{2}(?:\s*[-–]\s*(?:(?:19|20)\d{2}|present))?\s*$", "", ln, flags=re.I).strip()
    if cur and not cur["institution"]:
        cur["institution"] = inst_clean
        if year_str and not cur["year"]:
            cur["year"] = year_str
        return cur
    new_cur = {"degree": "", "institution": ln, "year": year_str}
    out.append(new_cur)
    return new_cur


def _handle_education_line(ln: str, cur: Optional[Dict[str, Any]], out: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    year = re.search(r"((?:19|20)\d{2})(?:\s*[-–]\s*((?:19|20)\d{2}|present))?", ln, re.I)
    year_str = year.group(0) if year else ""
    if DEGREE_WORDS.search(ln):
        cur = {"degree": re.sub(r"\s*[-–|,]?\s*((?:19|20)\d{2}.*)$", "", ln).strip(), "institution": "", "year": year_str}
        out.append(cur)
        return cur
    if INSTITUTION.search(ln):
        return _handle_institution_line(ln, cur, year_str, out)
    if year and cur and not cur["year"]:
        cur["year"] = year_str
    return cur


def parse_education(lines: List[str]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    cur: Optional[Dict[str, Any]] = None
    for ln in lines:
        cur = _handle_education_line(ln, cur, out)
    return out


def parse_projects(lines: List[str]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    cur = None
    for ln in lines:
        if len(ln) < 80 and not ln.endswith(".") and (cur is None or cur["description"]):
            cur = {"name": ln, "description": ""}
            out.append(cur)
        elif cur is not None:
            cur["description"] = (cur["description"] + " " + ln).strip()
    return out[:12]


def parse_list(lines: List[str]) -> List[str]:
    return [l for l in lines if len(l) > 4][:20]
