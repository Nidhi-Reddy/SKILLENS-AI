import pytest
from backend.models.schemas import JobRequirementSkill, CapabilityStateSchema, GapItem
from backend.algorithms.ranking.sensitivity import RankingSensitivityEngine

def test_ranking_sensitivity_engine():
    job_reqs = [
        JobRequirementSkill(name="Python", importance=1.0, minimum_proficiency=0.8, is_required=True),
        JobRequirementSkill(name="Kubernetes", importance=0.9, minimum_proficiency=0.8, is_required=True)
    ]

    all_states = {
        "cand_1": [
            CapabilityStateSchema(candidate_id="cand_1", skill_name="Python", possession_probability=0.9, proficiency=0.85, evidence_strength=0.8, uncertainty=0.1, verification_status="VERIFIED", requirement_relevance=1.0),
            CapabilityStateSchema(candidate_id="cand_1", skill_name="Kubernetes", possession_probability=0.7, proficiency=0.50, evidence_strength=0.5, uncertainty=0.5, verification_status="UNVERIFIED", requirement_relevance=0.9)
        ],
        "cand_2": [
            CapabilityStateSchema(candidate_id="cand_2", skill_name="Python", possession_probability=0.95, proficiency=0.90, evidence_strength=0.9, uncertainty=0.05, verification_status="VERIFIED", requirement_relevance=1.0),
            CapabilityStateSchema(candidate_id="cand_2", skill_name="Kubernetes", possession_probability=0.85, proficiency=0.80, evidence_strength=0.8, uncertainty=0.15, verification_status="VERIFIED", requirement_relevance=0.9)
        ]
    }

    gaps = [
        GapItem(skill_name="Kubernetes", importance=0.9, deficit=0.3, uncertainty=0.5, dependency_criticality=1.2, gap_severity=0.6, severity_label="HIGH"),
        GapItem(skill_name="Python", importance=1.0, deficit=0.0, uncertainty=0.1, dependency_criticality=1.0, gap_severity=0.1, severity_label="LOW")
    ]

    sensitivity = RankingSensitivityEngine.calculate_ranking_sensitivity("cand_1", "Candidate 1", job_reqs, all_states, gaps)
    assert len(sensitivity) == 2
    top_rss = sensitivity[0]
    assert top_rss["skill_name"] == "Kubernetes"
    assert top_rss["rss"] > 0.0
    assert "explanation" in top_rss
