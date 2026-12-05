import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.database.session import get_db
from backend.database.models import TrackerEntryDB, CandidateDB, ApplicationDB, JobDB, UserDB
from backend.auth.security import require_role

router = APIRouter(prefix="/tracker", tags=["Job Tracker"])
STATUSES = ["SAVED", "APPLIED", "INTERVIEW", "OFFER", "REJECTED"]


class TrackerIn(BaseModel):
    company: str
    role: str
    url: Optional[str] = None
    status: str = "SAVED"
    notes: Optional[str] = None
    location: Optional[str] = None
    applied_on: Optional[str] = None


class TrackerPatch(BaseModel):
    company: Optional[str] = None
    role: Optional[str] = None
    url: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None
    location: Optional[str] = None
    applied_on: Optional[str] = None


def _cand(user: UserDB, db: Session) -> CandidateDB:
    cand = db.query(CandidateDB).filter(CandidateDB.user_id == user.id).first()
    if not cand:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    return cand


def _row(e: TrackerEntryDB) -> dict:
    return {"id": e.id, "source": "EXTERNAL", "company": e.company, "role": e.role, "url": e.url, "status": e.status, "notes": e.notes,
            "location": e.location, "applied_on": e.applied_on, "updated_at": (e.updated_at or e.created_at).isoformat()}


_STATUS_MAP = {"APPLIED": "APPLIED", "SHORTLISTED": "APPLIED", "INTERVIEW": "INTERVIEW", "OFFER": "OFFER", "REJECTED": "REJECTED", "SAVED": "SAVED"}


def _platform_app_row(a: ApplicationDB, db: Session) -> dict:
    job = db.query(JobDB).filter(JobDB.id == a.job_id).first()
    comp_name = job.company.name if (job and job.company) else "Company"
    return {
        "id": a.id, "source": "PLATFORM", "company": comp_name, "role": job.title if job else "Position",
        "url": None, "status": _STATUS_MAP.get(a.status, "APPLIED"), "platform_status": a.status, "notes": None,
        "location": job.location if job else None, "applied_on": a.created_at.date().isoformat(),
        "job_id": a.job_id, "updated_at": (a.updated_at or a.created_at).isoformat()
    }


@router.get("")
def list_entries(db: Session = Depends(get_db), user: UserDB = Depends(require_role(["CANDIDATE"]))):
    cand = _cand(user, db)
    rows = [_row(e) for e in db.query(TrackerEntryDB).filter(TrackerEntryDB.candidate_id == cand.id).all()]
    apps = db.query(ApplicationDB).filter(ApplicationDB.candidate_id == cand.id).all()
    rows.extend(_platform_app_row(a, db) for a in apps)
    return rows


@router.post("")
def create_entry(body: TrackerIn, db: Session = Depends(get_db), user: UserDB = Depends(require_role(["CANDIDATE"]))):
    if body.status not in STATUSES:
        raise HTTPException(status_code=400, detail="Invalid status")
    if not body.company.strip() or not body.role.strip():
        raise HTTPException(status_code=400, detail="Company and role are required.")
    cand = _cand(user, db)
    e = TrackerEntryDB(id=f"trk_{uuid.uuid4().hex[:8]}", candidate_id=cand.id, company=body.company.strip(), role=body.role.strip(), url=body.url, status=body.status,
                       notes=body.notes, location=body.location, applied_on=body.applied_on)
    db.add(e)
    db.commit()
    return _row(e)


@router.put("/{entry_id}")
def update_entry(entry_id: str, body: TrackerPatch, db: Session = Depends(get_db), user: UserDB = Depends(require_role(["CANDIDATE"]))):
    cand = _cand(user, db)
    e = db.query(TrackerEntryDB).filter(TrackerEntryDB.id == entry_id, TrackerEntryDB.candidate_id == cand.id).first()
    if not e:
        raise HTTPException(status_code=404, detail="Entry not found")
    data = body.model_dump(exclude_unset=True)
    if "status" in data and data["status"] not in STATUSES:
        raise HTTPException(status_code=400, detail="Invalid status")
    for k, v in data.items():
        setattr(e, k, v)
    e.updated_at = datetime.now(timezone.utc)
    db.commit()
    return _row(e)


@router.delete("/{entry_id}")
def delete_entry(entry_id: str, db: Session = Depends(get_db), user: UserDB = Depends(require_role(["CANDIDATE"]))):
    cand = _cand(user, db)
    n = db.query(TrackerEntryDB).filter(TrackerEntryDB.id == entry_id, TrackerEntryDB.candidate_id == cand.id).delete()
    db.commit()
    if not n:
        raise HTTPException(status_code=404, detail="Entry not found")
    return {"status": "SUCCESS"}
