from __future__ import annotations

import anthropic

from core.analyzer import analyze_samples
from core.interviewer import generate_generic_questions
from core.profile_store import Profile, load_profile, save_profile


def build_profile_phase_a(samples: list[str]) -> dict:
    """Phase A: analyse samples + return generic interview questions."""
    client = _get_client()
    profile = load_profile()

    personality = analyze_samples(samples, client)
    profile = Profile(
        facts=profile.facts,
        personality=personality,
        samples=profile.samples + samples,
        refinement_history=profile.refinement_history,
    )
    save_profile(profile)

    questions = generate_generic_questions(profile, client)
    return {
        "status": "questions_ready",
        "personality_captured": personality.model_dump(),
        "questions": questions,
        "message": (
            "I've analysed your writing samples and extracted some personality signals. "
            "Please answer the following questions so I can build a complete profile."
        ),
    }


def build_profile_phase_b(answers: dict[str, str]) -> dict:
    """Phase B: incorporate interview answers into profile."""
    client = _get_client()
    profile = load_profile()

    # Let Claude merge the answers into the profile fields
    merge_prompt = (
        "Given this existing personality profile and the interview answers below, "
        "return an updated profile JSON that incorporates the answers. "
        "Preserve existing data; enrich it with new information.\n\n"
        f"Existing profile:\n{profile.model_dump_json(indent=2)}\n\n"
        f"Interview answers:\n{answers}\n\n"
        "Return only valid JSON matching the profile schema."
    )
    msg = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        messages=[{"role": "user", "content": merge_prompt}],
    )

    import json

    raw = msg.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    updated = Profile.model_validate_json(raw)
    save_profile(updated)

    return {
        "status": "profile_complete",
        "profile": updated.model_dump(),
        "message": "Profile built and saved. You're ready to generate documents.",
    }


def _get_client() -> anthropic.Anthropic:
    import os
    from dotenv import load_dotenv

    load_dotenv()
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not set")
    return anthropic.Anthropic(api_key=api_key)
