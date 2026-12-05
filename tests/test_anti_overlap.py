import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.database.session import Base
from backend.database.models import RecruiterQuestionPoolDB
from backend.algorithms.interview.anti_overlap import AntiOverlapQuestionProtection

def test_anti_overlap_protection(tmp_path):
    db_path = tmp_path / "test_ao.db"
    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()

    # Add recruiter private question
    rq = RecruiterQuestionPoolDB(
        id="rq1",
        company_id="comp_techcorp",
        target_skill="Python",
        question_text="How do you manage memory and handle concurrency (GIL, asyncio, multiprocessing) in high-throughput Python backend microservices?"
    )
    db.add(rq)
    db.commit()

    # Test identical / highly similar candidate practice question (Must be blocked)
    practice_q_leaked = "How do you manage memory and handle concurrency (GIL, asyncio, multiprocessing) in high-throughput Python backend microservices?"
    is_valid, reason = AntiOverlapQuestionProtection.filter_candidate_question(practice_q_leaked, "comp_techcorp", db, similarity_threshold=0.65)
    assert is_valid is False
    assert "filtered" in reason

    # Test different educational candidate practice question (Must be allowed)
    practice_q_valid = "What is the difference between Python list comprehensions and generator expressions?"
    is_valid_allowed, _ = AntiOverlapQuestionProtection.filter_candidate_question(practice_q_valid, "comp_techcorp", db, similarity_threshold=0.65)
    assert is_valid_allowed is True

    db.close()
