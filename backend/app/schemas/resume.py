"""Pydantic schemas for resume upload and parsed resume responses."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    file_name: str
    extracted_skills: List[str]
    parsed_data: Dict[str, Any]
    processing_status: str
    upload_date: datetime


class ResumeDetailOut(ResumeOut):
    extracted_text: Optional[str] = None


class ResumeUploadItem(BaseModel):
    resume: Optional[ResumeOut] = None
    file_name: str
    status: str
    message: str
    is_duplicate: bool = False


class ResumeUploadResponse(BaseModel):
    uploaded_count: int
    failed_count: int
    duplicate_count: int
    items: List[ResumeUploadItem]
