from __future__ import annotations

from core.profile_store import load_profile


def view_profile() -> dict:
    profile = load_profile()
    return {
        "status": "ok",
        "profile": profile.model_dump(),
        "has_personality": bool(
            profile.personality.values
            or profile.personality.work_style
            or profile.personality.career_narrative
        ),
        "has_facts": bool(
            profile.facts.name
            or profile.facts.experience
            or profile.facts.education
        ),
        "refinement_count": len(profile.refinement_history),
    }
