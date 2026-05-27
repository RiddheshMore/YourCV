from __future__ import annotations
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


def load_profile(path: Path = DATA_PATH) -> Profile:
    if not path.exists():
        return Profile()
    return Profile.model_validate_json(path.read_text(encoding="utf-8"))


def save_profile(profile: Profile, path: Path = DATA_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(profile.model_dump_json(indent=2), encoding="utf-8")
