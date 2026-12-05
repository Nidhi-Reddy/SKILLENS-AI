from sqlalchemy import Column, Integer, String, Float, Text, JSON, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from backend.database.session import Base

class UserDB(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    name = Column(String, index=True)
    hashed_password = Column(String)
    role = Column(String, index=True)  # CANDIDATE, RECRUITER, COMPANY_ADMIN, PLATFORM_ADMIN
    company_id = Column(String, ForeignKey("companies.id"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    recruiter_profile = relationship("RecruiterProfileDB", back_populates="user", uselist=False)
    candidate_profile = relationship("CandidateDB", back_populates="user", uselist=False)


class CompanyDB(Base):
    __tablename__ = "companies"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    industry = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    logo = Column(String, nullable=True)
    settings_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    recruiters = relationship("RecruiterProfileDB", back_populates="company")
    jobs = relationship("JobDB", back_populates="company")


class RecruiterProfileDB(Base):
    __tablename__ = "recruiter_profiles"

    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), index=True)
    company_id = Column(String, ForeignKey("companies.id"), index=True)
    title = Column(String, nullable=True)
    permissions_json = Column(JSON, nullable=True)

    user = relationship("UserDB", back_populates="recruiter_profile")
    company = relationship("CompanyDB", back_populates="recruiters")


class CandidateDB(Base):
    __tablename__ = "candidates"

    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=True, index=True)
    name = Column(String, index=True)
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    file_path = Column(String, nullable=True)
    file_type = Column(String, nullable=True)
    raw_text = Column(Text, nullable=True)
    canonical_data = Column(JSON, nullable=True)
    headline = Column(String, nullable=True)
    is_discoverable = Column(Boolean, default=True)  # recruiters can find this profile in Talent Search
    resume_uploaded_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("UserDB", back_populates="candidate_profile")
    states = relationship("CandidateStateDB", back_populates="candidate", cascade="all, delete-orphan")
    evidences = relationship("EvidenceDB", back_populates="candidate", cascade="all, delete-orphan")
    applications = relationship("ApplicationDB", back_populates="candidate", cascade="all, delete-orphan")


class JobDB(Base):
    __tablename__ = "jobs"

    id = Column(String, primary_key=True, index=True)
    company_id = Column(String, ForeignKey("companies.id"), nullable=True, index=True)
    created_by_recruiter_id = Column(String, ForeignKey("recruiter_profiles.id"), nullable=True)
    title = Column(String, index=True)
    department = Column(String, nullable=True)
    location = Column(String, default="Remote")
    employment_type = Column(String, default="Full-time")
    status = Column(String, default="ACTIVE")  # ACTIVE, DRAFT, ARCHIVED
    raw_description = Column(Text, nullable=True)
    canonical_requirements = Column(JSON, nullable=True)
    experience_years = Column(Float, default=2.0)
    salary_range = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    company = relationship("CompanyDB", back_populates="jobs")
    applications = relationship("ApplicationDB", back_populates="job", cascade="all, delete-orphan")


class ApplicationDB(Base):
    __tablename__ = "applications"

    id = Column(String, primary_key=True, index=True)
    candidate_id = Column(String, ForeignKey("candidates.id"), index=True)
    job_id = Column(String, ForeignKey("jobs.id"), index=True)
    company_id = Column(String, ForeignKey("companies.id"), index=True)
    status = Column(String, default="APPLIED")  # SAVED, APPLIED, SHORTLISTED, INTERVIEW, REJECTED, OFFER
    recruiter_notes = Column(Text, nullable=True)  # PRIVATE to recruiter/company!
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    candidate = relationship("CandidateDB", back_populates="applications")
    job = relationship("JobDB", back_populates="applications")


class CandidateStateDB(Base):
    __tablename__ = "candidate_states"

    id = Column(Integer, primary_key=True, autoincrement=True)
    candidate_id = Column(String, ForeignKey("candidates.id"), index=True)
    skill_name = Column(String, index=True)
    possession_probability = Column(Float, default=0.5)
    proficiency = Column(Float, default=0.5)
    evidence_strength = Column(Float, default=0.0)
    uncertainty = Column(Float, default=0.5)
    verification_status = Column(String, default="UNVERIFIED")  # UNVERIFIED, VERIFIED, CONTRADICTED, PARTIAL
    requirement_relevance = Column(Float, default=0.0)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    candidate = relationship("CandidateDB", back_populates="states")


class CandidateStateHistoryDB(Base):
    __tablename__ = "candidate_state_histories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    candidate_id = Column(String, ForeignKey("candidates.id"), index=True)
    skill_name = Column(String, index=True)
    before_proficiency = Column(Float)
    after_proficiency = Column(Float)
    before_uncertainty = Column(Float)
    after_uncertainty = Column(Float)
    trigger_evidence_id = Column(String, nullable=True)
    reason = Column(Text)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    version = Column(String, default="v1.0")


class EvidenceDB(Base):
    __tablename__ = "evidences"

    id = Column(String, primary_key=True, index=True)
    candidate_id = Column(String, ForeignKey("candidates.id"), index=True)
    skill_name = Column(String, index=True)
    source_type = Column(String)  # RESUME_TEXT, PROJECT, EXPERIENCE, CERTIFICATION, EDUCATION, INTERVIEW, LEARNING_ASSESSMENT, INFERRED, GRAPH
    source_text = Column(Text)
    page = Column(Integer, nullable=True)
    bounding_box_json = Column(JSON, nullable=True)
    confidence = Column(Float, default=0.8)
    model_version = Column(String, default="v1.0")
    verification_status = Column(String, default="UNVERIFIED")
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    candidate = relationship("CandidateDB", back_populates="evidences")


class SkillNodeDB(Base):
    __tablename__ = "skill_nodes"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    category = Column(String, index=True)
    node_type = Column(String)
    description = Column(Text, nullable=True)
    metadata_json = Column(JSON, nullable=True)


class SkillEdgeDB(Base):
    __tablename__ = "skill_edges"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_id = Column(String, ForeignKey("skill_nodes.id"), index=True)
    target_id = Column(String, ForeignKey("skill_nodes.id"), index=True)
    edge_type = Column(String)
    weight = Column(Float, default=1.0)
    metadata_json = Column(JSON, nullable=True)


class RecruiterQuestionPoolDB(Base):
    __tablename__ = "recruiter_question_pool"

    id = Column(String, primary_key=True, index=True)
    company_id = Column(String, ForeignKey("companies.id"), index=True)
    target_skill = Column(String, index=True)
    question_text = Column(Text)
    reliability = Column(Float, default=0.9)
    expected_unc_red = Column(Float, default=0.4)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class LearningAssessmentDB(Base):
    __tablename__ = "learning_assessments"

    id = Column(String, primary_key=True, index=True)
    candidate_id = Column(String, ForeignKey("candidates.id"), index=True)
    skill_name = Column(String, index=True)
    quiz_score = Column(Float)
    completed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class InterviewSessionDB(Base):
    __tablename__ = "interview_sessions"

    id = Column(String, primary_key=True, index=True)
    candidate_id = Column(String, ForeignKey("candidates.id"), index=True)
    job_id = Column(String, ForeignKey("jobs.id"), index=True)
    current_target_skill = Column(String, nullable=True)
    status = Column(String, default="ACTIVE")
    questions_answers_json = Column(JSON, default=list)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class CandidateMatchDB(Base):
    __tablename__ = "candidate_matches"

    id = Column(String, primary_key=True, index=True)
    candidate_id = Column(String, ForeignKey("candidates.id"), index=True)
    job_id = Column(String, ForeignKey("jobs.id"), index=True)
    fit_score = Column(Float)
    breakdown_json = Column(JSON)
    percentile_rank = Column(Float, default=0.0)
    explanation = Column(Text)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class HistoricalClusterDB(Base):
    __tablename__ = "historical_clusters"

    id = Column(String, primary_key=True, index=True)
    job_role = Column(String, index=True)
    cluster_id = Column(Integer)
    label = Column(String)
    sample_count = Column(Integer, default=0)
    skill_stats_json = Column(JSON)


class MetricsLogDB(Base):
    __tablename__ = "metrics_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    category = Column(String, index=True)
    metric_name = Column(String, index=True)
    value = Column(Float)
    details_json = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class AcademyAttemptDB(Base):
    __tablename__ = "academy_attempts"

    id = Column(String, primary_key=True, index=True)
    candidate_id = Column(String, ForeignKey("candidates.id"), index=True)
    skill_name = Column(String, index=True)
    level = Column(Integer, default=1)
    score = Column(Float, default=0.0)
    passed = Column(Boolean, default=False)
    xp_earned = Column(Integer, default=0)
    seconds_taken = Column(Integer, nullable=True)
    answers_json = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class TrackerEntryDB(Base):
    """Candidate-owned job tracker (applications made anywhere, not only on the platform)."""
    __tablename__ = "tracker_entries"

    id = Column(String, primary_key=True, index=True)
    candidate_id = Column(String, ForeignKey("candidates.id"), index=True)
    company = Column(String)
    role = Column(String)
    url = Column(String, nullable=True)
    status = Column(String, default="SAVED")  # SAVED, APPLIED, INTERVIEW, OFFER, REJECTED
    notes = Column(Text, nullable=True)
    location = Column(String, nullable=True)
    applied_on = Column(String, nullable=True)
    job_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class UxEventDB(Base):
    __tablename__ = "ux_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String, index=True)
    user_id = Column(String, nullable=True, index=True)
    role = Column(String, nullable=True)
    event_type = Column(String, index=True)  # page_view, click, error, task_start, task_end, api_error
    page = Column(String, index=True, nullable=True)
    target = Column(String, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    success = Column(Boolean, nullable=True)
    meta_json = Column(JSON, nullable=True)
    ts = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)


class SusResponseDB(Base):
    __tablename__ = "sus_responses"

    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, nullable=True, index=True)
    role = Column(String, nullable=True)
    answers_json = Column(JSON)
    score = Column(Float)
    comments = Column(Text, nullable=True)
    ts = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class HeuristicEvalDB(Base):
    __tablename__ = "heuristic_evals"

    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, nullable=True, index=True)
    ratings_json = Column(JSON)
    score = Column(Float)
    ts = Column(DateTime, default=lambda: datetime.now(timezone.utc))
