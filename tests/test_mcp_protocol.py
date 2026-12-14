"""End-to-end over Streamable HTTP: initialization, tool discovery and a full Day-1 class flow."""

from __future__ import annotations

import pytest

from tests.helpers import mcp_client

EXPECTED_TOOLS = {
    "explain_topic", "generate_mcqs", "evaluate_test", "create_study_plan", "generate_mock_test", "track_progress",
    "identify_weakness", "revision_scheduler", "formula_notes", "syllabus_tracker", "get_daily_dashboard", "get_student_profile",
}

pytestmark = pytest.mark.anyio


async def test_initialization(live_server):
    async with mcp_client(live_server) as c:
        assert c.server_info.name == "UPTGT_AI_TEACHER"
        assert "Hinglish" in (c.instructions or "")
        assert c.server_capabilities.tools is not None


async def test_tool_discovery_lists_12_typed_tools(live_server):
    async with mcp_client(live_server) as c:
        tools = (await c.list_tools()).tools
        assert {t.name for t in tools} == EXPECTED_TOOLS
        for t in tools:
            assert t.description and len(t.description) > 30, t.name
            assert t.input_schema["type"] == "object"
            assert t.output_schema is not None, f"{t.name} has no structured output schema"
        gen = next(t for t in tools if t.name == "generate_mcqs")
        assert gen.input_schema["properties"]["count"]["maximum"] == 20


async def test_input_validation_errors_are_reported(live_server):
    async with mcp_client(live_server) as c:
        r = await c.call_tool("generate_mcqs", {"topic": "quadratic_equations", "count": 500})
        assert r.is_error
        r = await c.call_tool("explain_topic", {"topic": "astrology"})
        assert r.is_error and "Unknown topic" in r.content[0].text


async def test_day1_class_flow_over_http(live_server):
    """Mirrors 'Start my UP TGT Mathematics Day 1 class'."""
    async with mcp_client(live_server) as c:
        dash = (await c.call_tool("get_daily_dashboard", {})).structured_content
        assert "Day 1" in dash["greeting"] and dash["next_topic"] == "Number System"

        prof = (await c.call_tool("get_student_profile", {})).structured_content
        assert prof["language"] == "Hinglish" and prof["daily_hours"] == 8

        due = (await c.call_tool("revision_scheduler", {"action": "due"})).structured_content
        assert due["items"] == []

        lesson = (await c.call_tool("explain_topic", {"topic": "Number System"})).structured_content
        assert len(lesson["lesson_sequence"]) == 15 and lesson["key_formulas"]

        notes = (await c.call_tool("formula_notes", {"action": "get", "topic": "number_system"})).structured_content
        assert notes["formulas"]

        paper = (await c.call_tool("generate_mcqs", {"topic": "number_system", "count": 4, "difficulty": "easy"})).structured_content
        assert len(paper["questions"]) == 4
        for q in paper["questions"]:  # no answer keys or solutions leaked
            assert set(q) == {"number", "question", "options", "difficulty", "topic_code"}
        answers = {str(q["number"]): "A" for q in paper["questions"]}
        result = (await c.call_tool("evaluate_test", {"test_id": paper["test_id"], "answers": answers, "time_taken_minutes": 5})).structured_content
        assert result["correct"] + result["wrong"] == 4
        assert result["score"] == result["correct"] * 3 - result["wrong"]

        saved = (await c.call_tool("track_progress", {"topic": "number_system", "status": "completed", "minutes": 120, "activity": "concept"})).structured_content
        assert saved["update"]["saved"] is True and len(saved["update"]["revisions_scheduled"]) == 5

        plan = (await c.call_tool("create_study_plan", {})).structured_content
        assert plan["total_minutes"] == 480

        mock = (await c.call_tool("generate_mock_test", {"num_questions": 10})).structured_content
        assert len(mock["questions"]) == 10 and mock["duration_minutes"] == 10

        weak = (await c.call_tool("identify_weakness", {})).structured_content
        assert "weak_topics" in weak

        syl = (await c.call_tool("syllabus_tracker", {})).structured_content
        assert syl["completed_topics"] == 1 and syl["student_requested_topics_covered"] is True

        summary = (await c.call_tool("track_progress", {"action": "summary"})).structured_content["summary"]
        assert summary["topics_completed"] == 1 and summary["tests_taken"] == 1

    # progress persists across a brand-new connection
    async with mcp_client(live_server) as c2:
        dash2 = (await c2.call_tool("get_daily_dashboard", {})).structured_content
        assert dash2["study_minutes_today"] >= 125
        assert dash2["last_test"]["test_id"] == paper["test_id"]


async def test_start_class_prompt(live_server):
    async with mcp_client(live_server) as c:
        prompts = (await c.list_prompts()).prompts
        assert [p.name for p in prompts] == ["start_class"]
        msg = await c.get_prompt("start_class", {"day": "1"})
        assert "Day 1" in msg.messages[0].content.text and "get_daily_dashboard" in msg.messages[0].content.text
