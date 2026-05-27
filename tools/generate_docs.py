from __future__ import annotations

from pathlib import Path

import anthropic

from core.interviewer import generate_targeted_questions
from core.profile_store import load_profile

_GENERATE_TEMPLATE = (
    Path(__file__).parent.parent / "prompts" / "generate_docs.txt"
).read_text(encoding="utf-8")


def generate_docs_phase_a(job_description: str) -> dict:
    """Phase A: identify profile gaps, return targeted questions for this role."""
    client = _get_client()
    profile = load_profile()

    questions = generate_targeted_questions(profile, job_description, client)
    return {
        "status": "questions_ready",
        "questions": questions,
        "message": (
            "Before I write your documents, I have a few questions specific to this role. "
            "Your answers let me angle the CV and cover letter correctly."
        ),
    }


def generate_docs_phase_b(job_description: str, answers: dict[str, str]) -> dict:
    """Phase B: generate CV, cover letter, LinkedIn from profile + JD + answers."""
    client = _get_client()
    profile = load_profile()

    application_context = {
        "targeted_answers": answers,
        "job_description_summary": job_description[:500],
    }

    prompt = (
        _GENERATE_TEMPLATE
        .replace("{profile}", profile.model_dump_json(indent=2))
        .replace("{application_context}", str(application_context))
        .replace("{job_description}", job_description)
    )

    msg = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = msg.content[0].text
    cv, cover_letter, linkedin = _parse_output(raw)

    return {
        "status": "documents_ready",
        "cv": cv,
        "cover_letter": cover_letter,
        "linkedin_summary": linkedin,
        "message": "Documents generated. Review and adjust as needed.",
    }


def _parse_output(raw: str) -> tuple[str, str, str]:
    parts = {"cv": "", "cover_letter": "", "linkedin": ""}
    current = None
    lines: list[str] = []

    for line in raw.splitlines():
        stripped = line.strip()
        if stripped == "===CV===":
            if current:
                parts[current] = "\n".join(lines).strip()
            current = "cv"
            lines = []
        elif stripped == "===COVER_LETTER===":
            if current:
                parts[current] = "\n".join(lines).strip()
            current = "cover_letter"
            lines = []
        elif stripped == "===LINKEDIN===":
            if current:
                parts[current] = "\n".join(lines).strip()
            current = "linkedin"
            lines = []
        elif current:
            lines.append(line)

    if current:
        parts[current] = "\n".join(lines).strip()

    return parts["cv"], parts["cover_letter"], parts["linkedin"]


def _get_client() -> anthropic.Anthropic:
    import os
    from dotenv import load_dotenv

    load_dotenv()
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not set")
    return anthropic.Anthropic(api_key=api_key)
