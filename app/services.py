"""Business logic for all 12 tools. Every function takes a SQLAlchemy Session."""

from __future__ import annotations

import logging
import random
import secrets
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from mcp.server.mcpserver.exceptions import ToolError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import curriculum as C
from app import question_bank as QB
from app.config import get_settings
from app.models import (
    FormulaNote,
    Mistake,
    Module,
    Question,
    RevisionItem,
    StudySession,
    Student,
    Test,
    TestItem,
    Topic,
    TopicProgress,
    utcnow,
)
from app.schemas import (
    AuthoredMCQ,
    Dashboard,
    FormulaOut,
    FormulaReport,
    LessonPlan,
    LessonStep,
    ModuleRow,
    PlannedBlock,
    ProfileUpdate,
    ProgressSummary,
    ProgressUpdate,
    QuestionForStudent,
    QuestionResult,
    RevisionOut,
    RevisionReport,
    ScheduleBlock,
    StudentProfile,
    StudyPlan,
    SyllabusReport,
    TestPaper,
    TestResult,
    TopicHistory,
    TopicRow,
    TopicScore,
    WeakTopic,
    WeaknessReport,
)

log = logging.getLogger("uptgt.services")

DEFAULT_SLUG = "default"
REVISION_INTERVALS = [1, 3, 7, 15, 30]
WEAK_MIN_ATTEMPTS = 5
WEAK_ACCURACY = 60.0
MARKING = "+3 for correct, -1 for wrong, 0 for unattempted (UPESSC TGT scheme)"

DEFAULT_SCHEDULE: list[dict] = [
    {"activity": "concept", "minutes": 120, "label": "Concept learning"},
    {"activity": "practice", "minutes": 120, "label": "Solved examples and practice"},
    {"activity": "mcq", "minutes": 120, "label": "MCQ practice"},
    {"activity": "revision", "minutes": 60, "label": "Revision"},
    {"activity": "test", "minutes": 60, "label": "Test and performance analysis"},
]

DEFAULT_PROFILE = {
    "slug": DEFAULT_SLUG,
    "name": "Santosh",
    "exam": "UP TGT Mathematics 2026",
    "level": "Beginner / Weak",
    "daily_hours": 8.0,
    "language": "Hinglish",
    "learning_style": "Detailed step-by-step teaching",
    "goal": "Complete syllabus and exam-level preparation.",
    "target_cycle": "Next UP TGT exam cycle (full syllabus)",
}


# ------------------------------------------------------------------ helpers


def today() -> date:
    return datetime.now(ZoneInfo(get_settings().timezone)).date()


def letter(i: int) -> str:
    return QB.LETTERS[i]


def get_student(s: Session) -> Student:
    st = s.scalar(select(Student).where(Student.slug == DEFAULT_SLUG))
    if st is None:
        raise ToolError("Student profile missing. Run database seeding (python -m app.seed).")
    return st


def find_topic(s: Session, query: str) -> Topic:
    q = (query or "").strip().lower()
    if not q:
        raise ToolError("topic is required")
    t = s.get(Topic, q.replace(" ", "_"))
    if t:
        return t
    topics = s.scalars(select(Topic)).all()
    for t in topics:
        if t.name.lower() == q:
            return t
    for name, code in C.STUDENT_REQUESTED_TOPICS.items():
        if name.lower() == q:
            return s.get(Topic, code)
    matches = [t for t in topics if q in t.name.lower() or q in t.code or any(q in st.lower() for st in t.subtopics)]
    if len(matches) == 1:
        return matches[0]
    if matches:
        raise ToolError(f"'{query}' matches several topics: " + ", ".join(f"{t.code} ({t.name})" for t in matches[:10]))
    raise ToolError(f"Unknown topic '{query}'. Call syllabus_tracker to see valid topic codes.")


def progress_row(s: Session, st: Student, topic_code: str) -> TopicProgress:
    row = s.scalar(select(TopicProgress).where(TopicProgress.student_id == st.id, TopicProgress.topic_code == topic_code))
    if row is None:
        row = TopicProgress(student_id=st.id, topic_code=topic_code, status="not_started", questions_attempted=0,
                            questions_correct=0, questions_wrong=0, questions_skipped=0, is_weak=False, notes="")
        s.add(row)
        s.flush()
    return row


def _formula_out(f: FormulaNote) -> FormulaOut:
    return FormulaOut(id=f.id, topic_code=f.topic_code, title=f.title, formula=f.formula, explanation=f.explanation, source=f.source)


def _revision_out(r: RevisionItem, names: dict[str, str], ref: date) -> RevisionOut:
    label = "Remedial (low score)" if r.stage == 0 else f"Day {r.interval_days}"
    overdue = (ref - r.due_date).days if r.completed_on is None and r.due_date < ref else 0
    return RevisionOut(id=r.id, topic_code=r.topic_code, topic_name=names.get(r.topic_code, r.topic_code), stage=r.stage,
                       label=label, due_date=r.due_date, overdue_days=overdue, completed_on=r.completed_on, score_percent=r.score_percent)


def _topic_names(s: Session) -> dict[str, str]:
    return dict(s.execute(select(Topic.code, Topic.name)).all())


def ordered_topics(s: Session) -> list[Topic]:
    return list(s.scalars(select(Topic).join(Module).order_by(Module.sort_order, Topic.sort_order)).all())


def next_topic(s: Session, st: Student) -> Topic | None:
    status = dict(s.execute(select(TopicProgress.topic_code, TopicProgress.status).where(TopicProgress.student_id == st.id)).all())
    for t in ordered_topics(s):
        if t.module_code == "GK":
            continue
        if status.get(t.code, "not_started") == "not_started":
            return t
    return None


def current_topic(s: Session, st: Student) -> Topic | None:
    row = s.scalar(select(TopicProgress).where(TopicProgress.student_id == st.id, TopicProgress.status == "in_progress")
                   .order_by(TopicProgress.last_studied_at.desc().nulls_last()))
    return s.get(Topic, row.topic_code) if row else None


def due_revisions(s: Session, st: Student, ref: date) -> list[RevisionItem]:
    return list(s.scalars(select(RevisionItem).where(RevisionItem.student_id == st.id, RevisionItem.completed_on.is_(None),
                                                     RevisionItem.due_date <= ref).order_by(RevisionItem.due_date, RevisionItem.id)).all())


def schedule_revisions(s: Session, st: Student, topic_code: str, learned_on: date) -> list[RevisionItem]:
    pending = s.scalar(select(func.count()).select_from(RevisionItem).where(
        RevisionItem.student_id == st.id, RevisionItem.topic_code == topic_code, RevisionItem.stage > 0, RevisionItem.completed_on.is_(None)))
    if pending:
        return []
    cycle = (s.scalar(select(func.max(RevisionItem.cycle)).where(RevisionItem.student_id == st.id, RevisionItem.topic_code == topic_code)) or 0) + 1
    items = [RevisionItem(student_id=st.id, topic_code=topic_code, cycle=cycle, stage=i + 1, interval_days=d,
                          due_date=learned_on + timedelta(days=d), note="") for i, d in enumerate(REVISION_INTERVALS)]
    s.add_all(items)
    s.flush()
    return items


def recompute_weakness(s: Session, st: Student) -> list[str]:
    since = utcnow() - timedelta(days=14)
    recent = Counter(s.scalars(select(Mistake.topic_code).where(Mistake.student_id == st.id, Mistake.created_at >= since)).all())
    weak = []
    for p in s.scalars(select(TopicProgress).where(TopicProgress.student_id == st.id)).all():
        acc = p.accuracy
        answered = p.questions_correct + p.questions_wrong
        flag = (answered >= WEAK_MIN_ATTEMPTS and acc is not None and acc < WEAK_ACCURACY) or (
            recent.get(p.topic_code, 0) >= 3 and acc is not None and acc < 70)
        p.is_weak = bool(flag)
        if flag:
            weak.append(p.topic_code)
    s.flush()
    return weak


# ------------------------------------------------------------------ 12: profile


def get_student_profile(s: Session, update: ProfileUpdate | None = None) -> StudentProfile:
    st = get_student(s)
    if update is not None:
        for k, v in update.model_dump(exclude_none=True).items():
            setattr(st, k, v)
        st.updated_at = utcnow()
        s.flush()
    return StudentProfile(name=st.name, exam=st.exam, level=st.level, daily_hours=st.daily_hours, language=st.language,
                          learning_style=st.learning_style, goal=st.goal, target_cycle=st.target_cycle,
                          daily_schedule=st.schedule or DEFAULT_SCHEDULE)


# ------------------------------------------------------------------ 1: explain_topic


TEACHING_RULES = [
    "Teach in Hinglish (Hindi explanation, English maths terms) unless the student asks for another language.",
    "Beginner level: start from zero, one concept at a time, ask a small question and WAIT for the answer.",
    "Never skip a calculation step.",
    "Never reveal an MCQ answer before the student attempts it. Grade only through evaluate_test.",
    "Never call generated questions PYQs (previous year questions).",
    "Use +3 / -1 marking when discussing scores and guessing strategy.",
    "Save progress with track_progress at the end of the lesson; do not say it is saved unless the tool returned saved=true.",
]


def explain_topic(s: Session, topic: str, language: str = "Hinglish", mark_started: bool = True) -> LessonPlan:
    st = get_student(s)
    t = find_topic(s, topic)
    prog = progress_row(s, st, t.code)
    if mark_started and prog.status == "not_started":
        prog.status = "in_progress"
        prog.started_at = utcnow()
    if mark_started:
        prog.last_studied_at = utcnow()
    formulas = s.scalars(select(FormulaNote).where(FormulaNote.topic_code == t.code, (FormulaNote.student_id.is_(None)) | (FormulaNote.student_id == st.id))
                         .order_by(FormulaNote.id)).all()
    mistakes = s.scalars(select(Mistake.note).where(Mistake.student_id == st.id, Mistake.topic_code == t.code).order_by(Mistake.created_at.desc()).limit(5)).all()
    names = _topic_names(s)
    due = [f"{names.get(r.topic_code, r.topic_code)} (Day {r.interval_days})" for r in due_revisions(s, st, today())]
    s.flush()
    return LessonPlan(
        topic_code=t.code, topic_name=t.name, module=f"{t.module_code}: {t.module.name}", official_unit=t.official_unit,
        in_official_syllabus=t.in_official_syllabus, syllabus_note=t.note, subtopics=t.subtopics, language=language,
        teaching_rules=TEACHING_RULES,
        lesson_sequence=[LessonStep(step=i + 1, name=n, instruction=ins) for i, (n, ins) in enumerate(C.LESSON_SEQUENCE)],
        key_formulas=[_formula_out(f) for f in formulas], common_mistakes=C.COMMON_MISTAKES.get(t.code, []),
        student_history=TopicHistory(status=prog.status, questions_attempted=prog.questions_attempted, accuracy_percent=prog.accuracy,
                                     is_weak=prog.is_weak, recent_mistakes=[m for m in mistakes if m]),
        pending_revisions_today=due, mcq_generator_available=t.code in QB.GENERATORS,
        next_action=("Pending revisions pehle karo (revision_scheduler), phir step 1 se padhao." if due else "Step 1 (Introduction) se shuru karo."),
    )


# ------------------------------------------------------------------ MCQ storage


def _store_question(s: Session, q: QB.GeneratedMCQ) -> Question | None:
    fp = QB.fingerprint(q.stem)
    if s.scalar(select(Question.id).where(Question.fingerprint == fp)) is not None:
        return None
    row = Question(fingerprint=fp, topic_code=q.topic_code, difficulty=q.difficulty, source=q.source, stem=q.stem, options=q.options,
                   correct_index=q.correct_index, solution_steps=q.solution_steps, option_explanations=q.option_explanations)
    s.add(row)
    s.flush()
    return row


def _difficulty_cycle(difficulty: str, n: int) -> list[str]:
    if difficulty != "mixed":
        return [difficulty] * n
    order = ["easy", "moderate", "exam"]
    return [order[i * 3 // n] if n >= 3 else order[i] for i in range(n)]


def _make_test(s: Session, st: Student, kind: str, title: str, topic_code: str | None, questions: list[Question], minutes: int) -> Test:
    test = Test(student_id=st.id, kind=kind, title=title, topic_code=topic_code, duration_minutes=minutes, marks_correct=3.0, marks_wrong=-1.0)
    s.add(test)
    s.flush()
    for i, q in enumerate(questions, start=1):
        s.add(TestItem(test_id=test.id, question_id=q.id, position=i))
    s.flush()
    return test


def _paper(test: Test, questions: list[Question], skipped: int, note: str) -> TestPaper:
    return TestPaper(
        test_id=test.id, kind=test.kind, title=test.title, topic_code=test.topic_code, duration_minutes=test.duration_minutes, marking=MARKING,
        questions=[QuestionForStudent(number=i, question=q.stem, options={letter(j): o for j, o in enumerate(q.options)}, difficulty=q.difficulty,
                                      topic_code=q.topic_code) for i, q in enumerate(questions, start=1)],
        duplicates_skipped=skipped, note=note)


def _rng(seed: int | None) -> random.Random:
    return random.Random(seed if seed is not None else secrets.randbits(64))


def generate_unique(s: Session, topic_code: str, difficulty: str, rng: random.Random, max_tries: int = 60) -> tuple[Question | None, int]:
    dup = 0
    for _ in range(max_tries):
        row = _store_question(s, QB.generate(topic_code, difficulty, rng))
        if row is not None:
            return row, dup
        dup += 1
    return None, dup


# ------------------------------------------------------------------ 2: generate_mcqs


def generate_mcqs(s: Session, topic: str, count: int = 5, difficulty: str = "mixed", questions: list[AuthoredMCQ] | None = None,
                  seed: int | None = None) -> TestPaper:
    st = get_student(s)
    t = find_topic(s, topic)
    stored: list[Question] = []
    skipped = 0
    if questions:
        for a in questions:
            q = QB.GeneratedMCQ(topic_code=t.code, difficulty=a.difficulty, stem=a.stem.strip(), options=a.options,
                                correct_index="ABCD".index(a.correct_option), solution_steps=a.solution_steps,
                                option_explanations=a.option_explanations, source="claude_authored")
            row = _store_question(s, q)
            if row is None:
                skipped += 1
            else:
                stored.append(row)
        note = "Claude-authored practice questions (not PYQs). Answers stored on the server and hidden here."
        if not stored:
            raise ToolError(f"All {skipped} questions were already asked before (duplicate fingerprints). Write new questions.")
    else:
        if t.code not in QB.GENERATORS:
            raise ToolError(
                f"No built-in generator for '{t.name}'. Write {count} new MCQs yourself and call generate_mcqs again with "
                "the `questions` argument (stem, 4 options, correct_option, solution_steps, option_explanations, difficulty). "
                "The server will de-duplicate, hide the answers and grade them.")
        rng = _rng(seed)
        for d in _difficulty_cycle(difficulty, count):
            row, dup = generate_unique(s, t.code, d, rng)
            skipped += dup
            if row is not None:
                stored.append(row)
        if not stored:
            raise ToolError("Could not create new unique questions for this topic right now. Use the `questions` argument with your own MCQs.")
        note = "Computer-generated practice questions with code-checked answers (not PYQs)."
        if len(stored) < count:
            note += (f" Only {len(stored)} of {count} could be made without repeating earlier questions; "
                     "add more with the `questions` argument (Claude-authored).")
    test = _make_test(s, st, "practice", f"{t.name} practice ({difficulty})", t.code, stored, minutes=max(1, len(stored)))
    return _paper(test, stored, skipped, note)


# ------------------------------------------------------------------ 5: generate_mock_test


def generate_mock_test(s: Session, num_questions: int = 30, topics: list[str] | None = None, only_studied_topics: bool = False,
                       seed: int | None = None) -> TestPaper:
    st = get_student(s)
    if topics:
        codes = [find_topic(s, x).code for x in topics]
        missing = [c for c in codes if c not in QB.GENERATORS]
        codes = [c for c in codes if c in QB.GENERATORS]
        if not codes:
            raise ToolError(f"None of these topics have generators: {missing}. Use generate_mcqs with authored questions instead.")
    elif only_studied_topics:
        codes = [c for c in s.scalars(select(TopicProgress.topic_code).where(TopicProgress.student_id == st.id,
                                                                           TopicProgress.status.in_(["in_progress", "completed"]))).all() if c in QB.GENERATORS]
        if not codes:
            raise ToolError("No studied topic has a generator yet. Study a topic first or pass `topics`.")
    else:
        order = {t.code: i for i, t in enumerate(ordered_topics(s))}
        codes = sorted(QB.GENERATORS, key=lambda c: order.get(c, 999))
    rng = _rng(seed)
    mix = ["moderate"] * 5 + ["exam"] * 4 + ["easy"]
    stored: list[Question] = []
    skipped = 0
    plan = [codes[i % len(codes)] for i in range(num_questions)]
    rng.shuffle(plan)
    for code in plan:
        row, dup = generate_unique(s, code, rng.choice(mix), rng)
        skipped += dup
        if row is not None:
            stored.append(row)
    if not stored:
        raise ToolError("Could not build a mock test.")
    title = f"Mock test: {len(stored)} Maths MCQs"
    test = _make_test(s, st, "mock", title, None, stored, minutes=len(stored))
    note = ("Exam pace is 1 minute per question (120 questions in 120 minutes). Maths only: the real paper also has 30 GK "
            "questions. Generated questions, not PYQs.")
    return _paper(test, stored, skipped, note)


# ------------------------------------------------------------------ 3: evaluate_test


def _result(s: Session, test: Test, weak: list[str], feedback: list[str]) -> TestResult:
    rows: list[QuestionResult] = []
    by_topic: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    for it in test.items:
        q = it.question
        res = "unattempted" if it.chosen_index is None else ("correct" if it.is_correct else "wrong")
        by_topic[q.topic_code][["correct", "wrong", "unattempted"].index(res)] += 1
        rows.append(QuestionResult(
            number=it.position, question=q.stem, options={letter(j): o for j, o in enumerate(q.options)},
            your_answer=None if it.chosen_index is None else letter(it.chosen_index), correct_answer=letter(q.correct_index), result=res,
            solution_steps=q.solution_steps, option_explanations={letter(j): e for j, e in enumerate(q.option_explanations)}))
    return TestResult(
        test_id=test.id, title=test.title, total_questions=len(test.items), correct=test.correct or 0, wrong=test.wrong or 0,
        unattempted=test.unattempted or 0, score=test.score or 0.0, max_score=test.max_score or 0.0, accuracy_percent=test.accuracy or 0.0,
        marking=MARKING, by_topic=[TopicScore(topic_code=k, correct=v[0], wrong=v[1], unattempted=v[2]) for k, v in by_topic.items()],
        questions=rows, weak_topics_now=weak, feedback=feedback)


def evaluate_test(s: Session, test_id: int, answers: dict[int, str | None], time_taken_minutes: int | None = None) -> TestResult:
    st = get_student(s)
    test = s.get(Test, test_id)
    if test is None or test.student_id != st.id:
        raise ToolError(f"Test {test_id} not found.")
    names = _topic_names(s)
    if test.submitted_at is not None:
        weak = [names[c] for c in s.scalars(select(TopicProgress.topic_code).where(TopicProgress.student_id == st.id, TopicProgress.is_weak)).all()]
        return _result(s, test, weak, ["This test was already evaluated; answers cannot be changed. Showing the saved result."])
    n = len(test.items)
    bad = [k for k in answers if k < 1 or k > n]
    if bad:
        raise ToolError(f"Question numbers {bad} are out of range 1..{n}.")
    correct = wrong = skipped = 0
    per_topic: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])
    for it in test.items:
        a = answers.get(it.position)
        q = it.question
        if a is None:
            it.chosen_index, it.is_correct = None, None
            skipped += 1
            per_topic[q.topic_code][2] += 1
            continue
        idx = "ABCD".index(a.upper())
        it.chosen_index, it.is_correct = idx, idx == q.correct_index
        if it.is_correct:
            correct += 1
            per_topic[q.topic_code][0] += 1
        else:
            wrong += 1
            per_topic[q.topic_code][1] += 1
            s.add(Mistake(student_id=st.id, topic_code=q.topic_code, question_id=q.id, test_id=test.id, chosen_option=letter(idx),
                          correct_option=letter(q.correct_index), note=f"{q.stem[:140]} | chose {letter(idx)}: {q.option_explanations[idx][:160]}"))
    for code, (c, w, u) in per_topic.items():
        p = progress_row(s, st, code)
        p.questions_attempted += c + w + u
        p.questions_correct += c
        p.questions_wrong += w
        p.questions_skipped += u
        p.last_studied_at = utcnow()
    test.correct, test.wrong, test.unattempted = correct, wrong, skipped
    test.score = correct * test.marks_correct + wrong * test.marks_wrong
    test.max_score = n * test.marks_correct
    test.accuracy = round(100.0 * correct / (correct + wrong), 1) if correct + wrong else 0.0
    test.submitted_at = utcnow()
    test.time_taken_minutes = time_taken_minutes
    if time_taken_minutes:
        s.add(StudySession(student_id=st.id, study_date=today(), topic_code=test.topic_code, activity="test" if test.kind == "mock" else "mcq",
                           minutes=time_taken_minutes, notes=f"Test {test.id}"))
    s.flush()
    weak_codes = recompute_weakness(s, st)
    feedback = [f"Net score {test.score:g} / {test.max_score:g} with +3/-1 marking."]
    if wrong and wrong * 1 > correct:
        feedback.append("Galat answers zyada hain: negative marking se score gir raha hai. Sirf tab guess karo jab kam se kam 1 option pakka hata sako.")
    if skipped:
        feedback.append(f"{skipped} question(s) chhode. Blank ka 0 mark hai, galat ka -1.")
    if test.accuracy >= 80:
        feedback.append("Accuracy badhiya hai. Agla level try karo.")
    elif test.accuracy < 50 and correct + wrong:
        feedback.append("Accuracy 50% se kam hai: concept dobara padho aur solved examples practice karo.")
    return _result(s, test, [names[c] for c in weak_codes], feedback)


# ------------------------------------------------------------------ 4: create_study_plan


TASK_TEXT = {
    "concept": "Naya concept seekho: {topic} (explain_topic se 15-step lesson).",
    "practice": "Solved examples + numericals on {topic}, har step likh kar.",
    "mcq": "MCQ practice: generate_mcqs on {topic} (easy -> moderate -> exam). Isi block mein ~20 min GK bhi.",
    "revision": "Spaced revision: {revs}",
    "test": "Test + analysis: generate_mock_test (studied topics) ya topic test, phir evaluate_test aur identify_weakness.",
    "other": "{label}",
}


def _plan_blocks(s: Session, st: Student, blocks: list[dict], ref: date) -> tuple[list[PlannedBlock], str | None, list[str]]:
    focus = current_topic(s, st) or next_topic(s, st)
    names = _topic_names(s)
    revs = [f"{names.get(r.topic_code, r.topic_code)} (Day {r.interval_days})" for r in due_revisions(s, st, ref)]
    topic_name = focus.name if focus else "pending weak topics"
    out = []
    for i, b in enumerate(blocks, start=1):
        text = TASK_TEXT.get(b["activity"], "{label}").format(topic=topic_name, revs=", ".join(revs) or "aaj koi due nahi; formula notes revise karo",
                                                               label=b.get("label") or b["activity"])
        out.append(PlannedBlock(order=i, activity=b["activity"], label=b.get("label") or b["activity"].title(), minutes=b["minutes"], task=text))
    return out, (focus.name if focus else None), revs


def create_study_plan(s: Session, plan_date: date | None = None, blocks: list[ScheduleBlock] | None = None, save_as_default: bool = False) -> StudyPlan:
    st = get_student(s)
    ref = plan_date or today()
    raw = [b.model_dump() for b in blocks] if blocks else (st.schedule or DEFAULT_SCHEDULE)
    total = sum(b["minutes"] for b in raw)
    if total > 16 * 60:
        raise ToolError("Total planned time is more than 16 hours. Please reduce it.")
    warnings = []
    target = int(st.daily_hours * 60)
    if total != target:
        warnings.append(f"Plan is {total} min but daily target is {target} min.")
    if save_as_default and blocks:
        st.schedule = raw
        st.daily_hours = round(total / 60, 2)
        warnings = [w for w in warnings if "daily target" not in w]
        target = total
    planned, focus, revs = _plan_blocks(s, st, raw, ref)
    s.flush()
    return StudyPlan(date=ref, total_minutes=total, target_minutes=target, blocks=planned, focus_topic=focus, revisions_due=revs,
                     warnings=warnings, schedule_saved_as_default=bool(save_as_default and blocks))


# ------------------------------------------------------------------ 6: track_progress


def track_progress(s: Session, action: str = "log", topic: str | None = None, status: str | None = None, minutes: int = 0,
                   activity: str = "concept", notes: str = "", mistake_note: str | None = None, study_date: date | None = None):
    st = get_student(s)
    if action == "summary":
        return progress_summary(s, st)
    ref = study_date or today()
    t = find_topic(s, topic) if topic else None
    scheduled: list[str] = []
    if status and t is None:
        raise ToolError("status needs a topic")
    if t is not None:
        p = progress_row(s, st, t.code)
        if status:
            if status == "in_progress" and p.status == "not_started":
                p.started_at = utcnow()
            if status == "completed":
                p.started_at = p.started_at or utcnow()
                p.completed_on = ref
                scheduled = [f"Day {r.interval_days}: {r.due_date.isoformat()}" for r in schedule_revisions(s, st, t.code, ref)]
            p.status = status
        if notes:
            p.notes = (p.notes + "\n" if p.notes else "") + f"[{ref.isoformat()}] {notes}"
        p.last_studied_at = utcnow()
        if mistake_note:
            s.add(Mistake(student_id=st.id, topic_code=t.code, note=mistake_note))
    if minutes:
        s.add(StudySession(student_id=st.id, study_date=ref, topic_code=t.code if t else None, activity=activity, minutes=minutes, notes=notes))
    if not (t or minutes):
        raise ToolError("Nothing to save: give a topic and/or minutes.")
    s.flush()
    if mistake_note:
        recompute_weakness(s, st)
    today_total = s.scalar(select(func.coalesce(func.sum(StudySession.minutes), 0)).where(StudySession.student_id == st.id, StudySession.study_date == ref))
    msg = []
    if t and status:
        msg.append(f"{t.name} -> {status}")
    if minutes:
        msg.append(f"{minutes} min {activity} logged")
    if scheduled:
        msg.append("revisions scheduled for Day 1/3/7/15/30")
    return ProgressUpdate(saved=True, topic_code=t.code if t else None, status=status, minutes_logged=minutes, revisions_scheduled=scheduled,
                          today_total_minutes=int(today_total), message="; ".join(msg) + ".")


def progress_summary(s: Session, st: Student) -> ProgressSummary:
    total_topics = s.scalar(select(func.count()).select_from(Topic).where(Topic.module_code != "GK"))
    counts = dict(s.execute(select(TopicProgress.status, func.count()).where(TopicProgress.student_id == st.id).group_by(TopicProgress.status)).all())
    by_act = {a: round(m / 60, 2) for a, m in s.execute(select(StudySession.activity, func.sum(StudySession.minutes))
                                                       .where(StudySession.student_id == st.id).group_by(StudySession.activity)).all()}
    tests = s.scalars(select(Test).where(Test.student_id == st.id, Test.submitted_at.is_not(None)).order_by(Test.submitted_at.desc())).all()
    c = sum(t.correct or 0 for t in tests)
    w = sum(t.wrong or 0 for t in tests)
    ref = today()
    days = []
    for i in range(6, -1, -1):
        d = ref - timedelta(days=i)
        m = s.scalar(select(func.coalesce(func.sum(StudySession.minutes), 0)).where(StudySession.student_id == st.id, StudySession.study_date == d))
        days.append({"date": d.isoformat(), "hours": round(int(m) / 60, 2)})
    completed = counts.get("completed", 0)
    return ProgressSummary(
        topics_total=total_topics, topics_completed=completed, topics_in_progress=counts.get("in_progress", 0),
        completion_percent=round(100 * completed / total_topics, 1) if total_topics else 0.0, total_study_hours=round(sum(by_act.values()), 2),
        hours_by_activity=by_act, tests_taken=len(tests), overall_accuracy_percent=round(100 * c / (c + w), 1) if c + w else None,
        average_score_percent=round(sum(100 * t.score / t.max_score for t in tests if t.max_score) / len(tests), 1) if tests else None,
        last_7_days_hours=days,
        recent_tests=[{"test_id": t.id, "title": t.title, "score": t.score, "max": t.max_score, "accuracy": t.accuracy,
                       "date": t.submitted_at.date().isoformat()} for t in tests[:5]])


# ------------------------------------------------------------------ 7: identify_weakness


def identify_weakness(s: Session, min_attempts: int = WEAK_MIN_ATTEMPTS) -> WeaknessReport:
    st = get_student(s)
    recompute_weakness(s, st)
    names = _topic_names(s)
    mist = Counter(s.scalars(select(Mistake.topic_code).where(Mistake.student_id == st.id)).all())
    weak, strong, thin = [], [], []
    for p in s.scalars(select(TopicProgress).where(TopicProgress.student_id == st.id)).all():
        answered = p.questions_correct + p.questions_wrong
        if answered < min_attempts and not p.is_weak:
            if p.status != "not_started" or answered:
                thin.append(names[p.topic_code])
            continue
        if p.is_weak:
            weak.append(WeakTopic(topic_code=p.topic_code, topic_name=names[p.topic_code], attempted=p.questions_attempted, accuracy_percent=p.accuracy,
                                  mistakes_logged=mist.get(p.topic_code, 0),
                                  reason=f"Accuracy {p.accuracy}% (threshold {WEAK_ACCURACY:g}%)" if p.accuracy is not None else "Frequent recent mistakes",
                                  recommendation="explain_topic se concept dobara, 10 easy + 10 moderate MCQs, aur kal remedial revision."))
        elif p.accuracy is not None and p.accuracy >= 75:
            strong.append(names[p.topic_code])
    weak.sort(key=lambda w: (w.accuracy_percent if w.accuracy_percent is not None else 0))
    notes = Counter(n.split(" | chose")[-1].split(":", 1)[-1].strip()[:80] for n in s.scalars(select(Mistake.note).where(Mistake.student_id == st.id)).all() if n)
    freq = [{"mistake": k, "count": v} for k, v in notes.most_common(5)]
    summary = (f"{len(weak)} weak topic(s): " + ", ".join(w.topic_name for w in weak)) if weak else "Abhi koi weak topic nahi mila (ya data kam hai)."
    s.flush()
    return WeaknessReport(weak_topics=weak, strong_topics=strong, not_enough_data=thin, frequent_mistakes=freq, summary=summary)


# ------------------------------------------------------------------ 8: revision_scheduler


def revision_scheduler(s: Session, action: str = "due", topic: str | None = None, score_percent: float | None = None, days_ahead: int = 7,
                       learned_on: date | None = None) -> RevisionReport:
    st = get_student(s)
    ref = today()
    names = _topic_names(s)
    if action == "due":
        items = due_revisions(s, st, ref)
        msg = f"{len(items)} revision(s) due today or overdue." if items else "Aaj koi revision due nahi hai."
    elif action == "upcoming":
        items = list(s.scalars(select(RevisionItem).where(RevisionItem.student_id == st.id, RevisionItem.completed_on.is_(None),
                                                          RevisionItem.due_date <= ref + timedelta(days=days_ahead)).order_by(RevisionItem.due_date)).all())
        msg = f"{len(items)} revision(s) in the next {days_ahead} days (including overdue)."
    elif action == "schedule":
        if not topic:
            raise ToolError("topic is required to schedule revisions")
        t = find_topic(s, topic)
        items = schedule_revisions(s, st, t.code, learned_on or ref)
        msg = f"Scheduled Day 1/3/7/15/30 revisions for {t.name}." if items else f"{t.name} already has pending revisions; nothing added."
    elif action == "complete":
        if not topic:
            raise ToolError("topic is required to complete a revision")
        if score_percent is None:
            raise ToolError("score_percent is required (0-100) to complete a revision")
        t = find_topic(s, topic)
        item = s.scalar(select(RevisionItem).where(RevisionItem.student_id == st.id, RevisionItem.topic_code == t.code,
                                                   RevisionItem.completed_on.is_(None), RevisionItem.due_date <= ref)
                        .order_by(RevisionItem.due_date, RevisionItem.stage).limit(1))
        if item is None:
            raise ToolError(f"No revision of {t.name} is due today. Use action='upcoming' to see dates.")
        item.completed_on, item.score_percent = ref, score_percent
        items = [item]
        msg = f"Revision of {t.name} ({_revision_out(item, names, ref).label}) saved with {score_percent:g}%."
        if score_percent < 60:
            extra = RevisionItem(student_id=st.id, topic_code=t.code, cycle=item.cycle, stage=0, interval_days=1, due_date=ref + timedelta(days=1),
                                 note=f"Remedial after {score_percent:g}% on {ref.isoformat()}")
            s.add(extra)
            items.append(extra)
            msg += " Score 60% se kam tha, isliye kal ek remedial revision bhi add kiya."
    elif action == "history":
        items = list(s.scalars(select(RevisionItem).where(RevisionItem.student_id == st.id, RevisionItem.completed_on.is_not(None))
                               .order_by(RevisionItem.completed_on.desc()).limit(50)).all())
        msg = f"{len(items)} completed revision(s)."
    else:
        raise ToolError("action must be one of: due, upcoming, schedule, complete, history")
    s.flush()
    return RevisionReport(action=action, today=ref, items=[_revision_out(r, names, ref) for r in items], message=msg)


# ------------------------------------------------------------------ 9: formula_notes


def formula_notes(s: Session, action: str = "get", topic: str | None = None, module: str | None = None, title: str | None = None,
                  formula: str | None = None, explanation: str = "", query: str | None = None) -> FormulaReport:
    st = get_student(s)
    base = select(FormulaNote).where((FormulaNote.student_id.is_(None)) | (FormulaNote.student_id == st.id))
    if action == "add":
        if not (topic and title and formula):
            raise ToolError("topic, title and formula are required to add a note")
        t = find_topic(s, topic)
        f = FormulaNote(student_id=st.id, topic_code=t.code, title=title.strip(), formula=formula.strip(), explanation=explanation.strip(), source="student")
        s.add(f)
        s.flush()
        return FormulaReport(action=action, topic_code=t.code, formulas=[_formula_out(f)], message=f"Saved to {t.name} formula notes.")
    if action == "search":
        if not query:
            raise ToolError("query is required for search")
        like = f"%{query.lower()}%"
        rows = s.scalars(base.where(func.lower(FormulaNote.title).like(like) | func.lower(FormulaNote.formula).like(like)
                                    | func.lower(FormulaNote.explanation).like(like)).order_by(FormulaNote.topic_code, FormulaNote.id)).all()
        return FormulaReport(action=action, topic_code=None, formulas=[_formula_out(f) for f in rows], message=f"{len(rows)} match(es).")
    if action != "get":
        raise ToolError("action must be one of: get, add, search")
    code = None
    if topic:
        code = find_topic(s, topic).code
        rows = s.scalars(base.where(FormulaNote.topic_code == code).order_by(FormulaNote.id)).all()
    elif module:
        rows = s.scalars(base.join(Topic, Topic.code == FormulaNote.topic_code).where(Topic.module_code == module.upper())
                         .order_by(Topic.sort_order, FormulaNote.id)).all()
    else:
        raise ToolError("Give a topic or a module code (e.g. M1)")
    return FormulaReport(action=action, topic_code=code, formulas=[_formula_out(f) for f in rows], message=f"{len(rows)} formula(s).")


# ------------------------------------------------------------------ 10: syllabus_tracker


def syllabus_tracker(s: Session, module: str | None = None) -> SyllabusReport:
    st = get_student(s)
    prog = {p.topic_code: p for p in s.scalars(select(TopicProgress).where(TopicProgress.student_id == st.id)).all()}
    mods = s.scalars(select(Module).order_by(Module.sort_order)).all()
    if module:
        mods = [m for m in mods if m.code == module.upper()]
        if not mods:
            raise ToolError(f"Unknown module '{module}'. Use M0..M17 or GK.")
    rows = []
    done = total = 0
    for m in mods:
        trs = []
        for t in m.topics:
            p = prog.get(t.code)
            stt = p.status if p else "not_started"
            trs.append(TopicRow(code=t.code, name=t.name, status=stt, in_official_syllabus=t.in_official_syllabus, accuracy_percent=p.accuracy if p else None))
        c = sum(1 for r in trs if r.status == "completed")
        rows.append(ModuleRow(code=m.code, name=m.name, official_units=m.official_units, completed=c, total=len(trs), topics=trs))
        if m.code != "GK":
            done += c
            total += len(trs)
    all_codes = set(s.scalars(select(Topic.code)).all())
    nt = next_topic(s, st)
    return SyllabusReport(source=C.SYLLABUS_SOURCE, modules=rows, completed_topics=done, total_topics=total,
                          completion_percent=round(100 * done / total, 1) if total else 0.0,
                          student_requested_topics_covered=set(C.STUDENT_REQUESTED_TOPICS.values()) <= all_codes,
                          next_topic=f"{nt.code} ({nt.name})" if nt else None)


# ------------------------------------------------------------------ 11: get_daily_dashboard


def get_daily_dashboard(s: Session, on: date | None = None) -> Dashboard:
    st = get_student(s)
    ref = on or today()
    names = _topic_names(s)
    by_act = {a: int(m) for a, m in s.execute(select(StudySession.activity, func.sum(StudySession.minutes)).where(
        StudySession.student_id == st.id, StudySession.study_date == ref).group_by(StudySession.activity)).all()}
    study_days = sorted(set(s.scalars(select(StudySession.study_date).where(StudySession.student_id == st.id, StudySession.study_date <= ref)).all()), reverse=True)
    streak = 0
    d = ref if ref in study_days else ref - timedelta(days=1)
    sd = set(study_days)
    while d in sd:
        streak += 1
        d -= timedelta(days=1)
    class_day = len([x for x in study_days if x < ref]) + 1
    revs = [_revision_out(r, names, ref) for r in due_revisions(s, st, ref)]
    cur = current_topic(s, st)
    nxt = next_topic(s, st)
    weak = [names[c] for c in s.scalars(select(TopicProgress.topic_code).where(TopicProgress.student_id == st.id, TopicProgress.is_weak)).all()]
    open_tests = [{"test_id": t.id, "title": t.title, "questions": len(t.items)} for t in s.scalars(
        select(Test).where(Test.student_id == st.id, Test.submitted_at.is_(None)).order_by(Test.created_at.desc()).limit(5)).all()]
    last = s.scalar(select(Test).where(Test.student_id == st.id, Test.submitted_at.is_not(None)).order_by(Test.submitted_at.desc()).limit(1))
    plan, _, _ = _plan_blocks(s, st, st.schedule or DEFAULT_SCHEDULE, ref)
    if revs:
        step = f"Pehle {len(revs)} due revision(s) karo, phir " + (f"'{cur.name}' continue karo." if cur else f"naya topic '{nxt.name}' shuru karo." if nxt else "mock test do.")
    elif cur:
        step = f"'{cur.name}' continue karo (explain_topic)."
    elif nxt:
        step = f"Naya topic shuru karo: '{nxt.name}' (explain_topic)."
    else:
        step = "Saare topics complete! Full mock tests do."
    return Dashboard(
        date=ref, greeting=f"Namaste {st.name}! Aaj aapki UP TGT Maths class ka Day {class_day} hai.",
        profile_summary=f"{st.exam} | Level: {st.level} | {st.daily_hours:g} h/day | {st.language}",
        study_minutes_today=sum(by_act.values()), target_minutes_today=int(st.daily_hours * 60), minutes_by_activity_today=by_act, streak_days=streak,
        revisions_due=revs, current_topic=cur.name if cur else None, next_topic=nxt.name if nxt else None, weak_topics=weak,
        unsubmitted_tests=open_tests,
        last_test={"test_id": last.id, "title": last.title, "score": last.score, "max": last.max_score, "accuracy": last.accuracy} if last else None,
        todays_plan=plan, suggested_next_step=step)
