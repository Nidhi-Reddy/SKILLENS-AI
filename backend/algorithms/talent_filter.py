"""Candidate search and filtering algorithms for recruiters."""
from typing import List, Optional, Dict, Any
from backend.database.models import CandidateDB, CandidateStateDB


def parse_skill_filter(skills: Optional[str]) -> List[str]:
    if not skills:
        return []
    return [s.strip().lower() for s in skills.split(",") if s.strip()]


def _get_candidate_years(candidate: CandidateDB) -> float:
    cdata = getattr(candidate, "canonical_data", None)
    if isinstance(cdata, dict):
        return float(cdata.get("total_experience_years") or cdata.get("years_experience") or 0.0)
    return 0.0


def _passes_min_years(years: float, min_years: Optional[float]) -> bool:
    if min_years is None:
        return True
    return years >= min_years


def _passes_verified_filter(verified_count: int, verified_only: bool) -> bool:
    if not verified_only:
        return True
    return verified_count > 0


def _has_skill_match(w: str, skills_lower: Dict[str, Any]) -> bool:
    for s in skills_lower:
        if w in s:
            return True
    return False


def _match_wanted_skills(wanted: List[str], skills_lower: Dict[str, Any], match: str) -> Optional[List[str]]:
    if not wanted:
        return []
    matched = [w for w in wanted if _has_skill_match(w, skills_lower)]
    if match == "all" and len(matched) < len(wanted):
        return None
    if match == "any" and not matched:
        return None
    return matched


def _matches_text_query(candidate: CandidateDB, q: str, skills_lower: Dict[str, Any]) -> bool:
    if not q:
        return True
    fields = (candidate.name or "", candidate.headline or "", candidate.raw_text or "")
    return any(q in f.lower() for f in fields) or any(q in s for s in skills_lower)


def _extract_top_skills(cand_states: List[CandidateStateDB]) -> List[Dict[str, Any]]:
    sorted_states = sorted(
        cand_states,
        key=lambda s: (s.verification_status == "VERIFIED", getattr(s, "proficiency_score", 0.0) or 0.0),
        reverse=True
    )
    return [
        {
            "name": s.skill_name,
            "verified": s.verification_status == "VERIFIED",
            "proficiency": getattr(s, "proficiency_score", 0.0) or 0.0
        }
        for s in sorted_states[:6]
    ]


def _build_candidate_row(
    c: CandidateDB,
    cand_states: List[CandidateStateDB],
    verified_states: List[CandidateStateDB],
    matched_skills: List[str],
    years: float,
    fit_info: Dict[str, Any]
) -> Dict[str, Any]:
    top_skills = _extract_top_skills(cand_states)
    uploaded_at = None
    if c.resume_uploaded_at:
        uploaded_at = c.resume_uploaded_at.isoformat()
    elif c.created_at:
        uploaded_at = c.created_at.isoformat()

    return {
        "id": c.id,
        "name": c.name or "Candidate",
        "email": c.email,
        "headline": c.headline or (f"{years:.0f} yrs exp" if years > 0 else "Open to opportunities"),
        "years": years,
        "has_resume": bool(c.raw_text or c.file_path),
        "skill_count": len(cand_states),
        "verified_count": len(verified_states),
        "top_skills": top_skills,
        "matched_skills": matched_skills,
        "fit_score": fit_info.get("fit_score"),
        "evidence_strength": fit_info.get("evidence_strength"),
        "critical_coverage": fit_info.get("critical_coverage"),
        "uploaded_at": uploaded_at
    }


def _sort_results(results: List[Dict[str, Any]], sort: str, has_fit_map: bool) -> None:
    if sort == "fit":
        results.sort(key=lambda x: (x["fit_score"] is not None, x["fit_score"] or 0.0), reverse=True)
    elif sort == "experience":
        results.sort(key=lambda x: x["years"], reverse=True)
    elif sort == "verified":
        results.sort(key=lambda x: x["verified_count"], reverse=True)
    elif sort == "recent":
        results.sort(key=lambda x: x["uploaded_at"] or "", reverse=True)
    elif has_fit_map:
        results.sort(key=lambda x: (x["fit_score"] or 0.0, len(x["matched_skills"]), x["verified_count"]), reverse=True)
    else:
        results.sort(key=lambda x: (len(x["matched_skills"]), x["verified_count"], x["skill_count"]), reverse=True)


def _candidate_qualifies(c, cand_states, skills_lower, years, min_years, verified_only, wanted_clean, match, q_term):
    if not _passes_min_years(years, min_years):
        return None
    verified = [s for s in cand_states if getattr(s, "verification_status", "") == "VERIFIED"]
    if not _passes_verified_filter(len(verified), verified_only):
        return None
    matched = _match_wanted_skills(wanted_clean, skills_lower, match)
    if matched is None or not _matches_text_query(c, q_term, skills_lower):
        return None
    return verified, matched


def filter_and_rank(
    pool: List[CandidateDB],
    st_by: Dict[str, List[CandidateStateDB]],
    fit_map: Dict[str, Dict[str, Any]],
    q: Optional[str] = None,
    wanted: Optional[List[str]] = None,
    match: str = "all",
    min_years: Optional[float] = None,
    verified_only: bool = False,
    sort: str = "relevance"
) -> List[Dict[str, Any]]:
    wanted_clean = [w.lower() for w in (wanted or [])]
    q_term = (q or "").strip().lower()
    results = []

    for c in pool:
        cand_states = st_by.get(c.id, [])
        skills_lower = {s.skill_name.lower(): s for s in cand_states}
        years = _get_candidate_years(c)
        qual = _candidate_qualifies(c, cand_states, skills_lower, years, min_years, verified_only, wanted_clean, match, q_term)
        if not qual:
            continue
        verified_states, matched_skills = qual
        fit_info = fit_map.get(c.id, {})
        results.append(_build_candidate_row(c, cand_states, verified_states, matched_skills, years, fit_info))

    _sort_results(results, sort, bool(fit_map))
    return results
