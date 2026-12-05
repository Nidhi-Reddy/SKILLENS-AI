"""Skill Evidence & Ranking Impact Report.

For every job requirement it answers three questions:
  1. How well is the requirement supported by evidence (with the evidence itself)?
  2. What is the single best next action?
  3. If that requirement were resolved, how would the candidate's rank in the current pool move?
Impact numbers are SIMULATED ESTIMATES inside the platform's candidate pool, not hiring predictions.
"""
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.database.models import JobDB, CandidateDB, EvidenceDB
from backend.models.schemas import JobRequirementSkill, CapabilityStateSchema
from backend.algorithms.skill_graph.graph_manager import SkillGraphManager
from backend.algorithms.candidate_state.capability_state import CandidateCapabilityStateManager
from backend.algorithms.gap_engine.gap_calculator import GapEngine
from backend.algorithms.ranking.candidate_ranker import CandidateRanker
from backend.algorithms.academy.question_bank import resources_for

STATUS_ORDER = {"MISSING": 0, "INSUFFICIENT": 1, "PARTIAL": 2, "SUPPORTED": 3, "VERIFIED": 4}


def _fit(gap_engine, cand_id, name, reqs, states) -> float:
    gaps = gap_engine.calculate_gaps(reqs, states)
    return CandidateRanker.rank_candidate(cand_id, name, reqs, states, gaps).fit_score


def _resolved_state(cand_id: str, req: JobRequirementSkill, existing: Optional[CapabilityStateSchema]) -> CapabilityStateSchema:
    target = min(0.95, req.minimum_proficiency + 0.05)
    base = existing.proficiency if existing else 0.0
    return CapabilityStateSchema(
        candidate_id=cand_id, skill_name=req.name, possession_probability=0.95, proficiency=max(base, target),
        evidence_strength=max(existing.evidence_strength if existing else 0.0, 0.85), uncertainty=0.1,
        verification_status="VERIFIED", requirement_relevance=req.importance)


def _classify_none(req: JobRequirementSkill, related: List[str]) -> Dict[str, str]:
    if related:
        return {
            "status": "INSUFFICIENT",
            "action_type": "TAKE_ASSESSMENT",
            "action": f"No direct evidence for {req.name}. Related skills found ({', '.join(related[:2])}); complete a {req.name} assessment to show transfer."
        }
    return {
        "status": "MISSING",
        "action_type": "LEARN",
        "action": f"Not found in the resume. Start the {req.name} Academy path, then add a project that uses it."
    }


def _is_supported(meets: bool, st: CapabilityStateSchema) -> bool:
    return meets and st.possession_probability >= 0.7 and st.uncertainty <= 0.45


def _is_partial(req: JobRequirementSkill, st: CapabilityStateSchema) -> bool:
    return st.possession_probability >= 0.5 and st.proficiency >= req.minimum_proficiency * 0.6


def _classify_present(req: JobRequirementSkill, st: CapabilityStateSchema) -> Dict[str, str]:
    meets = bool(st.proficiency >= req.minimum_proficiency * 0.95)
    if st.verification_status == "VERIFIED" and meets:
        return {"status": "VERIFIED", "action_type": "REVIEW_EVIDENCE", "action": "Verified by an assessment. Keep the evidence visible on your profile."}
    if st.verification_status == "CONTRADICTED":
        return {
            "status": "INSUFFICIENT",
            "action_type": "TAKE_ASSESSMENT",
            "action": f"An assessment did not support the resume claim for {req.name}. Revisit the lesson and retake it."
        }
    if _is_supported(meets, st):
        return {
            "status": "SUPPORTED",
            "action_type": "TAKE_ASSESSMENT",
            "action": f"Supported by resume evidence. Complete the {req.name} assessment to turn it into verified proof."
        }
    if _is_partial(req, st):
        return {
            "status": "PARTIAL",
            "action_type": "ADD_PROJECT",
            "action": f"{req.name} is mentioned but the evidence is thin. Add a project or measurable result, then take the assessment."
        }
    return {
        "status": "INSUFFICIENT",
        "action_type": "TAKE_ASSESSMENT",
        "action": f"Only a weak signal for {req.name}. Take the assessment and add a concrete example."
    }


def classify(req: JobRequirementSkill, st: Optional[CapabilityStateSchema], related: List[str]) -> Dict[str, str]:
    if st is None:
        return _classify_none(req, related)
    return _classify_present(req, st)


class _Ctx:
    """Everything needed to evaluate one candidate against one job (built once per report)."""
    def __init__(self, cand, job, reqs, gm, gap_engine, pool, target_states, others, base_fit):
        self.cand, self.job, self.reqs, self.gm, self.gap_engine = cand, job, reqs, gm, gap_engine
        self.pool, self.target_states, self.others, self.base_fit = pool, target_states, others, base_fit
        self.state_map = {s.skill_name.lower(): s for s in target_states}
        self.base_rank = self.rank_of(base_fit)

    def rank_of(self, score: float) -> int:
        return 1 + sum(1 for v in self.others.values() if v > score)

    def fit(self, states) -> float:
        return _fit(self.gap_engine, self.cand.id, self.cand.name, self.reqs, states)


def _build_context(candidate_id: str, job_id: str, db: Session) -> Optional[_Ctx]:
    cand = db.query(CandidateDB).filter(CandidateDB.id == candidate_id).first()
    job = db.query(JobDB).filter(JobDB.id == job_id).first()
    if not cand or not job:
        return None
    reqs = [JobRequirementSkill(**r) for r in (job.canonical_requirements or [])]
    gm = SkillGraphManager(db)
    gap_engine = GapEngine(gm)
    mgr = CandidateCapabilityStateManager(db)
    pool = {c.id: (c.name, mgr.get_all_candidate_states(c.id)) for c in db.query(CandidateDB).all()}
    target_states = pool.get(candidate_id, (cand.name, []))[1]
    others = {cid: _fit(gap_engine, cid, nm, reqs, sts) for cid, (nm, sts) in pool.items() if cid != candidate_id}
    return _Ctx(cand, job, reqs, gm, gap_engine, pool, target_states, others, _fit(gap_engine, candidate_id, cand.name, reqs, target_states))


def _evidence_by_skill(db: Session, candidate_id: str) -> Dict[str, List[Any]]:
    out: Dict[str, List[Any]] = {}
    for e in db.query(EvidenceDB).filter(EvidenceDB.candidate_id == candidate_id).all():
        out.setdefault(e.skill_name.lower(), []).append(e)
    return out


def _evidence_list(items) -> List[Dict[str, Any]]:
    rows = [{"source_type": e.source_type, "text": e.source_text, "confidence": round(e.confidence, 2),
             "verification_status": e.verification_status} for e in items]
    rows.sort(key=lambda x: (x["source_type"] != "LEARNING_ASSESSMENT", -x["confidence"]))
    return rows


def _related_skills(ctx: _Ctx, req, st) -> List[str]:
    if st is not None:
        return []
    have = {s.skill_name.lower() for s in ctx.target_states}
    return [n for n in ctx.gm.get_related_skills(req.name) if n.lower() in have]


def _impact_of(ctx: _Ctx, req, st) -> Dict[str, Any]:
    sim_states = [s for s in ctx.target_states if s.skill_name.lower() != req.name.lower()] + [_resolved_state(ctx.cand.id, req, st)]
    sim_fit = ctx.fit(sim_states)
    return {"fit_before": round(ctx.base_fit, 1), "fit_after": round(sim_fit, 1), "fit_delta": round(sim_fit - ctx.base_fit, 1),
            "rank_before": ctx.base_rank, "rank_after": ctx.rank_of(sim_fit), "pool_size": len(ctx.pool)}


def _requirement_row(ctx: _Ctx, req, ev_by_skill) -> Dict[str, Any]:
    st = ctx.state_map.get(req.name.lower())
    related = _related_skills(ctx, req, st)
    c = classify(req, st, related)
    return {
        "skill": req.name, "category": req.category, "importance": req.importance, "required": req.is_required,
        "min_proficiency": req.minimum_proficiency, "status": c["status"], "proficiency": round(st.proficiency, 2) if st else 0.0,
        "possession": round(st.possession_probability, 2) if st else 0.0, "uncertainty": round(st.uncertainty, 2) if st else 1.0,
        "verification": st.verification_status if st else "NONE", "evidence": _evidence_list(ev_by_skill.get(req.name.lower(), []))[:3],
        "related_skills": related, "prerequisites": ctx.gm.get_prerequisites(req.name)[:3], "resources": resources_for(req.name)[:3],
        "action_type": c["action_type"], "recommended_action": c["action"],
        "impact": _impact_of(ctx, req, st) if c["status"] != "VERIFIED" else None}


def _collect_resolved_states(ctx: _Ctx, unresolved: list, req_map: dict):
    names = {r["skill"].lower() for r in unresolved}
    states = [s for s in ctx.target_states if s.skill_name.lower() not in names]
    for r in unresolved:
        rq = req_map.get(r["skill"])
        if rq:
            states.append(_resolved_state(ctx.cand.id, rq, ctx.state_map.get(rq.name.lower())))
    return states


def _fit_if_all_resolved(ctx: _Ctx, rows: List[Dict[str, Any]]) -> float:
    req_map = {q.name: q for q in ctx.reqs}
    unresolved = [r for r in rows if r["status"] != "VERIFIED"]
    states = _collect_resolved_states(ctx, unresolved, req_map)
    return ctx.fit(states)


def _best_next_step(rows: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    best = max((r for r in rows if r["impact"]), key=lambda r: r["impact"]["fit_delta"], default=None)
    return {"skill": best["skill"], "fit_delta": best["impact"]["fit_delta"], "action": best["recommended_action"]} if best else None


def build_report(candidate_id: str, job_id: str, db: Session, include_pool_names: bool = False) -> Dict[str, Any]:
    ctx = _build_context(candidate_id, job_id, db)
    if ctx is None:
        return {}
    ev_by_skill = _evidence_by_skill(db, candidate_id)
    rows = [_requirement_row(ctx, req, ev_by_skill) for req in ctx.reqs]
    rows.sort(key=lambda r: (STATUS_ORDER[r["status"]], -r["importance"]))
    full_fit = _fit_if_all_resolved(ctx, rows)
    n = len(ctx.pool)
    return {
        "candidate_id": candidate_id, "candidate_name": ctx.cand.name,
        "job": {"id": ctx.job.id, "title": ctx.job.title, "location": ctx.job.location, "experience_years": ctx.job.experience_years},
        "fit_score": round(ctx.base_fit, 1), "rank": ctx.base_rank, "pool_size": n,
        "percentile": round(100.0 * (n - ctx.base_rank) / max(1, n - 1), 0) if n > 1 else 100.0,
        "counts": {k: sum(1 for r in rows if r["status"] == k) for k in STATUS_ORDER}, "requirements": rows,
        "best_next_step": _best_next_step(rows),
        "if_all_resolved": {"fit_after": round(full_fit, 1), "rank_after": ctx.rank_of(full_fit)},
        "disclaimer": "Impact figures are simulated estimates within the current candidate pool. They are not a prediction of any hiring decision."}


def _matrix_cell(r: JobRequirementSkill, st: Optional[CapabilityStateSchema], have: set, gm: SkillGraphManager) -> Dict[str, Any]:
    related = [n for n in gm.get_related_skills(r.name) if n.lower() in have] if st is None else []
    return {
        "skill": r.name,
        "status": classify(r, st, related)["status"],
        "proficiency": round(st.proficiency, 2) if st else 0.0
    }


def _matrix_candidate_row(
    c: CandidateDB,
    reqs: List[JobRequirementSkill],
    gm: SkillGraphManager,
    gap_engine: GapEngine,
    mgr: CandidateCapabilityStateManager
) -> Dict[str, Any]:
    states = mgr.get_all_candidate_states(c.id)
    smap = {s.skill_name.lower(): s for s in states}
    have = set(smap)
    cells = [_matrix_cell(r, smap.get(r.name.lower()), have, gm) for r in reqs]
    counts = {k: sum(1 for x in cells if x["status"] == k) for k in STATUS_ORDER}
    return {
        "candidate_id": c.id,
        "name": c.name,
        "headline": c.headline,
        "years": (c.canonical_data or {}).get("total_experience_years", 0),
        "fit_score": round(_fit(gap_engine, c.id, c.name, reqs, states), 1),
        "cells": cells,
        "counts": counts
    }


def _fetch_matrix_dependencies(job_id: str, db: Session):
    job = db.query(JobDB).filter(JobDB.id == job_id).first()
    if not job:
        return None
    reqs = [JobRequirementSkill(**r) for r in (job.canonical_requirements or [])]
    gm = SkillGraphManager(db)
    gap_engine = GapEngine(gm)
    mgr = CandidateCapabilityStateManager(db)
    candidates = [c for c in db.query(CandidateDB).all() if c.is_discoverable is not False]
    return job, reqs, gm, gap_engine, mgr, candidates


def build_matrix(job_id: str, db: Session) -> Dict[str, Any]:
    """Ranked candidate pool for one job with a per-requirement evidence status for every candidate (one pass, no simulation)."""
    deps = _fetch_matrix_dependencies(job_id, db)
    if not deps:
        return {}
    job, reqs, gm, gap_engine, mgr, candidates = deps
    rows = [_matrix_candidate_row(c, reqs, gm, gap_engine, mgr) for c in candidates]
    rows.sort(key=lambda r: (-r["fit_score"], r["name"] or ""))
    for i, r in enumerate(rows, start=1):
        r["rank"] = i
    return {
        "job": {"id": job.id, "title": job.title, "location": job.location},
        "requirements": [{"skill": r.name, "required": r.is_required, "importance": r.importance} for r in reqs],
        "candidates": rows
    }
