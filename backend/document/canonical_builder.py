import re
import uuid
from typing import List, Dict, Any, Optional
from backend.models.schemas import CanonicalResume, SkillItem, EvidenceItem, TokenLocation
from backend.document.section_detector import SectionDetector
from ml.extraction.entity_extractor import EntityExtractor
from ml.extraction import resume_structure as rs


def _find_token(tokens: List[TokenLocation], alias: str) -> Optional[TokenLocation]:
    target = alias.split()[0].lower()
    for t in tokens:
        if t.text.lower().strip(",.;:()|") == target:
            return t
    return None


def _build_skills_and_evidences(
    candidate_id: str,
    skills_raw: List[Dict[str, Any]],
    tokens: List[TokenLocation]
) -> tuple[List[SkillItem], List[EvidenceItem]]:
    skills_list: List[SkillItem] = []
    evidences: List[EvidenceItem] = []
    for sk in skills_raw:
        tok = _find_token(tokens, sk["name"].lower())
        bbox = {"x": tok.x, "y": tok.y, "width": tok.width, "height": tok.height} if tok else None
        page = tok.page if tok else 1
        for ev in sk["evidence"]:
            evidences.append(EvidenceItem(
                id=f"ev_{uuid.uuid4().hex[:10]}", candidate_id=candidate_id, skill_name=sk["name"],
                source_type=ev["source_type"], source_text=ev["text"], page=page,
                bounding_box=bbox, confidence=ev["confidence"], verification_status="UNVERIFIED"
            ))
        snippets = [e["text"] for e in sk["evidence"]]
        skills_list.append(SkillItem(
            name=sk["name"], category=sk["category"], proficiency=sk["proficiency"],
            years_experience=sk["years"], evidence_snippets=snippets
        ))
    return skills_list, evidences


def _process_experience(exp_lines: List[str]) -> tuple[List[Dict[str, Any]], float]:
    exp = rs.parse_experience(exp_lines)
    total_years = rs.total_experience_years(exp)
    for e in exp:
        e.pop("_range", None)
    return exp, total_years


def _process_projects(project_lines: List[str]) -> List[Dict[str, Any]]:
    projects = rs.parse_projects(project_lines)
    for p in projects:
        desc = p["name"] + " " + p["description"]
        p["skills"] = [s["name"] for s in EntityExtractor.extract_from_lines([("projects", desc)])]
    return projects


def _extract_languages(lang_lines: List[str]) -> List[str]:
    langs: List[str] = []
    for l in lang_lines:
        for x in re.split(r"[,;|]", l):
            cleaned = x.strip()
            if 2 < len(cleaned) < 25:
                langs.append(cleaned)
    return langs[:8]


class CanonicalBuilder:
    """Converts parsed resume text into a CanonicalResume with evidence provenance. Nothing is invented:
    fields that cannot be found stay empty."""

    @staticmethod
    def build_canonical_resume(candidate_id: str, name: str, full_text: str,
                               tokens: List[TokenLocation] = [], parse_meta: Optional[Dict[str, Any]] = None) -> CanonicalResume:
        labeled = rs.label_lines(full_text)
        by_section: Dict[str, List[str]] = {}
        for sec, line in labeled:
            by_section.setdefault(sec, []).append(line)

        contact = rs.extract_contact(full_text, name)
        skills_raw = EntityExtractor.extract_from_lines(labeled)
        skills_raw.sort(key=lambda s: (-s["confidence"], -s["proficiency"], s["name"]))

        skills_list, evidences = _build_skills_and_evidences(candidate_id, skills_raw, tokens)
        exp, total_years = _process_experience(by_section.get("experience", []))
        edu = rs.parse_education(by_section.get("education", []))
        projects = _process_projects(by_section.get("projects", []))
        certs = [{"name": c} for c in rs.parse_list(by_section.get("certifications", []))]
        summary = " ".join(by_section.get("summary", []))[:400]
        sections = SectionDetector.detect_sections(full_text, tokens)
        langs = _extract_languages(by_section.get("languages", []))

        return CanonicalResume(
            candidate_id=candidate_id, name=contact["name"] or name, email=contact["email"], phone=contact["phone"],
            summary=summary, education=edu, experience=exp, projects=projects, skills=skills_list, certifications=certs,
            languages=langs, sections=sections, evidences=evidences,
            links={"linkedin": contact["linkedin"], "github": contact["github"]},
            total_experience_years=total_years, parse_meta=parse_meta or {})
