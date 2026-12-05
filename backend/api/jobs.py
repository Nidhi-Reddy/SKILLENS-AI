import uuid
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.database.session import get_db
from backend.database.models import JobDB, CandidateDB, CompanyDB, UserDB
from backend.models.schemas import CanonicalJob, JobRequirementSkill, CandidateRanking
from backend.algorithms.skill_graph.graph_manager import SkillGraphManager
from backend.algorithms.candidate_state.capability_state import CandidateCapabilityStateManager
from backend.algorithms.gap_engine.gap_calculator import GapEngine
from backend.algorithms.ranking.candidate_ranker import CandidateRanker
from backend.algorithms.recommendation.two_sided import TwoSidedRecommendationEngine
from backend.auth.security import get_current_user, require_role, verify_company_access, RECRUITER_ROLES
from backend.database.models import RecruiterProfileDB
from ml.extraction.entity_extractor import EntityExtractor
from ml.extraction.skill_taxonomy import category_for

router = APIRouter(prefix="/jobs", tags=["Jobs"])

class CustomJobCreate(BaseModel):
    title: str
    department: Optional[str] = "Engineering"
    location: Optional[str] = "Remote"
    employment_type: Optional[str] = "Full-time"
    raw_description: str
    required_skills: List[JobRequirementSkill] = []
    preferred_skills: List[JobRequirementSkill] = []
    experience_years: float = 2.0
    salary_range: Optional[str] = "Not disclosed"

class AnalyzeRequest(BaseModel):
    description: str


@router.post("/analyze")
def analyze_job_description(req: AnalyzeRequest, current_user: UserDB = Depends(require_role(RECRUITER_ROLES))):
    """Turn a pasted job description into structured requirements the recruiter can edit before publishing."""
    if len(req.description.strip()) < 40:
        raise HTTPException(status_code=400, detail="Paste a longer job description (at least a few lines).")
    res = EntityExtractor.analyze_job_description(req.description)
    reqs = []
    for i, (name, info) in enumerate(res["required"].items()):
        reqs.append({"name": name, "category": info["category"], "importance": round(max(0.6, 1.0 - 0.04 * i), 2), "minimum_proficiency": 0.6, "is_required": True, "evidence_line": info["line"]})
    for name, info in res["preferred"].items():
        reqs.append({"name": name, "category": info["category"], "importance": 0.5, "minimum_proficiency": 0.45, "is_required": False, "evidence_line": info["line"]})
    return {"title_guess": res["title_guess"], "experience_years": res["experience_years"], "requirements": reqs}


@router.get("/mine")
def my_jobs(db: Session = Depends(get_db), current_user: UserDB = Depends(require_role(RECRUITER_ROLES))):
    q = db.query(JobDB)
    if current_user.role != "PLATFORM_ADMIN":
        q = q.filter(JobDB.company_id == current_user.company_id)
    out = []
    for j in q.order_by(JobDB.created_at.desc()).all():
        from backend.database.models import ApplicationDB
        out.append({"id": j.id, "title": j.title, "department": j.department, "location": j.location, "employment_type": j.employment_type, "status": j.status,
                    "salary_range": j.salary_range, "raw_description": j.raw_description, "required_skills": j.canonical_requirements or [],
                    "experience_years": j.experience_years, "applicants": db.query(ApplicationDB).filter(ApplicationDB.job_id == j.id).count()})
    return out


class JobStatus(BaseModel):
    status: str


@router.put("/{job_id}/status")
def set_job_status(job_id: str, body: JobStatus, db: Session = Depends(get_db), current_user: UserDB = Depends(require_role(RECRUITER_ROLES))):
    job = db.query(JobDB).filter(JobDB.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    verify_company_access(current_user, job.company_id)
    if body.status not in ("ACTIVE", "ARCHIVED", "DRAFT"):
        raise HTTPException(status_code=400, detail="Invalid status")
    job.status = body.status
    db.commit()
    return {"status": "SUCCESS", "job_id": job_id, "new_status": body.status}


@router.get("")
def list_jobs(
    company_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    query = db.query(JobDB).filter(JobDB.status == "ACTIVE")
    if company_id:
        query = query.filter(JobDB.company_id == company_id)
    jobs = query.all()
    res = []
    for j in jobs:
        reqs = j.canonical_requirements or []
        comp = db.query(CompanyDB).filter(CompanyDB.id == j.company_id).first()
        res.append({
            "id": j.id,
            "title": j.title,
            "department": j.department,
            "company": comp.name if comp else (j.company_id or "TechCorp"),
            "company_id": j.company_id,
            "location": j.location,
            "employment_type": j.employment_type,
            "salary_range": j.salary_range,
            "description": j.raw_description,
            "required_skills_count": len(reqs),
            "skills": [r.get("name") for r in reqs]
        })
    return res

@router.get("/{job_id}")
def get_job(job_id: str, db: Session = Depends(get_db), current_user: UserDB = Depends(get_current_user)):
    job = db.query(JobDB).filter(JobDB.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    comp = db.query(CompanyDB).filter(CompanyDB.id == job.company_id).first()
    return {
        "id": job.id,
        "title": job.title,
        "department": job.department,
        "company": comp.name if comp else "Company",
        "company_id": job.company_id,
        "location": job.location,
        "employment_type": job.employment_type,
        "salary_range": job.salary_range,
        "raw_description": job.raw_description,
        "required_skills": job.canonical_requirements
    }

@router.post("")
def create_custom_job(
    job_data: CustomJobCreate,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_role(["RECRUITER", "COMPANY_ADMIN", "PLATFORM_ADMIN"]))
):
    job_id = f"job_{uuid.uuid4().hex[:8]}"
    company_id = current_user.company_id or "comp_techcorp"
    rp = db.query(RecruiterProfileDB).filter(RecruiterProfileDB.user_id == current_user.id).first()
    if not job_data.title.strip() or not job_data.required_skills:
        raise HTTPException(status_code=400, detail="A job needs a title and at least one required skill.")

    db_job = JobDB(
        id=job_id,
        company_id=company_id,
        created_by_recruiter_id=(rp.id if rp else None),
        title=job_data.title,
        department=job_data.department,
        location=job_data.location,
        employment_type=job_data.employment_type,
        raw_description=job_data.raw_description,
        canonical_requirements=[r.model_dump() for r in job_data.required_skills],
        experience_years=job_data.experience_years,
        salary_range=job_data.salary_range,
        status="ACTIVE"
    )
    db.add(db_job)
    db.commit()
    return {"status": "SUCCESS", "job_id": job_id, "title": job_data.title}

@router.get("/{job_id}/candidates")
def get_ranked_candidates_for_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_role(["RECRUITER", "COMPANY_ADMIN", "PLATFORM_ADMIN"]))
):
    job = db.query(JobDB).filter(JobDB.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if current_user.company_id and job.company_id:
        verify_company_access(current_user, job.company_id)

    recs = TwoSidedRecommendationEngine.recommend_candidates_for_job(job_id, db)
    return recs
