from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.database.models import CandidateStateDB, CandidateStateHistoryDB
from backend.models.schemas import CapabilityStateSchema

class CandidateCapabilityStateManager:
    """Manages candidate capability state vectors, possession probability, uncertainty, and transition history audit logs."""

    def __init__(self, db_session: Optional[Session] = None):
        self.db = db_session

    def get_or_create_state(
        self,
        candidate_id: str,
        skill_name: str,
        initial_prob: float = 0.6,
        initial_prof: float = 0.5,
        evidence_strength: float = 0.5,
        requirement_relevance: float = 0.8
    ) -> CapabilityStateSchema:
        if self.db:
            db_state = self.db.query(CandidateStateDB).filter(
                CandidateStateDB.candidate_id == candidate_id,
                CandidateStateDB.skill_name == skill_name
            ).first()
            if db_state:
                return CapabilityStateSchema(
                    candidate_id=db_state.candidate_id,
                    skill_name=db_state.skill_name,
                    possession_probability=round(db_state.possession_probability, 4),
                    proficiency=round(db_state.proficiency, 4),
                    evidence_strength=round(db_state.evidence_strength, 4),
                    uncertainty=round(db_state.uncertainty, 4),
                    verification_status=db_state.verification_status,
                    requirement_relevance=round(db_state.requirement_relevance, 4)
                )
            
            uncertainty = max(0.05, 1.0 - (initial_prob * 0.5 + evidence_strength * 0.5))
            db_state = CandidateStateDB(
                candidate_id=candidate_id,
                skill_name=skill_name,
                possession_probability=initial_prob,
                proficiency=initial_prof,
                evidence_strength=evidence_strength,
                uncertainty=uncertainty,
                verification_status="UNVERIFIED",
                requirement_relevance=requirement_relevance
            )
            self.db.add(db_state)
            
            # Record initial state transition history
            history = CandidateStateHistoryDB(
                candidate_id=candidate_id,
                skill_name=skill_name,
                before_proficiency=0.0,
                after_proficiency=initial_prof,
                before_uncertainty=1.0,
                after_uncertainty=uncertainty,
                reason="Initial state constructed from resume parsing.",
                version="v1.0"
            )
            self.db.add(history)
            self.db.commit()

            return CapabilityStateSchema(
                candidate_id=candidate_id,
                skill_name=skill_name,
                possession_probability=round(initial_prob, 4),
                proficiency=round(initial_prof, 4),
                evidence_strength=round(evidence_strength, 4),
                uncertainty=round(uncertainty, 4),
                verification_status="UNVERIFIED",
                requirement_relevance=round(requirement_relevance, 4)
            )
        
        unc = max(0.05, 1.0 - (initial_prob * 0.5 + evidence_strength * 0.5))
        return CapabilityStateSchema(
            candidate_id=candidate_id,
            skill_name=skill_name,
            possession_probability=initial_prob,
            proficiency=initial_prof,
            evidence_strength=evidence_strength,
            uncertainty=unc,
            verification_status="UNVERIFIED",
            requirement_relevance=requirement_relevance
        )

    def get_all_candidate_states(self, candidate_id: str) -> List[CapabilityStateSchema]:
        if not self.db: return []
        states = self.db.query(CandidateStateDB).filter(CandidateStateDB.candidate_id == candidate_id).all()
        return [
            CapabilityStateSchema(
                candidate_id=s.candidate_id,
                skill_name=s.skill_name,
                possession_probability=round(s.possession_probability, 4),
                proficiency=round(s.proficiency, 4),
                evidence_strength=round(s.evidence_strength, 4),
                uncertainty=round(s.uncertainty, 4),
                verification_status=s.verification_status,
                requirement_relevance=round(s.requirement_relevance, 4)
            ) for s in states
        ]

    def get_state_history(self, candidate_id: str, skill_name: Optional[str] = None) -> List[Dict[str, Any]]:
        if not self.db: return []
        q = self.db.query(CandidateStateHistoryDB).filter(CandidateStateHistoryDB.candidate_id == candidate_id)
        if skill_name:
            q = q.filter(CandidateStateHistoryDB.skill_name == skill_name)
        histories = q.order_by(CandidateStateHistoryDB.timestamp.desc()).all()
        return [
            {
                "id": h.id,
                "candidate_id": h.candidate_id,
                "skill_name": h.skill_name,
                "before_proficiency": round(h.before_proficiency, 2),
                "after_proficiency": round(h.after_proficiency, 2),
                "before_uncertainty": round(h.before_uncertainty, 2),
                "after_uncertainty": round(h.after_uncertainty, 2),
                "trigger_evidence_id": h.trigger_evidence_id,
                "reason": h.reason,
                "timestamp": h.timestamp.isoformat(),
                "version": h.version
            } for h in histories
        ]
