import json
import pytest
import anthropic
from unittest.mock import MagicMock, patch
from core.analyzer import analyze_samples
from core.profile_store import Personality


def _make_client(response_text: str) -> anthropic.Anthropic:
    client = MagicMock(spec=anthropic.Anthropic)
    msg = MagicMock()
    msg.content = [MagicMock(text=response_text)]
    client.messages.create.return_value = msg
    return client


_SAMPLE_RESPONSE = json.dumps({
    "communication_style": "direct and concise",
    "self_promotion_comfort": "moderate",
    "values": ["autonomy", "impact"],
    "motivations": ["solving hard problems"],
    "work_style": "async-first, deep work",
    "proud_of": ["shipped X in 2 weeks"],
    "unconventional_opinions": ["meetings are waste"],
    "self_description": "builder who ships",
    "sample_phrases": ["let's just do it"],
})


def test_analyze_samples_returns_personality():
    client = _make_client(_SAMPLE_RESPONSE)
    result = analyze_samples(["I love shipping fast."], client)
    assert isinstance(result, Personality)
    assert result.communication_style == "direct and concise"
    assert result.self_promotion_comfort == "moderate"
    assert "autonomy" in result.values
    assert result.work_style == "async-first, deep work"


def test_analyze_samples_strips_code_fences():
    fenced = "```json\n" + _SAMPLE_RESPONSE + "\n```"
    client = _make_client(fenced)
    result = analyze_samples(["some text"], client)
    assert result.self_description == "builder who ships"


def test_analyze_samples_empty_input_returns_empty_personality():
    client = MagicMock(spec=anthropic.Anthropic)
    result = analyze_samples([], client)
    assert isinstance(result, Personality)
    assert result.values == []
    client.messages.create.assert_not_called()


def test_analyze_samples_missing_keys_use_defaults():
    sparse = json.dumps({"communication_style": "formal"})
    client = _make_client(sparse)
    result = analyze_samples(["text"], client)
    assert result.communication_style == "formal"
    assert result.values == []
    assert result.self_promotion_comfort == "moderate"
