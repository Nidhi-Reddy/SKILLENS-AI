import os
import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.database.session import get_db
from backend.database.models import (CandidateDB, JobDB, EvidenceDB, UserDB, CandidateStateDB, CandidateStateHistoryDB, ApplicationDB, AcademyAttemptDB)
from backend.config import settings
from backend.document.parser import DocumentParser, ResumeParseError
from backend.document.canonical_builder import CanonicalBuilder
from backend.algorithms.skill_graph.graph_manager import SkillGraphManager
from backend.algorithms.candidate_state.capability_state import CandidateCapabilityStateManager
from backend.algorithms.gap_engine.gap_calculator import GapEngine
from backend.algorithms.gap_engine.missing_target import MissingTargetEngine
from backend.algorithms.ranking.candidate_ranker import CandidateRanker
from backend.algorithms.ranking.sensitivity import RankingSensitivityEngine
from backend.algorithms.ranking.impact_report import build_report
from backend.algorithms.recommendation.skill_void import SkillVoidEngine
from backend.algorithms.recommendation.learning_path import LearningPathEngine
from backend.algorithms.recommendation.two_sided import TwoSidedRecommendationEngine
from backend.models.schemas import JobRequirementSkill, EvidenceItem, CapabilityStateSchema
from backend.auth.security import get_current_user, require_role, verify_candidate_ownership, RECRUITER_ROLES
from ml.extraction.skill_taxonomy import category_for, canonical_name

router = APIRouter(prefix="/candidates", tags=["Candidates"])

ALLOWED_EXT = {".pdf", ".docx", ".png", ".jpg", ".jpeg", ".txt", ".bmp", ".tif", ".tiff", ".webp"}
RESUME_SOURCES = ["RESUME_TEXT", "PROJECT", "EXPERIENCE", "CERTIFICATION", "EDUCATION", "SELF_DECLARED"]


def _ev_item(e: EvidenceDB) -> EvidenceItem:
    return EvidenceItem(id=e.id, candidate_id=e.candidate_id, skill_name=e.skill_name, source_type=e.source_type, source_text=e.source_text,
                        page=e.page or 1, bounding_box=e.bounding_box_json, confidence=e.confidence, verification_status=e.verification_status,
                        timestamp=e.timestamp.isoformat() if e.timestamp else datetime.now(timezone.utc).isoformat())


def _format_skill_item(st, ev_by: dict) -> dict:
    items = sorted(ev_by.get(st.skill_name.lower(), []), key=lambda e: (e.source_type != "LEARNING_ASSESSMENT", -e.confidence))
    return {
        "name": st.skill_name, "category": category_for(st.skill_name), "proficiency": round(st.proficiency, 2),
        "confidence": round(st.possession_probability, 2), "uncertainty": round(st.uncertainty, 2),
        "verification_status": st.verification_status,
        "evidence": [{"id": e.id, "source_type": e.source_type, "text": e.source_text, "confidence": round(e.confidence, 2),
                      "verification_status": e.verification_status} for e in items]
    }


def profile_payload(cand: CandidateDB, db: Session) -> dict:
    """Full candidate profile with skills joined to their states and evidence."""
    states = {s.skill_name.lower(): s for s in db.query(CandidateStateDB).filter(CandidateStateDB.candidate_id == cand.id).all()}
    evs = db.query(EvidenceDB).filter(EvidenceDB.candidate_id == cand.id).all()
    ev_by: dict = {}
    for e in evs:
        ev_by.setdefault(e.skill_name.lower(), []).append(e)
    data = cand.canonical_data or {}
    skills = [_format_skill_item(st, ev_by) for st in states.values()]
    skills.sort(key=lambda x: (-x["confidence"], -x["proficiency"], x["name"]))
    attempts = db.query(AcademyAttemptDB).filter(AcademyAttemptDB.candidate_id == cand.id).count()
    return {
        "id": cand.id, "user_id": cand.user_id, "name": cand.name, "email": cand.email, "phone": cand.phone, "headline": cand.headline,
        "file_type": cand.file_type, "has_resume": bool(cand.raw_text), "is_discoverable": cand.is_discoverable is not False,
        "resume_uploaded_at": cand.resume_uploaded_at.isoformat() if cand.resume_uploaded_at else None,
        "summary": data.get("summary", ""), "education": data.get("education", []), "experience": data.get("experience", []),
        "projects": data.get("projects", []), "certifications": data.get("certifications", []), "links": data.get("links", {}),
        "total_experience_years": data.get("total_experience_years", 0), "parse_meta": data.get("parse_meta", {}),
        "skills": skills, "skill_names": [s["name"] for s in skills], "verified_count": sum(1 for s in skills if s["verification_status"] == "VERIFIED"),
        "assessments_taken": attempts}


def _own_candidate(user: UserDB, db: Session) -> CandidateDB:
    cand = db.query(CandidateDB).filter(CandidateDB.user_id == user.id).first()
    if not cand:
        cand = CandidateDB(id=f"cand_{uuid.uuid4().hex[:8]}", user_id=user.id, name=user.name, email=user.email)
        db.add(cand)
        db.commit()
    return cand


@router.get("/me")
def get_current_candidate(db: Session = Depends(get_db), current_user: UserDB = Depends(require_role(["CANDIDATE"]))):
    return profile_payload(_own_candidate(current_user, db), db)


class SettingsUpdate(BaseModel):
    is_discoverable: Optional[bool] = None
    headline: Optional[str] = None


@router.put("/me/settings")
def update_settings(body: SettingsUpdate, db: Session = Depends(get_db), current_user: UserDB = Depends(require_role(["CANDIDATE"]))):
    cand = _own_candidate(current_user, db)
    if body.is_discoverable is not None:
        cand.is_discoverable = body.is_discoverable
    if body.headline is not None:
        cand.headline = body.headline.strip()[:120]
    db.commit()
    return profile_payload(cand, db)


class SkillAdd(BaseModel):
    name: str
    level: str = "beginner"  # beginner | intermediate | advanced


@router.post("/me/skills")
def add_skill(body: SkillAdd, db: Session = Depends(get_db), current_user: UserDB = Depends(require_role(["CANDIDATE"]))):
    cand = _own_candidate(current_user, db)
    name = canonical_name(body.name.strip())
    if not name or len(name) > 60:
        raise HTTPException(status_code=400, detail="Enter a skill name (max 60 characters).")
    prof = {"beginner": 0.3, "intermediate": 0.5, "advanced": 0.7}.get(body.level, 0.3)
    exists = db.query(CandidateStateDB).filter(CandidateStateDB.candidate_id == cand.id, CandidateStateDB.skill_name == name).first()
    if exists:
        raise HTTPException(status_code=400, detail=f"{name} is already on your profile.")
    CandidateCapabilityStateManager(db).get_or_create_state(cand.id, name, initial_prob=0.35, initial_prof=prof, evidence_strength=0.15)
    db.add(EvidenceDB(id=f"ev_self_{uuid.uuid4().hex[:8]}", candidate_id=cand.id, skill_name=name, source_type="SELF_DECLARED",
                      source_text=f"Self-declared {body.level} level. Take an Academy assessment to verify it.", confidence=0.3, verification_status="UNVERIFIED"))
    db.commit()
    return profile_payload(cand, db)


@router.delete("/me/skills/{skill_name}")
def remove_skill(skill_name: str, db: Session = Depends(get_db), current_user: UserDB = Depends(require_role(["CANDIDATE"]))):
    cand = _own_candidate(current_user, db)
    db.query(CandidateStateDB).filter(CandidateStateDB.candidate_id == cand.id, CandidateStateDB.skill_name == skill_name).delete()
    db.query(EvidenceDB).filter(EvidenceDB.candidate_id == cand.id, EvidenceDB.skill_name == skill_name, EvidenceDB.source_type != "LEARNING_ASSESSMENT").delete()
    db.commit()
    return profile_payload(cand, db)


@router.get("")
def list_candidates(db: Session = Depends(get_db), current_user: UserDB = Depends(require_role(RECRUITER_ROLES))):
    return [{"id": c.id, "name": c.name, "email": c.email, "headline": c.headline, "skills": [s["name"] for s in (c.canonical_data or {}).get("skills", [])]}
            for c in db.query(CandidateDB).all() if c.is_discoverable is not False]


@router.get("/recommended-jobs")
def get_candidate_recommended_jobs(db: Session = Depends(get_db), current_user: UserDB = Depends(require_role(["CANDIDATE"]))):
    cand = db.query(CandidateDB).filter(CandidateDB.user_id == current_user.id).first()
    if not cand:
        return []
    recs = TwoSidedRecommendationEngine.recommend_jobs_for_candidate(cand.id, db)
    applied = {a.job_id for a in db.query(ApplicationDB).filter(ApplicationDB.candidate_id == cand.id).all()}
    for r in recs:
        r["applied"] = r["job_id"] in applied
    return recs


@router.get("/{candidate_id}/profile")
def get_candidate_profile(candidate_id: str, db: Session = Depends(get_db), current_user: UserDB = Depends(get_current_user)):
    verify_candidate_ownership(current_user, candidate_id, db)
    cand = db.query(CandidateDB).filter(CandidateDB.id == candidate_id).first()
    if not cand:
        raise HTTPException(status_code=404, detail="Candidate not found")
    if current_user.role in RECRUITER_ROLES and cand.is_discoverable is False:
        has_app = db.query(ApplicationDB).filter(ApplicationDB.candidate_id == cand.id, ApplicationDB.company_id == current_user.company_id).first()
        if not has_app:
            raise HTTPException(status_code=403, detail="This candidate has chosen not to be discoverable.")
    p = profile_payload(cand, db)
    if current_user.role in RECRUITER_ROLES:
        p["raw_text"] = cand.raw_text
    return p


@router.get("/{candidate_id}/resume-file")
def download_resume(candidate_id: str, db: Session = Depends(get_db), current_user: UserDB = Depends(get_current_user)):
    verify_candidate_ownership(current_user, candidate_id, db)
    cand = db.query(CandidateDB).filter(CandidateDB.id == candidate_id).first()
    if not cand or not cand.file_path or not os.path.exists(cand.file_path):
        raise HTTPException(status_code=404, detail="No resume file stored for this candidate.")
    return FileResponse(cand.file_path, filename=f"{cand.name.replace(' ', '_')}_resume{cand.file_type or ''}")


@router.get("/{candidate_id}")
def get_candidate(candidate_id: str, db: Session = Depends(get_db), current_user: UserDB = Depends(get_current_user)):
    verify_candidate_ownership(current_user, candidate_id, db)
    cand = db.query(CandidateDB).filter(CandidateDB.id == candidate_id).first()
    if not cand:
        raise HTTPException(status_code=404, detail="Candidate not found")
    evs = db.query(EvidenceDB).filter(EvidenceDB.candidate_id == candidate_id).all()
    return {"candidate": cand.canonical_data, "raw_text": cand.raw_text, "evidences": [_ev_item(e) for e in evs]}


def _validate_extension(file: UploadFile) -> str:
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(status_code=415, detail="Unsupported file type. Upload a PDF, DOCX, PNG, JPG or TXT resume.")
    return ext


def _validate_content(content: bytes) -> None:
    if len(content) > settings.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File is larger than {settings.MAX_UPLOAD_MB} MB.")
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")


def _save_and_parse(content: bytes, candidate_id: str, ext: str):
    save_path = os.path.join(settings.UPLOAD_DIR, f"{candidate_id}{ext}")
    with open(save_path, "wb") as f:
        f.write(content)
    try:
        raw_text, tokens, meta = DocumentParser.parse_document_ex(save_path)
    except ResumeParseError as e:
        os.remove(save_path)
        raise HTTPException(status_code=422, detail=str(e))
    return save_path, raw_text, tokens, meta


def _apply_profile_fields(cand: CandidateDB, canonical, save_path: str, ext: str, raw_text: str) -> None:
    cand.email = canonical.email or cand.email
    cand.phone = canonical.phone or cand.phone
    cand.file_path, cand.file_type, cand.raw_text = save_path, ext, raw_text
    cand.canonical_data = canonical.model_dump()
    cand.resume_uploaded_at = datetime.now(timezone.utc)
    cand.headline = (canonical.experience[0]["role"] if canonical.experience else cand.headline)
    if cand.is_discoverable is None:
        cand.is_discoverable = True


def _replace_resume_evidence(db: Session, cand: CandidateDB, canonical) -> None:
    """Replace resume-derived evidence and drop unverified skills that vanished; Academy / interview evidence is kept."""
    db.query(EvidenceDB).filter(EvidenceDB.candidate_id == cand.id, EvidenceDB.source_type.in_(RESUME_SOURCES)).delete(synchronize_session=False)
    new_names = {s.name for s in canonical.skills}
    kept = {e.skill_name for e in db.query(EvidenceDB).filter(EvidenceDB.candidate_id == cand.id).all()}
    for st in db.query(CandidateStateDB).filter(CandidateStateDB.candidate_id == cand.id).all():
        if st.skill_name not in new_names and st.skill_name not in kept and st.verification_status == "UNVERIFIED":
            db.delete(st)
    for ev in canonical.evidences:
        db.add(EvidenceDB(id=ev.id, candidate_id=cand.id, skill_name=ev.skill_name, source_type=ev.source_type, source_text=ev.source_text, page=ev.page,
                          bounding_box_json=ev.bounding_box, confidence=ev.confidence, verification_status=ev.verification_status))
    db.flush()


def _upsert_skill_state(db: Session, cand: CandidateDB, sk, conf: float) -> None:
    st = db.query(CandidateStateDB).filter(CandidateStateDB.candidate_id == cand.id, CandidateStateDB.skill_name == sk.name).first()
    unc = max(0.08, round(1.0 - (conf * 0.6 + sk.proficiency * 0.4), 2))
    if st is None:
        db.add(CandidateStateDB(candidate_id=cand.id, skill_name=sk.name, possession_probability=conf, proficiency=sk.proficiency, evidence_strength=conf,
                                uncertainty=unc, verification_status="UNVERIFIED", requirement_relevance=0.8))
        db.add(CandidateStateHistoryDB(candidate_id=cand.id, skill_name=sk.name, before_proficiency=0.0, after_proficiency=sk.proficiency, before_uncertainty=1.0,
                                       after_uncertainty=unc, reason="Initial state from resume extraction.", version="v2.0"))
    elif st.verification_status != "VERIFIED":
        st.possession_probability = max(st.possession_probability, conf)
        st.proficiency = max(st.proficiency, sk.proficiency)
        st.evidence_strength = max(st.evidence_strength, conf)
        st.uncertainty = min(st.uncertainty, unc)


def _sync_skill_states(db: Session, cand: CandidateDB, canonical) -> None:
    for sk in canonical.skills:
        conf = next((e.confidence for e in canonical.evidences if e.skill_name == sk.name), 0.55)
        _upsert_skill_state(db, cand, sk, conf)


def _determine_display_name(cand, is_self: bool, name: Optional[str], canonical_name: str, fallback: str) -> str:
    if is_self and cand:
        return cand.name
    return (name or "").strip() or canonical_name or fallback


def _ensure_candidate_record(cand: Optional[CandidateDB], candidate_id: str, display_name: str, db: Session) -> CandidateDB:
    if cand is None:
        cand = CandidateDB(id=candidate_id, user_id=None, name=display_name)
        db.add(cand)
    return cand


@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...),
    name: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_role(["CANDIDATE", "RECRUITER", "COMPANY_ADMIN", "PLATFORM_ADMIN"]))
):
    ext = _validate_extension(file)
    content = await file.read()
    _validate_content(content)

    is_self = current_user.role == "CANDIDATE"
    cand = _own_candidate(current_user, db) if is_self else None
    candidate_id = cand.id if cand else f"cand_{uuid.uuid4().hex[:8]}"
    save_path, raw_text, tokens, meta = _save_and_parse(content, candidate_id, ext)

    fallback = (name or "").strip() or (cand.name if cand else "Unnamed candidate")
    canonical = CanonicalBuilder.build_canonical_resume(candidate_id, fallback, raw_text, tokens, meta)
    display_name = _determine_display_name(cand, is_self, name, canonical.name, fallback)
    canonical.name = display_name

    cand = _ensure_candidate_record(cand, candidate_id, display_name, db)
    _apply_profile_fields(cand, canonical, save_path, ext, raw_text)
    _replace_resume_evidence(db, cand, canonical)
    _sync_skill_states(db, cand, canonical)
    db.commit()
    payload = profile_payload(cand, db)
    payload.update({"status": "SUCCESS", "candidate_id": cand.id, "skills_found": len(canonical.skills)})
    return payload


@router.get("/{candidate_id}/report")
def evidence_impact_report(candidate_id: str, job_id: str, db: Session = Depends(get_db), current_user: UserDB = Depends(get_current_user)):
    verify_candidate_ownership(current_user, candidate_id, db)
    rep = build_report(candidate_id, job_id, db)
    if not rep:
        raise HTTPException(status_code=404, detail="Candidate or job not found")
    return rep


@router.get("/{candidate_id}/states")
def get_candidate_states(
    candidate_id: str,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    verify_candidate_ownership(current_user, candidate_id, db)
    state_mgr = CandidateCapabilityStateManager(db)
    states = state_mgr.get_all_candidate_states(candidate_id)
    return states

@router.get("/{candidate_id}/history")
def get_candidate_state_history(
    candidate_id: str,
    skill_name: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    verify_candidate_ownership(current_user, candidate_id, db)
    state_mgr = CandidateCapabilityStateManager(db)
    hist = state_mgr.get_state_history(candidate_id, skill_name)
    return hist

@router.get("/{candidate_id}/gaps")
def get_candidate_gaps(
    candidate_id: str,
    job_id: str,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    verify_candidate_ownership(current_user, candidate_id, db)
    job = db.query(JobDB).filter(JobDB.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    job_reqs = [JobRequirementSkill(**r) for r in job.canonical_requirements]
    state_mgr = CandidateCapabilityStateManager(db)
    states = state_mgr.get_all_candidate_states(candidate_id)
    
    gm = SkillGraphManager(db)
    gap_engine = GapEngine(gm)
    gaps = gap_engine.calculate_gaps(job_reqs, states)

    evs = db.query(EvidenceDB).filter(EvidenceDB.candidate_id == candidate_id).all()
    ev_items = [
        EvidenceItem(
            id=e.id,
            candidate_id=e.candidate_id,
            skill_name=e.skill_name,
            source_type=e.source_type,
            source_text=e.source_text,
            confidence=e.confidence,
            verification_status=e.verification_status
        ) for e in evs
    ]

    missing_target = MissingTargetEngine.identify_missing_target(gaps, ev_items)
    return {"candidate_id": candidate_id, "job_id": job_id, "gaps": gaps, "missing_target": missing_target}

@router.get("/{candidate_id}/sensitivity")
def get_candidate_ranking_sensitivity(
    candidate_id: str,
    job_id: str,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(require_role(["RECRUITER", "COMPANY_ADMIN", "PLATFORM_ADMIN"]))
):
    job = db.query(JobDB).filter(JobDB.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    job_reqs = [JobRequirementSkill(**r) for r in job.canonical_requirements]
    state_mgr = CandidateCapabilityStateManager(db)
    
    all_cands = db.query(CandidateDB).all()
    all_states_map = {}
    for c in all_cands:
        all_states_map[c.id] = state_mgr.get_all_candidate_states(c.id)

    target_states = all_states_map.get(candidate_id, [])
    cand = db.query(CandidateDB).filter(CandidateDB.id == candidate_id).first()
    gm = SkillGraphManager(db)
    gap_engine = GapEngine(gm)
    gaps = gap_engine.calculate_gaps(job_reqs, target_states)

    sensitivity = RankingSensitivityEngine.calculate_ranking_sensitivity(
        candidate_id,
        cand.name if cand else "Candidate",
        job_reqs,
        all_states_map,
        gaps
    )
    return sensitivity

@router.get("/{candidate_id}/rank")
def get_candidate_ranking(
    candidate_id: str,
    job_id: str,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    cand = db.query(CandidateDB).filter(CandidateDB.id == candidate_id).first()
    job = db.query(JobDB).filter(JobDB.id == job_id).first()
    if not cand or not job:
        raise HTTPException(status_code=404, detail="Candidate or Job not found")

    job_reqs = [JobRequirementSkill(**r) for r in job.canonical_requirements]
    state_mgr = CandidateCapabilityStateManager(db)
    states = state_mgr.get_all_candidate_states(candidate_id)
    
    gm = SkillGraphManager(db)
    gap_engine = GapEngine(gm)
    gaps = gap_engine.calculate_gaps(job_reqs, states)

    ranking = CandidateRanker.rank_candidate(cand.id, cand.name, job_reqs, states, gaps)
    return ranking

@router.get("/{candidate_id}/skill-void")
def get_skill_void(
    candidate_id: str,
    job_id: str,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    job = db.query(JobDB).filter(JobDB.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    job_reqs = [JobRequirementSkill(**r) for r in job.canonical_requirements]
    state_mgr = CandidateCapabilityStateManager(db)
    states = state_mgr.get_all_candidate_states(candidate_id)
    
    gm = SkillGraphManager(db)
    gap_engine = GapEngine(gm)
    gaps = gap_engine.calculate_gaps(job_reqs, states)

    coords = SkillVoidEngine.generate_skill_void_map(gaps, states)
    return coords

@router.get("/{candidate_id}/learning-path")
def get_learning_path(
    candidate_id: str,
    job_id: str,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    job = db.query(JobDB).filter(JobDB.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    job_reqs = [JobRequirementSkill(**r) for r in job.canonical_requirements]
    state_mgr = CandidateCapabilityStateManager(db)
    states = state_mgr.get_all_candidate_states(candidate_id)
    
    gm = SkillGraphManager(db)
    gap_engine = GapEngine(gm)
    gaps = gap_engine.calculate_gaps(job_reqs, states)

    lp_engine = LearningPathEngine(gm)
    roadmap = lp_engine.generate_learning_roadmap(candidate_id, job.title, gaps)
    return roadmap
