from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from backend.database.session import Base
from backend.database.models import CandidateDB, CandidateStateDB, EvidenceDB
from backend.algorithms.academy.academy_engine import SkillLensAcademyEngine
from backend.algorithms.academy import question_bank as qb


def _answers(skill, level):
    bank = qb.bank_for(skill, "Programming Languages")
    return {q["id"]: q["options"][q["answer"]] for q in qb.level_questions(bank, level)}


def test_academy_levels_unlock_and_create_evidence(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'academy.db'}")
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine)()
    db.add(CandidateDB(id="cand_t", name="T", email="t@example.com"))
    db.add(CandidateStateDB(candidate_id="cand_t", skill_name="Python", possession_probability=0.6, proficiency=0.5,
                            evidence_strength=0.4, uncertainty=0.5, verification_status="UNVERIFIED"))
    db.commit()

    # level 2 is locked until level 1 is passed
    try:
        SkillLensAcademyEngine.start_level("cand_t", "Python", 2, db)
        assert False, "level 2 should be locked"
    except PermissionError:
        pass

    res = SkillLensAcademyEngine.submit_level("cand_t", "Python", 1, _answers("Python", 1), 30, db)
    assert res["passed"] and res["score"] == 1.0 and res["xp_earned"] > 0
    res2 = SkillLensAcademyEngine.submit_level("cand_t", "Python", 2, _answers("Python", 2), 45, db)
    assert res2["state"]["after"]["status"] == "VERIFIED"
    assert res2["state"]["after"]["proficiency"] > res2["state"]["before"]["proficiency"]

    ev = db.query(EvidenceDB).filter(EvidenceDB.candidate_id == "cand_t", EvidenceDB.source_type == "LEARNING_ASSESSMENT").count()
    assert ev == 2
    ov = SkillLensAcademyEngine.overview("cand_t", db)
    assert ov["skills"][0]["levels_cleared"] == 2 and ov["xp"] > 0
    db.close()


def test_question_bank_is_well_formed():
    for bank in list(qb.SKILL_BANK.values()) + list(qb.CATEGORY_BANK.values()):
        for x in bank:
            assert 0 <= x["answer"] < len(x["options"])
            assert len(set(x["options"])) == len(x["options"])
