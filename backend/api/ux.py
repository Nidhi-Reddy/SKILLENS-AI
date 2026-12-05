import uuid
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.database.session import get_db
from backend.database.models import UxEventDB, SusResponseDB, HeuristicEvalDB, UserDB
from backend.auth.security import get_current_user, get_optional_user
from backend.metrics import ux_stats

router = APIRouter(prefix="/ux", tags=["Quality Lab: UX Evaluation"])

TASK_TARGETS_S = {"upload_resume": 60, "add_skill": 20, "run_skill_gap_report": 40, "apply_to_job": 30, "complete_assessment": 240,
                  "add_tracker_entry": 40, "search_candidates": 30, "analyze_job_description": 120, "update_application_status": 20}

SUS_ITEMS = ["I think that I would like to use this system frequently.", "I found the system unnecessarily complex.", "I thought the system was easy to use.",
             "I think that I would need the support of a technical person to be able to use this system.", "I found the various functions in this system were well integrated.",
             "I thought there was too much inconsistency in this system.", "I would imagine that most people would learn to use this system very quickly.",
             "I found the system very cumbersome to use.", "I felt very confident using the system.", "I needed to learn a lot of things before I could get going with this system."]
HEURISTICS = ["Visibility of system status", "Match between system and the real world", "User control and freedom", "Consistency and standards", "Error prevention",
              "Recognition rather than recall", "Flexibility and efficiency of use", "Aesthetic and minimalist design", "Help users recognize, diagnose and recover from errors", "Help and documentation"]


class EventIn(BaseModel):
    type: str
    page: Optional[str] = None
    target: Optional[str] = None
    duration_ms: Optional[int] = None
    success: Optional[bool] = None
    meta: Optional[Dict[str, Any]] = None


class EventBatch(BaseModel):
    session_id: str
    events: List[EventIn]


@router.post("/events")
def ingest(batch: EventBatch, db: Session = Depends(get_db), user: Optional[UserDB] = Depends(get_optional_user)):
    for e in batch.events[:200]:
        db.add(UxEventDB(session_id=batch.session_id[:64], user_id=user.id if user else None, role=user.role if user else None, event_type=e.type[:32],
                         page=(e.page or "")[:80], target=(e.target or "")[:120], duration_ms=e.duration_ms, success=e.success, meta_json=e.meta))
    db.commit()
    return {"stored": min(len(batch.events), 200)}


def sus_score(answers: List[int]) -> float:
    total = sum((a - 1) if i % 2 == 0 else (5 - a) for i, a in enumerate(answers))
    return round(total * 2.5, 1)


def sus_grade(score: float) -> str:
    return "Excellent" if score >= 85 else "Good" if score >= 73 else "OK" if score >= 52 else "Poor" if score >= 39 else "Awful"


class SusIn(BaseModel):
    answers: List[int]
    comments: Optional[str] = None


@router.get("/sus/items")
def sus_items():
    return {"items": SUS_ITEMS, "scale": "1 = strongly disagree, 5 = strongly agree"}


@router.post("/sus")
def submit_sus(body: SusIn, db: Session = Depends(get_db), user: UserDB = Depends(get_current_user)):
    if len(body.answers) != 10 or any(a < 1 or a > 5 for a in body.answers):
        raise HTTPException(status_code=400, detail="Answer all 10 questions with a value from 1 to 5.")
    score = sus_score(body.answers)
    db.add(SusResponseDB(id=f"sus_{uuid.uuid4().hex[:8]}", user_id=user.id, role=user.role, answers_json=body.answers, score=score, comments=(body.comments or "")[:500]))
    db.commit()
    return {"score": score, "grade": sus_grade(score)}


class HeuristicIn(BaseModel):
    ratings: List[int]  # 10 values, 1 (major problem) .. 5 (fully satisfied)


@router.get("/heuristics/items")
def heuristic_items():
    return {"items": HEURISTICS}


@router.post("/heuristics")
def submit_heuristics(body: HeuristicIn, db: Session = Depends(get_db), user: UserDB = Depends(get_current_user)):
    if len(body.ratings) != 10 or any(r < 1 or r > 5 for r in body.ratings):
        raise HTTPException(status_code=400, detail="Rate all 10 heuristics from 1 to 5.")
    score = round(sum(body.ratings) / 50.0 * 100, 1)
    db.add(HeuristicEvalDB(id=f"he_{uuid.uuid4().hex[:8]}", user_id=user.id, ratings_json=body.ratings, score=score))
    db.commit()
    return {"score": score}


@router.get("/summary")
def summary(db: Session = Depends(get_db), user: UserDB = Depends(get_current_user)):
    events = db.query(UxEventDB).all()
    sus_scores = [r.score for r in db.query(SusResponseDB).all()]
    heuristic_rows = [(h.ratings_json, h.score) for h in db.query(HeuristicEvalDB).all()]
    return ux_stats.build_summary(events, sus_scores, heuristic_rows, TASK_TARGETS_S, HEURISTICS, sus_grade)
