from typing import Dict, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.database.session import get_db
from backend.database.models import UserDB, CandidateDB
from backend.auth.security import require_role
from backend.algorithms.academy.academy_engine import SkillLensAcademyEngine

router = APIRouter(prefix="/academy", tags=["SkillLens Academy"])


class StartRequest(BaseModel):
    skill: str
    level: int = 1


class SubmitRequest(BaseModel):
    skill: str
    level: int
    answers: Dict[str, str]
    seconds: Optional[int] = None


def _cand(user: UserDB, db: Session) -> CandidateDB:
    cand = db.query(CandidateDB).filter(CandidateDB.user_id == user.id).first()
    if not cand:
        raise HTTPException(status_code=404, detail="Candidate profile not found")
    return cand


@router.get("/overview")
def overview(db: Session = Depends(get_db), user: UserDB = Depends(require_role(["CANDIDATE"]))):
    return SkillLensAcademyEngine.overview(_cand(user, db).id, db)


@router.get("/skills/{skill_name}")
def skill_detail(skill_name: str, db: Session = Depends(get_db), user: UserDB = Depends(require_role(["CANDIDATE"]))):
    return SkillLensAcademyEngine.skill_detail(_cand(user, db).id, skill_name, db)


@router.post("/challenge")
def start(req: StartRequest, db: Session = Depends(get_db), user: UserDB = Depends(require_role(["CANDIDATE"]))):
    try:
        return SkillLensAcademyEngine.start_level(_cand(user, db).id, req.skill, req.level, db)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/submit")
def submit(req: SubmitRequest, db: Session = Depends(get_db), user: UserDB = Depends(require_role(["CANDIDATE"]))):
    try:
        return SkillLensAcademyEngine.submit_level(_cand(user, db).id, req.skill, req.level, req.answers, req.seconds, db)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
