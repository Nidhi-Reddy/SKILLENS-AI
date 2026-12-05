from typing import List, Dict, Any, Tuple
from backend.models.schemas import JobRequirementSkill, CapabilityStateSchema, GapItem
from backend.algorithms.ranking.candidate_ranker import CandidateRanker

def _get_leaderboard_rank(cand_id_target: str, states_map: Dict[str, List[CapabilityStateSchema]], job_requirements, gaps) -> Tuple[int, float]:
    rankings = []
    for cid, st_list in states_map.items():
        c_gaps = gaps if cid == cand_id_target else []
        rk = CandidateRanker.rank_candidate(cid, "Candidate", job_requirements, st_list, c_gaps)
        rankings.append((cid, rk.fit_score))
    rankings.sort(key=lambda x: x[1], reverse=True)
    for r_idx, (cid, score) in enumerate(rankings, start=1):
        if cid == cand_id_target:
            return r_idx, score
    return len(rankings), 50.0


def _simulate_lower_states(target_states, sk_name):
    out = []
    for s in target_states:
        if s.skill_name.lower() == sk_name.lower():
            out.append(CapabilityStateSchema(
                candidate_id=s.candidate_id, skill_name=s.skill_name,
                possession_probability=max(0.1, s.possession_probability * 0.6),
                proficiency=max(0.1, s.proficiency - 0.25),
                evidence_strength=s.evidence_strength, uncertainty=s.uncertainty,
                verification_status=s.verification_status, requirement_relevance=s.requirement_relevance
            ))
        else:
            out.append(s)
    return out


def _simulate_upper_states(target_states, sk_name):
    out = []
    for s in target_states:
        if s.skill_name.lower() == sk_name.lower():
            out.append(CapabilityStateSchema(
                candidate_id=s.candidate_id, skill_name=s.skill_name,
                possession_probability=min(0.99, s.possession_probability * 1.3),
                proficiency=min(0.99, s.proficiency + 0.25),
                evidence_strength=s.evidence_strength,
                uncertainty=max(0.1, s.uncertainty * 0.5),
                verification_status="VERIFIED", requirement_relevance=s.requirement_relevance
            ))
        else:
            out.append(s)
    return out


def _evaluate_gap_sensitivity(gap, state_map, target_states, all_candidates_states, target_candidate_id, job_requirements, gaps, base_rank):
    sk_name = gap.skill_name
    cs = state_map.get(sk_name.lower())
    curr_prof = cs.proficiency if cs else 0.4
    curr_unc = cs.uncertainty if cs else 0.7

    sim_lower_map = dict(all_candidates_states)
    sim_lower_map[target_candidate_id] = _simulate_lower_states(target_states, sk_name)
    lower_rank, lower_score = _get_leaderboard_rank(target_candidate_id, sim_lower_map, job_requirements, gaps)

    sim_upper_map = dict(all_candidates_states)
    sim_upper_map[target_candidate_id] = _simulate_upper_states(target_states, sk_name)
    upper_rank, upper_score = _get_leaderboard_rank(target_candidate_id, sim_upper_map, job_requirements, gaps)

    rank_movement = abs(lower_rank - upper_rank)
    score_movement = abs(upper_score - lower_score)
    rss = round(max(0.05, min(0.99, (rank_movement * 0.4 + (score_movement / 20.0) * 0.3) * gap.importance * curr_unc)), 4)

    explanation = (
        f"Skill '{sk_name}' has Ranking Sensitivity Score {rss:.2f}. Resolving its uncertainty "
        f"can shift candidate position from rank #{lower_rank} (score {lower_score:.1f}%) to rank #{upper_rank} (score {upper_score:.1f}%)."
    )
    return {
        "skill_name": sk_name, "current_proficiency": round(curr_prof, 2), "uncertainty": round(curr_unc, 2),
        "current_rank": base_rank, "lower_sim_rank": lower_rank, "upper_sim_rank": upper_rank,
        "rank_movement": rank_movement, "score_movement": round(score_movement, 2),
        "rss": rss, "explanation": explanation
    }


class RankingSensitivityEngine:
    """Simulates lower and upper capability states to measure rank movement and compute Ranking Sensitivity Score (RSS)."""

    @staticmethod
    def calculate_ranking_sensitivity(
        target_candidate_id: str,
        candidate_name: str,
        job_requirements: List[JobRequirementSkill],
        all_candidates_states: Dict[str, List[CapabilityStateSchema]],
        gaps: List[GapItem]
    ) -> List[Dict[str, Any]]:
        target_states = all_candidates_states.get(target_candidate_id, [])
        if not target_states or not job_requirements:
            return []

        base_rank, _ = _get_leaderboard_rank(target_candidate_id, all_candidates_states, job_requirements, gaps)
        state_map = {s.skill_name.lower(): s for s in target_states}

        sensitivity_results = [
            _evaluate_gap_sensitivity(gap, state_map, target_states, all_candidates_states, target_candidate_id, job_requirements, gaps, base_rank)
            for gap in gaps
        ]
        sensitivity_results.sort(key=lambda x: x["rss"], reverse=True)
        return sensitivity_results
