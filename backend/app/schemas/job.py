"""Pydantic schemas for job descriptions and requirements."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _clean_skill_list(skills: List[str]) -> List[str]:
    seen = set()
    cleaned = []
    for item in skills:
        val = item.strip()
        if not val:
            continue
        key = val.lower()
        if key not in seen:
            seen.add(key)
            cleaned.append(val)
    return cleaned


class JobBase(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    company: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=10, max_length=20000)
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    minimum_experience: float = Field(default=0.0, ge=0.0, le=50.0)
    location: Optional[str] = Field(default=None, max_length=200)

    @field_validator("required_skills", "preferred_skills")
    @classmethod
    def normalize_skills(cls, value: List[str]) -> List[str]:
        return _clean_skill_list(value)


class JobCreate(JobBase):
    pass


class JobUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    company: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, min_length=10, max_length=20000)
    required_skills: Optional[List[str]] = None
    preferred_skills: Optional[List[str]] = None
    minimum_experience: Optional[float] = Field(default=None, ge=0.0, le=50.0)
    location: Optional[str] = Field(default=None, max_length=200)

    @field_validator("required_skills", "preferred_skills")
    @classmethod
    def normalize_optional_skills(cls, value: Optional[List[str]]) -> Optional[List[str]]:
        if value is None:
            return None
        return _clean_skill_list(value)


class JobOut(JobBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    created_at: datetime
