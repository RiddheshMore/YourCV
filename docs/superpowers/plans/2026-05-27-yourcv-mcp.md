# YourCV MCP Server Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an MCP server that learns a user's personality through writing sample analysis + interview, then generates authentic CVs, cover letters, and LinkedIn summaries tailored to specific job descriptions.

**Architecture:** Python MCP server using FastMCP. Core pipeline: analyze samples → build personality profile → targeted interview per job → generate docs. Profile stored as local JSON (gitignored). Claude API calls use prompt caching for cost efficiency.

**Tech Stack:** Python 3.11+, `mcp` SDK (FastMCP), `anthropic` SDK, `pydantic` v2, `pytest`, `pytest-mock`

---

## File Map

| File | Responsibility |
|------|---------------|
| `server.py` | FastMCP entry point, registers 4 tools |
| `core/profile_store.py` | Pydantic models (Profile, Facts, Personality) + JSON read/write |
| `core/analyzer.py` | Call Claude to extract personality signals from writing samples |
| `core/interviewer.py` | Generate generic onboarding questions + JD-targeted questions |
| `tools/build_profile.py` | MCP tool: onboarding flow (samples → analysis → questions → save) |
| `tools/generate_docs.py` | MCP tool: per-application flow (JD → targeted Qs → CV+CL+LinkedIn) |
| `tools/refine_profile.py` | MCP tool: apply user feedback to profile |
| `tools/view_profile.py` | MCP tool: return profile JSON |
| `prompts/analyze_samples.txt` | Prompt: extract personality from writing |
| `prompts/generic_interview.txt` | Prompt: generate onboarding questions |
| `prompts/targeted_interview.txt` | Prompt: generate JD-specific questions |
| `prompts/generate_docs.txt` | Prompt: write CV/CL/LinkedIn in user's personality |
| `tests/test_profile_store.py` | Unit tests for profile models + persistence |
| `tests/test_analyzer.py` | Unit tests for analyzer (mocked Claude) |
| `tests/test_interviewer.py` | Unit tests for interviewer (mocked Claude) |
| `tests/test_tools.py` | Unit tests for all 4 tools (mocked Claude + file I/O) |
| `tests/test_server.py` | Integration test: server registers all tools |

---

## Task 1: Project Scaffold

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `.gitignore`
- Create: `data/.gitkeep`
- Create: `prompts/` (empty dir placeholder)
- Create: `core/__init__.py`
- Create: `tools/__init__.py`
- Create: `tests/__init__.py`

- [ ] **Step 1: Create requirements.txt**

```
mcp>=1.0.0
anthropic>=0.40.0
pydantic>=2.0.0
pytest>=8.0.0
pytest-mock>=3.12.0
python-dotenv>=1.0.0
```

- [ ] **Step 2: Create .env.example**

```
ANTHROPIC_API_KEY=your_api_key_here
```

- [ ] **Step 3: Create .gitignore**

```
data/profile.json
.env
__pycache__/
*.pyc
.pytest_cache/
*.egg-info/
dist/
.venv/
```

- [ ] **Step 4: Create directory structure**

```bash
mkdir -p data prompts core tools tests
touch data/.gitkeep core/__init__.py tools/__init__.py tests/__init__.py
```

- [ ] **Step 5: Install dependencies**

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Expected: all packages install without error.

- [ ] **Step 6: Commit**

```bash
git add requirements.txt .env.example .gitignore data/.gitkeep core/__init__.py tools/__init__.py tests/__init__.py
git commit -m "chore: scaffold project structure and install deps"
```

---

## Task 2: Profile Schema + Store

**Files:**
- Create: `core/profile_store.py`
- Create: `tests/test_profile_store.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_profile_store.py`:

```python
import json
import pytest
from pathlib import Path
from unittest.mock import patch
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
    p = Profile()
    p.facts.name = "Alice"
    p.personality.work_style = "async-first"
    data = json.loads(p.model_dump_json())
    assert data["facts"]["name"] == "Alice"
    assert data["personality"]["work_style"] == "async-first"


def test_load_profile_returns_empty_when_no_file(tmp_path):
    fake_path = tmp_path / "profile.json"
    with patch("core.profile_store.DATA_PATH", fake_path):
        profile = load_profile()
    assert isinstance(profile, Profile)
    assert profile.facts.name == ""


def test_save_and_load_roundtrip(tmp_path):
    fake_path = tmp_path / "profile.json"
    profile = Profile()
    profile.facts.name = "Bob"
    profile.personality.career_narrative = "Started in ops, moved to product."
    with patch("core.profile_store.DATA_PATH", fake_path):
        save_profile(profile)
        loaded = load_profile()
    assert loaded.facts.name == "Bob"
    assert loaded.personality.career_narrative == "Started in ops, moved to product."


def test_refinement_entry_appends():
    p = Profile()
    entry = RefinementEntry(
        section="work_style",
        feedback="too formal",
        correction="I work best async with occasional syncs"
    )
    p.refinement_history.append(entry)
    assert len(p.refinement_history) == 1
    assert p.refinement_history[0].section == "work_style"
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/test_profile_store.py -v
```

Expected: `ModuleNotFoundError: No module named 'core.profile_store'`

- [ ] **Step 3: Implement core/profile_store.py**

```python
from __future__ import annotations
import json
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, Field

DATA_PATH = Path(__file__).parent.parent / "data" / "profile.json"


class Education(BaseModel):
    institution: str = ""
    degree: str = ""
    field: str = ""
    year: str = ""
    notes: str = ""


class Experience(BaseModel):
    company: str = ""
    role: str = ""
    duration: str = ""
    description: str = ""
    achievements: list[str] = Field(default_factory=list)


class Facts(BaseModel):
    name: str = ""
    education: list[Education] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


class Personality(BaseModel):
    values: list[str] = Field(default_factory=list)
    motivations: list[str] = Field(default_factory=list)
    work_style: str = ""
    career_narrative: str = ""
    proud_of: list[str] = Field(default_factory=list)
    unconventional_opinions: list[str] = Field(default_factory=list)
    self_description: str = ""
    self_promotion_comfort: Literal["low", "moderate", "high"] = "moderate"
    communication_style: str = ""


class RefinementEntry(BaseModel):
    section: str
    feedback: str
    correction: str


class Profile(BaseModel):
    facts: Facts = Field(default_factory=Facts)
    personality: Personality = Field(default_factory=Personality)
    samples: list[str] = Field(default_factory=list)
    refinement_history: list[RefinementEntry] = Field(default_factory=list)


def load_profile() -> Profile:
    if not DATA_PATH.exists():
        return Profile()
    return Profile.model_validate_json(DATA_PATH.read_text())


def save_profile(profile: Profile) -> None:
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(profile.model_dump_json(indent=2))
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/test_profile_store.py -v
```

Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add core/profile_store.py tests/test_profile_store.py
git commit -m "feat: add profile schema and persistence"
```

---

## Task 3: Prompt Files

**Files:**
- Create: `prompts/analyze_samples.txt`
- Create: `prompts/generic_interview.txt`
- Create: `prompts/targeted_interview.txt`
- Create: `prompts/generate_docs.txt`

No tests for prompt files — content is validated implicitly by analyzer/interviewer tests.

- [ ] **Step 1: Create prompts/analyze_samples.txt**

```
You are a personality analyst. Extract genuine personality signals from a person's writing samples.

Analyze the provided samples and extract:
- values: principles or beliefs that show up consistently
- motivations: what seems to genuinely drive this person
- work_style: how they approach work (e.g. "structured and solo", "collaborative and iterative")
- career_narrative: the story arc visible across their writing
- proud_of: accomplishments or contributions they mention with energy or detail
- unconventional_opinions: non-standard views or perspectives they express
- self_description: how they describe themselves or their work
- self_promotion_comfort: "low" (understates achievements), "moderate" (balanced), or "high" (confident self-promoter)
- communication_style: direct/indirect, formal/casual, technical/human

Focus on WHAT they say and what they value — not grammar, punctuation, or sentence mechanics.

Return ONLY a valid JSON object matching this schema exactly:
{
  "values": [],
  "motivations": [],
  "work_style": "",
  "career_narrative": "",
  "proud_of": [],
  "unconventional_opinions": [],
  "self_description": "",
  "self_promotion_comfort": "moderate",
  "communication_style": ""
}
```

- [ ] **Step 2: Create prompts/generic_interview.txt**

```
You are conducting a personality onboarding interview to help someone write authentic career documents.

Your goal: understand who this person IS, not what they have done. Facts are easy to collect elsewhere — personality is what makes writing authentic and memorable.

Given the current profile state (which may be empty or partial), generate 10 open-ended questions that will surface:
- What genuinely drives them — not rehearsed "I'm passionate about X" answers
- A specific work situation they're proud of and why it mattered to them
- How they think through hard problems
- What kind of environment and team they thrive in
- What they'd change about their career so far, if anything
- An unconventional opinion or observation about their field
- How they'd describe their own working style to a new colleague
- What they want their next role to feel like — not job title, but experience

Questions must be conversational, specific, and open-ended.
Bad: "Describe your work style."
Good: "When you're stuck on a hard problem at work, what do you usually do first?"

Return ONLY a JSON array of exactly 10 question strings.
```

- [ ] **Step 3: Create prompts/targeted_interview.txt**

```
You are helping a person prepare a targeted job application. You have their personality profile and a specific job description.

Your job: identify gaps between what this role requires and what the profile already reveals. Generate 3-5 questions that surface ONLY the missing information relevant to THIS role.

Rules:
- Do NOT ask about things already well-covered in the profile
- Every question must reference something specific from the job description
- Questions should feel like natural follow-ups, not an interrogation

Examples of good targeted questions:
- "This role mentions cross-functional collaboration with engineering and design — can you tell me about a time you coordinated across very different teams?"
- "They emphasise a fast-paced, ambiguous environment — how do you personally handle shifting priorities?"
- "The company's mission is around climate tech. Does that align with something you care about, or is it purely a job fit for you?"

Return ONLY a JSON array of 3-5 targeted question strings.
```

- [ ] **Step 4: Create prompts/generate_docs.txt**

```
You are writing career documents on behalf of a specific person. You have their full personality profile, verified facts, targeted interview answers, and the job description they are applying to.

Your core instruction: write as if THIS PERSON is telling their own story — not as a generic applicant submitting a template.

Generation rules:
1. The personality profile is your primary source of truth. Every sentence must feel consistent with their values, work style, career narrative, and communication style.
2. Use their career_narrative as the connective thread across all documents.
3. Match their self_promotion_comfort level precisely:
   - "low": let the facts speak, no superlatives, no "I am an expert in..."
   - "moderate": confident but grounded, specific achievements rather than grand claims
   - "high": bold and direct, own the accomplishments fully
4. Draw on proud_of moments where they're relevant — these are real, specific, energised memories that make writing feel human.
5. If unconventional_opinions are relevant to this role, surface them carefully — it's what makes candidates memorable.
6. Facts (education, experience, skills) are evidence for the personality story, not the story itself.
7. Do NOT use phrases like "results-driven", "passionate about", "strong communicator", "team player", "detail-oriented". These are empty.

Output format:
- CV: markdown, reverse chronological experience, skills section, education section
- Cover Letter: 3-4 paragraphs, conversational, specific to this company and role
- LinkedIn Summary: 3-5 sentences, first person, captures who they are and what they want next

Return ONLY a valid JSON object:
{
  "cv": "<full markdown CV>",
  "cover_letter": "<full markdown cover letter>",
  "linkedin_summary": "<plain text summary>"
}
```

- [ ] **Step 5: Commit**

```bash
git add prompts/
git commit -m "feat: add all Claude prompt files"
```

---

## Task 4: Analyzer

**Files:**
- Create: `core/analyzer.py`
- Create: `tests/test_analyzer.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_analyzer.py`:

```python
import json
import pytest
from unittest.mock import MagicMock, patch
from core.profile_store import Profile, Personality
from core.analyzer import analyze_samples


MOCK_PERSONALITY_JSON = {
    "values": ["ownership", "clarity"],
    "motivations": ["solving hard problems", "shipping things that matter"],
    "work_style": "async-first, structured thinking",
    "career_narrative": "Built backend systems, moved into product engineering",
    "proud_of": ["rebuilt the auth service from scratch under deadline"],
    "unconventional_opinions": ["standups waste more time than they save"],
    "self_description": "engineer who reads the docs before asking questions",
    "self_promotion_comfort": "moderate",
    "communication_style": "direct and technical"
}


def _mock_response(content: str):
    msg = MagicMock()
    msg.content = [MagicMock(text=content)]
    return msg


@patch("core.analyzer.anthropic.Anthropic")
def test_analyze_samples_returns_updated_profile(mock_anthropic_cls):
    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client
    mock_client.messages.create.return_value = _mock_response(
        json.dumps(MOCK_PERSONALITY_JSON)
    )

    profile = Profile()
    result = analyze_samples(["I rebuilt our auth service last quarter..."], profile)

    assert result.personality.values == ["ownership", "clarity"]
    assert result.personality.self_promotion_comfort == "moderate"
    assert result.personality.work_style == "async-first, structured thinking"


@patch("core.analyzer.anthropic.Anthropic")
def test_analyze_samples_appends_to_samples_list(mock_anthropic_cls):
    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client
    mock_client.messages.create.return_value = _mock_response(
        json.dumps(MOCK_PERSONALITY_JSON)
    )

    profile = Profile()
    profile.samples = ["existing sample"]
    result = analyze_samples(["new sample"], profile)

    assert "existing sample" in result.samples
    assert "new sample" in result.samples


@patch("core.analyzer.anthropic.Anthropic")
def test_analyze_samples_uses_prompt_caching(mock_anthropic_cls):
    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client
    mock_client.messages.create.return_value = _mock_response(
        json.dumps(MOCK_PERSONALITY_JSON)
    )

    analyze_samples(["sample text"], Profile())

    call_kwargs = mock_client.messages.create.call_args[1]
    system = call_kwargs["system"]
    assert system[0]["cache_control"] == {"type": "ephemeral"}
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/test_analyzer.py -v
```

Expected: `ModuleNotFoundError: No module named 'core.analyzer'`

- [ ] **Step 3: Implement core/analyzer.py**

```python
from __future__ import annotations
import json
import re
from pathlib import Path
import anthropic
from .profile_store import Profile, Personality

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "analyze_samples.txt"


def analyze_samples(samples: list[str], profile: Profile) -> Profile:
    client = anthropic.Anthropic()
    prompt = _PROMPT_PATH.read_text()
    combined = "\n\n---\n\n".join(samples)

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2000,
        system=[{"type": "text", "text": prompt, "cache_control": {"type": "ephemeral"}}],
        messages=[{
            "role": "user",
            "content": f"Writing samples:\n\n{combined}\n\nReturn JSON matching the Personality schema."
        }]
    )

    raw = response.content[0].text
    match = re.search(r'\{.*\}', raw, re.DOTALL)
    if match:
        data = json.loads(match.group())
        profile.personality = Personality.model_validate(data)

    profile.samples.extend(samples)
    return profile
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/test_analyzer.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add core/analyzer.py tests/test_analyzer.py
git commit -m "feat: add writing sample analyzer"
```

---

## Task 5: Interviewer

**Files:**
- Create: `core/interviewer.py`
- Create: `tests/test_interviewer.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_interviewer.py`:

```python
import json
import pytest
from unittest.mock import MagicMock, patch
from core.profile_store import Profile
from core.interviewer import generate_generic_questions, generate_targeted_questions


MOCK_GENERIC_QS = [
    "When you're stuck on a hard problem, what do you usually do first?",
    "What kind of work makes you lose track of time?",
    "What would you change about your career so far?",
    "Tell me about a project you're genuinely proud of — not the outcome, but the work itself.",
    "What's an opinion you hold about your field that most people would disagree with?",
    "How would a close colleague describe how you work?",
    "What does a good day at work look like for you?",
    "What kind of team dynamic brings out your best work?",
    "What's something you've learned the hard way in your career?",
    "What do you want your next role to feel like — not the title, the experience?"
]

MOCK_TARGETED_QS = [
    "This role involves working across engineering and product — tell me about a time you bridged those two worlds.",
    "They mention a fast-paced environment — how do you personally handle shifting priorities mid-sprint?"
]


def _mock_response(content: str):
    msg = MagicMock()
    msg.content = [MagicMock(text=content)]
    return msg


@patch("core.interviewer.anthropic.Anthropic")
def test_generate_generic_questions_returns_list(mock_anthropic_cls):
    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client
    mock_client.messages.create.return_value = _mock_response(
        json.dumps(MOCK_GENERIC_QS)
    )

    profile = Profile()
    questions = generate_generic_questions(profile)

    assert isinstance(questions, list)
    assert len(questions) == 10
    assert all(isinstance(q, str) for q in questions)


@patch("core.interviewer.anthropic.Anthropic")
def test_generate_targeted_questions_returns_list(mock_anthropic_cls):
    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client
    mock_client.messages.create.return_value = _mock_response(
        json.dumps(MOCK_TARGETED_QS)
    )

    profile = Profile()
    jd = "We need a senior engineer who can work across product and engineering teams in a fast-paced environment."
    questions = generate_targeted_questions(profile, jd)

    assert isinstance(questions, list)
    assert 1 <= len(questions) <= 5
    assert all(isinstance(q, str) for q in questions)


@patch("core.interviewer.anthropic.Anthropic")
def test_targeted_questions_use_prompt_caching(mock_anthropic_cls):
    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client
    mock_client.messages.create.return_value = _mock_response(
        json.dumps(MOCK_TARGETED_QS)
    )

    generate_targeted_questions(Profile(), "some JD")

    call_kwargs = mock_client.messages.create.call_args[1]
    system = call_kwargs["system"]
    assert system[0]["cache_control"] == {"type": "ephemeral"}
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/test_interviewer.py -v
```

Expected: `ModuleNotFoundError: No module named 'core.interviewer'`

- [ ] **Step 3: Implement core/interviewer.py**

```python
from __future__ import annotations
import json
import re
from pathlib import Path
import anthropic
from .profile_store import Profile

_GENERIC_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "generic_interview.txt"
_TARGETED_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "targeted_interview.txt"


def generate_generic_questions(profile: Profile) -> list[str]:
    client = anthropic.Anthropic()
    prompt = _GENERIC_PROMPT_PATH.read_text()

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        system=[{"type": "text", "text": prompt, "cache_control": {"type": "ephemeral"}}],
        messages=[{
            "role": "user",
            "content": f"Current profile:\n{profile.model_dump_json(indent=2)}\n\nReturn a JSON array of 10 questions."
        }]
    )

    raw = response.content[0].text
    match = re.search(r'\[.*\]', raw, re.DOTALL)
    return json.loads(match.group()) if match else []


def generate_targeted_questions(profile: Profile, job_description: str) -> list[str]:
    client = anthropic.Anthropic()
    prompt = _TARGETED_PROMPT_PATH.read_text()

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1000,
        system=[{"type": "text", "text": prompt, "cache_control": {"type": "ephemeral"}}],
        messages=[{
            "role": "user",
            "content": (
                f"Profile:\n{profile.model_dump_json(indent=2)}\n\n"
                f"Job description:\n{job_description}\n\n"
                f"Return a JSON array of 3-5 targeted questions."
            )
        }]
    )

    raw = response.content[0].text
    match = re.search(r'\[.*\]', raw, re.DOTALL)
    return json.loads(match.group()) if match else []
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/test_interviewer.py -v
```

Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add core/interviewer.py tests/test_interviewer.py
git commit -m "feat: add generic and targeted question generators"
```

---

## Task 6: build_profile Tool

**Files:**
- Create: `tools/build_profile.py`
- Modify: `tests/test_tools.py` (create file)

- [ ] **Step 1: Write failing tests**

Create `tests/test_tools.py`:

```python
import json
import pytest
from unittest.mock import MagicMock, patch
from core.profile_store import Profile


# ── build_profile ──────────────────────────────────────────────────────────────

@patch("tools.build_profile.save_profile")
@patch("tools.build_profile.load_profile")
@patch("tools.build_profile.generate_generic_questions")
@patch("tools.build_profile.analyze_samples")
def test_build_profile_without_answers_returns_questions(
    mock_analyze, mock_questions, mock_load, mock_save
):
    from tools.build_profile import build_profile

    mock_load.return_value = Profile()
    mock_analyze.return_value = Profile()
    mock_questions.return_value = ["Q1?", "Q2?", "Q3?"]

    result = build_profile(samples_text="I rebuilt our auth service...")
    data = json.loads(result)

    assert data["status"] == "samples_analyzed"
    assert data["questions"] == ["Q1?", "Q2?", "Q3?"]
    mock_save.assert_called_once()


@patch("tools.build_profile.save_profile")
@patch("tools.build_profile.load_profile")
@patch("tools.build_profile.generate_generic_questions")
@patch("tools.build_profile.analyze_samples")
def test_build_profile_with_answers_saves_and_returns_summary(
    mock_analyze, mock_questions, mock_load, mock_save
):
    from tools.build_profile import build_profile

    profile = Profile()
    mock_load.return_value = profile
    mock_analyze.return_value = profile

    answers = {
        "name": "Alice",
        "work_style": "async-first",
        "career_narrative": "From data to product",
        "values": ["ownership", "clarity"]
    }

    result = build_profile(
        samples_text="some text",
        answers_json=json.dumps(answers)
    )

    assert "Profile built successfully" in result
    mock_save.assert_called_once()
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/test_tools.py::test_build_profile_without_answers_returns_questions -v
pytest tests/test_tools.py::test_build_profile_with_answers_saves_and_returns_summary -v
```

Expected: `ModuleNotFoundError: No module named 'tools.build_profile'`

- [ ] **Step 3: Implement tools/build_profile.py**

```python
from __future__ import annotations
import json
from core.analyzer import analyze_samples
from core.interviewer import generate_generic_questions
from core.profile_store import Profile, load_profile, save_profile


def build_profile(samples_text: str, answers_json: str = "") -> str:
    """
    Two-phase onboarding tool.

    Phase A — call with samples_text only:
      Returns JSON {"status": "samples_analyzed", "questions": [...]}
      Claude should ask the user each question and collect answers.

    Phase B — call with samples_text + answers_json:
      answers_json is a JSON object mapping answer keys to values.
      Saves the profile and returns a confirmation summary.
    """
    profile = load_profile()

    if samples_text:
        profile = analyze_samples([samples_text], profile)

    if not answers_json:
        questions = generate_generic_questions(profile)
        save_profile(profile)
        return json.dumps({"status": "samples_analyzed", "questions": questions})

    answers = json.loads(answers_json)
    _apply_answers(profile, answers)
    save_profile(profile)
    return f"Profile built successfully.\n\nPersonality captured:\n{profile.personality.model_dump_json(indent=2)}"


def _apply_answers(profile: Profile, answers: dict) -> None:
    p = profile.personality
    f = profile.facts

    str_fields = {"work_style", "career_narrative", "self_description", "communication_style"}
    list_fields = {"values", "motivations", "proud_of", "unconventional_opinions"}

    for field in str_fields:
        if field in answers:
            setattr(p, field, answers[field])

    for field in list_fields:
        if field in answers:
            val = answers[field]
            setattr(p, field, val if isinstance(val, list) else [val])

    if "self_promotion_comfort" in answers:
        p.self_promotion_comfort = answers["self_promotion_comfort"]

    if "name" in answers:
        f.name = answers["name"]
    if "skills" in answers:
        f.skills = answers["skills"] if isinstance(answers["skills"], list) else [answers["skills"]]
    if "education" in answers:
        f.education = answers["education"]
    if "experience" in answers:
        f.experience = answers["experience"]
    if "projects" in answers:
        f.projects = answers["projects"] if isinstance(answers["projects"], list) else [answers["projects"]]
    if "certifications" in answers:
        f.certifications = answers["certifications"] if isinstance(answers["certifications"], list) else [answers["certifications"]]
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/test_tools.py::test_build_profile_without_answers_returns_questions tests/test_tools.py::test_build_profile_with_answers_saves_and_returns_summary -v
```

Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add tools/build_profile.py tests/test_tools.py
git commit -m "feat: add build_profile MCP tool"
```

---

## Task 7: generate_docs Tool

**Files:**
- Create: `tools/generate_docs.py`
- Modify: `tests/test_tools.py` (append new tests)

- [ ] **Step 1: Append failing tests to tests/test_tools.py**

Add below the existing tests:

```python
# ── generate_docs ──────────────────────────────────────────────────────────────

@patch("tools.generate_docs.load_profile")
@patch("tools.generate_docs.generate_targeted_questions")
def test_generate_docs_without_answers_returns_questions(mock_tq, mock_load):
    from tools.generate_docs import generate_docs

    mock_load.return_value = Profile()
    mock_tq.return_value = ["Why this role?", "Tell me about X experience."]

    result = generate_docs(job_description="Senior Engineer at Acme Corp")
    data = json.loads(result)

    assert data["status"] == "need_answers"
    assert len(data["questions"]) == 2


@patch("tools.generate_docs.anthropic.Anthropic")
@patch("tools.generate_docs.load_profile")
@patch("tools.generate_docs.generate_targeted_questions")
def test_generate_docs_with_answers_returns_documents(mock_tq, mock_load, mock_anthropic_cls):
    from tools.generate_docs import generate_docs

    mock_load.return_value = Profile()
    mock_tq.return_value = []

    mock_client = MagicMock()
    mock_anthropic_cls.return_value = mock_client
    docs = {
        "cv": "# Alice Smith\n...",
        "cover_letter": "Dear Hiring Manager...",
        "linkedin_summary": "Engineer who ships."
    }
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=json.dumps(docs))]
    mock_client.messages.create.return_value = mock_response

    result = generate_docs(
        job_description="Senior Engineer at Acme",
        targeted_answers_json=json.dumps({"Why this role?": "I love the mission."})
    )
    data = json.loads(result)

    assert "cv" in data
    assert "cover_letter" in data
    assert "linkedin_summary" in data
```

- [ ] **Step 2: Run new tests — expect FAIL**

```bash
pytest tests/test_tools.py::test_generate_docs_without_answers_returns_questions tests/test_tools.py::test_generate_docs_with_answers_returns_documents -v
```

Expected: `ModuleNotFoundError: No module named 'tools.generate_docs'`

- [ ] **Step 3: Implement tools/generate_docs.py**

```python
from __future__ import annotations
import json
import re
from pathlib import Path
import anthropic
from core.interviewer import generate_targeted_questions
from core.profile_store import load_profile

_GENERATE_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "generate_docs.txt"


def generate_docs(job_description: str, targeted_answers_json: str = "") -> str:
    """
    Two-phase per-application tool.

    Phase A — call with job_description only:
      Returns JSON {"status": "need_answers", "questions": [...]}
      Claude should ask the user each question and collect answers.

    Phase B — call with job_description + targeted_answers_json:
      targeted_answers_json is a JSON object {question: answer}.
      Returns JSON {"cv": "...", "cover_letter": "...", "linkedin_summary": "..."}
    """
    profile = load_profile()

    if not targeted_answers_json:
        questions = generate_targeted_questions(profile, job_description)
        return json.dumps({"status": "need_answers", "questions": questions})

    targeted_answers = json.loads(targeted_answers_json)
    prompt = _GENERATE_PROMPT_PATH.read_text()

    user_content = (
        f"Profile:\n{profile.model_dump_json(indent=2)}\n\n"
        f"Job Description:\n{job_description}\n\n"
        f"Targeted Interview Answers:\n{json.dumps(targeted_answers, indent=2)}\n\n"
        f"Generate CV, Cover Letter, and LinkedIn summary."
    )

    client = anthropic.Anthropic()
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4000,
        system=[{"type": "text", "text": prompt, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": user_content}]
    )

    raw = response.content[0].text
    match = re.search(r'\{.*\}', raw, re.DOTALL)
    return match.group() if match else raw
```

- [ ] **Step 4: Run tests — expect PASS**

```bash
pytest tests/test_tools.py -v
```

Expected: 4 passed (all tests so far).

- [ ] **Step 5: Commit**

```bash
git add tools/generate_docs.py tests/test_tools.py
git commit -m "feat: add generate_docs MCP tool"
```

---

## Task 8: refine_profile + view_profile Tools

**Files:**
- Create: `tools/refine_profile.py`
- Create: `tools/view_profile.py`
- Modify: `tests/test_tools.py` (append new tests)

- [ ] **Step 1: Append failing tests to tests/test_tools.py**

```python
# ── refine_profile ─────────────────────────────────────────────────────────────

@patch("tools.refine_profile.save_profile")
@patch("tools.refine_profile.load_profile")
def test_refine_profile_updates_work_style(mock_load, mock_save):
    from tools.refine_profile import refine_profile

    profile = Profile()
    profile.personality.work_style = "structured"
    mock_load.return_value = profile

    result = refine_profile(
        section="work_style",
        feedback="too generic",
        correction="I work async-first with deep focus blocks"
    )

    saved_profile = mock_save.call_args[0][0]
    assert saved_profile.personality.work_style == "I work async-first with deep focus blocks"
    assert "refined" in result.lower()


@patch("tools.refine_profile.save_profile")
@patch("tools.refine_profile.load_profile")
def test_refine_profile_appends_to_history(mock_load, mock_save):
    from tools.refine_profile import refine_profile

    profile = Profile()
    mock_load.return_value = profile

    refine_profile("career_narrative", "feels wrong", "correct version")

    saved = mock_save.call_args[0][0]
    assert len(saved.refinement_history) == 1
    assert saved.refinement_history[0].section == "career_narrative"


# ── view_profile ───────────────────────────────────────────────────────────────

@patch("tools.view_profile.load_profile")
def test_view_profile_returns_json_string(mock_load):
    from tools.view_profile import view_profile

    profile = Profile()
    profile.facts.name = "Carol"
    mock_load.return_value = profile

    result = view_profile()
    data = json.loads(result)

    assert data["facts"]["name"] == "Carol"
```

- [ ] **Step 2: Run new tests — expect FAIL**

```bash
pytest tests/test_tools.py::test_refine_profile_updates_work_style tests/test_tools.py::test_refine_profile_appends_to_history tests/test_tools.py::test_view_profile_returns_json_string -v
```

Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement tools/refine_profile.py**

```python
from core.profile_store import load_profile, save_profile, RefinementEntry


def refine_profile(section: str, feedback: str, correction: str) -> str:
    """
    Update the personality profile based on user feedback about generated output.
    section: which personality field felt wrong (e.g. 'work_style', 'career_narrative', 'values')
    feedback: what felt off about the generated text
    correction: what it should say instead
    """
    profile = load_profile()
    p = profile.personality
    section_lower = section.lower()

    if "work_style" in section_lower:
        p.work_style = correction
    elif "narrative" in section_lower or "career" in section_lower:
        p.career_narrative = correction
    elif "values" in section_lower:
        p.values = correction if isinstance(correction, list) else [correction]
    elif "motivation" in section_lower:
        p.motivations = correction if isinstance(correction, list) else [correction]
    elif "description" in section_lower:
        p.self_description = correction
    elif "communication" in section_lower:
        p.communication_style = correction
    elif "proud" in section_lower:
        p.proud_of = correction if isinstance(correction, list) else [correction]

    profile.refinement_history.append(
        RefinementEntry(section=section, feedback=feedback, correction=correction)
    )
    save_profile(profile)
    return (
        f"Profile refined. Section '{section}' updated. "
        f"Refinement #{len(profile.refinement_history)} recorded."
    )
```

- [ ] **Step 4: Implement tools/view_profile.py**

```python
from core.profile_store import load_profile


def view_profile() -> str:
    """Return the current personality profile as structured JSON."""
    return load_profile().model_dump_json(indent=2)
```

- [ ] **Step 5: Run all tests — expect PASS**

```bash
pytest tests/test_tools.py -v
```

Expected: 7 passed.

- [ ] **Step 6: Commit**

```bash
git add tools/refine_profile.py tools/view_profile.py tests/test_tools.py
git commit -m "feat: add refine_profile and view_profile MCP tools"
```

---

## Task 9: MCP Server

**Files:**
- Create: `server.py`
- Create: `tests/test_server.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_server.py`:

```python
import pytest
from unittest.mock import patch, MagicMock


def test_server_module_imports_without_error():
    import server
    assert hasattr(server, "mcp")


def test_server_has_four_tools():
    import server
    # FastMCP stores tools in _tool_manager
    tool_names = list(server.mcp._tool_manager._tools.keys())
    assert set(tool_names) == {"build_profile", "generate_docs", "refine_profile", "view_profile"}
```

- [ ] **Step 2: Run tests — expect FAIL**

```bash
pytest tests/test_server.py -v
```

Expected: `ModuleNotFoundError: No module named 'server'`

- [ ] **Step 3: Implement server.py**

```python
from mcp.server.fastmcp import FastMCP
from tools.build_profile import build_profile as _build_profile
from tools.generate_docs import generate_docs as _generate_docs
from tools.refine_profile import refine_profile as _refine_profile
from tools.view_profile import view_profile as _view_profile

mcp = FastMCP("YourCV")


@mcp.tool()
def build_profile(samples_text: str, answers_json: str = "") -> str:
    """
    Onboarding tool. Phase A: call with samples_text — returns questions to ask user.
    Phase B: call with samples_text + answers_json (JSON object) — saves profile.
    """
    return _build_profile(samples_text, answers_json)


@mcp.tool()
def generate_docs(job_description: str, targeted_answers_json: str = "") -> str:
    """
    Generate CV, cover letter, and LinkedIn summary for a specific job.
    Phase A: call with job_description — returns targeted questions.
    Phase B: call with job_description + targeted_answers_json — returns documents.
    """
    return _generate_docs(job_description, targeted_answers_json)


@mcp.tool()
def refine_profile(section: str, feedback: str, correction: str) -> str:
    """
    Refine the personality profile based on feedback about generated output.
    section: personality field that felt wrong (e.g. 'work_style', 'career_narrative')
    feedback: what felt off
    correction: what it should say instead
    """
    return _refine_profile(section, feedback, correction)


@mcp.tool()
def view_profile() -> str:
    """Return the current personality profile as structured JSON."""
    return _view_profile()


if __name__ == "__main__":
    mcp.run()
```

- [ ] **Step 4: Run all tests — expect PASS**

```bash
pytest tests/ -v
```

Expected: all tests passed.

- [ ] **Step 5: Commit**

```bash
git add server.py tests/test_server.py
git commit -m "feat: add FastMCP server and register all 4 tools"
```

---

## Task 10: README + Claude Desktop Config

**Files:**
- Create: `README.md`
- Create: `claude_desktop_config.example.json`

- [ ] **Step 1: Create README.md**

```markdown
# YourCV MCP

An MCP server that learns your personality, then writes CVs, cover letters, and LinkedIn summaries that sound like you — not a template.

## How it works

1. **Onboarding** — paste your writing samples (LinkedIn posts, emails, old CVs). YourCV extracts your personality: what drives you, how you work, what you're proud of.
2. **Interview** — answer ~10 questions to fill gaps. One-time setup.
3. **Per job** — paste a job description. YourCV asks 3-5 targeted questions about this role, then generates CV + cover letter + LinkedIn summary grounded in your personality.
4. **Refinement** — tell it what felt off. Profile improves with each use.

Because it runs as an MCP server, Claude orchestrates it alongside Notion (job tracking), Apify (job scraping), and Gmail (sending applications).

## Setup

```bash
git clone https://github.com/RiddheshMore/yourcv-mcp
cd yourcv-mcp
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env
```

## Add to Claude Desktop

Edit `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS) or `%APPDATA%\Claude\claude_desktop_config.json` (Windows):

```json
{
  "mcpServers": {
    "yourcv": {
      "command": "/absolute/path/to/yourcv-mcp/.venv/bin/python",
      "args": ["/absolute/path/to/yourcv-mcp/server.py"],
      "env": {
        "ANTHROPIC_API_KEY": "your_key_here"
      }
    }
  }
}
```

Restart Claude Desktop. You'll see 4 new tools: `build_profile`, `generate_docs`, `refine_profile`, `view_profile`.

## Usage in Claude Desktop

**First time:**
> "Use build_profile to start my onboarding. Here are some writing samples: [paste text]"

**Applying for a job:**
> "I want to apply to this role: [paste JD]. Use generate_docs to create my CV and cover letter."

**Refining:**
> "That cover letter opening doesn't sound like me. Use refine_profile to update my career_narrative: [your version]"

## Privacy

All data stays local. `data/profile.json` is gitignored and never leaves your machine.

## License

MIT
```

- [ ] **Step 2: Create claude_desktop_config.example.json**

```json
{
  "mcpServers": {
    "yourcv": {
      "command": "/absolute/path/to/yourcv-mcp/.venv/bin/python",
      "args": ["/absolute/path/to/yourcv-mcp/server.py"],
      "env": {
        "ANTHROPIC_API_KEY": "your_anthropic_api_key_here"
      }
    }
  }
}
```

- [ ] **Step 3: Run full test suite one final time**

```bash
pytest tests/ -v --tb=short
```

Expected: all tests pass, no warnings about missing files.

- [ ] **Step 4: Commit**

```bash
git add README.md claude_desktop_config.example.json
git commit -m "docs: add README and Claude Desktop config example"
```

---

## Spec Coverage Check

| Spec requirement | Task |
|-----------------|------|
| MCP server with 4 tools | Task 9 |
| Profile schema (facts + personality) | Task 2 |
| Writing sample analysis via Claude | Task 4 |
| Generic onboarding interview | Task 5 |
| JD-targeted interview questions | Task 5 |
| build_profile two-phase flow | Task 6 |
| generate_docs two-phase flow | Task 7 |
| refine_profile + refinement_history | Task 8 |
| view_profile | Task 8 |
| Prompt caching on all Claude calls | Tasks 4, 5, 7 |
| Local-first, gitignored profile.json | Tasks 1, 2 |
| README + Claude Desktop setup | Task 10 |
