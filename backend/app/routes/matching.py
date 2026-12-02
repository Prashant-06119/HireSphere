"""Candidate-job matching execution, ranked results, and candidate profile detail APIs."""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.analysis import Analysis
from app.models.job import Job
from app.models.resume import Resume
from app.models.user import User
from app.schemas.analysis import (
    AnalyzeJobRequest,
    CandidateAnalysisDetail,
    MatchingResultItem,
    MatchingResultsResponse,
)
from app.services.matching_engine import compute_matches_for_job
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/matching", tags=["Matching"])


def _to_matching_item(analysis: Analysis, resume: Resume, job: Job, rank: int) -> MatchingResultItem:
    parsed = resume.parsed_data or {}
    candidate_name = parsed.get("candidate_name") or resume.file_name
    return MatchingResultItem(
        id=analysis.id,
        resume_id=resume.id,
        job_id=job.id,
        rank=rank,
        candidate_name=candidate_name,
        file_name=resume.file_name,
        job_title=job.title,
        company=job.company,
        tfidf_score=analysis.tfidf_score,
        required_skill_score=analysis.required_skill_score,
        preferred_skill_score=analysis.preferred_skill_score,
        combined_score=analysis.combined_score,
        matched_skills=analysis.matched_skills or [],
        missing_skills=analysis.missing_skills or [],
        explanation=analysis.explanation or {},
        created_at=analysis.created_at,
    )


@router.post("/analyze/{job_id}", response_model=MatchingResultsResponse)
def analyze_candidates_for_job(
    job_id: int,
    payload: AnalyzeJobRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Run TF-IDF and skill-coverage matching for selected resumes against a job."""
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    unique_ids = list(dict.fromkeys(payload.resume_ids))
    resumes = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id, Resume.id.in_(unique_ids))
        .all()
    )
    if not resumes:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No matching resumes found for your account.",
        )

    analyzable_resumes = [r for r in resumes if r.processing_status == "processed" and (r.extracted_text or "").strip()]
    if not analyzable_resumes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selected resumes have no extractable text (e.g., scanned or empty PDFs) and cannot be analyzed.",
        )

    computations = compute_matches_for_job(job, analyzable_resumes)
    now = datetime.now(timezone.utc)

    for comp in computations:
        existing = (
            db.query(Analysis)
            .filter(
                Analysis.user_id == current_user.id,
                Analysis.resume_id == comp.resume_id,
                Analysis.job_id == comp.job_id,
            )
            .first()
        )
        if existing:
            existing.tfidf_score = comp.tfidf_score
            existing.required_skill_score = comp.required_skill_score
            existing.preferred_skill_score = comp.preferred_skill_score
            existing.combined_score = comp.combined_score
            existing.matched_skills = comp.matched_skills
            existing.missing_skills = comp.missing_skills
            existing.explanation = comp.explanation
            existing.created_at = now
        else:
            db.add(
                Analysis(
                    user_id=current_user.id,
                    resume_id=comp.resume_id,
                    job_id=comp.job_id,
                    tfidf_score=comp.tfidf_score,
                    required_skill_score=comp.required_skill_score,
                    preferred_skill_score=comp.preferred_skill_score,
                    combined_score=comp.combined_score,
                    matched_skills=comp.matched_skills,
                    missing_skills=comp.missing_skills,
                    explanation=comp.explanation,
                    created_at=now,
                )
            )

    db.commit()
    return _fetch_matching_results(job_id=job_id, db=db, current_user=current_user)


def _fetch_matching_results(
    job_id: int,
    db: Session,
    current_user: User,
    min_score: Optional[float] = None,
    skill: Optional[str] = None,
    search: Optional[str] = None,
) -> MatchingResultsResponse:
    """Query, filter, and rank candidate analyses for a job."""
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    rows = (
        db.query(Analysis, Resume)
        .join(Resume, Analysis.resume_id == Resume.id)
        .filter(Analysis.user_id == current_user.id, Analysis.job_id == job_id)
        .order_by(Analysis.combined_score.desc(), Analysis.required_skill_score.desc(), Analysis.id.asc())
        .all()
    )

    items: List[MatchingResultItem] = []
    for rank_idx, (analysis, resume) in enumerate(rows, start=1):
        item = _to_matching_item(analysis, resume, job, rank=rank_idx)
        if min_score is not None and item.combined_score < min_score:
            continue
        if skill:
            skill_term = skill.strip().lower()
            candidate_all = [s.lower() for s in (resume.extracted_skills or []) + (analysis.matched_skills or [])]
            if not any(skill_term in s for s in candidate_all):
                continue
        if search:
            term = search.strip().lower()
            if term not in item.candidate_name.lower() and term not in item.file_name.lower():
                continue
        items.append(item)

    return MatchingResultsResponse(
        job_id=job.id,
        job_title=job.title,
        company=job.company,
        total_candidates=len(items),
        results=items,
    )


@router.get("/results/{job_id}", response_model=MatchingResultsResponse)
def get_matching_results(
    job_id: int,
    min_score: Optional[float] = Query(default=None, ge=0.0, le=100.0),
    skill: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return ranked matching candidates for a job with optional filters."""
    return _fetch_matching_results(
        job_id=job_id,
        db=db,
        current_user=current_user,
        min_score=min_score,
        skill=skill,
        search=search,
    )


@router.get("/candidate/{candidate_id}", response_model=CandidateAnalysisDetail)
def get_candidate_analysis(
    candidate_id: int,
    by: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve detailed candidate profile and matching breakdown.

    `candidate_id` normally refers to the Analysis ID (`analysis.id`).
    Pass `?by=resume` (or fallback when no Analysis ID matches) to inspect by `resume.id`.
    """
    analysis: Optional[Analysis] = None
    if by != "resume":
        analysis = (
            db.query(Analysis)
            .filter(Analysis.id == candidate_id, Analysis.user_id == current_user.id)
            .first()
        )

    if analysis is None:
        analysis = (
            db.query(Analysis)
            .filter(Analysis.resume_id == candidate_id, Analysis.user_id == current_user.id)
            .order_by(Analysis.created_at.desc(), Analysis.id.desc())
            .first()
        )

    if analysis is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate analysis not found. Run candidate matching against a job first.",
        )

    resume = (
        db.query(Resume)
        .filter(Resume.id == analysis.resume_id, Resume.user_id == current_user.id)
        .first()
    )
    job = (
        db.query(Job)
        .filter(Job.id == analysis.job_id, Job.user_id == current_user.id)
        .first()
    )
    if not resume or not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Associated resume or job not found.")

    parsed = resume.parsed_data or {}
    candidate_name = parsed.get("candidate_name") or resume.file_name

    return CandidateAnalysisDetail(
        analysis_id=analysis.id,
        resume_id=resume.id,
        job_id=job.id,
        candidate_name=candidate_name,
        file_name=resume.file_name,
        upload_date=resume.upload_date,
        processing_status=resume.processing_status,
        parsed_data=parsed,
        extracted_skills=resume.extracted_skills or [],
        job_title=job.title,
        company=job.company,
        job_location=job.location,
        minimum_experience=job.minimum_experience,
        required_skills=job.required_skills or [],
        preferred_skills=job.preferred_skills or [],
        tfidf_score=analysis.tfidf_score,
        required_skill_score=analysis.required_skill_score,
        preferred_skill_score=analysis.preferred_skill_score,
        combined_score=analysis.combined_score,
        matched_skills=analysis.matched_skills or [],
        missing_skills=analysis.missing_skills or [],
        explanation=analysis.explanation or {},
        created_at=analysis.created_at,
    )
