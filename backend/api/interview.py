from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.database.session import get_db
from backend.database.models import JobDB, CandidateDB, EvidenceDB, UserDB
from backend.auth.security import get_current_user, verify_candidate_ownership
from backend.models.schemas import JobRequirementSkill, EvidenceItem
from backend.algorithms.skill_graph.graph_manager import SkillGraphManager
from backend.algorithms.candidate_state.capability_state import CandidateCapabilityStateManager
from backend.algorithms.gap_engine.gap_calculator import GapEngine
from backend.algorithms.interview.adaptive_session import AdaptiveInterviewSession

router = APIRouter(prefix="/interview", tags=["Adaptive Interview"])

class InterviewStepRequest(BaseModel):
    candidate_id: str
    job_id: str
    user_answer: Optional[str] = None
    last_question_text: Optional[str] = None
    last_target_skill: Optional[str] = None
    questions_asked: int = 0

@router.post("/step")
def step_interview_session(req: InterviewStepRequest, db: Session = Depends(get_db), current_user: UserDB = Depends(get_current_user)):
    verify_candidate_ownership(current_user, req.candidate_id, db)
    job = db.query(JobDB).filter(JobDB.id == req.job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    job_reqs = [JobRequirementSkill(**r) for r in job.canonical_requirements]
    state_mgr = CandidateCapabilityStateManager(db)
    states = state_mgr.get_all_candidate_states(req.candidate_id)
    
    gm = SkillGraphManager(db)
    gap_engine = GapEngine(gm)
    gaps = gap_engine.calculate_gaps(job_reqs, states)

    evs = db.query(EvidenceDB).filter(EvidenceDB.candidate_id == req.candidate_id).all()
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

    session = AdaptiveInterviewSession(req.candidate_id, req.job_id, db)
    session.questions_asked = max(0, min(req.questions_asked, session.budget_max))
    step_res = session.step_interview(
        gaps=gaps,
        evidences=ev_items,
        user_answer=req.user_answer,
        last_question_text=req.last_question_text,
        last_target_skill=req.last_target_skill
    )

    return step_res
