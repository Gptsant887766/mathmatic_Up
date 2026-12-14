"""Pydantic models for tool inputs and structured outputs."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

Difficulty = Literal["easy", "moderate", "exam", "mixed"]
Activity = Literal["concept", "practice", "mcq", "revision", "test", "other"]
TopicStatus = Literal["not_started", "in_progress", "completed"]


# ---------------- profile


class StudentProfile(BaseModel):
    name: str
    exam: str
    level: str
    daily_hours: float
    language: str
    learning_style: str
    goal: str
    target_cycle: str
    daily_schedule: list[dict]


class ProfileUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=120)
    level: str | None = Field(None, min_length=1, max_length=60)
    daily_hours: float | None = Field(None, gt=0, le=16)
    language: str | None = Field(None, min_length=2, max_length=40)
    learning_style: str | None = Field(None, min_length=2, max_length=200)
    goal: str | None = Field(None, min_length=2, max_length=1000)
    target_cycle: str | None = Field(None, max_length=200)


# ---------------- lessons


class FormulaOut(BaseModel):
    id: int
    topic_code: str
    title: str
    formula: str
    explanation: str
    source: str


class LessonStep(BaseModel):
    step: int
    name: str
    instruction: str


class TopicHistory(BaseModel):
    status: str
    questions_attempted: int
    accuracy_percent: float | None
    is_weak: bool
    recent_mistakes: list[str]


class LessonPlan(BaseModel):
    topic_code: str
    topic_name: str
    module: str
    official_unit: str
    in_official_syllabus: bool
    syllabus_note: str
    subtopics: list[str]
    language: str
    teaching_rules: list[str]
    lesson_sequence: list[LessonStep]
    key_formulas: list[FormulaOut]
    common_mistakes: list[str]
    student_history: TopicHistory
    pending_revisions_today: list[str]
    mcq_generator_available: bool
    next_action: str


# ---------------- MCQs and tests


class AuthoredMCQ(BaseModel):
    """A question written by Claude, sent to the server so it can be stored, de-duplicated and graded."""

    stem: str = Field(..., min_length=10, max_length=4000)
    options: list[str] = Field(..., min_length=4, max_length=4)
    correct_option: Literal["A", "B", "C", "D"]
    solution_steps: list[str] = Field(..., min_length=1)
    option_explanations: list[str] = Field(..., min_length=4, max_length=4)
    difficulty: Literal["easy", "moderate", "exam"] = "moderate"

    @field_validator("options")
    @classmethod
    def _distinct(cls, v: list[str]) -> list[str]:
        cleaned = [o.strip() for o in v]
        if any(not o for o in cleaned):
            raise ValueError("options must be non-empty")
        if len({o.lower() for o in cleaned}) != 4:
            raise ValueError("the 4 options must be different")
        return cleaned


class QuestionForStudent(BaseModel):
    """What the student sees. No answer, no solution."""

    number: int
    question: str
    options: dict[str, str]
    difficulty: str
    topic_code: str


class TestPaper(BaseModel):
    test_id: int
    kind: str
    title: str
    topic_code: str | None
    duration_minutes: int
    marking: str
    questions: list[QuestionForStudent]
    duplicates_skipped: int
    note: str
    answer_policy: str = (
        "Answers and solutions are hidden. Show the questions, collect the student's answers, "
        "then call evaluate_test. Never reveal or hint the correct option before the student attempts."
    )


class QuestionResult(BaseModel):
    number: int
    question: str
    options: dict[str, str]
    your_answer: str | None
    correct_answer: str
    result: Literal["correct", "wrong", "unattempted"]
    solution_steps: list[str]
    option_explanations: dict[str, str]


class TopicScore(BaseModel):
    topic_code: str
    correct: int
    wrong: int
    unattempted: int


class TestResult(BaseModel):
    test_id: int
    title: str
    total_questions: int
    correct: int
    wrong: int
    unattempted: int
    score: float
    max_score: float
    accuracy_percent: float
    marking: str
    by_topic: list[TopicScore]
    questions: list[QuestionResult]
    weak_topics_now: list[str]
    feedback: list[str]


class AnswerSheet(BaseModel):
    answers: dict[int, Literal["A", "B", "C", "D", "a", "b", "c", "d"] | None]

    @model_validator(mode="after")
    def _upper(self) -> AnswerSheet:
        self.answers = {k: (v.upper() if v else None) for k, v in self.answers.items()}
        return self


# ---------------- planning


class ScheduleBlock(BaseModel):
    activity: Activity
    minutes: int = Field(..., ge=5, le=600)
    label: str = Field("", max_length=120)


class PlannedBlock(BaseModel):
    order: int
    activity: str
    label: str
    minutes: int
    task: str


class StudyPlan(BaseModel):
    date: date
    total_minutes: int
    target_minutes: int
    blocks: list[PlannedBlock]
    focus_topic: str | None
    revisions_due: list[str]
    warnings: list[str]
    schedule_saved_as_default: bool


# ---------------- progress


class ProgressUpdate(BaseModel):
    saved: bool
    topic_code: str | None
    status: str | None
    minutes_logged: int
    revisions_scheduled: list[str]
    today_total_minutes: int
    message: str


class ProgressSummary(BaseModel):
    topics_total: int
    topics_completed: int
    topics_in_progress: int
    completion_percent: float
    total_study_hours: float
    hours_by_activity: dict[str, float]
    tests_taken: int
    overall_accuracy_percent: float | None
    average_score_percent: float | None
    last_7_days_hours: list[dict]
    recent_tests: list[dict]


class WeakTopic(BaseModel):
    topic_code: str
    topic_name: str
    attempted: int
    accuracy_percent: float | None
    mistakes_logged: int
    reason: str
    recommendation: str


class WeaknessReport(BaseModel):
    weak_topics: list[WeakTopic]
    strong_topics: list[str]
    not_enough_data: list[str]
    frequent_mistakes: list[dict]
    summary: str


class RevisionOut(BaseModel):
    id: int
    topic_code: str
    topic_name: str
    stage: int
    label: str
    due_date: date
    overdue_days: int
    completed_on: date | None
    score_percent: float | None


class RevisionReport(BaseModel):
    action: str
    today: date
    items: list[RevisionOut]
    message: str


class FormulaReport(BaseModel):
    action: str
    topic_code: str | None
    formulas: list[FormulaOut]
    message: str


class TopicRow(BaseModel):
    code: str
    name: str
    status: str
    in_official_syllabus: bool
    accuracy_percent: float | None


class ModuleRow(BaseModel):
    code: str
    name: str
    official_units: str
    completed: int
    total: int
    topics: list[TopicRow]


class SyllabusReport(BaseModel):
    source: dict
    modules: list[ModuleRow]
    completed_topics: int
    total_topics: int
    completion_percent: float
    student_requested_topics_covered: bool
    next_topic: str | None


class Dashboard(BaseModel):
    date: date
    greeting: str
    profile_summary: str
    study_minutes_today: int
    target_minutes_today: int
    minutes_by_activity_today: dict[str, int]
    streak_days: int
    revisions_due: list[RevisionOut]
    current_topic: str | None
    next_topic: str | None
    weak_topics: list[str]
    unsubmitted_tests: list[dict]
    last_test: dict | None
    todays_plan: list[PlannedBlock]
    suggested_next_step: str
