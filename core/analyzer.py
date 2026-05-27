from __future__ import annotations

import json
from pathlib import Path

import anthropic

from core.profile_store import Personality

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "analyze_samples.txt"
_PROMPT_TEMPLATE = _PROMPT_PATH.read_text(encoding="utf-8")


def analyze_samples(samples: list[str], client: anthropic.Anthropic) -> Personality:
    if not samples:
        return Personality()

    combined = "\n\n---\n\n".join(samples)
    prompt = _PROMPT_TEMPLATE.replace("{samples}", combined)

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()
    # strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    data = json.loads(raw)

    return Personality(
        communication_style=data.get("communication_style", ""),
        self_promotion_comfort=data.get("self_promotion_comfort", "moderate"),
        values=data.get("values", []),
        motivations=data.get("motivations", []),
        work_style=data.get("work_style", ""),
        proud_of=data.get("proud_of", []),
        unconventional_opinions=data.get("unconventional_opinions", []),
        self_description=data.get("self_description", ""),
    )
