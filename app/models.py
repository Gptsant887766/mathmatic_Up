"""Database models (PostgreSQL)."""

from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Student(Base):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    exam: Mapped[str] = mapped_column(String(120), nullable=False)
    level: Mapped[str] = mapped_column(String(60), nullable=False)
    daily_hours: Mapped[float] = mapped_column(Float, nullable=False, default=8.0)
    language: Mapped[str] = mapped_column(String(40), nullable=False, default="Hinglish")
    learning_style: Mapped[str] = mapped_column(String(200), nullable=False)
    goal: Mapped[str] = mapped_column(Text, nullable=False)
    target_cycle: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    schedule: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Module(Base):
    __tablename__ = "modules"

    code: Mapped[str] = mapped_column(String(8), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    official_units: Mapped[str] = mapped_column(String(300), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)

    topics: Mapped[list[Topic]] = relationship(back_populates="module", order_by="Topic.sort_order")


class Topic(Base):
    __tablename__ = "topics"

    code: Mapped[str] = mapped_column(String(40), primary_key=True)
    module_code: Mapped[str] = mapped_column(ForeignKey("modules.code"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    official_unit: Mapped[str] = mapped_column(String(120), nullable=False)
    subtopics: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    in_official_syllabus: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)

    module: Mapped[Module] = relationship(back_populates="topics")


class TopicProgress(Base):
    __tablename__ = "topic_progress"
    __table_args__ = (UniqueConstraint("student_id", "topic_code", name="uq_progress_student_topic"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    topic_code: Mapped[str] = mapped_column(ForeignKey("topics.code"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="not_started")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_on: Mapped[date | None] = mapped_column(Date)
    questions_attempted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    questions_correct: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    questions_wrong: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    questions_skipped: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_weak: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    last_studied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @property
    def accuracy(self) -> float | None:
        answered = self.questions_correct + self.questions_wrong
        return round(100.0 * self.questions_correct / answered, 1) if answered else None


class StudySession(Base):
    __tablename__ = "study_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    study_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    topic_code: Mapped[str | None] = mapped_column(ForeignKey("topics.code"))
    activity: Mapped[str] = mapped_column(String(20), nullable=False)
    minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fingerprint: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    topic_code: Mapped[str] = mapped_column(ForeignKey("topics.code"), nullable=False, index=True)
    difficulty: Mapped[str] = mapped_column(String(12), nullable=False)
    source: Mapped[str] = mapped_column(String(60), nullable=False)
    stem: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list] = mapped_column(JSONB, nullable=False)
    correct_index: Mapped[int] = mapped_column(Integer, nullable=False)
    solution_steps: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    option_explanations: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Test(Base):
    __tablename__ = "tests"
    __test__ = False  # not a pytest class

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    kind: Mapped[str] = mapped_column(String(12), nullable=False)  # practice | mock
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    topic_code: Mapped[str | None] = mapped_column(ForeignKey("topics.code"))
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    marks_correct: Mapped[float] = mapped_column(Float, nullable=False, default=3.0)
    marks_wrong: Mapped[float] = mapped_column(Float, nullable=False, default=-1.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    correct: Mapped[int | None] = mapped_column(Integer)
    wrong: Mapped[int | None] = mapped_column(Integer)
    unattempted: Mapped[int | None] = mapped_column(Integer)
    score: Mapped[float | None] = mapped_column(Float)
    max_score: Mapped[float | None] = mapped_column(Float)
    accuracy: Mapped[float | None] = mapped_column(Float)
    time_taken_minutes: Mapped[int | None] = mapped_column(Integer)

    items: Mapped[list[TestItem]] = relationship(
        back_populates="test", order_by="TestItem.position", cascade="all, delete-orphan"
    )


class TestItem(Base):
    __tablename__ = "test_items"
    __test__ = False
    __table_args__ = (UniqueConstraint("test_id", "position", name="uq_test_position"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    test_id: Mapped[int] = mapped_column(ForeignKey("tests.id", ondelete="CASCADE"), nullable=False, index=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    chosen_index: Mapped[int | None] = mapped_column(Integer)
    is_correct: Mapped[bool | None] = mapped_column(Boolean)

    test: Mapped[Test] = relationship(back_populates="items")
    question: Mapped[Question] = relationship()


class Mistake(Base):
    __tablename__ = "mistakes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    topic_code: Mapped[str] = mapped_column(ForeignKey("topics.code"), nullable=False, index=True)
    question_id: Mapped[int | None] = mapped_column(ForeignKey("questions.id"))
    test_id: Mapped[int | None] = mapped_column(ForeignKey("tests.id", ondelete="SET NULL"))
    chosen_option: Mapped[str | None] = mapped_column(String(1))
    correct_option: Mapped[str | None] = mapped_column(String(1))
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class RevisionItem(Base):
    __tablename__ = "revision_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    topic_code: Mapped[str] = mapped_column(ForeignKey("topics.code"), nullable=False, index=True)
    cycle: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    stage: Mapped[int] = mapped_column(Integer, nullable=False)  # 1..5 = Day 1/3/7/15/30, 0 = remedial
    interval_days: Mapped[int] = mapped_column(Integer, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    completed_on: Mapped[date | None] = mapped_column(Date)
    score_percent: Mapped[float | None] = mapped_column(Float)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")


class FormulaNote(Base):
    __tablename__ = "formula_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_id: Mapped[int | None] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"))
    topic_code: Mapped[str] = mapped_column(ForeignKey("topics.code"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    formula: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")
    source: Mapped[str] = mapped_column(String(20), nullable=False)  # seed | student
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


# ---------- OAuth storage (single-user authorization server) ----------


class OAuthClient(Base):
    __tablename__ = "oauth_clients"

    client_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    client_info: Mapped[dict] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class OAuthPending(Base):
    """An /authorize request waiting for the teacher password."""

    __tablename__ = "oauth_pending"

    txn: Mapped[str] = mapped_column(String(100), primary_key=True)
    client_id: Mapped[str] = mapped_column(String(100), nullable=False)
    params: Mapped[dict] = mapped_column(JSONB, nullable=False)
    expires_at: Mapped[float] = mapped_column(Float, nullable=False)


class OAuthCode(Base):
    __tablename__ = "oauth_codes"

    code: Mapped[str] = mapped_column(String(200), primary_key=True)
    client_id: Mapped[str] = mapped_column(String(100), nullable=False)
    data: Mapped[dict] = mapped_column(JSONB, nullable=False)
    expires_at: Mapped[float] = mapped_column(Float, nullable=False)


class OAuthToken(Base):
    """Only SHA-256 hashes of tokens are stored."""

    __tablename__ = "oauth_tokens"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    kind: Mapped[str] = mapped_column(String(10), nullable=False)  # access | refresh
    client_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    scopes: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    resource: Mapped[str | None] = mapped_column(String(300))
    expires_at: Mapped[int | None] = mapped_column(Integer)
    revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
