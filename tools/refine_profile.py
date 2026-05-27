from __future__ import annotations

from core.profile_store import RefinementEntry, load_profile, save_profile


def refine_profile(section: str, feedback: str, correction: str) -> dict:
    profile = load_profile()

    entry = RefinementEntry(section=section, feedback=feedback, correction=correction)
    updated = profile.model_copy(
        update={"refinement_history": profile.refinement_history + [entry]}
    )

    # Apply correction to the relevant field if it maps directly
    _apply_correction(updated, section, correction)
    save_profile(updated)

    return {
        "status": "refined",
        "section": section,
        "refinement_count": len(updated.refinement_history),
        "message": f"Profile updated. Correction recorded for '{section}'.",
    }


def _apply_correction(profile, section: str, correction: str) -> None:
    personality_fields = {
        "work_style", "career_narrative", "self_description",
        "self_promotion_comfort", "communication_style",
    }
    if section in personality_fields:
        if section == "self_promotion_comfort" and correction in ("low", "moderate", "high"):
            object.__setattr__(profile.personality, section, correction)
        elif section != "self_promotion_comfort":
            object.__setattr__(profile.personality, section, correction)
