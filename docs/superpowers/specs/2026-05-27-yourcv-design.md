# YourCV — Design Spec
**Date:** 2026-05-27  
**Status:** Approved

---

## Problem

AI CV/cover letter tools produce generic output. They write *at* the user — same tone, same structure, same phrasing — because they know facts but not the person. Every applicant's output sounds like every other applicant's output.

The fix isn't better writing. It's better understanding. Build a personality model first, write from it second.

---

## What It Is

**YourCV** is an MCP server that plugs into Claude Desktop. It learns who the user is through an onboarding interview + writing sample analysis, stores a local personality profile, and generates CVs, cover letters, and LinkedIn summaries that sound genuinely like the user — not a template.

Because it's an MCP server, Claude orchestrates it alongside other MCP servers the user already has: Notion (job tracking), Apify (job scraping), Gmail (sending applications), Google Drive (storing docs). YourCV handles the personality layer; the rest of the Claude ecosystem handles everything else.

---

## Architecture

```
yourcv-mcp/
├── server.py                   # MCP server, registers all tools
├── tools/
│   ├── build_profile.py        # Onboarding: analyze samples + run interview
│   ├── generate_docs.py        # Generate CV + cover letter + LinkedIn from profile + JD
│   ├── refine_profile.py       # Update profile based on user feedback
│   └── view_profile.py         # Read current profile (for Claude to reason about)
├── core/
│   ├── analyzer.py             # Extract personality signals from writing samples
│   ├── interviewer.py          # Dynamic question generation (generic + JD-targeted)
│   └── profile_store.py        # Read/write profile.json
├── prompts/
│   ├── analyze_samples.txt     # Prompt: extract personality from writing
│   ├── generic_interview.txt   # Prompt: onboarding questions
│   ├── targeted_interview.txt  # Prompt: JD-specific follow-up questions
│   └── generate_docs.txt       # Prompt: write CV/CL/LinkedIn in user's personality
├── data/
│   └── profile.json            # Local only, gitignored
├── .env.example
├── requirements.txt
└── README.md
```

---

## Personality Profile Schema

```json
{
  "facts": {
    "name": "",
    "education": [],
    "experience": [],
    "skills": [],
    "projects": [],
    "certifications": []
  },
  "personality": {
    "values": [],
    "motivations": [],
    "work_style": "",
    "career_narrative": "",
    "proud_of": [],
    "unconventional_opinions": [],
    "self_description": "",
    "self_promotion_comfort": "moderate",
    "communication_style": ""
  },
  "samples": [],
  "refinement_history": []
}
```

`personality` is the core. Facts alone produce generic output. Personality produces authentic output.

---

## User Flow

### Phase 1 — One-time Onboarding

Run once. Builds the base personality profile.

1. User pastes writing samples (LinkedIn posts, old CVs, emails, anything)
2. `build_profile` tool → Claude runs `analyzer.py` → extracts personality signals from samples
3. Generic interview: ~10 questions about values, work style, career narrative, proud moments
4. Facts collected: education, experience, skills, projects
5. Profile saved to `data/profile.json`

### Phase 2 — Per-Application (every new job)

1. User pastes job description (or Apify MCP scrapes it)
2. `generate_docs` tool → Claude reads JD + existing profile
3. Claude identifies: what's relevant in the profile, what's missing for this role
4. **Targeted interview**: Claude asks 3–5 questions specific to this JD — "They want X, you haven't mentioned that yet — any experience?" or "This company emphasises Y culture — does that match how you work?"
5. Answers stored as per-application layer (doesn't overwrite base profile)
6. Claude generates: CV + Cover Letter + LinkedIn summary
7. Output goes wherever user wants — Notion via Notion MCP, Google Drive via Drive MCP, etc.

### Phase 3 — Refinement

1. User reviews output, marks sections that feel off
2. `refine_profile` tool → Claude asks why it feels wrong
3. Profile updated with correction
4. Next application is sharper

---

## MCP Tools Exposed

| Tool | Input | Output |
|------|-------|--------|
| `build_profile` | Writing samples (text) | Updated profile.json, summary of personality captured |
| `generate_docs` | Job description (text) | CV (markdown), Cover Letter (markdown), LinkedIn summary (text) |
| `refine_profile` | Feedback text + section that felt wrong | Updated profile.json |
| `view_profile` | None | Current profile as structured JSON |

---

## Integration with Claude Ecosystem

YourCV handles the personality + generation layer only. Claude orchestrates the rest:

```
Apify MCP          →  scrape job listings
YourCV MCP         →  targeted interview + generate docs
Notion MCP         →  save to job tracker database
Gmail MCP          →  draft application email with cover letter
Google Drive MCP   →  store CV as PDF
```

No direct integrations needed inside YourCV. Claude is the glue.

---

## What Makes Output Sound Like the User

The generation prompt does NOT receive "write a CV in a professional tone." It receives:

- Full personality profile (values, motivations, work style, narrative, proud moments)
- Per-application answers (targeted interview for this role)
- The job description
- Instruction: write as if the user is telling their story, not applying to a job

The personality profile is the system prompt's core. Facts are just supporting evidence.

---

## Local-First & Privacy

- `data/profile.json` is gitignored — never leaves the machine
- No auth, no cloud, no database
- Claude API key is the only external dependency
- Users own their data completely

---

## Tech Stack

- Python 3.11+
- `mcp` SDK (Anthropic's MCP Python library)
- `anthropic` SDK for Claude API calls
- `pydantic` for profile schema validation
- No database, no web framework, no frontend

---

## Non-Goals (v1)

- No web UI (Claude Desktop is the UI)
- No multi-user support (single profile per install)
- No PDF export (downstream MCP handles formatting)
- No job board scraping (Apify MCP handles this)

---

## Repository

**Name:** `yourcv-mcp`  
**GitHub:** `github.com/RiddheshMore/yourcv-mcp`  
**License:** MIT  
**Install:** `pip install yourcv-mcp` or clone + configure `claude_desktop_config.json`
