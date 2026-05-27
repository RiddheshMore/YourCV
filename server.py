from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from tools.build_profile import build_profile_phase_a, build_profile_phase_b
from tools.generate_docs import generate_docs_phase_a, generate_docs_phase_b
from tools.refine_profile import refine_profile
from tools.view_profile import view_profile

mcp = FastMCP("YourCV")


@mcp.tool()
def build_profile(
    phase: str,
    samples: list[str] | None = None,
    answers: dict[str, str] | None = None,
) -> dict:
    """Build a personality profile from writing samples and an interview.

    Call with phase='a' and samples=[...] to analyse writing and get interview questions.
    Call with phase='b' and answers={question: answer, ...} to save interview answers.
    """
    if phase == "a":
        return build_profile_phase_a(samples or [])
    if phase == "b":
        return build_profile_phase_b(answers or {})
    return {"error": f"Unknown phase '{phase}'. Use 'a' or 'b'."}


@mcp.tool()
def generate_docs(
    job_description: str,
    phase: str,
    answers: dict[str, str] | None = None,
) -> dict:
    """Generate CV, cover letter, and LinkedIn summary for a specific job.

    Call with phase='a' to get targeted interview questions for this role.
    Call with phase='b' and answers={question: answer, ...} to generate documents.
    """
    if phase == "a":
        return generate_docs_phase_a(job_description)
    if phase == "b":
        return generate_docs_phase_b(job_description, answers or {})
    return {"error": f"Unknown phase '{phase}'. Use 'a' or 'b'."}


@mcp.tool()
def refine_profile_tool(section: str, feedback: str, correction: str) -> dict:
    """Update the personality profile based on feedback about a generated document.

    section: the profile field that felt wrong (e.g. 'work_style', 'career_narrative')
    feedback: what felt off about the generated output
    correction: the correct version in the user's own words
    """
    return refine_profile(section, feedback, correction)


@mcp.tool()
def view_profile_tool() -> dict:
    """Return the current personality profile as structured JSON."""
    return view_profile()


if __name__ == "__main__":
    mcp.run()
