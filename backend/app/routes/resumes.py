"""Resume upload, listing, inspection, safe download, and deletion endpoints."""

from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.resume import Resume
from app.models.user import User
from app.schemas.resume import (
    ResumeDetailOut,
    ResumeOut,
    ResumeUploadItem,
    ResumeUploadResponse,
)
from app.services.pdf_parser import extract_text_from_pdf_bytes
from app.services.resume_analyzer import analyze_resume_text
from app.utils.file_validation import (
    compute_sha256,
    generate_stored_path,
    safe_resolve_upload_path,
    validate_pdf_upload,
)
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/resumes", tags=["Resumes"])


@router.post("/upload", response_model=ResumeUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_resumes(
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload one or multiple PDF resumes, validate, extract text, and parse skills."""
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide at least one PDF file to upload.",
        )

    items: List[ResumeUploadItem] = []
    uploaded_count = 0
    failed_count = 0
    duplicate_count = 0
    single_file = len(files) == 1

    for upload in files:
        try:
            display_name, content = await validate_pdf_upload(upload)
        except HTTPException as exc:
            if single_file:
                raise exc
            failed_count += 1
            items.append(
                ResumeUploadItem(
                    resume=None,
                    file_name=upload.filename or "unknown",
                    status="invalid",
                    message=str(exc.detail),
                    is_duplicate=False,
                )
            )
            continue

        file_hash = compute_sha256(content)
        existing_dup = (
            db.query(Resume)
            .filter(Resume.user_id == current_user.id, Resume.file_hash == file_hash)
            .first()
        )
        if existing_dup is not None:
            duplicate_count += 1
            items.append(
                ResumeUploadItem(
                    resume=ResumeOut.model_validate(existing_dup),
                    file_name=display_name,
                    status="duplicate",
                    message=f"Duplicate upload detected: matches existing resume '{existing_dup.file_name}'.",
                    is_duplicate=True,
                )
            )
            continue

        pdf_result = extract_text_from_pdf_bytes(content)
        if pdf_result.status in {"corrupted", "encrypted_unsupported"}:
            if single_file:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=pdf_result.error_message or "Invalid or corrupted PDF file.",
                )
            failed_count += 1
            items.append(
                ResumeUploadItem(
                    resume=None,
                    file_name=display_name,
                    status=pdf_result.status,
                    message=pdf_result.error_message or "Corrupted PDF.",
                    is_duplicate=False,
                )
            )
            continue

        stored_path = generate_stored_path(current_user.id)
        stored_path.write_bytes(content)

        if pdf_result.status == "processed":
            parsed = analyze_resume_text(pdf_result.text)
            extracted_skills = parsed.pop("extracted_skills", [])
            parsed["page_count"] = pdf_result.page_count
            parsed["word_count"] = pdf_result.word_count
            message = "Resume uploaded and analyzed successfully."
        else:
            extracted_skills = []
            parsed = {
                "candidate_name": None,
                "email": None,
                "phone": None,
                "education": [],
                "experience": [],
                "projects": [],
                "certifications": [],
                "skills_by_category": {},
                "page_count": pdf_result.page_count,
                "word_count": pdf_result.word_count,
                "error_message": pdf_result.error_message,
            }
            message = pdf_result.error_message or "No extractable text found."

        resume = Resume(
            user_id=current_user.id,
            file_name=display_name,
            stored_file_path=str(stored_path),
            file_hash=file_hash,
            extracted_text=pdf_result.text,
            extracted_skills=extracted_skills,
            parsed_data=parsed,
            processing_status=pdf_result.status,
        )
        db.add(resume)
        db.commit()
        db.refresh(resume)

        uploaded_count += 1
        items.append(
            ResumeUploadItem(
                resume=ResumeOut.model_validate(resume),
                file_name=display_name,
                status=pdf_result.status,
                message=message,
                is_duplicate=False,
            )
        )

    return ResumeUploadResponse(
        uploaded_count=uploaded_count,
        failed_count=failed_count,
        duplicate_count=duplicate_count,
        items=items,
    )


@router.get("/", response_model=List[ResumeOut])
def list_resumes(
    search: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    skill: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List resumes belonging to the authenticated recruiter with optional filtering."""
    query = db.query(Resume).filter(Resume.user_id == current_user.id)
    if status_filter:
        query = query.filter(Resume.processing_status == status_filter)

    resumes = query.order_by(Resume.upload_date.desc(), Resume.id.desc()).all()

    if search:
        term = search.strip().lower()
        resumes = [
            r
            for r in resumes
            if term in r.file_name.lower()
            or term in str((r.parsed_data or {}).get("candidate_name") or "").lower()
            or term in str((r.parsed_data or {}).get("email") or "").lower()
            or any(term in s.lower() for s in (r.extracted_skills or []))
        ]

    if skill:
        skill_term = skill.strip().lower()
        resumes = [
            r
            for r in resumes
            if any(skill_term in s.lower() for s in (r.extracted_skills or []))
        ]

    return resumes


@router.get("/{resume_id}", response_model=ResumeDetailOut)
def get_resume(
    resume_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retrieve detailed extracted information for a single resume."""
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return resume


@router.get("/{resume_id}/download")
def download_resume_pdf(
    resume_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Safely download the original uploaded PDF for an authorized recruiter."""
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    resolved_path = safe_resolve_upload_path(resume.stored_file_path)
    if not resolved_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored PDF file not found.")

    return FileResponse(
        path=str(resolved_path),
        media_type="application/pdf",
        filename=resume.file_name,
    )


@router.delete("/{resume_id}", status_code=status.HTTP_200_OK)
def delete_resume(
    resume_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a resume record and remove its stored PDF from disk."""
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    stored_path = resume.stored_file_path
    db.delete(resume)
    db.commit()

    try:
        resolved = safe_resolve_upload_path(stored_path)
        if Path(resolved).is_file():
            Path(resolved).unlink()
    except HTTPException:
        pass
    except OSError:
        pass

    return {"message": "Resume deleted successfully.", "id": resume_id}
