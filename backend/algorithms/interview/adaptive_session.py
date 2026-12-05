from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.models.schemas import InformationValueQuestion, ConfidenceUpdateLog, MissingTarget
from backend.algorithms.gap_engine.gap_calculator import GapEngine
from backend.algorithms.gap_engine.missing_target import MissingTargetEngine
from backend.algorithms.interview.info_value import InformationValueEngine
from backend.algorithms.interview.confidence_update import ConfidenceUpdateEngine

def _process_prev_answer(candidate_id: str, user_answer: Optional[str], last_target_skill: Optional[str],
                         last_question_text: Optional[str], db) -> tuple[Optional[ConfidenceUpdateLog], int]:
    if not (user_answer and last_target_skill and last_question_text):
        return None, 0
    _, update_log = ConfidenceUpdateEngine.process_interview_answer(
        candidate_id=candidate_id, target_skill=last_target_skill,
        question_text=last_question_text, user_answer=user_answer, db_session=db
    )
    return update_log, 1


def _check_stop_condition(questions_asked: int, budget_max: int, missing_target_res) -> Optional[str]:
    if questions_asked >= budget_max:
        return "Maximum interview question budget reached. Candidate capability state resolved."
    if not missing_target_res or missing_target_res.priority < 0.2:
        return "Candidate uncertainty resolved below target threshold."
    return None


def _find_matching_gap(gaps: list, target_name: str):
    target_lower = target_name.lower()
    for g in gaps:
        if g.skill_name.lower() == target_lower:
            return g
    return gaps[0] if gaps else None


class AdaptiveInterviewSession:
    """Orchestrates adaptive interview session flow, question selection, and state updates."""

    def __init__(self, candidate_id: str, job_id: str, db_session: Optional[Session] = None):
        self.candidate_id = candidate_id
        self.job_id = job_id
        self.db = db_session
        self.budget_max = 5
        self.questions_asked = 0

    def step_interview(
        self,
        gaps: list,
        evidences: list,
        user_answer: Optional[str] = None,
        last_question_text: Optional[str] = None,
        last_target_skill: Optional[str] = None
    ) -> Dict[str, Any]:
        update_log, count_inc = _process_prev_answer(
            self.candidate_id, user_answer, last_target_skill, last_question_text, self.db
        )
        self.questions_asked += count_inc

        missing_target_res = MissingTargetEngine.identify_missing_target(gaps, evidences)
        stop_msg = _check_stop_condition(self.questions_asked, self.budget_max, missing_target_res)
        if stop_msg:
            return {"status": "COMPLETED", "message": stop_msg, "update_log": update_log}

        matching_gap = _find_matching_gap(gaps, missing_target_res.missing_target)
        question = InformationValueEngine.select_best_question(missing_target_res.missing_target, matching_gap)

        return {
            "status": "ACTIVE",
            "current_question": question,
            "missing_target": missing_target_res,
            "questions_asked": self.questions_asked,
            "budget_remaining": self.budget_max - self.questions_asked,
            "update_log": update_log
        }
