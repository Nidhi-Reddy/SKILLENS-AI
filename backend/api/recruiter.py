from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.database.session import get_db
from backend.database.models import CandidateDB, CandidateStateDB, JobDB, ApplicationDB, UserDB
from backend.auth.security import require_role, RECRUITER_ROLES
from backend.algorithms.recommendation.two_sided import TwoSidedRecommendationEngine
from backend.algorithms.ranking.impact_report import build_report, build_matrix
from backend.algorithms import talent_filter

router = APIRouter(prefix="/recruiter", tags=["Recruiter Workspace"])


def _pool(db: Session, user: UserDB) -> List[CandidateDB]:
    applicants = set()
    if user.company_id:
        applicants = {a.candidate_id for a in db.query(ApplicationDB).filter(ApplicationDB.company_id == user.company_id).all()}
    return [c for c in db.query(CandidateDB).all() if c.is_discoverable is not False or c.id in applicants]


def _build_recent_applications(apps: List[ApplicationDB], jobs: List[JobDB], db: Session) -> List[Dict[str, Any]]:
    job_map = {j.id: j.title for j in jobs}
    recent = []
    top_apps = sorted(apps, key=lambda a: a.created_at, reverse=True)[:6]
    cand_ids = {a.candidate_id for a in top_apps}
    cand_map = {c.id: c.name for c in db.query(CandidateDB).filter(CandidateDB.id.in_(cand_ids)).all()}
    for a in top_apps:
        recent.append({
            "application_id": a.id, "candidate_id": a.candidate_id, "candidate_name": cand_map.get(a.candidate_id, "Candidate"),
            "job_id": a.job_id, "job_title": job_map.get(a.job_id, ""), "status": a.status, "applied_at": a.created_at.isoformat()
        })
    return recent


def _build_job_summaries(jobs: List[JobDB], apps: List[ApplicationDB]) -> List[Dict[str, Any]]:
    app_counts: Dict[str, int] = {}
    for a in apps:
        app_counts[a.job_id] = app_counts.get(a.job_id, 0) + 1
    return [{
        "id": j.id, "title": j.title, "location": j.location, "status": j.status,
        "applicants": app_counts.get(j.id, 0)
    } for j in jobs]


def _count_by_status(apps: List[ApplicationDB]) -> Dict[str, int]:
    by_status: Dict[str, int] = {}
    for a in apps:
        by_status[a.status] = by_status.get(a.status, 0) + 1
    return by_status


def _count_verified_candidates(db: Session) -> int:
    states = db.query(CandidateStateDB).all()
    return len({s.candidate_id for s in states if s.verification_status == "VERIFIED"})


@router.get("/overview")
def overview(db: Session = Depends(get_db), user: UserDB = Depends(require_role(RECRUITER_ROLES))):
    jobs = db.query(JobDB).filter(JobDB.company_id == user.company_id).all() if user.company_id else []
    job_ids = [j.id for j in jobs]
    apps = db.query(ApplicationDB).filter(ApplicationDB.job_id.in_(job_ids)).all() if job_ids else []
    recent = _build_recent_applications(apps, jobs, db)
    job_summaries = _build_job_summaries(jobs, apps)
    return {
        "pool_size": len(_pool(db, user)),
        "candidates_with_verified_skills": _count_verified_candidates(db),
        "active_jobs": sum(1 for j in jobs if j.status == "ACTIVE"),
        "applications": len(apps),
        "by_status": _count_by_status(apps),
        "recent_applications": recent,
        "jobs": job_summaries
    }


@router.get("/candidates")
def search_candidates(
    q: Optional[str] = None,
    skills: Optional[str] = Query(None, description="Comma separated skill names"),
    match: str = "all",
    min_years: Optional[float] = None,
    verified_only: bool = False,
    job_id: Optional[str] = None,
    sort: str = "relevance",
    limit: int = 30,
    offset: int = 0,
    db: Session = Depends(get_db),
    user: UserDB = Depends(require_role(RECRUITER_ROLES)),
):
    wanted = talent_filter.parse_skill_filter(skills)
    st_by: dict = {}
    for s in db.query(CandidateStateDB).all():
        st_by.setdefault(s.candidate_id, []).append(s)
    fit_map = {}
    if job_id:
        fit_map = {r["candidate_id"]: r for r in TwoSidedRecommendationEngine.recommend_candidates_for_job(job_id, db)}
    rows = talent_filter.filter_and_rank(_pool(db, user), st_by, fit_map, q=q, wanted=wanted, match=match, min_years=min_years,
                                         verified_only=verified_only, sort=sort)
    return {"total": len(rows), "items": rows[offset:offset + limit]}


@router.get("/facets")
def facets(db: Session = Depends(get_db), user: UserDB = Depends(require_role(RECRUITER_ROLES))):
    ids = {c.id for c in _pool(db, user)}
    counts: dict = {}
    for s in db.query(CandidateStateDB).all():
        if s.candidate_id in ids:
            counts[s.skill_name] = counts.get(s.skill_name, 0) + 1
    top = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:40]
    return {"skills": [{"name": k, "count": v} for k, v in top], "pool_size": len(ids)}


class CompareRequest(BaseModel):
    job_id: str
    candidate_ids: List[str]


def _build_compare_matrix(reports: List[Dict[str, Any]], skills: List[str]) -> Dict[str, Dict[str, Any]]:
    matrix = {}
    for rep in reports:
        by = {r["skill"]: r for r in rep["requirements"]}
        matrix[rep["candidate_id"]] = {
            s: {"status": by[s]["status"], "proficiency": by[s]["proficiency"], "uncertainty": by[s]["uncertainty"]}
            for s in skills if s in by
        }
    return matrix


@router.post("/compare")
def compare(req: CompareRequest, db: Session = Depends(get_db), user: UserDB = Depends(require_role(RECRUITER_ROLES))):
    if not (2 <= len(req.candidate_ids) <= 4):
        raise HTTPException(status_code=400, detail="Select between 2 and 4 candidates to compare.")
    raw_reports = [build_report(cid, req.job_id, db) for cid in req.candidate_ids]
    reports = [r for r in raw_reports if r]
    if not reports:
        raise HTTPException(status_code=404, detail="Job or candidates not found")
    skills = [r["skill"] for r in reports[0]["requirements"]]
    matrix = _build_compare_matrix(reports, skills)
    candidates = [
        {"id": r["candidate_id"], "name": r["candidate_name"], "fit_score": r["fit_score"], "rank": r["rank"], "pool_size": r["pool_size"], "counts": r["counts"]}
        for r in reports
    ]
    return {"job": reports[0]["job"], "skills": skills, "candidates": candidates, "matrix": matrix}


@router.get("/matching/{job_id}")
def matching(job_id: str, db: Session = Depends(get_db), user: UserDB = Depends(require_role(RECRUITER_ROLES))):
    res = build_matrix(job_id, db)
    if not res:
        raise HTTPException(status_code=404, detail="Job not found")
    return res
