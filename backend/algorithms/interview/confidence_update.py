from typing import Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from backend.database.models import CandidateStateDB, EvidenceDB
from backend.models.schemas import ConfidenceUpdateLog
from ml.embeddings.vector_store import vector_store

import re as _re
import uuid

_STOP_WORDS = {
    "about", "which", "their", "using", "should", "would", "could", "there", "these", "those",
    "between", "explain", "describe", "walk", "through", "experience", "work", "works", "handle",
    "how", "what", "when", "where", "your", "with", "that", "this", "from", "have", "into", "under", "hood"
}


def _score_answer_quality(question_text: str, user_answer: str) -> float:
    words = user_answer.strip().split()
    length_factor = min(1.0, len(words) / 15.0)
    q_terms = {w for w in _re.findall(r"[a-zA-Z][a-zA-Z+#.\-]{3,}", question_text.lower()) if w not in _STOP_WORDS}
    a_terms = set(_re.findall(r"[a-zA-Z][a-zA-Z+#.\-]{3,}", user_answer.lower()))
    coverage = min(1.0, (len(q_terms & a_terms) / float(max(1, len(q_terms)))) / 0.35) if q_terms else 0.0
    semantic = vector_store.compute_similarity(question_text, user_answer)
    relevance = max(coverage, min(1.0, semantic * 1.4))
    return round(0.3 * length_factor + 0.7 * relevance, 2)


def _compute_bayesian_update(prior_prob, prior_prof, prior_unc, prior_ev, answer_quality, target_skill):
    new_prob = min(0.99, max(0.05, prior_prob + (1.0 - prior_prob) * 0.4 * answer_quality))
    new_prof = min(0.99, max(0.05, prior_prof + (1.0 - prior_prof) * 0.5 * answer_quality))
    new_unc = max(0.05, prior_unc * (1.0 - 0.5 * answer_quality))
    new_ev_strength = min(1.0, prior_ev + 0.3 * answer_quality)
    conflict_detected = False
    conflict_reason = None
    verification_status = "VERIFIED" if answer_quality >= 0.6 else "PARTIAL"

    if prior_prof >= 0.6 and answer_quality < 0.25:
        conflict_detected = True
        verification_status = "CONTRADICTED"
        conflict_reason = (
            f"Contradiction detected for '{target_skill}': Candidate resume claimed high proficiency ({prior_prof:.2f}), "
            f"but interview answer quality was low ({answer_quality:.2f}). Confidence penalized."
        )
        new_prob = max(0.2, prior_prob * 0.5)
        new_prof = max(0.2, prior_prof * 0.5)
        new_unc = min(0.9, prior_unc * 1.5)

    return new_prob, new_prof, new_unc, new_ev_strength, conflict_detected, conflict_reason, verification_status


def _persist_interview_state(db_session, candidate_id, target_skill, question_text, user_answer, answer_quality,
                             new_prob, new_prof, new_ev_strength, new_unc, verification_status, db_state):
    if not db_session:
        return db_state
    if not db_state:
        db_state = CandidateStateDB(
            candidate_id=candidate_id, skill_name=target_skill,
            possession_probability=new_prob, proficiency=new_prof,
            evidence_strength=new_ev_strength, uncertainty=new_unc,
            verification_status=verification_status, requirement_relevance=0.8
        )
        db_session.add(db_state)
    else:
        db_state.possession_probability = new_prob
        db_state.proficiency = new_prof
        db_state.evidence_strength = new_ev_strength
        db_state.uncertainty = new_unc
        db_state.verification_status = verification_status

    ev = EvidenceDB(
        id=f"ev_int_{uuid.uuid4().hex[:8]}", candidate_id=candidate_id,
        skill_name=target_skill, source_type="INTERVIEW",
        source_text=f"Q: {question_text} | A: {user_answer}",
        confidence=answer_quality, verification_status=verification_status
    )
    db_session.add(ev)
    db_session.commit()
    db_session.refresh(db_state)
    return db_state


class ConfidenceUpdateEngine:
    """Performs Bayesian state confidence updates and evidence contradiction detection."""

    @staticmethod
    def process_interview_answer(
        candidate_id: str,
        target_skill: str,
        question_text: str,
        user_answer: str,
        db_session: Optional[Session] = None
    ) -> Tuple[CandidateStateDB, ConfidenceUpdateLog]:
        answer_quality = _score_answer_quality(question_text, user_answer)
        db_state = db_session.query(CandidateStateDB).filter(
            CandidateStateDB.candidate_id == candidate_id,
            CandidateStateDB.skill_name == target_skill
        ).first() if db_session else None

        prior_prob = db_state.possession_probability if db_state else 0.5
        prior_prof = db_state.proficiency if db_state else 0.5
        prior_unc = db_state.uncertainty if db_state else 0.5
        prior_ev = db_state.evidence_strength if db_state else 0.4

        new_prob, new_prof, new_unc, new_ev_str, conflict_detected, conflict_reason, verification_status = _compute_bayesian_update(
            prior_prob, prior_prof, prior_unc, prior_ev, answer_quality, target_skill
        )

        db_state = _persist_interview_state(
            db_session, candidate_id, target_skill, question_text, user_answer, answer_quality,
            new_prob, new_prof, new_ev_str, new_unc, verification_status, db_state
        )

        log = ConfidenceUpdateLog(
            candidate_id=candidate_id, skill_name=target_skill,
            before_possession=round(prior_prob, 4), after_possession=round(new_prob, 4),
            before_proficiency=round(prior_prof, 4), after_proficiency=round(new_prof, 4),
            before_uncertainty=round(prior_unc, 4), after_uncertainty=round(new_unc, 4),
            evidence_source="INTERVIEW", verification_status=verification_status,
            conflict_detected=conflict_detected, conflict_reason=conflict_reason
        )
        return db_state, log
