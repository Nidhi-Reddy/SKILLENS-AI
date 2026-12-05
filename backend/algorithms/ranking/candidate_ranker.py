from typing import List, Dict, Any
from backend.models.schemas import CandidateRanking, JobRequirementSkill, CapabilityStateSchema, GapItem

def _default_ranking(candidate_id: str, candidate_name: str) -> CandidateRanking:
    return CandidateRanking(
        candidate_id=candidate_id,
        candidate_name=candidate_name,
        fit_score=50.0,
        job_match=0.5,
        skill_confidence=0.5,
        critical_coverage=0.5,
        experience_relevance=0.5,
        evidence_strength=0.5,
        interview_validation=0.5,
        gap_penalty=0.0,
        explanation="Default benchmark score - no specific job requirements provided."
    )


def _score_requirement(req: JobRequirementSkill, cs: CapabilityStateSchema | None) -> tuple[float, bool]:
    if not cs:
        return 0.1, False
    score = cs.proficiency * cs.possession_probability
    is_valid_status = cs.verification_status in ("VERIFIED", "ACCEPT", "UNVERIFIED")
    critical_match = bool(req.is_required and is_valid_status and score >= 0.5)
    return score, critical_match


def _evaluate_requirements(
    job_requirements: List[JobRequirementSkill],
    state_map: Dict[str, CapabilityStateSchema]
) -> tuple[float, float, int, int]:
    if not job_requirements:
        return 0.5, 1.0, 0, 0
    matched_scores = []
    critical_count = 0
    critical_matched = 0
    for req in job_requirements:
        if req.is_required:
            critical_count += 1
        score, crit_match = _score_requirement(req, state_map.get(req.name.lower()))
        matched_scores.append(score)
        if crit_match:
            critical_matched += 1
    job_match = sum(matched_scores) / float(len(job_requirements))
    critical_coverage = (critical_matched / float(critical_count)) if critical_count > 0 else 1.0
    return job_match, critical_coverage, critical_matched, critical_count


def _evaluate_capabilities(capability_states: List[CapabilityStateSchema]) -> tuple[float, float, float]:
    if not capability_states:
        return 0.5, 0.5, 0.5
    conf_scores = [cs.possession_probability for cs in capability_states]
    ev_scores = [cs.evidence_strength for cs in capability_states]
    int_validated = [cs.proficiency for cs in capability_states if cs.verification_status == "VERIFIED"]
    skill_confidence = sum(conf_scores) / float(len(conf_scores))
    evidence_strength = sum(ev_scores) / float(len(ev_scores))
    interview_validation = (sum(int_validated) / float(len(int_validated))) if int_validated else skill_confidence
    return skill_confidence, evidence_strength, interview_validation


def _calculate_gap_penalty(gaps: List[GapItem]) -> float:
    if not gaps:
        return 0.0
    return (sum(g.gap_severity for g in gaps) / float(len(gaps))) * 0.25


class CandidateRanker:
    """Explainable Multi-Criteria Candidate Fit Ranking Engine."""

    @staticmethod
    def rank_candidate(
        candidate_id: str,
        candidate_name: str,
        job_requirements: List[JobRequirementSkill],
        capability_states: List[CapabilityStateSchema],
        gaps: List[GapItem]
    ) -> CandidateRanking:
        if not job_requirements:
            return _default_ranking(candidate_id, candidate_name)

        state_map = {cs.skill_name.lower(): cs for cs in capability_states}
        job_match, critical_coverage, crit_matched, crit_count = _evaluate_requirements(job_requirements, state_map)
        skill_confidence, evidence_strength, interview_validation = _evaluate_capabilities(capability_states)
        gap_penalty = _calculate_gap_penalty(gaps)

        raw_fit = (
            0.35 * job_match +
            0.25 * critical_coverage +
            0.15 * evidence_strength +
            0.15 * interview_validation +
            0.10 * skill_confidence -
            gap_penalty
        )
        fit_score = round(max(5.0, min(99.5, raw_fit * 100.0)), 2)

        explanation = (
            f"Overall Candidate Fit Score: {fit_score:.1f}%. Breakdown: Direct Job Requirement Match: {job_match*100:.1f}%, "
            f"Mandatory Skill Coverage: {critical_coverage*100:.1f}% ({crit_matched}/{crit_count}), "
            f"Evidence Provenance Strength: {evidence_strength*100:.1f}%, Interview Validation: {interview_validation*100:.1f}%, "
            f"Skill Gap Penalty: -{gap_penalty*100:.1f}%."
        )

        return CandidateRanking(
            candidate_id=candidate_id,
            candidate_name=candidate_name,
            fit_score=fit_score,
            job_match=round(job_match, 4),
            skill_confidence=round(skill_confidence, 4),
            critical_coverage=round(critical_coverage, 4),
            experience_relevance=round(0.8, 4),
            evidence_strength=round(evidence_strength, 4),
            interview_validation=round(interview_validation, 4),
            gap_penalty=round(gap_penalty, 4),
            explanation=explanation
        )
