"""Reproducible ranking benchmark.

Ground truth: hand-assigned relevance grades (2 = strong fit, 1 = partial fit, 0 = not a fit) for every
(job, candidate) pair of the bundled demo dataset (8 jobs x 10 resumes). Three rankers score the same pairs and are evaluated with
Precision@3, Recall@3, MRR, MAP and NDCG@5. All numbers are computed, none are hard-coded.
NOTE: the dataset is small and synthetic. Use it to compare methods under identical conditions, not as a population-level accuracy claim.
"""
import math
import re
from typing import Dict, List, Any, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from ml.extraction import resume_structure as rs
from ml.extraction.entity_extractor import EntityExtractor

LABELS: Dict[str, Dict[str, int]] = {
    "job_senior_ml_eng": {"cand_01_alex": 2, "cand_08_meera": 1},
    "job_fullstack_lead": {"cand_02_sophia": 2, "cand_10_fatima": 1},
    "job_cloud_devops_eng": {"cand_03_marcus": 2, "cand_01_alex": 1, "cand_10_fatima": 1},
    "job_frontend_eng": {"cand_02_sophia": 2, "cand_10_fatima": 1, "cand_06_ananya": 1},
    "job_data_analyst": {"cand_05_rahul": 2, "cand_01_alex": 1, "cand_08_meera": 1},
    "job_java_backend": {"cand_04_priya": 2},
    "job_qa_automation": {"cand_07_david": 2, "cand_03_marcus": 1},
    "job_ml_engineer_jr": {"cand_08_meera": 2, "cand_01_alex": 2, "cand_05_rahul": 1},
}
RELATED_PAIRS = {("pytorch", "tensorflow"), ("react", "next.js"), ("mysql", "postgresql"), ("power bi", "tableau"), ("jenkins", "github actions"),
                 ("javascript", "typescript"), ("aws", "kubernetes"), ("scikit-learn", "machine learning"), ("pandas", "data analysis"), ("selenium", "test automation")}


def _kw(job: Dict, cand: Dict) -> float:
    text = cand["text"].lower()
    reqs = job["required_skills"]
    return sum(1 for r in reqs if r["name"].lower() in text) / float(max(1, len(reqs)))


def _tfidf_scores(job: Dict, cands: List[Dict]) -> Dict[str, float]:
    docs = [job["raw_description"]] + [c["text"] for c in cands]
    m = TfidfVectorizer(ngram_range=(1, 2), stop_words="english").fit_transform(docs)
    sims = cosine_similarity(m[0:1], m[1:])[0]
    return {c["id"]: float(s) for c, s in zip(cands, sims)}


def _req_gain(r: Dict, found: Dict[str, Dict], w: float) -> float:
    s = found.get(r["name"].lower())
    if s:
        prof_factor = min(1.0, s["proficiency"] / max(0.3, r["minimum_proficiency"]))
        return w * prof_factor * (0.55 + 0.45 * s["confidence"])
    rel = [f for n, f in found.items() if (n, r["name"].lower()) in RELATED_PAIRS or (r["name"].lower(), n) in RELATED_PAIRS]
    return w * 0.35 * rel[0]["confidence"] if rel else 0.0


def _skilllens(job: Dict, cand: Dict) -> float:
    """Evidence-weighted coverage: proficiency x confidence per requirement, partial credit for related skills, importance weighted."""
    found = {s["name"].lower(): s for s in EntityExtractor.extract_from_lines(rs.label_lines(cand["text"]))}
    total = gained = 0.0
    for r in job["required_skills"]:
        w = r["importance"] * (1.0 if r["is_required"] else 0.6)
        total += w
        gained += _req_gain(r, found, w)
    return gained / total if total else 0.0


def _calc_ap(rel: List[int], total_rel: int) -> float:
    if not total_rel:
        return 0.0
    hits, ap = 0, 0.0
    for i, r in enumerate(rel, start=1):
        if r:
            hits += 1
            ap += hits / float(i)
    return ap / total_rel


def _calc_ndcg5(ranked: List[str], grades: Dict[str, int]) -> float:
    gains = [(2 ** grades.get(c, 0) - 1) / math.log2(i + 2) for i, c in enumerate(ranked[:5])]
    ideal = sorted(grades.values(), reverse=True)[:5]
    idcg = sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(ideal))
    return (sum(gains) / idcg) if idcg else 0.0


def _metrics(ranked: List[str], grades: Dict[str, int], k: int = 3) -> Dict[str, float]:
    rel = [1 if grades.get(c, 0) >= 1 else 0 for c in ranked]
    total_rel = sum(1 for g in grades.values() if g >= 1)
    p_k = sum(rel[:k]) / float(k)
    r_k = sum(rel[:k]) / float(total_rel) if total_rel else 0.0
    mrr = next((1.0 / (i + 1) for i, r in enumerate(rel) if r), 0.0)
    ap = _calc_ap(rel, total_rel)
    ndcg5 = _calc_ndcg5(ranked, grades)
    return {"precision_at_3": p_k, "recall_at_3": r_k, "mrr": mrr, "map": ap, "ndcg_at_5": ndcg5}


def _score_job_methods(job: Dict, cands: List[Dict], methods: List[str]) -> Dict[str, Dict[str, float]]:
    tf = _tfidf_scores(job, cands)
    return {
        methods[0]: {c["id"]: _kw(job, c) for c in cands},
        methods[1]: tf,
        methods[2]: {c["id"]: _skilllens(job, c) for c in cands}
    }


def _aggregate_summary(methods: List[str], per_job: Dict, jobs: List[Dict], keys: List[str]) -> List[Dict[str, Any]]:
    summary = []
    for m in methods:
        row = {"method": m}
        for k in keys:
            row[k] = round(sum(per_job[m][j["id"]][k] for j in jobs) / len(jobs), 4)
        summary.append(row)
    return summary


def _evaluate_jobs(jobs, cands, methods):
    per_job = {m: {} for m in methods}
    for job in jobs:
        scores = _score_job_methods(job, cands, methods)
        for m in methods:
            ranked = [cid for cid, _ in sorted(scores[m].items(), key=lambda kv: (-kv[1], kv[0]))]
            per_job[m][job["id"]] = _metrics(ranked, LABELS[job["id"]])
    return per_job


def _round_per_job(per_job, methods):
    out = {}
    for m in methods:
        out[m] = {jid: {k: round(v, 3) for k, v in d.items()} for jid, d in per_job[m].items()}
    return out


def _count_labelled_relevant(labels):
    cnt = 0
    for j in labels.values():
        for g in j.values():
            if g >= 1:
                cnt += 1
    return cnt


def run_benchmark() -> Dict[str, Any]:
    from backend.demo_data import DEMO_JOBS, EXTRA_JOBS, DEMO_CANDIDATES
    jobs = [j for j in DEMO_JOBS + EXTRA_JOBS if j["id"] in LABELS]
    cands = DEMO_CANDIDATES
    methods = ["Keyword match", "TF-IDF cosine", "SkillLens (evidence-weighted)"]
    per_job = _evaluate_jobs(jobs, cands, methods)
    keys = ["precision_at_3", "recall_at_3", "mrr", "map", "ndcg_at_5"]
    summary = _aggregate_summary(methods, per_job, jobs, keys)
    return {
        "summary": summary,
        "per_job": _round_per_job(per_job, methods),
        "jobs": [{"id": j["id"], "title": j["title"]} for j in jobs],
        "dataset": {
            "jobs": len(jobs), "candidates": len(cands), "pairs": len(jobs) * len(cands),
            "labelled_relevant": _count_labelled_relevant(LABELS)
        },
        "note": "Small synthetic dataset with hand-assigned relevance labels. Compare methods under identical conditions; do not read as population accuracy."
    }
