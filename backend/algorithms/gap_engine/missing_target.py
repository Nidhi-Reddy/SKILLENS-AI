from typing import List, Dict, Any, Optional
from backend.models.schemas import GapItem, MissingTarget, EvidenceItem
from backend.algorithms.gap_engine.historical import HistoricalCandidateModel

class MissingTargetEngine:
    """Identifies the highest priority unresolved capability or evidence item."""

    @staticmethod
    def identify_missing_target(
        gaps: List[GapItem],
        evidences: List[EvidenceItem] = [],
        historical_model: Optional[HistoricalCandidateModel] = None
    ) -> Optional[MissingTarget]:
        if not gaps:
            return None

        ev_map = {e.skill_name.lower(): e for e in evidences}
        scored_targets = []

        for gap in gaps:
            ev = ev_map.get(gap.skill_name.lower())
            ev_deficit = 1.0 - (ev.confidence if ev else 0.0)
            
            hist_relevance = historical_model.get_benchmark_relevance(gap.skill_name) if historical_model else 0.7

            # Priority Score Math:
            # P = 0.3 * JobImportance + 0.35 * GapSeverity + 0.15 * Uncertainty + 0.1 * HistoricalRelevance + 0.1 * EvDeficit
            priority = (
                0.30 * gap.importance +
                0.35 * gap.gap_severity +
                0.15 * gap.uncertainty +
                0.10 * hist_relevance +
                0.10 * ev_deficit
            )
            
            reason = (
                f"High priority target '{gap.skill_name}' (Severity: {gap.gap_severity:.2f}, "
                f"Deficit: {gap.deficit:.2f}, Uncertainty: {gap.uncertainty:.2f}, "
                f"Historical Importance: {hist_relevance:.2f})."
            )
            
            supp_ev = [ev.source_text] if ev else ["No direct resume evidence found for this capability."]

            scored_targets.append({
                "target": gap.skill_name,
                "priority": round(priority, 4),
                "reason": reason,
                "supporting_evidence": supp_ev
            })

        scored_targets.sort(key=lambda x: x["priority"], reverse=True)
        top = scored_targets[0]
        
        return MissingTarget(
            missing_target=top["target"],
            priority=top["priority"],
            reason=top["reason"],
            supporting_evidence=top["supporting_evidence"]
        )
