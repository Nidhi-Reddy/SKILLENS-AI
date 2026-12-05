from typing import List, Dict, Any
from backend.models.schemas import GapItem, JobRequirementSkill, CapabilityStateSchema
from backend.algorithms.skill_graph.graph_manager import SkillGraphManager

class GapEngine:
    """Computes Candidate Skill Deficit, Uncertainty, Dependency Criticality, and Gap Severity."""

    def __init__(self, graph_manager: SkillGraphManager):
        self.gm = graph_manager

    def calculate_gaps(
        self,
        job_requirements: List[JobRequirementSkill],
        candidate_states: List[CapabilityStateSchema]
    ) -> List[GapItem]:
        cand_map = {cs.skill_name.lower(): cs for cs in candidate_states}
        gap_items = []

        for req in job_requirements:
            req_name = req.name
            req_lower = req_name.lower()
            importance = req.importance
            min_prof = req.minimum_proficiency
            
            # Retrieve state or default unlearned state
            cand_state = cand_map.get(req_lower)
            if cand_state:
                cand_prof = cand_state.proficiency
                possession = cand_state.possession_probability
                uncertainty = cand_state.uncertainty
            else:
                cand_prof = 0.0
                possession = 0.1
                uncertainty = 0.85

            # 1. Deficit
            deficit = max(0.0, min_prof - cand_prof * possession)

            # 2. Dependency Criticality via Skill Graph
            prereqs = self.gm.get_prerequisites(req_name)
            dep_criticality = 1.0 + 0.25 * len(prereqs)

            # 3. Gap Severity Formula: Importance * Deficit * Uncertainty * Dependency
            raw_severity = importance * deficit * (1.0 + uncertainty * 0.5) * dep_criticality
            norm_severity = round(max(0.0, min(1.0, raw_severity / 2.0)), 4)

            # Classification: LOW, MEDIUM, HIGH, CRITICAL
            if norm_severity >= 0.75:
                label = "CRITICAL"
            elif norm_severity >= 0.50:
                label = "HIGH"
            elif norm_severity >= 0.25:
                label = "MEDIUM"
            else:
                label = "LOW"

            gap_items.append(GapItem(
                skill_name=req_name,
                importance=round(importance, 4),
                deficit=round(deficit, 4),
                uncertainty=round(uncertainty, 4),
                dependency_criticality=round(dep_criticality, 4),
                gap_severity=norm_severity,
                severity_label=label
            ))

        # Sort by gap severity descending
        gap_items.sort(key=lambda g: g.gap_severity, reverse=True)
        return gap_items
