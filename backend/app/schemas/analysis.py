"""Pydantic schemas for matching analyses and candidate profiles."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class AnalyzeJobRequest(BaseModel):
    resume_ids: List[int] = Field(..., min_length=1)


class MatchingResultItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    resume_id: int
    job_id: int
    rank: int
    candidate_name: str
    file_name: str
    job_title: str
    company: str
    tfidf_score: float
    required_skill_score: float
    preferred_skill_score: float
    combined_score: float
    matched_skills: List[str]
    missing_skills: List[str]
    explanation: Dict[str, Any]
    created_at: datetime


class MatchingResultsResponse(BaseModel):
    job_id: int
    job_title: str
    company: str
    total_candidates: int
    results: List[MatchingResultItem]


class CandidateAnalysisDetail(BaseModel):
    analysis_id: int
    resume_id: int
    job_id: int
    candidate_name: str
    file_name: str
    upload_date: datetime
    processing_status: str
    parsed_data: Dict[str, Any]
    extracted_skills: List[str]
    job_title: str
    company: str
    job_location: Optional[str] = None
    minimum_experience: float
    required_skills: List[str]
    preferred_skills: List[str]
    tfidf_score: float
    required_skill_score: float
    preferred_skill_score: float
    combined_score: float
    matched_skills: List[str]
    missing_skills: List[str]
    explanation: Dict[str, Any]
    created_at: datetime
