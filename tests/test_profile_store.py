import pytest
from pathlib import Path
from core.profile_store import (
    Profile, Facts, Personality, RefinementEntry,
    load_profile, save_profile
)


def test_empty_profile_has_defaults():
    p = Profile()
    assert p.facts.name == ""
    assert p.facts.education == []
    assert p.personality.values == []
    assert p.personality.self_promotion_comfort == "moderate"
    assert p.samples == []
    assert p.refinement_history == []


def test_profile_serializes_to_json():
    p = Profile(
        facts=Facts(name="Alice"),
        personality=Personality(work_style="async-first"),
    )
    data = p.model_dump()
    assert data["facts"]["name"] == "Alice"
    assert data["personality"]["work_style"] == "async-first"


def test_load_profile_returns_empty_when_no_file(tmp_path):
    profile = load_profile(path=tmp_path / "profile.json")
    assert isinstance(profile, Profile)
    assert profile.facts.name == ""


def test_save_and_load_roundtrip(tmp_path):
    fake_path = tmp_path / "profile.json"
    profile = Profile(
        facts=Facts(name="Bob"),
        personality=Personality(career_narrative="Started in ops, moved to product."),
    )
    save_profile(profile, path=fake_path)
    loaded = load_profile(path=fake_path)
    assert loaded.facts.name == "Bob"
    assert loaded.personality.career_narrative == "Started in ops, moved to product."


def test_refinement_entry_appends():
    p = Profile()
    entry = RefinementEntry(
        section="work_style",
        feedback="too formal",
        correction="I work best async with occasional syncs",
    )
    p.refinement_history.append(entry)
    assert len(p.refinement_history) == 1
    assert p.refinement_history[0].section == "work_style"
