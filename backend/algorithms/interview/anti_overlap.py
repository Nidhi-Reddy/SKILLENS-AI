from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from backend.database.models import RecruiterQuestionPoolDB
from ml.embeddings.vector_store import vector_store

class AntiOverlapQuestionProtection:
    """Enforces semantic similarity checks between recruiter private questions and candidate practice questions to prevent leakage."""

    @staticmethod
    def filter_candidate_question(
        candidate_question_text: str,
        company_id: Optional[str] = None,
        db_session: Optional[Session] = None,
        similarity_threshold: float = 0.65
    ) -> Tuple[bool, Optional[str]]:
        if not db_session or not company_id:
            return True, None

        recruiter_qs = db_session.query(RecruiterQuestionPoolDB).filter(
            RecruiterQuestionPoolDB.company_id == company_id
        ).all()

        for rq in recruiter_qs:
            sim = vector_store.compute_similarity(candidate_question_text, rq.question_text)
            if sim >= similarity_threshold:
                reason = f"Question filtered due to semantic similarity ({sim:.2f}) with private recruiter assessment pool."
                return False, reason

        return True, None
