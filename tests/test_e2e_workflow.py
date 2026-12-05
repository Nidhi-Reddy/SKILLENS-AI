import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.database.session import Base
from backend.database.models import CandidateDB, JobDB, CandidateStateDB, EvidenceDB
from backend.document.parser import DocumentParser
from backend.document.canonical_builder import CanonicalBuilder
from backend.algorithms.skill_graph.graph_manager import SkillGraphManager
from backend.algorithms.retrieval.adaptive_retrieval import AdaptiveGraphRetrieval
from backend.algorithms.verifier.skill_verifier import SkillVerifier
from backend.algorithms.candidate_state.capability_state import CandidateCapabilityStateManager
from backend.algorithms.gap_engine.gap_calculator import GapEngine
from backend.algorithms.gap_engine.missing_target import MissingTargetEngine
from backend.algorithms.interview.info_value import InformationValueEngine
from backend.algorithms.interview.confidence_update import ConfidenceUpdateEngine
from backend.algorithms.ranking.candidate_ranker import CandidateRanker
from backend.metrics.software_metrics import SoftwareMetricsCalculator
from ml.evaluation.baselines import BaselineComparisonEngine

def test_full_26_step_end_to_end_workflow(tmp_path):
    # Setup test database
    db_path = tmp_path / "test_e2e.db"
    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()

    # Step 1: Create Sample Resume File
    resume_file = tmp_path / "alex_rivera_resume.txt"
    resume_file.write_text("""
Dr. Alex Rivera
Email: alex.rivera@example.com
Summary: Staff AI Research Scientist with expertise in Python, PyTorch deep learning models, Transformers, and System Design.
Education: Ph.D. in Computer Science from MIT (2020)
Experience: Senior AI Scientist at AI Labs. Developed large language models and PyTorch pipelines.
Skills: Python, PyTorch, Transformers, System Design, Docker, SQL
    """)

    # Step 2: Document Processing & Token Extraction
    raw_text, tokens = DocumentParser.parse_document(str(resume_file))
    assert "PyTorch" in raw_text
    assert len(tokens) > 0

    # Step 3: Canonical Resume & Evidence Provenance Building
    canonical = CanonicalBuilder.build_canonical_resume("cand_test_alex", "Dr. Alex Rivera", raw_text, tokens)
    assert canonical.candidate_id == "cand_test_alex"
    assert len(canonical.skills) >= 4
    assert len(canonical.evidences) >= 4

    # Step 4: Skill Graph Setup & Seed
    gm = SkillGraphManager(db)
    gm.add_node("Python", "Python", "Language", "SKILL")
    gm.add_node("PyTorch", "PyTorch", "ML", "SKILL")
    gm.add_node("Transformers", "Transformers", "ML", "SKILL")
    gm.add_edge("Python", "PyTorch", "PREREQUISITE_OF", 1.0)
    gm.add_edge("PyTorch", "Transformers", "PREREQUISITE_OF", 1.0)

    # Step 5: Adaptive Retrieval with Degree Correction
    retriever = AdaptiveGraphRetrieval(gm)
    retrieved = retriever.retrieve_candidate_skills_for_requirement("Transformers", [{"name": "PyTorch", "confidence": 0.9, "proficiency": 0.8}])
    assert len(retrieved) > 0
    assert "degree_penalty" in retrieved[0]

    # Step 6: Verifier Evaluation
    verifier = SkillVerifier(gm)
    verdict = verifier.verify_skill("PyTorch", "PyTorch")
    assert verdict.verdict == "ACCEPT"

    # Step 7: Capability State Initialization
    state_mgr = CandidateCapabilityStateManager(db)
    for sk in canonical.skills:
        state_mgr.get_or_create_state("cand_test_alex", sk.name, initial_prob=0.8, initial_prof=0.7)

    # Step 8: Job Requirements & Gap Severity Calculation
    from backend.models.schemas import JobRequirementSkill
    job_reqs = [
        JobRequirementSkill(name="Python", importance=1.0, minimum_proficiency=0.8, is_required=True),
        JobRequirementSkill(name="PyTorch", importance=0.9, minimum_proficiency=0.8, is_required=True),
        JobRequirementSkill(name="Transformers", importance=0.95, minimum_proficiency=0.8, is_required=True)
    ]
    
    states = state_mgr.get_all_candidate_states("cand_test_alex")
    gap_engine = GapEngine(gm)
    gaps = gap_engine.calculate_gaps(job_reqs, states)
    assert len(gaps) == 3

    # Step 9: Missing Target Engine
    missing_target = MissingTargetEngine.identify_missing_target(gaps, canonical.evidences)
    assert missing_target is not None

    # Step 10: Information Value Question Selection
    target_gap = gaps[0]
    question = InformationValueEngine.select_best_question(target_gap.skill_name, target_gap)
    assert question is not None
    assert question.info_value_score > 0.0

    # Step 11: Candidate Answer Submission & Bayesian Confidence Update
    answer = "In PyTorch, autograd builds a dynamic computational graph during forward pass. Backward pass computes gradients via backward()."
    db_state, update_log = ConfidenceUpdateEngine.process_interview_answer(
        candidate_id="cand_test_alex",
        target_skill=target_gap.skill_name,
        question_text=question.question_text,
        user_answer=answer,
        db_session=db
    )
    assert update_log.after_proficiency >= update_log.before_proficiency

    # Step 12: Candidate Fit Ranking
    updated_states = state_mgr.get_all_candidate_states("cand_test_alex")
    ranking = CandidateRanker.rank_candidate("cand_test_alex", "Dr. Alex Rivera", job_reqs, updated_states, gaps)
    assert ranking.fit_score > 50.0

    # Step 13: Software Metrics & Baselines Verification
    code_metrics = SoftwareMetricsCalculator.calculate_codebase_metrics("backend")
    assert code_metrics["maintainability_index"] > 20.0  # rank A on the 0-100 MI scale

    baselines = BaselineComparisonEngine.execute_full_experiment_benchmark(
        ["Python", "PyTorch"], raw_text, ["Python", "PyTorch"]
    )
    assert len(baselines) == 3
    assert all(0.0 <= b["match_ratio"] <= 1.0 for b in baselines)

    db.close()
