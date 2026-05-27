from __future__ import annotations

import json
from pathlib import Path

import anthropic

from core.profile_store import Facts, Personality, Profile

_PROMPTS = Path(__file__).parent.parent / "prompts"
_GENERIC_TEMPLATE = (_PROMPTS / "generic_interview.txt").read_text(encoding="utf-8")
_TARGETED_TEMPLATE = (_PROMPTS / "targeted_interview.txt").read_text(encoding="utf-8")


def generate_generic_questions(profile: Profile, client: anthropic.Anthropic) -> list[str]:
    system = (
        "You are helping build a personality profile. "
        "Return a JSON array of 8-10 interview questions, one per item. "
        "Questions should feel conversational, not like a form."
    )
    prompt = (
        f"{_GENERIC_TEMPLATE}\n\n"
        f"Existing profile so far:\n{profile.model_dump_json(indent=2)}\n\n"
        "Return only a JSON array of question strings."
    )

    msg = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        system=system,
        messages=[{"role": "user", "content": prompt}],
    )

    return _parse_json_array(msg.content[0].text.strip())


def generate_targeted_questions(
    profile: Profile,
    job_description: str,
    client: anthropic.Anthropic,
) -> list[str]:
    prompt = (
        _TARGETED_TEMPLATE
        .replace("{profile}", profile.model_dump_json(indent=2))
        .replace("{job_description}", job_description)
    )
    prompt += "\n\nReturn only a JSON array of 3-5 question strings."

    msg = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )

    return _parse_json_array(msg.content[0].text.strip())


def _parse_json_array(raw: str) -> list[str]:
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []
    if isinstance(data, list):
        return [str(q) for q in data]
    return []
