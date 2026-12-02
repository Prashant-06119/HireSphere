"""Job description CRUD endpoints with strict user-level isolation."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.job import Job
from app.models.user import User
from app.schemas.job import JobCreate, JobOut, JobUpdate
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/jobs", tags=["Jobs"])


@router.post("/", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new job description and skill profile."""
    job = Job(
        user_id=current_user.id,
        title=payload.title.strip(),
        company=payload.company.strip(),
        description=payload.description.strip(),
        required_skills=payload.required_skills,
        preferred_skills=payload.preferred_skills,
        minimum_experience=payload.minimum_experience,
        location=payload.location.strip() if payload.location else None,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@router.get("/", response_model=List[JobOut])
def list_jobs(
    search: Optional[str] = Query(default=None),
    location: Optional[str] = Query(default=None),
    skill: Optional[str] = Query(default=None),
    min_exp: Optional[float] = Query(default=None, ge=0.0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List jobs belonging to the authenticated recruiter with optional filters."""
    jobs = (
        db.query(Job)
        .filter(Job.user_id == current_user.id)
        .order_by(Job.created_at.desc(), Job.id.desc())
        .all()
    )

    if search:
        term = search.strip().lower()
        jobs = [
            j
            for j in jobs
            if term in j.title.lower()
            or term in j.company.lower()
            or term in j.description.lower()
            or term in (j.location or "").lower()
        ]

    if location:
        loc_term = location.strip().lower()
        jobs = [j for j in jobs if loc_term in (j.location or "").lower()]

    if skill:
        skill_term = skill.strip().lower()
        jobs = [
            j
            for j in jobs
            if any(skill_term in s.lower() for s in (j.required_skills or []) + (j.preferred_skills or []))
        ]

    if min_exp is not None:
        jobs = [j for j in jobs if j.minimum_experience <= min_exp]

    return jobs


@router.get("/{job_id}", response_model=JobOut)
def get_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a single job owned by the current recruiter."""
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    return job


@router.put("/{job_id}", response_model=JobOut)
def update_job(
    job_id: int,
    payload: JobUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update an existing job owned by the current recruiter."""
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(job, field, value)

    db.commit()
    db.refresh(job)
    return job


@router.delete("/{job_id}", status_code=status.HTTP_200_OK)
def delete_job(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a job and its associated matching analyses."""
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    db.delete(job)
    db.commit()
    return {"message": "Job deleted successfully.", "id": job_id}
