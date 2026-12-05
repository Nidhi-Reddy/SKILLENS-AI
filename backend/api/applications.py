import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.database.session import get_db
from backend.database.models import ApplicationDB, JobDB, CandidateDB, UserDB
from datetime import datetime, timezone
from backend.auth.security import get_current_user, require_role, verify_company_access, RECRUITER_ROLES
from backend.algorithms.ranking.impact_report import build_report

router = APIRouter(prefix="/applications", tags=["Candidate Applications"])

class ApplicationStatusUpdate(BaseModel):
    status: str  # SAVED, APPLIED, SHORTLISTED, INTERVIEW, REJECTED, OFFER
    recruiter_notes: Optional[str] = None

@router.post("/apply/{job_id}")
def apply_to_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_role(["CANDIDATE"]))
):
    cand = db.query(CandidateDB).filter(CandidateDB.user_id == current_user.id).first()
    if not cand:
        raise HTTPException(status_code=404, detail="Candidate profile not found")

    job = db.query(JobDB).filter(JobDB.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    existing = db.query(ApplicationDB).filter(
        ApplicationDB.candidate_id == cand.id,
        ApplicationDB.job_id == job_id
    ).first()

    if existing:
        return {"status": "SUCCESS", "message": "Already applied", "application": existing}

    app_id = f"app_{uuid.uuid4().hex[:8]}"
    db_app = ApplicationDB(
        id=app_id,
        candidate_id=cand.id,
        job_id=job_id,
        company_id=job.company_id or "comp_techcorp",
        status="APPLIED"
    )
    db.add(db_app)
    db.commit()

    return {"status": "SUCCESS", "application_id": app_id}

def _format_open_requirements(gaps):
    return [{"skill": g["skill"], "status": g["status"], "action": g["recommended_action"]} for g in gaps[:5]]


def _extract_open_gaps(rep: dict):
    return [r for r in rep.get("requirements", []) if r["status"] in ("MISSING", "INSUFFICIENT", "PARTIAL")]


def _resolve_job_metadata(job: Optional[JobDB]):
    if not job:
        return "Position", "Company", None
    comp_name = job.company.name if job.company else "Company"
    return job.title, comp_name, job.location


def _build_application_card(a, cand_id: str, db: Session):
    job = db.query(JobDB).filter(JobDB.id == a.job_id).first()
    rep = build_report(cand_id, a.job_id, db) if job else {}
    gaps = _extract_open_gaps(rep)
    job_title, company_name, location = _resolve_job_metadata(job)
    return {
        "id": a.id,
        "job_id": a.job_id,
        "job_title": job_title,
        "company_name": company_name,
        "location": location,
        "status": a.status,
        "applied_at": a.created_at.isoformat(),
        "updated_at": (a.updated_at or a.created_at).isoformat(),
        "fit_score": rep.get("fit_score"),
        "rank": rep.get("rank"), "pool_size": rep.get("pool_size"),
        "open_requirements": _format_open_requirements(gaps),
    }


def _build_job_application_card(a, job_id: str, db: Session):
    cand = db.query(CandidateDB).filter(CandidateDB.id == a.candidate_id).first()
    rep = build_report(a.candidate_id, job_id, db)
    return {
        "id": a.id,
        "candidate_id": a.candidate_id,
        "candidate_name": cand.name if cand else "Candidate",
        "email": cand.email if cand else "",
        "headline": cand.headline if cand else None,
        "status": a.status,
        "recruiter_notes": a.recruiter_notes,
        "applied_at": a.created_at.isoformat(),
        "fit_score": rep.get("fit_score"),
        "counts": rep.get("counts"),
    }


@router.get("/my-applications")
def get_my_applications(
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_role(["CANDIDATE"]))
):
    cand = db.query(CandidateDB).filter(CandidateDB.user_id == current_user.id).first()
    if not cand:
        return []
    apps = db.query(ApplicationDB).filter(ApplicationDB.candidate_id == cand.id).order_by(ApplicationDB.created_at.desc()).all()
    return [_build_application_card(a, cand.id, db) for a in apps]


@router.get("/job/{job_id}")
def get_job_applications(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_role(RECRUITER_ROLES))
):
    job = db.query(JobDB).filter(JobDB.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if current_user.company_id and job.company_id:
        verify_company_access(current_user, job.company_id)

    apps = db.query(ApplicationDB).filter(ApplicationDB.job_id == job_id).all()
    res = [_build_job_application_card(a, job_id, db) for a in apps]
    res.sort(key=lambda r: -(r["fit_score"] or 0))
    return res

@router.put("/{app_id}/status")
def update_application_status(
    app_id: str,
    update: ApplicationStatusUpdate,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_role(RECRUITER_ROLES))
):
    app_obj = db.query(ApplicationDB).filter(ApplicationDB.id == app_id).first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Application not found")

    if current_user.company_id and app_obj.company_id:
        verify_company_access(current_user, app_obj.company_id)

    app_obj.status = update.status
    app_obj.updated_at = datetime.now(timezone.utc)
    if update.recruiter_notes is not None:
        app_obj.recruiter_notes = update.recruiter_notes
    db.commit()

    return {"status": "SUCCESS", "application_id": app_id, "new_status": update.status}
