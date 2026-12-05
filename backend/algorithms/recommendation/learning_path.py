from typing import List, Dict, Any
from backend.models.schemas import LearningRoadmap, LearningStep, GapItem
from backend.algorithms.skill_graph.graph_manager import SkillGraphManager

CURATED_RESOURCES = {
    "Python": {"title": "Advanced Python & Concurrency Masterclass", "url": "https://docs.python.org/3/howto/functional.html", "hours": 15},
    "React": {"title": "React 18 Fiber Architecture & Performance Optimization", "url": "https://react.dev/learn", "hours": 20},
    "PyTorch": {"title": "Deep Learning & PyTorch Model Optimization", "url": "https://pytorch.org/tutorials/", "hours": 30},
    "PostgreSQL": {"title": "PostgreSQL Internals, Indexing & Query Tuning", "url": "https://www.postgresql.org/docs/", "hours": 18},
    "Docker": {"title": "Docker & Container Security in Production", "url": "https://docs.docker.com/get-started/", "hours": 12},
    "System Design": {"title": "Distributed Systems & Enterprise Architecture", "url": "https://microservices.io/", "hours": 40}
}

class LearningPathEngine:
    """Constructs Prerequisite-Aware Learning Paths from the Skill Graph."""

    def __init__(self, graph_manager: SkillGraphManager):
        self.gm = graph_manager

    def generate_learning_roadmap(
        self,
        candidate_id: str,
        target_job_title: str,
        gaps: List[GapItem]
    ) -> LearningRoadmap:
        steps = []
        step_num = 1
        total_hrs = 0

        # Filter high/critical gaps
        critical_gaps = [g for g in gaps if g.severity_label in ["CRITICAL", "HIGH", "MEDIUM"]]
        if not critical_gaps:
            critical_gaps = gaps[:3]

        for gap in critical_gaps:
            sk_name = gap.skill_name
            prereqs = self.gm.get_prerequisites(sk_name)
            
            res_info = CURATED_RESOURCES.get(sk_name, {
                "title": f"Mastering {sk_name}: Fundamentals to Production",
                "url": f"https://coursera.org/search?query={sk_name}",
                "hours": 15
            })

            step = LearningStep(
                step_number=step_num,
                skill_name=sk_name,
                level="Intermediate/Advanced" if gap.severity_label in ["HIGH", "CRITICAL"] else "Foundational",
                prerequisites=prereqs if prereqs else ["General Software Engineering"],
                resource_title=res_info["title"],
                resource_url=res_info["url"],
                estimated_hours=res_info["hours"]
            )
            steps.append(step)
            step_num += 1
            total_hrs += res_info["hours"]

        return LearningRoadmap(
            candidate_id=candidate_id,
            target_job=target_job_title,
            steps=steps,
            total_hours=total_hrs
        )
