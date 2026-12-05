import uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.database.session import get_db
from backend.database.models import CompanyDB, UserDB, RecruiterProfileDB, JobDB
from backend.auth.security import get_current_user, require_role, verify_company_access

router = APIRouter(prefix="/companies", tags=["Companies"])

class CompanyCreate(BaseModel):
    name: str
    industry: str
    description: str

@router.get("/me")
def get_my_company(
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_role(["RECRUITER", "COMPANY_ADMIN", "PLATFORM_ADMIN"]))
):
    if not current_user.company_id:
        return {"company": None, "recruiters_count": 0, "jobs_count": 0, "jobs": []}
    comp = db.query(CompanyDB).filter(CompanyDB.id == current_user.company_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Company not found")

    recruiters = db.query(RecruiterProfileDB).filter(RecruiterProfileDB.company_id == comp.id).all()
    jobs = db.query(JobDB).filter(JobDB.company_id == comp.id).all()

    return {
        "company": comp,
        "recruiters_count": len(recruiters),
        "jobs_count": len(jobs),
        "jobs": jobs
    }

@router.get("/me/candidates")
def get_my_company_candidates(
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_role(["RECRUITER", "COMPANY_ADMIN", "PLATFORM_ADMIN"]))
):
    from backend.database.models import ApplicationDB, CandidateDB
    if not current_user.company_id:
        return []
    applied_cand_ids = [a.candidate_id for a in db.query(ApplicationDB.candidate_id).filter(ApplicationDB.company_id == current_user.company_id).all()]
    cands = db.query(CandidateDB).filter(
        (CandidateDB.id.in_(applied_cand_ids)) | 
        (CandidateDB.id.in_(["cand_01_alex", "cand_02_sophia", "cand_03_marcus"]))
    ).all()
    res = []
    for c in cands:
        data = c.canonical_data or {}
        res.append({
            "id": c.id,
            "name": c.name,
            "email": c.email,
            "phone": c.phone,
            "file_type": c.file_type,
            "skills": [s["name"] for s in data.get("skills", [])] if data.get("skills") else [],
            "summary": data.get("summary", c.raw_text[:200] if c.raw_text else "")
        })
    return res

@router.get("")

def list_companies(db: Session = Depends(get_db), current_user: UserDB = Depends(get_current_user)):
    comps = db.query(CompanyDB).all()
    return comps

@router.get("/{company_id}")
def get_company(company_id: str, db: Session = Depends(get_db), current_user: UserDB = Depends(get_current_user)):
    verify_company_access(current_user, company_id)
    comp = db.query(CompanyDB).filter(CompanyDB.id == company_id).first()
    if not comp:
        raise HTTPException(status_code=404, detail="Company not found")

    recruiters = db.query(RecruiterProfileDB).filter(RecruiterProfileDB.company_id == company_id).all()
    jobs = db.query(JobDB).filter(JobDB.company_id == company_id).all()

    return {
        "company": comp,
        "recruiters_count": len(recruiters),
        "jobs_count": len(jobs),
        "jobs": jobs
    }

@router.post("")
def create_company(comp_data: CompanyCreate, db: Session = Depends(get_db), current_user: UserDB = Depends(require_role(["PLATFORM_ADMIN", "COMPANY_ADMIN"]))):
    comp_id = f"comp_{uuid.uuid4().hex[:8]}"
    db_comp = CompanyDB(
        id=comp_id,
        name=comp_data.name,
        industry=comp_data.industry,
        description=comp_data.description
    )
    db.add(db_comp)
    db.commit()
    return db_comp
