from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database.session import get_db
from backend.algorithms.skill_graph.graph_manager import SkillGraphManager
from backend.algorithms.retrieval.adaptive_retrieval import AdaptiveGraphRetrieval
from backend.algorithms.verifier.skill_verifier import SkillVerifier

router = APIRouter(prefix="/graph", tags=["Skill Graph"])

@router.get("/nodes")
def get_graph_nodes(db: Session = Depends(get_db)):
    gm = SkillGraphManager(db)
    return gm.get_all_nodes()

@router.get("/edges")
def get_graph_edges(db: Session = Depends(get_db)):
    gm = SkillGraphManager(db)
    return gm.get_all_edges()

@router.get("/neighbors/{node_id}")
def get_node_neighbors(node_id: str, radius: int = 1, db: Session = Depends(get_db)):
    gm = SkillGraphManager(db)
    return gm.get_neighbors(node_id, radius=radius)

@router.get("/retrieve")
def adaptive_retrieve(job_skill: str, candidate_skill: str, db: Session = Depends(get_db)):
    gm = SkillGraphManager(db)
    retriever = AdaptiveGraphRetrieval(gm)
    cand = [{"name": candidate_skill, "confidence": 0.88, "proficiency": 0.75}]
    matches = retriever.retrieve_candidate_skills_for_requirement(job_skill, cand)
    return matches[0] if matches else {}

@router.get("/verify")
def verify_skill_verdict(candidate_skill: str, job_skill: str, db: Session = Depends(get_db)):
    gm = SkillGraphManager(db)
    verifier = SkillVerifier(gm)
    res = verifier.verify_skill(candidate_skill, job_skill)
    return res
