import uuid
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from backend.database.models import (
    UserDB, CompanyDB, RecruiterProfileDB, CandidateDB, JobDB, SkillNodeDB,
    SkillEdgeDB, HistoricalClusterDB, CandidateStateDB, EvidenceDB, ApplicationDB, RecruiterQuestionPoolDB,
    CandidateStateHistoryDB, TrackerEntryDB
)
from backend.algorithms.skill_graph.graph_manager import SkillGraphManager
from backend.auth.security import hash_password
from backend.document.canonical_builder import CanonicalBuilder
from ml.extraction.skill_taxonomy import TAXONOMY, category_for
from backend.demo_data import DEMO_COMPANIES, DEMO_JOBS, EXTRA_JOBS, DEMO_CANDIDATES, PREREQS, RELATED

DEMO_USERS = [
    ("user_cand_alex", "alex.rivera@example.com", "Alex Rivera", "CANDIDATE", None),
    ("user_cand_sophia", "sophia.chen@example.com", "Sophia Chen", "CANDIDATE", None),
    ("user_cand_marcus", "marcus.vance@example.com", "Marcus Vance", "CANDIDATE", None),
    ("user_rec_sarah", "sarah.recruiter@example.com", "Sarah Jenkins", "RECRUITER", "comp_techcorp"),
    ("user_comp_admin", "admin.techcorp@example.com", "Victor Stone", "COMPANY_ADMIN", "comp_techcorp"),
    ("user_platform_admin", "admin.platform@example.com", "Platform Admin", "PLATFORM_ADMIN", None),
]
DEMO_APPLICATIONS = [("cand_02_sophia", "job_frontend_eng"), ("cand_10_fatima", "job_frontend_eng"), ("cand_06_ananya", "job_frontend_eng"),
                     ("cand_01_alex", "job_senior_ml_eng"), ("cand_08_meera", "job_ml_engineer_jr"), ("cand_05_rahul", "job_data_analyst")]
DEMO_TRACKER = [("Google", "ML Engineer", "APPLIED"), ("Razorpay", "Data Scientist", "INTERVIEW"), ("Atlassian", "Backend Engineer", "SAVED")]


def _seed_companies(db: Session):
    for comp in DEMO_COMPANIES:
        if not db.query(CompanyDB).filter(CompanyDB.id == comp["id"]).first():
            db.add(CompanyDB(id=comp["id"], name=comp["name"], industry=comp["industry"], description=comp["description"]))
    db.commit()


def _seed_users(db: Session):
    for uid, email, name, role, cid in DEMO_USERS:
        if db.query(UserDB).filter(UserDB.id == uid).first():
            continue
        db.add(UserDB(id=uid, email=email, name=name, hashed_password=hash_password("password123"), role=role, company_id=cid))
        if role in ["RECRUITER", "COMPANY_ADMIN"] and cid:
            db.add(RecruiterProfileDB(id=f"rec_{uid}", user_id=uid, company_id=cid, title="Talent Partner"))
    db.commit()


def _seed_jobs(db: Session):
    for job in DEMO_JOBS + EXTRA_JOBS:
        if db.query(JobDB).filter(JobDB.id == job["id"]).first():
            continue
        recruiter = "rec_user_rec_sarah" if job["company_id"] == "comp_techcorp" else None
        db.add(JobDB(id=job["id"], company_id=job["company_id"], created_by_recruiter_id=recruiter, title=job["title"], department=job["department"],
                     location=job["location"], employment_type=job["employment_type"], salary_range=job["salary_range"], raw_description=job["raw_description"],
                     canonical_requirements=job["required_skills"], status="ACTIVE"))
    db.commit()


def _seed_skill_graph(db: Session):
    gm = SkillGraphManager(db)
    for sd in TAXONOMY.values():
        gm.add_node(sd.name, sd.name, sd.category, "SKILL", f"{sd.name} ({sd.category})")
    for pairs, kind, weight in ((PREREQS, "PREREQUISITE_OF", 1.0), (RELATED, "RELATED_TO", 0.8)):
        for s, t in pairs:
            if s in TAXONOMY and t in TAXONOMY:
                gm.add_edge(s, t, kind, weight)


def _seed_skill_state(db: Session, cand: dict, canon, sk):
    conf = next((e.confidence for e in canon.evidences if e.skill_name == sk.name), 0.55)
    unc = max(0.08, round(1.0 - (conf * 0.6 + sk.proficiency * 0.4), 2))
    verified = sk.name in cand["verified"]
    db.add(CandidateStateDB(candidate_id=cand["id"], skill_name=sk.name, possession_probability=0.95 if verified else conf,
                            proficiency=max(sk.proficiency, 0.8) if verified else sk.proficiency, evidence_strength=conf,
                            uncertainty=0.1 if verified else unc, verification_status="VERIFIED" if verified else "UNVERIFIED", requirement_relevance=0.8))
    db.add(CandidateStateHistoryDB(candidate_id=cand["id"], skill_name=sk.name, before_proficiency=0.0, after_proficiency=sk.proficiency,
                                   before_uncertainty=1.0, after_uncertainty=unc, reason="Initial state from resume extraction.", version="v2.0"))
    if verified:
        db.add(EvidenceDB(id=f"ev_acad_{cand['id']}_{sk.name.lower()}", candidate_id=cand["id"], skill_name=sk.name, source_type="LEARNING_ASSESSMENT",
                          source_text=f"Scored 100% on the {sk.name} Level 2 assessment in SkillLens Academy.", confidence=0.95, verification_status="VERIFIED"))


def _seed_candidate(db: Session, index: int, cand: dict):
    """Create one demo candidate by running the real extraction pipeline on the resume text."""
    canon = CanonicalBuilder.build_canonical_resume(cand["id"], cand["name"], cand["text"], [], {"method": "seed", "pages": 1})
    db.add(CandidateDB(id=cand["id"], user_id=cand["user_id"], name=cand["name"], email=cand["email"], phone=canon.phone,
                       raw_text=cand["text"], canonical_data=canon.model_dump(), file_type=".txt", is_discoverable=True,
                       headline=(canon.experience[0]["role"] if canon.experience else "Early-career candidate"),
                       resume_uploaded_at=datetime.now(timezone.utc) - timedelta(days=3 + index)))
    db.commit()
    for ev in canon.evidences:
        db.add(EvidenceDB(id=ev.id, candidate_id=cand["id"], skill_name=ev.skill_name, source_type=ev.source_type, source_text=ev.source_text,
                          page=1, bounding_box_json=None, confidence=ev.confidence, verification_status="UNVERIFIED"))
    for sk in canon.skills:
        _seed_skill_state(db, cand, canon, sk)
    db.commit()


def _seed_candidates(db: Session):
    for i, cand in enumerate(DEMO_CANDIDATES):
        if not db.query(CandidateDB).filter(CandidateDB.id == cand["id"]).first():
            _seed_candidate(db, i, cand)


def _seed_applications_and_tracker(db: Session):
    for cid, jid in DEMO_APPLICATIONS:
        if not db.query(ApplicationDB).filter(ApplicationDB.candidate_id == cid, ApplicationDB.job_id == jid).first():
            job = db.query(JobDB).filter(JobDB.id == jid).first()
            db.add(ApplicationDB(id=f"app_{cid}_{jid}", candidate_id=cid, job_id=jid, company_id=job.company_id, status="APPLIED"))
    db.commit()
    if not db.query(TrackerEntryDB).filter(TrackerEntryDB.candidate_id == "cand_01_alex").first():
        for i, (co, role, st) in enumerate(DEMO_TRACKER):
            db.add(TrackerEntryDB(id=f"trk_alex_{i}", candidate_id="cand_01_alex", company=co, role=role, status=st, applied_on=None if st == "SAVED" else "2026-10-0%d" % (i + 2)))
        db.commit()


def _seed_question_pool(db: Session):
    if not db.query(RecruiterQuestionPoolDB).filter(RecruiterQuestionPoolDB.id == "rq_python_private").first():
        db.add(RecruiterQuestionPoolDB(id="rq_python_private", company_id="comp_techcorp", target_skill="Python",
               question_text="How do you manage memory and handle concurrency (GIL, asyncio, multiprocessing) in high-throughput Python backend microservices?", reliability=0.95))
        db.commit()


def seed_database(db: Session):
    """Populates the database with a realistic demo dataset. Candidates are processed through the real extraction pipeline."""
    _seed_companies(db)
    _seed_users(db)
    _seed_jobs(db)
    _seed_skill_graph(db)
    _seed_candidates(db)
    _seed_applications_and_tracker(db)
    _seed_question_pool(db)
