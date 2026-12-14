"""MCP server definition: 12 tools, /health, OAuth pages, Streamable HTTP app at /mcp."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from datetime import date
from typing import Annotated, Literal, TypeVar

from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions, RevocationOptions
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app import __version__
from app import services as svc
from app.auth import SCOPE, StaticKeyVerifier, TeacherOAuthProvider
from app.config import Settings, get_settings
from app.db import check_database, session_scope
from app.schemas import (
    AuthoredMCQ,
    Dashboard,
    FormulaReport,
    LessonPlan,
    ProfileUpdate,
    ProgressSummary,
    ProgressUpdate,
    RevisionReport,
    ScheduleBlock,
    StudentProfile,
    StudyPlan,
    SyllabusReport,
    TestPaper,
    TestResult,
    WeaknessReport,
)

log = logging.getLogger("uptgt.server")
T = TypeVar("T")

INSTRUCTIONS = """You are Santosh's personal UP TGT Mathematics teacher.
At the start of every class: call get_daily_dashboard, then revision_scheduler(action='due'), then explain_topic for the topic to teach.
Teach in Hinglish, from beginner level, one concept at a time, never skipping calculation steps; ask a question and wait for the answer.
Use generate_mcqs / generate_mock_test for practice. NEVER reveal or hint the correct option before the student answers; grade only with evaluate_test.
Generated questions are practice questions, never PYQs. Marking is +3 / -1 / 0.
At the end of the class save progress with track_progress (topic status + minutes per activity) and run identify_weakness.
Only say progress is saved when a tool returned saved=true or a result object."""

READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)


def _run(name: str, fn: Callable[..., T], *args, **kwargs) -> T:
    t0 = time.perf_counter()
    try:
        with session_scope() as s:
            out = fn(s, *args, **kwargs)
        log.info("tool=%s ok in %.0f ms", name, (time.perf_counter() - t0) * 1000)
        return out
    except Exception as exc:
        log.warning("tool=%s failed in %.0f ms: %s", name, (time.perf_counter() - t0) * 1000, type(exc).__name__)
        raise


class TrackProgressResult(BaseModel):
    update: ProgressUpdate | None = None
    summary: ProgressSummary | None = None


TopicArg = Annotated[str, Field(min_length=2, max_length=120, description="Topic code (e.g. 'quadratic_equations') or name (e.g. 'Quadratic Equations').")]


def create_mcp(settings: Settings) -> MCPServer:
    base = settings.public_base_url
    if settings.oauth_enabled:
        provider = TeacherOAuthProvider(settings)
        mcp = MCPServer(
            name="UPTGT_AI_TEACHER", title="UP TGT AI Mathematics Teacher", version=__version__, instructions=INSTRUCTIONS,
            auth_server_provider=provider,
            auth=AuthSettings(
                issuer_url=base, resource_server_url=settings.mcp_url, validate_token_resource=False, required_scopes=[SCOPE],
                client_registration_options=ClientRegistrationOptions(enabled=True, valid_scopes=[SCOPE], default_scopes=[SCOPE]),
                revocation_options=RevocationOptions(enabled=True),
            ),
        )
        mcp.custom_route("/oauth/login", methods=["GET", "POST"])(provider.login_page)
    else:
        mcp = MCPServer(
            name="UPTGT_AI_TEACHER", title="UP TGT AI Mathematics Teacher", version=__version__, instructions=INSTRUCTIONS,
            token_verifier=StaticKeyVerifier(settings),
            auth=AuthSettings(issuer_url=base, resource_server_url=None, required_scopes=[SCOPE]),
        )

    @mcp.custom_route("/health", methods=["GET"])
    async def health(_: Request) -> Response:
        import anyio

        try:
            await anyio.to_thread.run_sync(check_database)
            db = "ok"
        except Exception as exc:  # pragma: no cover - exercised manually
            log.error("Health check DB failure: %s", type(exc).__name__)
            db = "error"
        status = 200 if db == "ok" else 503
        return JSONResponse({"status": "ok" if db == "ok" else "degraded", "database": db, "service": "UPTGT_AI_TEACHER",
                             "version": __version__}, status_code=status)

    @mcp.custom_route("/", methods=["GET"])
    async def root(_: Request) -> Response:
        return JSONResponse({"service": "UPTGT_AI_TEACHER", "mcp_endpoint": settings.mcp_url, "health": f"{base}/health",
                             "auth": "OAuth 2.1 + Bearer API key" if settings.oauth_enabled else "Bearer API key"})

    @mcp.prompt(name="start_class", title="Start my UP TGT Mathematics class")
    def start_class(day: str = "") -> str:
        """Start today's coaching class: check saved progress, revise, teach, test and save."""
        label = f"Day {day} " if day else ""
        return (f"Start my UP TGT Mathematics {label}class. First call get_daily_dashboard and revision_scheduler(action='due'). "
                "Do due revisions first. Then call explain_topic for the current or next topic and teach it in Hinglish, "
                "beginner level, one concept at a time, waiting for my answers. Give MCQs with generate_mcqs, never reveal answers "
                "before I attempt, grade with evaluate_test, and at the end save progress with track_progress and run identify_weakness.")

    # ---------------------------------------------------------------- tools

    @mcp.tool(annotations=WRITE)
    def explain_topic(
        topic: TopicArg,
        language: Annotated[str, Field(max_length=40, description="Teaching language. Default Hinglish.")] = "Hinglish",
        mark_started: Annotated[bool, Field(description="Mark the topic as in progress for the student.")] = True,
    ) -> LessonPlan:
        """Start or continue teaching a topic. Returns the 15-step lesson sequence (introduction -> interactive test),
        key formulas, common mistakes, the student's history on this topic and pending revisions. Claude teaches the
        content itself following the sequence, in Hinglish, one concept at a time, waiting for answers."""
        return _run("explain_topic", svc.explain_topic, topic, language, mark_started)

    @mcp.tool(annotations=WRITE)
    def generate_mcqs(
        topic: TopicArg,
        count: Annotated[int, Field(ge=1, le=20, description="Number of questions (1-20).")] = 5,
        difficulty: Annotated[Literal["easy", "moderate", "exam", "mixed"], Field(description="easy, moderate, exam or mixed.")] = "mixed",
        questions: Annotated[list[AuthoredMCQ] | None, Field(max_length=20, description=(
            "Optional. MCQs written by Claude for topics without a built-in generator (or for richer questions). "
            "The server stores them, blocks duplicates, hides answers and grades them in evaluate_test."))] = None,
    ) -> TestPaper:
        """Create a practice MCQ set for a topic. Answers are NOT returned: show the questions to the student,
        collect answers, then call evaluate_test. Previously asked questions are never repeated (fingerprint check)."""
        return _run("generate_mcqs", svc.generate_mcqs, topic, count, difficulty, questions)

    @mcp.tool(annotations=WRITE)
    def evaluate_test(
        test_id: Annotated[int, Field(ge=1, description="test_id from generate_mcqs or generate_mock_test.")],
        answers: Annotated[dict[int, Literal["A", "B", "C", "D", "a", "b", "c", "d"] | None], Field(
            description="Map of question number to chosen option, e.g. {\"1\": \"B\", \"2\": null}. Missing = unattempted.")],
        time_taken_minutes: Annotated[int | None, Field(ge=0, le=600, description="Optional time spent; logged as study time.")] = None,
    ) -> TestResult:
        """Grade a test with +3/-1/0 marking, reveal correct answers with step-by-step solutions and option-wise
        explanations, save mistakes, update topic accuracy and weak-topic analysis. A test can be graded once."""
        clean = {k: (v.upper() if v else None) for k, v in answers.items()}
        return _run("evaluate_test", svc.evaluate_test, test_id, clean, time_taken_minutes)

    @mcp.tool(annotations=WRITE)
    def create_study_plan(
        plan_date: Annotated[date | None, Field(description="Date (YYYY-MM-DD). Default today (India time).")] = None,
        blocks: Annotated[list[ScheduleBlock] | None, Field(max_length=12, description=(
            "Optional custom schedule: list of {activity, minutes, label}. activity is concept, practice, mcq, revision, test or other."))] = None,
        save_as_default: Annotated[bool, Field(description="Save the custom blocks as the student's daily schedule.")] = False,
    ) -> StudyPlan:
        """Build the day's study plan. Default 8 hours: 2h concept, 2h solved examples/practice, 2h MCQs, 1h revision,
        1h test and analysis. Fills in the focus topic and due revisions. Pass blocks to change the schedule."""
        return _run("create_study_plan", svc.create_study_plan, plan_date, blocks, save_as_default)

    @mcp.tool(annotations=WRITE)
    def generate_mock_test(
        num_questions: Annotated[int, Field(ge=5, le=120, description="Number of Maths MCQs (real paper: 90 Maths + 30 GK).")] = 30,
        topics: Annotated[list[str] | None, Field(max_length=40, description="Optional list of topic codes or names.")] = None,
        only_studied_topics: Annotated[bool, Field(description="Only use topics the student has started or completed.")] = False,
    ) -> TestPaper:
        """Create an exam-style mixed mock test (1 minute per question, +3/-1). Answers are hidden until evaluate_test."""
        return _run("generate_mock_test", svc.generate_mock_test, num_questions, topics, only_studied_topics)

    @mcp.tool(annotations=WRITE)
    def track_progress(
        action: Annotated[Literal["log", "summary"], Field(description="'log' saves progress; 'summary' returns overall progress.")] = "log",
        topic: Annotated[str | None, Field(max_length=120, description="Topic code or name.")] = None,
        status: Annotated[Literal["not_started", "in_progress", "completed"] | None, Field(
            description="New topic status. 'completed' schedules Day 1/3/7/15/30 revisions.")] = None,
        minutes: Annotated[int, Field(ge=0, le=960, description="Study minutes to log.")] = 0,
        activity: Annotated[Literal["concept", "practice", "mcq", "revision", "test", "other"], Field(description="What the minutes were spent on.")] = "concept",
        notes: Annotated[str, Field(max_length=2000, description="Short lesson notes.")] = "",
        mistake_note: Annotated[str | None, Field(max_length=1000, description="A conceptual mistake to remember.")] = None,
        study_date: Annotated[date | None, Field(description="Date of study (default today).")] = None,
    ) -> TrackProgressResult:
        """Save learning progress (topic status, study minutes, notes, mistakes) or get an overall progress summary."""
        out = _run("track_progress", svc.track_progress, action, topic, status, minutes, activity, notes, mistake_note, study_date)
        return TrackProgressResult(summary=out) if isinstance(out, ProgressSummary) else TrackProgressResult(update=out)

    @mcp.tool(annotations=WRITE)
    def identify_weakness(
        min_attempts: Annotated[int, Field(ge=1, le=100, description="Minimum answered questions before judging a topic.")] = 5,
    ) -> WeaknessReport:
        """Analyse accuracy and saved mistakes to list weak topics (accuracy below 60%), strong topics and frequent mistakes."""
        return _run("identify_weakness", svc.identify_weakness, min_attempts)

    @mcp.tool(annotations=WRITE)
    def revision_scheduler(
        action: Annotated[Literal["due", "upcoming", "schedule", "complete", "history"], Field(description="What to do.")] = "due",
        topic: Annotated[str | None, Field(max_length=120, description="Topic for schedule/complete.")] = None,
        score_percent: Annotated[float | None, Field(ge=0, le=100, description="Revision quiz score, required for complete.")] = None,
        days_ahead: Annotated[int, Field(ge=1, le=60, description="Window for 'upcoming'.")] = 7,
        learned_on: Annotated[date | None, Field(description="For 'schedule': the date the topic was learned.")] = None,
    ) -> RevisionReport:
        """Spaced repetition on Day 1, 3, 7, 15 and 30 after a topic is learned. 'due' lists today's and overdue revisions;
        'complete' records a revision score (below 60% adds a remedial revision tomorrow)."""
        return _run("revision_scheduler", svc.revision_scheduler, action, topic, score_percent, days_ahead, learned_on)

    @mcp.tool(annotations=WRITE)
    def formula_notes(
        action: Annotated[Literal["get", "add", "search"], Field(description="get, add or search.")] = "get",
        topic: Annotated[str | None, Field(max_length=120, description="Topic code or name.")] = None,
        module: Annotated[str | None, Field(max_length=4, description="Module code M0..M17 for get.")] = None,
        title: Annotated[str | None, Field(max_length=200, description="For add.")] = None,
        formula: Annotated[str | None, Field(max_length=2000, description="For add.")] = None,
        explanation: Annotated[str, Field(max_length=2000, description="For add (Hinglish).")] = "",
        query: Annotated[str | None, Field(max_length=100, description="For search.")] = None,
    ) -> FormulaReport:
        """Read the formula bank for a topic or module, search it, or save a new formula note for the student."""
        return _run("formula_notes", svc.formula_notes, action, topic, module, title, formula, explanation, query)

    @mcp.tool(annotations=READ_ONLY)
    def syllabus_tracker(
        module: Annotated[str | None, Field(max_length=4, description="Optional module code M0..M17 or GK.")] = None,
    ) -> SyllabusReport:
        """Show the curriculum (verified against the UPESSC 2026 TGT Maths syllabus) with each topic's status,
        completion percentage, the source of the syllabus and the next topic to study."""
        return _run("syllabus_tracker", svc.syllabus_tracker, module)

    @mcp.tool(annotations=READ_ONLY)
    def get_daily_dashboard(
        on: Annotated[date | None, Field(description="Date (default today, India time).")] = None,
    ) -> Dashboard:
        """Call this first in every class. Today's class day number, study time vs target, streak, due revisions,
        current and next topic, weak topics, unfinished tests, last test score, today's plan and the next step."""
        return _run("get_daily_dashboard", svc.get_daily_dashboard, on)

    @mcp.tool(annotations=WRITE)
    def get_student_profile(
        update: Annotated[ProfileUpdate | None, Field(description="Optional fields to change (language, daily_hours, level, goal...).")] = None,
    ) -> StudentProfile:
        """Read the student's profile (exam, level, daily hours, language, learning style, goal, schedule), optionally updating it."""
        return _run("get_student_profile", svc.get_student_profile, update)

    return mcp


def create_app(settings: Settings | None = None):
    settings = settings or get_settings()
    mcp = create_mcp(settings)
    security = None
    if settings.allowed_hosts:
        security = TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=settings.allowed_hosts,
                                             allowed_origins=[f"https://{h}" for h in settings.allowed_hosts] + ["https://claude.ai"])
    return mcp.streamable_http_app(streamable_http_path="/mcp", stateless_http=True, json_response=True, transport_security=security, host="0.0.0.0")
