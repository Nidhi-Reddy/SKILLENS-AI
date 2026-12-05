"""Single-pair matching baselines. For ranking-quality metrics (P@K, MRR, NDCG) over a labelled dataset see ml/evaluation/benchmark.py.
Nothing here is hard-coded: each method returns the score it actually computes."""
from typing import List, Dict, Any
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from ml.embeddings.vector_store import vector_store


class BaselineComparisonEngine:
    @staticmethod
    def run_baseline_1_keyword(job_skills: List[str], candidate_text: str) -> Dict[str, Any]:
        """Share of job skills that appear verbatim in the resume text."""
        low = candidate_text.lower()
        hits = sum(1 for s in job_skills if s.lower() in low)
        return {"method": "Baseline 1: Exact Keyword Matching", "match_ratio": round(hits / float(len(job_skills)), 4) if job_skills else 0.0}

    @staticmethod
    def run_baseline_2_tfidf(job_skills: List[str], candidate_text: str) -> Dict[str, Any]:
        """TF-IDF cosine similarity between the job's skill list and the resume text."""
        try:
            m = TfidfVectorizer().fit_transform([" ".join(job_skills), candidate_text])
            sim = float(cosine_similarity(m[0:1], m[1:2])[0][0])
        except ValueError:
            sim = 0.0
        return {"method": "Baseline 2: TF-IDF + Cosine Similarity", "match_ratio": round(sim, 4)}

    @staticmethod
    def run_skill_lens_ai(job_skills: List[str], candidate_skills: List[str], verifier_score: float = 1.0) -> Dict[str, Any]:
        """Semantic skill coverage: best similarity of each required skill to any candidate skill, scaled by the evidence/verification score."""
        sims = [max((vector_store.compute_similarity(js, cs) for cs in candidate_skills), default=0.0) for js in job_skills]
        coverage = sum(sims) / float(len(sims)) if sims else 0.0
        return {"method": "SkillLens (semantic coverage x evidence)", "match_ratio": round(min(1.0, coverage * verifier_score), 4)}

    @classmethod
    def execute_full_experiment_benchmark(cls, job_skills: List[str], candidate_text: str, candidate_skills: List[str]) -> List[Dict[str, Any]]:
        return [cls.run_baseline_1_keyword(job_skills, candidate_text), cls.run_baseline_2_tfidf(job_skills, candidate_text), cls.run_skill_lens_ai(job_skills, candidate_skills)]
