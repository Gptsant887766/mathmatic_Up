"""Unit tests for every tool's business logic against PostgreSQL."""

from __future__ import annotations

from datetime import timedelta

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from sqlalchemy import func, select

from app import services as svc
from app.db import session_scope
from app.models import Mistake, Question, RevisionItem, StudySession, Test, TopicProgress
from app.schemas import AuthoredMCQ, ProfileUpdate, ScheduleBlock


def _answer_all(test_id: int, pick) -> dict[int, str]:
    with session_scope() as s:
        t = s.get(Test, test_id)
        return {it.position: pick(it) for it in t.items}


def right(it):
    return "ABCD"[it.question.correct_index]


def wrong(it):
    return "ABCD"[(it.question.correct_index + 1) % 4]


# ---- get_student_profile
def test_default_profile(db):
    p = svc.get_student_profile(db)
    assert p.exam == "UP TGT Mathematics 2026"
    assert p.level == "Beginner / Weak" and p.daily_hours == 8 and p.language == "Hinglish"
    assert p.learning_style == "Detailed step-by-step teaching"
    assert p.goal == "Complete syllabus and exam-level preparation."
    assert [b["minutes"] for b in p.daily_schedule] == [120, 120, 120, 60, 60]


def test_profile_update_persists():
    with session_scope() as s:
        svc.get_student_profile(s, ProfileUpdate(language="English", daily_hours=6))
    with session_scope() as s:
        p = svc.get_student_profile(s)
    assert p.language == "English" and p.daily_hours == 6


# ---- explain_topic
def test_explain_topic_returns_15_steps_and_marks_started(db):
    plan = svc.explain_topic(db, "Quadratic Equations")
    assert plan.topic_code == "quadratic_equations"
    assert [s.name for s in plan.lesson_sequence][:2] == ["Introduction", "Basic concept"]
    assert plan.lesson_sequence[-1].name == "Interactive test" and len(plan.lesson_sequence) == 15
    assert any("b^2 - 4ac" in f.formula for f in plan.key_formulas)
    assert plan.common_mistakes and plan.mcq_generator_available
    db.flush()
    row = db.scalar(select(TopicProgress).where(TopicProgress.topic_code == "quadratic_equations"))
    assert row.status == "in_progress"


def test_explain_topic_by_requested_name_and_unknown(db):
    assert svc.explain_topic(db, "HP").topic_code == "harmonic_progression"
    with pytest.raises(ToolError):
        svc.explain_topic(db, "cricket scores")


# ---- generate_mcqs + duplicate checking
def test_generate_mcqs_hides_answers(db):
    paper = svc.generate_mcqs(db, "logarithms", count=6, difficulty="mixed", seed=1)
    assert len(paper.questions) == 6
    dumped = paper.model_dump()
    for q in dumped["questions"]:
        assert set(q) == {"number", "question", "options", "difficulty", "topic_code"}
        assert list(q["options"]) == ["A", "B", "C", "D"]
    assert {q.difficulty for q in paper.questions} == {"easy", "moderate", "exam"}


def test_no_question_is_ever_repeated():
    stems = set()
    for i in range(8):
        with session_scope() as s:
            paper = svc.generate_mcqs(s, "simple_interest", count=10, difficulty="easy", seed=42)  # same seed on purpose
            for q in paper.questions:
                assert q.question not in stems
                stems.add(q.question)
    with session_scope() as s:
        n = s.scalar(select(func.count()).select_from(Question))
        fps = s.scalar(select(func.count(func.distinct(Question.fingerprint))))
    assert n == fps == len(stems)


def _authored(stem="What is the value of 2 + 2 in base ten arithmetic?"):
    return AuthoredMCQ(stem=stem, options=["3", "4", "5", "6"], correct_option="B", solution_steps=["2 + 2 = 4"],
                       option_explanations=["no", "yes", "no", "no"], difficulty="easy")


def test_authored_questions_are_stored_and_duplicates_rejected():
    with session_scope() as s:
        paper = svc.generate_mcqs(s, "group_theory", questions=[_authored()])
        assert len(paper.questions) == 1
    with session_scope() as s, pytest.raises(ToolError, match="already asked"):
        svc.generate_mcqs(s, "group_theory", questions=[_authored("  WHAT is the value of 2 + 2   in base ten arithmetic? ")])


def test_topic_without_generator_asks_for_authored_questions(db):
    with pytest.raises(ToolError, match="questions"):
        svc.generate_mcqs(db, "group_theory", count=3)


def test_authored_mcq_validation():
    with pytest.raises(ValueError):
        AuthoredMCQ(stem="Duplicate options question here?", options=["1", "1", "2", "3"], correct_option="A",
                    solution_steps=["x"], option_explanations=["a", "b", "c", "d"])


# ---- evaluate_test
def test_evaluate_scoring_and_mistakes():
    with session_scope() as s:
        paper = svc.generate_mcqs(s, "arithmetic_progression", count=5, difficulty="easy", seed=3)
    ans = _answer_all(paper.test_id, right)
    ans_w = _answer_all(paper.test_id, wrong)
    answers = {1: ans[1], 2: ans[2], 3: ans_w[3], 4: ans_w[4]}  # q5 unattempted
    with session_scope() as s:
        res = svc.evaluate_test(s, paper.test_id, answers, time_taken_minutes=7)
    assert (res.correct, res.wrong, res.unattempted) == (2, 2, 1)
    assert res.score == 2 * 3 - 2 and res.max_score == 15 and res.accuracy_percent == 50.0
    assert res.questions[0].result == "correct" and res.questions[4].result == "unattempted"
    assert len(res.questions[2].option_explanations) == 4 and res.questions[2].solution_steps
    with session_scope() as s:
        assert s.scalar(select(func.count()).select_from(Mistake)) == 2
        p = s.scalar(select(TopicProgress).where(TopicProgress.topic_code == "arithmetic_progression"))
        assert (p.questions_attempted, p.questions_correct, p.questions_wrong, p.questions_skipped) == (5, 2, 2, 1)
        assert s.scalar(select(func.sum(StudySession.minutes))) == 7


def test_evaluate_twice_returns_saved_result():
    with session_scope() as s:
        paper = svc.generate_mcqs(s, "surds", count=2, seed=5)
    with session_scope() as s:
        first = svc.evaluate_test(s, paper.test_id, {1: "A", 2: "B"})
    with session_scope() as s:
        second = svc.evaluate_test(s, paper.test_id, {1: "C", 2: "C"})
    assert second.score == first.score and "already evaluated" in second.feedback[0]


def test_evaluate_validates_input(db):
    paper = svc.generate_mcqs(db, "surds", count=2, seed=6)
    with pytest.raises(ToolError):
        svc.evaluate_test(db, paper.test_id, {9: "A"})
    with pytest.raises(ToolError):
        svc.evaluate_test(db, 99999, {1: "A"})


# ---- create_study_plan
def test_default_plan_is_8_hours(db):
    plan = svc.create_study_plan(db)
    assert plan.total_minutes == 480 and [b.minutes for b in plan.blocks] == [120, 120, 120, 60, 60]
    assert [b.activity for b in plan.blocks] == ["concept", "practice", "mcq", "revision", "test"]
    assert plan.focus_topic == "Number System" and not plan.warnings


def test_custom_plan_can_be_saved():
    blocks = [ScheduleBlock(activity="concept", minutes=180), ScheduleBlock(activity="mcq", minutes=180), ScheduleBlock(activity="revision", minutes=60)]
    with session_scope() as s:
        plan = svc.create_study_plan(s, blocks=blocks, save_as_default=True)
        assert plan.schedule_saved_as_default and plan.total_minutes == 420
    with session_scope() as s:
        assert svc.get_student_profile(s).daily_hours == 7
        assert svc.create_study_plan(s).total_minutes == 420


def test_plan_over_16_hours_rejected(db):
    with pytest.raises(ToolError):
        svc.create_study_plan(db, blocks=[ScheduleBlock(activity="concept", minutes=600), ScheduleBlock(activity="mcq", minutes=600)])


# ---- generate_mock_test
def test_mock_test_mixes_topics(db):
    paper = svc.generate_mock_test(db, num_questions=40, seed=9)
    assert len(paper.questions) == 40 and paper.duration_minutes == 40 and paper.kind == "mock"
    assert len({q.topic_code for q in paper.questions}) >= 20
    assert "GK" in paper.note


def test_mock_only_studied_topics(db):
    with pytest.raises(ToolError):
        svc.generate_mock_test(db, num_questions=5, only_studied_topics=True)
    svc.explain_topic(db, "indices")
    paper = svc.generate_mock_test(db, num_questions=5, only_studied_topics=True, seed=2)
    assert {q.topic_code for q in paper.questions} == {"indices"}


# ---- track_progress + revision schedule
def test_complete_topic_schedules_day_1_3_7_15_30(db):
    learned = svc.today() - timedelta(days=2)
    out = svc.track_progress(db, topic="surds", status="completed", minutes=90, activity="concept", study_date=learned)
    assert out.saved and len(out.revisions_scheduled) == 5
    items = db.scalars(select(RevisionItem).where(RevisionItem.topic_code == "surds").order_by(RevisionItem.stage)).all()
    assert [(i.due_date - learned).days for i in items] == [1, 3, 7, 15, 30]
    # second completion does not duplicate pending revisions
    svc.track_progress(db, topic="surds", status="completed")
    assert db.scalar(select(func.count()).select_from(RevisionItem)) == 5


def test_track_progress_requires_something(db):
    with pytest.raises(ToolError):
        svc.track_progress(db)


def test_progress_summary(db):
    svc.track_progress(db, topic="indices", status="completed", minutes=60, activity="concept")
    svc.track_progress(db, minutes=30, activity="mcq")
    summ = svc.track_progress(db, action="summary")
    assert summ.topics_completed == 1 and summ.total_study_hours == 1.5
    assert summ.hours_by_activity == {"concept": 1.0, "mcq": 0.5}


# ---- revision_scheduler
def test_revision_due_complete_and_remedial():
    with session_scope() as s:
        svc.track_progress(s, topic="logarithms", status="completed", study_date=svc.today() - timedelta(days=1))
    with session_scope() as s:
        due = svc.revision_scheduler(s, "due")
        assert [i.label for i in due.items] == ["Day 1"]
    with session_scope() as s:
        res = svc.revision_scheduler(s, "complete", topic="logarithms", score_percent=40)
        assert "remedial" in res.message.lower()
    with session_scope() as s:
        up = svc.revision_scheduler(s, "upcoming", days_ahead=3)
        labels = [i.label for i in up.items]
        assert "Remedial (low score)" in labels and "Day 3" in labels
        hist = svc.revision_scheduler(s, "history")
        assert hist.items[0].score_percent == 40


def test_revision_complete_needs_due_item(db):
    with pytest.raises(ToolError):
        svc.revision_scheduler(db, "complete", topic="surds", score_percent=90)


# ---- identify_weakness
def test_weak_topic_detection():
    with session_scope() as s:
        paper = svc.generate_mcqs(s, "probability", count=6, difficulty="easy", seed=11)
    with session_scope() as s:
        svc.evaluate_test(s, paper.test_id, _answer_all(paper.test_id, wrong))
    with session_scope() as s:
        rep = svc.identify_weakness(s)
    assert [w.topic_code for w in rep.weak_topics] == ["probability"]
    assert rep.weak_topics[0].accuracy_percent == 0.0 and rep.frequent_mistakes


def test_strong_topic_detection():
    with session_scope() as s:
        paper = svc.generate_mcqs(s, "time_work", count=6, difficulty="easy", seed=12)
    with session_scope() as s:
        svc.evaluate_test(s, paper.test_id, _answer_all(paper.test_id, right))
    with session_scope() as s:
        rep = svc.identify_weakness(s)
    assert "Time and Work" in rep.strong_topics and not rep.weak_topics


# ---- formula_notes
def test_formula_notes_get_add_search(db):
    assert len(svc.formula_notes(db, "get", topic="logarithms").formulas) >= 5
    assert svc.formula_notes(db, "get", module="M2").formulas
    added = svc.formula_notes(db, "add", topic="logarithms", title="My trick", formula="log_a(a) = 1", explanation="Base = number")
    assert added.formulas[0].source == "student"
    assert any(f.title == "My trick" for f in svc.formula_notes(db, "search", query="my trick").formulas)
    with pytest.raises(ToolError):
        svc.formula_notes(db, "add", topic="logarithms")


# ---- syllabus_tracker
def test_syllabus_covers_official_units_and_requested_topics(db):
    rep = svc.syllabus_tracker(db)
    assert rep.student_requested_topics_covered
    units = {m.official_units for m in rep.modules}
    for needed in ["Commercial Mathematics", "Statics", "Dynamics", "Complex Numbers", "Set Theory", "Real Analysis", "Geometry"]:
        assert any(needed in u for u in units), needed
    assert rep.source["exam_pattern"]["marks_wrong"] == -1 and rep.source["verified_on"] == "2026-12-14"
    assert rep.next_topic.startswith("number_system")
    assert len(svc.syllabus_tracker(db, "M2").modules) == 1


# ---- dashboard
def test_dashboard_day_counter_and_streak():
    t = svc.today()
    with session_scope() as s:
        svc.track_progress(s, minutes=60, activity="concept", study_date=t - timedelta(days=2))
        svc.track_progress(s, minutes=60, activity="concept", study_date=t - timedelta(days=1))
        svc.track_progress(s, topic="indices", status="in_progress", minutes=30, activity="practice")
    with session_scope() as s:
        d = svc.get_daily_dashboard(s)
    assert "Day 3" in d.greeting and d.streak_days == 3
    assert d.study_minutes_today == 30 and d.target_minutes_today == 480
    assert d.current_topic == "Indices (Exponents)" and "Indices" in d.suggested_next_step
    assert len(d.todays_plan) == 5
