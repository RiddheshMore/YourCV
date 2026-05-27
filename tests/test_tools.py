import json
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch
import anthropic

from core.profile_store import Profile, Facts, Personality, save_profile


def _make_client(response_text: str) -> anthropic.Anthropic:
    client = MagicMock(spec=anthropic.Anthropic)
    msg = MagicMock()
    msg.content = [MagicMock(text=response_text)]
    client.messages.create.return_value = msg
    return client


# ── build_profile ──────────────────────────────────────────────────────────────

class TestBuildProfilePhaseA:
    def test_returns_questions_and_personality(self, tmp_path):
        from tools.build_profile import build_profile_phase_a

        personality_json = json.dumps({
            "communication_style": "direct",
            "self_promotion_comfort": "low",
            "values": ["honesty"],
            "motivations": [],
            "work_style": "",
            "proud_of": [],
            "unconventional_opinions": [],
            "self_description": "",
            "sample_phrases": [],
        })
        questions_json = json.dumps(["Q1?", "Q2?"])

        call_count = 0

        def side_effect(**kwargs):
            nonlocal call_count
            call_count += 1
            msg = MagicMock()
            msg.content = [MagicMock(text=personality_json if call_count == 1 else questions_json)]
            return msg

        client = MagicMock(spec=anthropic.Anthropic)
        client.messages.create.side_effect = side_effect

        with (
            patch("tools.build_profile._get_client", return_value=client),
            patch("tools.build_profile.load_profile", return_value=Profile()),
            patch("tools.build_profile.save_profile"),
        ):
            result = build_profile_phase_a(["I love shipping fast."])

        assert result["status"] == "questions_ready"
        assert "questions" in result
        assert len(result["questions"]) == 2

    def test_empty_samples_still_returns_questions(self):
        from tools.build_profile import build_profile_phase_a

        questions_json = json.dumps(["Q1?"])
        client = _make_client(questions_json)

        with (
            patch("tools.build_profile._get_client", return_value=client),
            patch("tools.build_profile.load_profile", return_value=Profile()),
            patch("tools.build_profile.save_profile"),
        ):
            result = build_profile_phase_a([])

        assert result["status"] == "questions_ready"


class TestBuildProfilePhaseB:
    def test_saves_updated_profile(self, tmp_path):
        from tools.build_profile import build_profile_phase_b

        updated_profile = Profile(facts=Facts(name="Alice"))
        client = _make_client(updated_profile.model_dump_json())

        saved = []

        with (
            patch("tools.build_profile._get_client", return_value=client),
            patch("tools.build_profile.load_profile", return_value=Profile()),
            patch("tools.build_profile.save_profile", side_effect=lambda p: saved.append(p)),
        ):
            result = build_profile_phase_b({"q1": "I led a team of 5."})

        assert result["status"] == "profile_complete"
        assert len(saved) == 1
        assert saved[0].facts.name == "Alice"


# ── generate_docs ──────────────────────────────────────────────────────────────

class TestGenerateDocsPhaseA:
    def test_returns_questions(self):
        from tools.generate_docs import generate_docs_phase_a

        client = _make_client(json.dumps(["Relevant experience with X?", "Culture fit?"]))

        with (
            patch("tools.generate_docs._get_client", return_value=client),
            patch("tools.generate_docs.load_profile", return_value=Profile()),
        ):
            result = generate_docs_phase_a("We need an ML engineer.")

        assert result["status"] == "questions_ready"
        assert len(result["questions"]) == 2


class TestGenerateDocsPhaseB:
    _OUTPUT = (
        "===CV===\n# Alice Resume\n"
        "===COVER_LETTER===\nDear Hiring Manager,\n"
        "===LINKEDIN===\nBuilder who ships.\n"
    )

    def test_returns_three_documents(self):
        from tools.generate_docs import generate_docs_phase_b

        client = _make_client(self._OUTPUT)

        with (
            patch("tools.generate_docs._get_client", return_value=client),
            patch("tools.generate_docs.load_profile", return_value=Profile(facts=Facts(name="Alice"))),
        ):
            result = generate_docs_phase_b("ML engineer role.", {"q1": "Yes I have."})

        assert result["status"] == "documents_ready"
        assert "Alice Resume" in result["cv"]
        assert "Dear Hiring Manager" in result["cover_letter"]
        assert "Builder who ships" in result["linkedin_summary"]

    def test_parse_output_handles_missing_sections(self):
        from tools.generate_docs import _parse_output

        raw = "===CV===\nsome cv\n===COVER_LETTER===\nsome letter\n"
        cv, cl, li = _parse_output(raw)
        assert cv == "some cv"
        assert cl == "some letter"
        assert li == ""


# ── refine_profile ─────────────────────────────────────────────────────────────

class TestRefineProfile:
    def test_records_refinement_entry(self, tmp_path):
        from tools.refine_profile import refine_profile

        profile = Profile()
        saved = []

        with (
            patch("tools.refine_profile.load_profile", return_value=profile),
            patch("tools.refine_profile.save_profile", side_effect=lambda p: saved.append(p)),
        ):
            result = refine_profile("work_style", "too formal", "async-first, deep work")

        assert result["status"] == "refined"
        assert result["refinement_count"] == 1
        assert saved[0].refinement_history[0].section == "work_style"

    def test_applies_correction_to_personality_field(self):
        from tools.refine_profile import refine_profile

        profile = Profile()
        saved = []

        with (
            patch("tools.refine_profile.load_profile", return_value=profile),
            patch("tools.refine_profile.save_profile", side_effect=lambda p: saved.append(p)),
        ):
            refine_profile("work_style", "too vague", "deep async work")

        assert saved[0].personality.work_style == "deep async work"


# ── view_profile ───────────────────────────────────────────────────────────────

class TestViewProfile:
    def test_returns_profile_dict(self):
        from tools.view_profile import view_profile

        profile = Profile(facts=Facts(name="Bob"), personality=Personality(values=["honesty"]))

        with patch("tools.view_profile.load_profile", return_value=profile):
            result = view_profile()

        assert result["status"] == "ok"
        assert result["profile"]["facts"]["name"] == "Bob"
        assert result["has_personality"] is True
        assert result["has_facts"] is True

    def test_flags_empty_profile(self):
        from tools.view_profile import view_profile

        with patch("tools.view_profile.load_profile", return_value=Profile()):
            result = view_profile()

        assert result["has_personality"] is False
        assert result["has_facts"] is False
