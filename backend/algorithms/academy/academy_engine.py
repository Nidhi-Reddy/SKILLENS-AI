import random
import uuid
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.database.models import CandidateStateDB, CandidateStateHistoryDB, EvidenceDB, LearningAssessmentDB, AcademyAttemptDB
from backend.algorithms.candidate_state.capability_state import CandidateCapabilityStateManager
from backend.algorithms.academy import question_bank as qb
from ml.extraction.skill_taxonomy import category_for

XP_PER_PLAYER_LEVEL = 250


def _has_boss(attempts: List[AcademyAttemptDB]) -> bool:
    for a in attempts:
        if a.passed and a.level >= 3 and (a.xp_earned or 0) >= 200:
            return True
    return False


def _has_perfect(attempts: List[AcademyAttemptDB]) -> bool:
    for a in attempts:
        if a.score >= 0.999:
            return True
    return False


def _badge_list(attempts: List[AcademyAttemptDB], verified_count: int) -> List[Dict[str, Any]]:
    passed = [a for a in attempts if a.passed]
    skills_l1 = {a.skill_name for a in passed if a.level >= 1}
    defs = [
        ("first_steps", "First Steps", "Pass your first assessment.", len(passed) >= 1),
        ("polyglot", "Polyglot", "Pass Level 1 in three different skills.", len(skills_l1) >= 3),
        ("perfectionist", "Perfectionist", "Score 100% on any level.", _has_perfect(attempts)),
        ("boss_slayer", "Boss Slayer", "Clear a Boss Round.", _has_boss(attempts)),
        ("verified_pro", "Verified Pro", "Have three skills verified by assessments.", verified_count >= 3),
        ("streak_3", "On a Roll", "Practise three days in a row.", _streak(attempts) >= 3),
    ]
    return [{"id": i, "name": n, "description": d, "earned": e} for i, n, d, e in defs]


def _streak(attempts: List[AcademyAttemptDB]) -> int:
    days = sorted({a.created_at.date() for a in attempts if a.created_at}, reverse=True)
    if not days:
        return 0
    today = datetime.now(timezone.utc).date()
    if days[0] < today - timedelta(days=1):
        return 0
    streak, cur = 1, days[0]
    for d in days[1:]:
        if d == cur - timedelta(days=1):
            streak += 1
            cur = d
        else:
            break
    return streak


def _build_skill_summary(st: CandidateStateDB, by_skill: Dict[str, List[AcademyAttemptDB]]) -> Dict[str, Any]:
    cat = category_for(st.skill_name)
    bank = qb.bank_for(st.skill_name, cat)
    atts = by_skill.get(st.skill_name.lower(), [])
    passed_levels = {a.level for a in atts if a.passed}
    total_levels = qb.max_level(bank)
    cleared = 0
    while (cleared + 1) in passed_levels:
        cleared += 1
    return {
        "name": st.skill_name, "category": cat, "proficiency": round(st.proficiency, 2), "uncertainty": round(st.uncertainty, 2),
        "verification_status": st.verification_status, "bank": bank["source"], "bank_label": bank["label"],
        "total_levels": total_levels, "levels_cleared": cleared, "attempts": len(atts),
        "best_score": round(max((a.score for a in atts), default=0.0), 2)
    }


def _build_level_info(lv: int, bank: Dict[str, Any], atts: List[AcademyAttemptDB], passed_levels: set) -> Dict[str, Any]:
    boss = lv > qb.top_level(bank)
    la = [a for a in atts if a.level == lv]
    return {
        "level": lv, "name": qb.level_name(bank, lv), "boss": boss,
        "question_count": len(qb.level_questions(bank, lv)), "xp_reward": qb.LEVEL_XP[4 if boss else lv],
        "time_limit_seconds": qb.BOSS_TIME_SECONDS if boss else None,
        "unlocked": lv == 1 or (lv - 1) in passed_levels, "passed": lv in passed_levels,
        "best_score": round(max((a.score for a in la), default=0.0), 2), "attempts": len(la)
    }


def _grade_level(questions: List[Dict[str, Any]], answers: Dict[str, str]) -> tuple[List[Dict[str, Any]], int, float]:
    results, correct = [], 0
    for x in questions:
        right = x["options"][x["answer"]]
        chosen = answers.get(x["id"])
        ok = (chosen == right)
        if ok:
            correct += 1
        results.append({
            "id": x["id"], "question": x["question"], "code": x["code"],
            "chosen": chosen, "correct_answer": right, "correct": ok, "explanation": x["explanation"]
        })
    score = round(correct / float(len(questions)), 2) if questions else 0.0
    return results, correct, score


def _compute_xp(score: float, passed: bool, was_passed: bool, base_xp: int) -> int:
    if not (passed or score >= 0.4):
        return 0
    multiplier = 1.0 if not was_passed else 0.35
    return int(round(base_xp * score * multiplier))


def _update_passed_state(st: CandidateStateDB, score: float, level: int, lv: Dict[str, Any], skill: str, candidate_id: str, db: Session) -> tuple[str, str]:
    target = qb.LEVEL_TARGET_PROFICIENCY[4 if lv["boss"] else level]
    st.proficiency = min(0.97, max(st.proficiency, target * (0.85 + 0.15 * score)))
    st.possession_probability = max(st.possession_probability, 0.9 if level >= 2 else 0.75)
    st.uncertainty = max(0.05, st.uncertainty * (1.0 - 0.45 * score))
    st.evidence_strength = min(1.0, st.evidence_strength + 0.2 * score)
    if level >= 2 or lv["boss"]:
        st.verification_status = "VERIFIED"
    elif st.verification_status in ("UNVERIFIED", "CONTRADICTED"):
        st.verification_status = "PARTIAL"
    ev_id = f"ev_acad_{uuid.uuid4().hex[:8]}"
    db.add(EvidenceDB(
        id=ev_id, candidate_id=candidate_id, skill_name=skill, source_type="LEARNING_ASSESSMENT",
        source_text=f"Scored {int(score * 100)}% on the {skill} {lv['name']} assessment (level {level}) in SkillLens Academy.",
        confidence=round(min(0.98, 0.6 + 0.4 * score), 2), verification_status=st.verification_status
    ))
    return f"Passed {skill} {lv['name']} (level {level}) with {int(score * 100)}%.", ev_id


def _update_failed_state(st: CandidateStateDB, score: float, level: int, lv: Dict[str, Any], skill: str) -> Optional[str]:
    if score < 0.4 and level <= 2 and st.proficiency >= 0.6 and st.verification_status != "VERIFIED":
        st.verification_status = "CONTRADICTED"
        st.proficiency = round(st.proficiency * 0.85, 4)
        st.uncertainty = min(0.9, st.uncertainty + 0.1)
        return f"Scored {int(score * 100)}% on a {skill} {lv['name']} assessment, which does not support the resume claim."
    return None


def _group_attempts_by_skill(attempts: List[AcademyAttemptDB]) -> Dict[str, List[AcademyAttemptDB]]:
    by_skill: Dict[str, List[AcademyAttemptDB]] = {}
    for a in attempts:
        by_skill.setdefault(a.skill_name.lower(), []).append(a)
    return by_skill


def _format_recent_attempts(attempts: List[AcademyAttemptDB]) -> List[Dict[str, Any]]:
    recent = []
    top_attempts = sorted(attempts, key=lambda a: a.created_at, reverse=True)[:8]
    for a in top_attempts:
        recent.append({
            "skill": a.skill_name, "level": a.level, "score": round(a.score, 2),
            "passed": bool(a.passed), "xp": a.xp_earned, "at": a.created_at.isoformat()
        })
    return recent


def _find_level(detail: dict, level: int):
    for l in detail.get("levels", []):
        if l["level"] == level:
            return l
    return None


def _record_attempt(candidate_id: str, skill: str, level: int, score: float, passed: bool, xp: int, seconds: Optional[int], answers: Dict[str, str], db: Session):
    db.add(AcademyAttemptDB(
        id=f"att_{uuid.uuid4().hex[:10]}", candidate_id=candidate_id, skill_name=skill, level=level, score=score,
        passed=passed, xp_earned=xp, seconds_taken=seconds, answers_json=answers
    ))
    db.add(LearningAssessmentDB(id=f"la_{uuid.uuid4().hex[:8]}", candidate_id=candidate_id, skill_name=skill, quiz_score=score))


class SkillLensAcademyEngine:
    # ---------------------------------------------------------------- overview
    @staticmethod
    def overview(candidate_id: str, db: Session) -> Dict[str, Any]:
        states = db.query(CandidateStateDB).filter(CandidateStateDB.candidate_id == candidate_id).all()
        attempts = db.query(AcademyAttemptDB).filter(AcademyAttemptDB.candidate_id == candidate_id).all()
        by_skill = _group_attempts_by_skill(attempts)
        sorted_states = sorted(states, key=lambda s: (-s.possession_probability, s.skill_name))
        skills = [_build_skill_summary(st, by_skill) for st in sorted_states]
        xp = sum(a.xp_earned or 0 for a in attempts)
        verified = sum(1 for s in states if s.verification_status == "VERIFIED")
        recent = _format_recent_attempts(attempts)
        return {"xp": xp, "player_level": 1 + xp // XP_PER_PLAYER_LEVEL, "xp_into_level": xp % XP_PER_PLAYER_LEVEL, "xp_per_level": XP_PER_PLAYER_LEVEL,
                "streak_days": _streak(attempts), "skills": skills, "badges": _badge_list(attempts, verified), "recent": recent}

    # ----------------------------------------------------------- skill details
    @staticmethod
    def skill_detail(candidate_id: str, skill: str, db: Session) -> Dict[str, Any]:
        cat = category_for(skill)
        bank = qb.bank_for(skill, cat)
        atts = db.query(AcademyAttemptDB).filter(AcademyAttemptDB.candidate_id == candidate_id,
                                                  AcademyAttemptDB.skill_name == skill).all()
        passed_levels = {a.level for a in atts if a.passed}
        levels = [_build_level_info(lv, bank, atts, passed_levels) for lv in range(1, qb.max_level(bank) + 1)]
        return {"skill": skill, "category": cat, "bank": bank["source"], "bank_label": bank["label"], "pass_mark": qb.PASS_MARK,
                "levels": levels, "resources": qb.resources_for(skill),
                "note": None if bank["source"] == "skill" else f"No dedicated {skill} question set yet, so these questions cover core {bank['label']} concepts."}

    # -------------------------------------------------------------- challenge
    @staticmethod
    def start_level(candidate_id: str, skill: str, level: int, db: Session) -> Dict[str, Any]:
        detail = SkillLensAcademyEngine.skill_detail(candidate_id, skill, db)
        lv = next((l for l in detail["levels"] if l["level"] == level), None)
        if not lv:
            raise ValueError("Unknown level.")
        if not lv["unlocked"]:
            raise PermissionError(f"Pass Level {level - 1} first to unlock this level.")
        bank = qb.bank_for(skill, detail["category"])
        qs = qb.level_questions(bank, level)
        random.shuffle(qs)
        out = []
        for x in qs:
            opts = list(x["options"])
            random.shuffle(opts)
            out.append({"id": x["id"], "question": x["question"], "code": x["code"], "options": opts})
        return {"skill": skill, "level": level, "name": lv["name"], "boss": lv["boss"], "time_limit_seconds": lv["time_limit_seconds"],
                "pass_mark": qb.PASS_MARK, "xp_reward": lv["xp_reward"], "questions": out}

    @staticmethod
    def submit_level(candidate_id: str, skill: str, level: int, answers: Dict[str, str], seconds: Optional[int], db: Session) -> Dict[str, Any]:
        detail = SkillLensAcademyEngine.skill_detail(candidate_id, skill, db)
        lv = _find_level(detail, level)
        if not lv or not lv["unlocked"]:
            raise PermissionError("This level is locked.")
        bank = qb.bank_for(skill, detail["category"])
        questions = qb.level_questions(bank, level)
        results, correct, score = _grade_level(questions, answers)
        passed = score >= qb.PASS_MARK
        base_xp = qb.LEVEL_XP[4 if lv["boss"] else level]
        xp = _compute_xp(score, passed, lv["passed"], base_xp)

        _record_attempt(candidate_id, skill, level, score, passed, xp, seconds, answers, db)
        state_change = SkillLensAcademyEngine._apply_to_state(candidate_id, skill, level, lv, score, passed, db)
        db.commit()
        ov = SkillLensAcademyEngine.overview(candidate_id, db)
        is_next_unlocked = bool(passed and not lv["boss"])
        return {"skill": skill, "level": level, "level_name": lv["name"], "score": score, "correct": correct, "total": len(questions), "passed": passed,
                "xp_earned": xp, "total_xp": ov["xp"], "player_level": ov["player_level"], "next_level_unlocked": is_next_unlocked,
                "results": results, "state": state_change, "pass_mark": qb.PASS_MARK, "resources": detail["resources"] if not passed else []}

    @staticmethod
    def _apply_to_state(candidate_id, skill, level, lv, score, passed, db: Session) -> Dict[str, Any]:
        mgr = CandidateCapabilityStateManager(db)
        mgr.get_or_create_state(candidate_id, skill, initial_prob=0.3, initial_prof=0.2, evidence_strength=0.1)
        st = db.query(CandidateStateDB).filter(CandidateStateDB.candidate_id == candidate_id, CandidateStateDB.skill_name == skill).first()
        before = {"proficiency": round(st.proficiency, 2), "uncertainty": round(st.uncertainty, 2), "status": st.verification_status}
        if passed:
            reason, ev_id = _update_passed_state(st, score, level, lv, skill, candidate_id, db)
        else:
            reason = _update_failed_state(st, score, level, lv, skill)
            ev_id = None
        after = {"proficiency": round(st.proficiency, 2), "uncertainty": round(st.uncertainty, 2), "status": st.verification_status}
        if reason:
            db.add(CandidateStateHistoryDB(candidate_id=candidate_id, skill_name=skill, before_proficiency=before["proficiency"], after_proficiency=after["proficiency"],
                                           before_uncertainty=before["uncertainty"], after_uncertainty=after["uncertainty"], trigger_evidence_id=ev_id, reason=reason, version="v2.0"))
        return {"before": before, "after": after}

    # ------------------------------------------- backwards-compatible helpers
    @staticmethod
    def get_lesson_for_skill(skill_name: str) -> Dict[str, Any]:
        bank = qb.bank_for(skill_name, category_for(skill_name))
        return {"title": f"{skill_name} assessment", "description": f"Assessment covering {bank['label']}.", "quiz": [
            {"id": x["id"], "question": x["question"], "options": x["options"], "correct_option": x["answer"]} for x in bank["questions"] if x["level"] == 1]}

    @staticmethod
    def submit_quiz_assessment(candidate_id: str, skill_name: str, selected_options: List[int], db_session: Session) -> Dict[str, Any]:
        lesson = SkillLensAcademyEngine.get_lesson_for_skill(skill_name)
        quiz = lesson["quiz"]
        answers = {q_["id"]: q_["options"][selected_options[i]] for i, q_ in enumerate(quiz) if i < len(selected_options) and 0 <= selected_options[i] < len(q_["options"])}
        res = SkillLensAcademyEngine.submit_level(candidate_id, skill_name, 1, answers, None, db_session)
        return {"status": "COMPLETED", "score": res["score"], "quiz_passed": res["passed"],
                "updated_proficiency": res["state"]["after"]["proficiency"], "updated_uncertainty": res["state"]["after"]["uncertainty"]}
