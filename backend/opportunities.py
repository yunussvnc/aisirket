from typing import TypedDict

from pydantic import BaseModel, Field, HttpUrl

from backend.discovery import normalized


class OpportunityInput(BaseModel):
    title: str = Field(min_length=1, max_length=200, pattern=r"\S")
    source_url: HttpUrl
    skills: list[str] = Field(min_length=1, max_length=30)


class CandidateInput(BaseModel):
    skills: list[str] = Field(min_length=1, max_length=100)


def clean_skills(skills: list[str]) -> dict[str, str]:
    results: dict[str, str] = {}
    for skill in skills:
        label = " ".join(skill.split())
        key = normalized(label) if label.isalnum() else label.casefold()
        if not key or len(label) > 80:
            raise ValueError("Beceriler 1–80 karakter olmalı")
        results.setdefault(key, label)
    return results


class SkillMatch(TypedDict):
    matched: list[str]
    missing: list[str]
    score: int


def match_skills(required: list[str], candidate: list[str]) -> SkillMatch:
    requirements = clean_skills(required)
    experience = clean_skills(candidate)
    matched = [label for key, label in requirements.items() if key in experience]
    missing = [label for key, label in requirements.items() if key not in experience]
    return {"matched": matched, "missing": missing, "score": round(100 * len(matched) / len(requirements))}
