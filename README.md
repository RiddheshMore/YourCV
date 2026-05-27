# YourCV

An MCP server that generates CVs, cover letters, and LinkedIn summaries that actually sound like you.

Most AI CV tools produce generic output because they know your facts but not your personality. YourCV builds a personality model first — from your writing samples and a short interview — then generates documents in your voice.

## How it works

**Phase 1 — One-time onboarding**

1. Paste writing samples (old CVs, LinkedIn posts, emails, anything you wrote)
2. Answer ~10 interview questions about your values, work style, and career story
3. Profile saved locally to `data/profile.json`

**Phase 2 — Per-application**

1. Paste a job description
2. Answer 3–5 targeted questions specific to that role
3. Get: CV (Markdown) + Cover Letter (Markdown) + LinkedIn Summary

**Phase 3 — Refinement**

Mark what felt off. Correct it. Next application is sharper.

## Setup

```bash
git clone https://github.com/RiddheshMore/YourCV.git
cd YourCV
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env
```

## Claude Desktop config

Add to `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS) or `%APPDATA%\Claude\claude_desktop_config.json` (Windows):

```json
{
  "mcpServers": {
    "yourcv": {
      "command": "/absolute/path/to/YourCV/.venv/bin/python",
      "args": ["/absolute/path/to/YourCV/server.py"],
      "env": {
        "ANTHROPIC_API_KEY": "your_api_key_here"
      }
    }
  }
}
```

Replace `/absolute/path/to/YourCV` with the actual path on your machine.

## MCP tools

| Tool | What it does |
|------|-------------|
| `build_profile` | Onboarding: analyse writing samples + run interview |
| `generate_docs` | Generate CV, cover letter, LinkedIn for a specific job |
| `refine_profile` | Correct something that felt wrong in the output |
| `view_profile` | Inspect the current personality profile |

Each tool uses a two-phase pattern: call with `phase='a'` to get questions, `phase='b'` with answers to act.

## Works with other MCP servers

YourCV handles the personality + generation layer. Claude orchestrates the rest:

- **Apify MCP** — scrape job listings
- **Notion MCP** — save to job tracker
- **Gmail MCP** — draft application email
- **Google Drive MCP** — store CV as PDF

## Privacy

`data/profile.json` is gitignored. Your profile never leaves your machine. The only external call is to the Claude API.

## Tests

```bash
pytest -v
```

## License

MIT
