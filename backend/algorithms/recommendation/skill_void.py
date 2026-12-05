import math
from typing import List, Dict, Any
from backend.models.schemas import SkillVoidCoord, GapItem, CapabilityStateSchema

def _determine_status_and_dist(cs):
    if not cs:
        return 0.90, "MISSING"
    radial_dist = 1.0 - (cs.proficiency * cs.possession_probability * 0.8)
    if cs.verification_status == "CONTRADICTED":
        return radial_dist, "UNVERIFIED"
    if cs.proficiency >= 0.7:
        return radial_dist, "STRONG"
    return radial_dist, "WEAK"


def _build_void_coord(sk: str, idx: int, n: int, state_map: dict, gap_map: dict) -> SkillVoidCoord:
    angle = (2.0 * math.pi * idx) / n
    cs = state_map.get(sk.lower())
    gap = gap_map.get(sk.lower())
    radial_dist, status = _determine_status_and_dist(cs)
    return SkillVoidCoord(
        skill_name=sk,
        x=round(radial_dist * math.cos(angle), 4),
        y=round(radial_dist * math.sin(angle), 4),
        possession_status=status,
        gap_severity=gap.gap_severity if gap else 0.1
    )


class SkillVoidEngine:
    """Computes 2D Spatial Vector Coordinate projections mapping candidate capability vs job skill space."""

    @staticmethod
    def generate_skill_void_map(
        gaps: List[GapItem],
        states: List[CapabilityStateSchema]
    ) -> List[SkillVoidCoord]:
        all_skills = sorted({g.skill_name for g in gaps}.union({s.skill_name for s in states}))
        if not all_skills:
            return []
        state_map = {s.skill_name.lower(): s for s in states}
        gap_map = {g.skill_name.lower(): g for g in gaps}
        n = len(all_skills)
        return [_build_void_coord(sk, idx, n, state_map, gap_map) for idx, sk in enumerate(all_skills)]
