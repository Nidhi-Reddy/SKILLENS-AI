import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.database.session import Base
from backend.database.models import UserDB, CandidateDB, JobDB, CompanyDB, ApplicationDB, RecruiterQuestionPoolDB
from backend.auth.security import create_token, decode_token, verify_company_access

def test_tenant_isolation_and_rbac(tmp_path):
    db_path = tmp_path / "test_rbac.db"
    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()

    # Create Companies
    c1 = CompanyDB(id="comp_a", name="Company A")
    c2 = CompanyDB(id="comp_b", name="Company B")
    db.add_all([c1, c2])

    # Create Users
    u_cand_a = UserDB(id="user_cand_a", email="cand.a@example.com", name="Candidate A", role="CANDIDATE")
    u_cand_b = UserDB(id="user_cand_b", email="cand.b@example.com", name="Candidate B", role="CANDIDATE")
    u_rec_a = UserDB(id="user_rec_a", email="rec.a@example.com", name="Recruiter A", role="RECRUITER", company_id="comp_a")
    u_rec_b = UserDB(id="user_rec_b", email="rec.b@example.com", name="Recruiter B", role="RECRUITER", company_id="comp_b")
    db.add_all([u_cand_a, u_cand_b, u_rec_a, u_rec_b])

    # Create Candidate Profiles
    cand_a = CandidateDB(id="cand_a", user_id="user_cand_a", name="Candidate A", email="cand.a@example.com")
    cand_b = CandidateDB(id="cand_b", user_id="user_cand_b", name="Candidate B", email="cand.b@example.com")
    db.add_all([cand_a, cand_b])

    # Create Jobs
    job_a = JobDB(id="job_a", company_id="comp_a", title="Job A")
    job_b = JobDB(id="job_b", company_id="comp_b", title="Job B")
    db.add_all([job_a, job_b])

    db.commit()

    # Test 1: Verify token encoding/decoding
    token = create_token("user_rec_a", "RECRUITER", "comp_a")
    payload = decode_token(token)
    assert payload["sub"] == "user_rec_a"
    assert payload["company_id"] == "comp_a"

    # Test 2: Recruiter A accessing Company A (Valid)
    verify_company_access(u_rec_a, "comp_a")

    # Test 3: Recruiter A attempting to access Company B (Must throw HTTP 403 Forbidden)
    with pytest.raises(Exception) as exc_info:
        verify_company_access(u_rec_a, "comp_b")
    assert "Forbidden" in str(exc_info.value)

    db.close()
