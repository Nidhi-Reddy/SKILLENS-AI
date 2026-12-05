from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.database.session import get_db
from backend.seed_data import seed_database

router = APIRouter(prefix="/seed", tags=["Seed Data"])

@router.post("")
def load_demo_data(db: Session = Depends(get_db)):
    """Loads rich synthetic demo data (10 candidates, 3 jobs, skill graph, historical clusters)."""
    seed_database(db)
    return {
        "status": "SUCCESS",
        "message": "Demo data loaded successfully into SKILL LENS AI platform.",
        "candidates_seeded": 10,
        "jobs_seeded": 3,
        "graph_nodes_seeded": 23
    }
