"""PDF Report generation and download endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.analysis import Analysis
from app.models.job import Job
from app.models.resume import Resume
from app.models.user import User
from app.services.report_generator import (
    generate_candidate_report_pdf,
    generate_job_report_pdf,
)
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("/candidate/{candidate_id}")
def download_candidate_report(
    candidate_id: int,
    by: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate and stream a PDF candidate analysis report."""
    analysis = None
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
            detail="Candidate analysis not found.",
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
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume or job not found.")

    pdf_bytes = generate_candidate_report_pdf(analysis, resume, job)
    filename = f"hiresphere_candidate_report_{analysis.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/job/{job_id}")
def download_job_report(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate and stream a ranked PDF shortlist report for a job."""
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    rows = (
        db.query(Analysis, Resume)
        .join(Resume, Analysis.resume_id == Resume.id)
        .filter(Analysis.user_id == current_user.id, Analysis.job_id == job_id)
        .order_by(Analysis.combined_score.desc(), Analysis.required_skill_score.desc())
        .all()
    )

    pdf_bytes = generate_job_report_pdf(job, rows)
    filename = f"hiresphere_job_report_{job.id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
