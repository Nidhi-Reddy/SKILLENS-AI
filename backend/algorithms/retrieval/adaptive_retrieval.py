import math
from typing import List, Dict, Any
from backend.algorithms.skill_graph.graph_manager import SkillGraphManager
from ml.embeddings.vector_store import vector_store

def _determine_relationship(job_skill: str, cand_skill_name: str, graph_dist: int, raw_sim: float):
    if job_skill.lower() == cand_skill_name.lower():
        return "DIRECT_MATCH", 1.0
    if graph_dist == 1:
        return "DIRECT_GRAPH_NEIGHBOR", 0.85
    if graph_dist == 2:
        return "TRANSITIVE_GRAPH_NEIGHBOR", 0.70
    if raw_sim > 0.6:
        return "SEMANTIC_SYNONYM", raw_sim
    return "WEAK_RELATIONSHIP", max(0.1, raw_sim)


def _score_single_skill(gm, alpha, job_skill, cand, job_context_importance):
    cand_skill_name = cand["name"] if isinstance(cand, dict) else str(cand)
    evidence_conf = cand.get("confidence", 0.8) if isinstance(cand, dict) else 0.8
    prof = cand.get("proficiency", 0.5) if isinstance(cand, dict) else 0.5
    raw_sim = vector_store.compute_similarity(job_skill, cand_skill_name)
    paths = gm.find_paths(job_skill, cand_skill_name)
    graph_dist = len(paths[0]) - 1 if paths else (0 if job_skill.lower() == cand_skill_name.lower() else 3)
    deg = gm.graph.degree(cand_skill_name) if cand_skill_name in gm.graph else 1
    deg_correction = 1.0 / (1.0 + alpha * math.log(1.0 + deg))
    relationship, rel_weight = _determine_relationship(job_skill, cand_skill_name, graph_dist, raw_sim)
    final_score = (0.4 * raw_sim + 0.3 * rel_weight + 0.2 * prof + 0.1 * evidence_conf) * deg_correction * job_context_importance
    final_score = round(max(0.0, min(1.0, final_score)), 4)
    explanation = (
        f"Match: {job_skill} <-> {cand_skill_name} | Rel: {relationship} | "
        f"Sim: {raw_sim:.2f} | Dist: {graph_dist} | Deg: {deg} (Penalty: {deg_correction:.2f}) | "
        f"Evidence Conf: {evidence_conf:.2f} | Score: {final_score:.4f}"
    )
    return {
        "skill": cand_skill_name, "relationship": relationship, "score": final_score,
        "semantic_similarity": round(raw_sim, 4), "graph_distance": graph_dist,
        "degree_penalty": round(deg_correction, 4), "explanation": explanation
    }


class AdaptiveGraphRetrieval:
    """Adaptive Context-Aware Graph Retrieval with Degree Correction."""

    def __init__(self, graph_manager: SkillGraphManager, degree_penalty_alpha: float = 0.3):
        self.gm = graph_manager
        self.alpha = degree_penalty_alpha
        self.retrieval_logs: List[Dict[str, Any]] = []

    def retrieve_candidate_skills_for_requirement(
        self,
        job_skill: str,
        candidate_skills: List[Dict[str, Any]],
        job_context_importance: float = 1.0
    ) -> List[Dict[str, Any]]:
        """
        Calculates relationship matches between a required job skill and candidate skills.
        Uses semantic similarity + graph path lookup + degree correction penalty.
        """
        results = [_score_single_skill(self.gm, self.alpha, job_skill, cand, job_context_importance) for cand in candidate_skills]
        results.sort(key=lambda x: x["score"], reverse=True)
        self.retrieval_logs.append({
            "job_skill": job_skill,
            "candidate_skills_count": len(candidate_skills),
            "top_match": results[0] if results else None
        })
        return results
