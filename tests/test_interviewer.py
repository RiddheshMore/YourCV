import json
import pytest
import anthropic
from unittest.mock import MagicMock
from core.interviewer import generate_generic_questions, generate_targeted_questions
from core.profile_store import Profile, Facts, Personality


def _make_client(response_text: str) -> anthropic.Anthropic:
    client = MagicMock(spec=anthropic.Anthropic)
    msg = MagicMock()
    msg.content = [MagicMock(text=response_text)]
    client.messages.create.return_value = msg
    return client


_QUESTIONS = ["Tell me about your career.", "What are you proud of?", "How do you work?"]


def test_generate_generic_questions_returns_list():
    client = _make_client(json.dumps(_QUESTIONS))
    profile = Profile()
    result = generate_generic_questions(profile, client)
    assert isinstance(result, list)
    assert len(result) == 3
    assert result[0] == "Tell me about your career."


def test_generate_generic_questions_strips_code_fences():
    fenced = "```json\n" + json.dumps(_QUESTIONS) + "\n```"
    client = _make_client(fenced)
    result = generate_generic_questions(Profile(), client)
    assert len(result) == 3


def test_generate_targeted_questions_returns_list():
    targeted = ["Do you have experience with X?", "Does async work match your style?"]
    client = _make_client(json.dumps(targeted))
    profile = Profile(
        facts=Facts(name="Alice"),
        personality=Personality(work_style="async-first"),
    )
    result = generate_targeted_questions(profile, "We need X and Y skills.", client)
    assert len(result) == 2
    assert "Do you have experience with X?" in result


def test_generate_targeted_questions_passes_jd_in_prompt():
    client = _make_client(json.dumps(["Q1"]))
    profile = Profile()
    generate_targeted_questions(profile, "Looking for Python expert.", client)
    call_args = client.messages.create.call_args
    prompt_text = call_args.kwargs["messages"][0]["content"]
    assert "Looking for Python expert." in prompt_text


def test_parse_invalid_json_returns_empty():
    client = _make_client("not valid json at all")
    result = generate_generic_questions(Profile(), client)
    assert result == []
