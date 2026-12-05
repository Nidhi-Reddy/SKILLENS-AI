from typing import List, Dict, Any
from sqlalchemy.orm import Session
from backend.database.models import JobDB, CandidateDB
from backend.models.schemas import JobRequirementSkill, CapabilityStateSchema
from backend.algorithms.skill_graph.graph_manager import SkillGraphManager
from backend.algorithms.candidate_state.capability_state import CandidateCapabilityStateManager
from backend.algorithms.gap_engine.gap_calculator import GapEngine
from backend.algorithms.ranking.candidate_ranker import CandidateRanker

def _candidate_job_bullets(ranking, states, gaps) -> List[str]:
    verified_skills = [s.skill_name for s in states if s.verification_status == "VERIFIED"]
    gap_skills = [g.skill_name for g in gaps if g.severity_label in ("HIGH", "CRITICAL")]
    bullets = []
    if ranking.critical_coverage >= 0.8:
        bullets.append(f"✓ Strong mandatory skill coverage ({ranking.critical_coverage*100:.0f}%)")
    if verified_skills:
        bullets.append(f"✓ Verified proficiency in {', '.join(verified_skills[:3])}")
    if gap_skills:
        bullets.append(f"△ Skill gaps to resolve: {', '.join(gap_skills[:2])}")
    else:
        bullets.append("✓ Minimal capability gaps detected for this role")
    return bullets


def _evaluate_single_job(j: JobDB, candidate_id: str, cand_name: str, states: list, gap_engine: GapEngine) -> Dict[str, Any]:
    job_reqs = [JobRequirementSkill(**r) for r in (j.canonical_requirements or [])]
    gaps = gap_engine.calculate_gaps(job_reqs, states)
    ranking = CandidateRanker.rank_candidate(candidate_id, cand_name, job_reqs, states, gaps)
    bullets = _candidate_job_bullets(ranking, states, gaps)
    comp_name = j.company.name if j.company else "Tech Company"
    return {
        "job_id": j.id, "title": j.title, "company": comp_name, "location": j.location,
        "employment_type": j.employment_type, "fit_score": ranking.fit_score, "job_match": ranking.job_match,
        "explanation_bullets": bullets, "required_skills": [r.name for r in job_reqs]
    }


def _recruiter_candidate_bullets(ranking, states: list) -> List[str]:
    verified_skills = [s.skill_name for s in states if s.verification_status == "VERIFIED"]
    unverified_skills = [s.skill_name for s in states if s.verification_status in ("UNVERIFIED", "CONTRADICTED")]
    bullets = []
    if ranking.critical_coverage >= 0.8:
        bullets.append(f"✓ Mandatory requirement coverage: {(ranking.critical_coverage*100):.0f}%")
    if verified_skills:
        bullets.append(f"✓ Verified capability in {', '.join(verified_skills[:3])}")
    if unverified_skills:
        bullets.append(f"△ Requires evidence verification for {', '.join(unverified_skills[:2])}")
    return bullets


def _evaluate_single_candidate(cand: CandidateDB, job_reqs: list, gap_engine: GapEngine, state_mgr: CandidateCapabilityStateManager) -> Dict[str, Any]:
    states = state_mgr.get_all_candidate_states(cand.id)
    gaps = gap_engine.calculate_gaps(job_reqs, states)
    ranking = CandidateRanker.rank_candidate(cand.id, cand.name, job_reqs, states, gaps)
    bullets = _recruiter_candidate_bullets(ranking, states)
    return {
        "candidate_id": cand.id, "candidate_name": cand.name, "email": cand.email,
        "fit_score": ranking.fit_score, "job_match": ranking.job_match,
        "critical_coverage": ranking.critical_coverage, "evidence_strength": ranking.evidence_strength,
        "explanation_bullets": bullets, "explanation": ranking.explanation
    }


class TwoSidedRecommendationEngine:
    """Provides candidate-facing job recommendations and recruiter-facing candidate recommendations with explanations."""

    @staticmethod
    def recommend_jobs_for_candidate(
        candidate_id: str,
        db_session: Session
    ) -> List[Dict[str, Any]]:
        cand = db_session.query(CandidateDB).filter(CandidateDB.id == candidate_id).first()
        if not cand:
            return []

        state_mgr = CandidateCapabilityStateManager(db_session)
        states = state_mgr.get_all_candidate_states(candidate_id)
        gm = SkillGraphManager(db_session)
        gap_engine = GapEngine(gm)

        jobs = db_session.query(JobDB).filter(JobDB.status == "ACTIVE").all()
        recommendations = [_evaluate_single_job(j, candidate_id, cand.name, states, gap_engine) for j in jobs]
        recommendations.sort(key=lambda x: x["fit_score"], reverse=True)
        return recommendations

    @staticmethod
    def recommend_candidates_for_job(
        job_id: str,
        db_session: Session
    ) -> List[Dict[str, Any]]:
        job = db_session.query(JobDB).filter(JobDB.id == job_id).first()
        if not job:
            return []

        job_reqs = [JobRequirementSkill(**r) for r in (job.canonical_requirements or [])]
        gm = SkillGraphManager(db_session)
        gap_engine = GapEngine(gm)
        state_mgr = CandidateCapabilityStateManager(db_session)

        cands = db_session.query(CandidateDB).all()
        recommendations = [_evaluate_single_candidate(c, job_reqs, gap_engine, state_mgr) for c in cands]
        recommendations.sort(key=lambda x: x["fit_score"], reverse=True)
        return recommendations
