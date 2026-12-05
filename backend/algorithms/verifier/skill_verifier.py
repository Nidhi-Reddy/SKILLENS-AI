from typing import Dict, Any, Optional
from backend.models.schemas import VerifierResult
from backend.algorithms.skill_graph.graph_manager import SkillGraphManager
from ml.embeddings.vector_store import vector_store

def _evaluate_accept(candidate_skill: str, job_skill: str, candidate_proficiency: float, sim: float):
    if candidate_skill.lower() == job_skill.lower() and candidate_proficiency >= 0.6:
        return "ACCEPT", 0.95, f"Direct exact skill match for '{job_skill}' with verified proficiency ({candidate_proficiency:.2f})."
    if sim >= 0.85:
        return "ACCEPT", round(sim, 2), f"High semantic equivalence between '{candidate_skill}' and required '{job_skill}' (similarity {sim:.2f})."
    return None


def _evaluate_verdict(candidate_skill: str, job_skill: str, candidate_proficiency: float, sim: float, dist: int):
    acc = _evaluate_accept(candidate_skill, job_skill, candidate_proficiency, sim)
    if acc:
        return acc
    if dist == 1:
        return "PARTIAL", 0.75, f"Candidate possesses adjacent graph skill '{candidate_skill}' (prerequisite/subskill of '{job_skill}')."
    if dist == 2 or sim >= 0.5:
        return "DECOMPOSE", 0.55, f"Skill '{job_skill}' requires decomposition into primitive components provided by '{candidate_skill}'."
    if candidate_skill and sim >= 0.35:
        return "REWRITE", 0.40, f"Terminology variance detected between '{candidate_skill}' and '{job_skill}'. Needs candidate clarification."
    return "REJECT", 0.10, f"Insufficient evidence or relationship between candidate skill '{candidate_skill}' and required '{job_skill}'."


class SkillVerifier:
    """Evaluates candidate capabilities against job requirements and emits structured verifier verdicts."""

    def __init__(self, graph_manager: SkillGraphManager):
        self.gm = graph_manager

    def verify_skill(
        self,
        candidate_skill: str,
        job_skill: str,
        evidence_snippets: Optional[list] = None,
        candidate_proficiency: float = 0.5
    ) -> VerifierResult:
        sim = vector_store.compute_similarity(candidate_skill, job_skill)
        paths = self.gm.find_paths(job_skill, candidate_skill)
        dist = len(paths[0]) - 1 if paths else (0 if candidate_skill.lower() == job_skill.lower() else 3)
        verdict, score, reason = _evaluate_verdict(candidate_skill, job_skill, candidate_proficiency, sim, dist)

        return VerifierResult(
            candidate_skill=candidate_skill,
            job_skill=job_skill,
            verdict=verdict,
            score=score,
            reason=reason,
            graph_distance=dist
        )
