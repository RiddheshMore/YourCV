import pytest
from unittest.mock import patch, MagicMock


def test_build_profile_phase_a_routes():
    from server import build_profile

    with patch("server.build_profile_phase_a", return_value={"status": "questions_ready", "questions": []}) as mock_a:
        result = build_profile(phase="a", samples=["sample text"])
    mock_a.assert_called_once_with(["sample text"])
    assert result["status"] == "questions_ready"


def test_build_profile_phase_b_routes():
    from server import build_profile

    with patch("server.build_profile_phase_b", return_value={"status": "profile_complete"}) as mock_b:
        result = build_profile(phase="b", answers={"q1": "ans"})
    mock_b.assert_called_once_with({"q1": "ans"})
    assert result["status"] == "profile_complete"


def test_build_profile_unknown_phase_returns_error():
    from server import build_profile

    result = build_profile(phase="x")
    assert "error" in result


def test_generate_docs_phase_a_routes():
    from server import generate_docs

    with patch("server.generate_docs_phase_a", return_value={"status": "questions_ready", "questions": []}) as mock_a:
        result = generate_docs(job_description="ML role", phase="a")
    mock_a.assert_called_once_with("ML role")
    assert result["status"] == "questions_ready"


def test_generate_docs_phase_b_routes():
    from server import generate_docs

    with patch("server.generate_docs_phase_b", return_value={"status": "documents_ready", "cv": "", "cover_letter": "", "linkedin_summary": ""}) as mock_b:
        result = generate_docs(job_description="ML role", phase="b", answers={"q1": "yes"})
    mock_b.assert_called_once_with("ML role", {"q1": "yes"})
    assert result["status"] == "documents_ready"


def test_refine_profile_tool_routes():
    from server import refine_profile_tool

    with patch("server.refine_profile", return_value={"status": "refined", "section": "work_style", "refinement_count": 1, "message": ""}) as mock_r:
        result = refine_profile_tool("work_style", "too formal", "async-first")
    mock_r.assert_called_once_with("work_style", "too formal", "async-first")
    assert result["status"] == "refined"


def test_view_profile_tool_routes():
    from server import view_profile_tool

    with patch("server.view_profile", return_value={"status": "ok", "profile": {}, "has_personality": False, "has_facts": False, "refinement_count": 0}) as mock_v:
        result = view_profile_tool()
    mock_v.assert_called_once()
    assert result["status"] == "ok"
