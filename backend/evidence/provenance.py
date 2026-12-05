import math
from datetime import datetime, timezone
from typing import Dict, Any, Optional

SOURCE_RELIABILITY_WEIGHTS = {
    "INTERVIEW": 0.95,
    "LEARNING_ASSESSMENT": 0.90,
    "PROJECT": 0.85,
    "CERTIFICATION": 0.82,
    "EXPERIENCE": 0.80,
    "RESUME_TEXT": 0.75,
    "EDUCATION": 0.70,
    "INFERRED": 0.60,
    "GRAPH": 0.50
}

class EvidenceProvenanceEngine:
    """Computes Evidence Strength incorporating extraction confidence, source reliability, verification status, and temporal decay."""

    @staticmethod
    def calculate_evidence_strength(
        source_type: str,
        confidence: float,
        verification_status: str,
        created_at: Optional[datetime] = None,
        decay_lambda: float = 0.001  # Half life ~ 700 days
    ) -> float:
        reliability = SOURCE_RELIABILITY_WEIGHTS.get(source_type, 0.70)
        
        # Verification Status Multiplier
        ver_mult = 1.0
        if verification_status == "VERIFIED": ver_mult = 1.15
        elif verification_status == "PARTIAL": ver_mult = 0.90
        elif verification_status == "CONTRADICTED": ver_mult = 0.40
        elif verification_status == "UNVERIFIED": ver_mult = 0.85

        # Temporal Decay Calculation
        age_days = 0
        if created_at:
            now = datetime.now(timezone.utc)
            if created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=timezone.utc)
            age_days = max(0, (now - created_at).days)

        temporal_relevance = math.exp(-decay_lambda * age_days)

        # Formula: Reliability * Confidence * VerificationMultiplier * TemporalRelevance
        strength = reliability * confidence * ver_mult * temporal_relevance
        return round(max(0.05, min(1.0, strength)), 4)
