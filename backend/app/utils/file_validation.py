"""Untrusted file upload validation, filename sanitization, and path safety."""

import hashlib
import os
import re
import uuid
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException, UploadFile, status

from app.config import get_settings

ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "application/octet-stream",  # Some browsers/clients send octet-stream for PDFs; magic bytes check verifies PDF
}
PDF_MAGIC_BYTES = b"%PDF-"


def sanitize_display_filename(filename: str | None) -> str:
    """Strip directory components and unsafe characters from an uploaded filename."""
    base = os.path.basename(filename or "resume.pdf")
    cleaned = re.sub(r"[^A-Za-z0-9._ -]", "_", base).strip()
    if not cleaned:
        cleaned = "resume.pdf"
    if not cleaned.lower().endswith(".pdf"):
        cleaned = f"{cleaned}.pdf"
    return cleaned[:255]


def generate_stored_path(user_id: int) -> Path:
    """Create a randomized, collision-free PDF storage path inside UPLOAD_DIR."""
    settings = get_settings()
    upload_root = Path(settings.UPLOAD_DIR).resolve()
    user_dir = (upload_root / f"user_{user_id}").resolve()
    if upload_root not in user_dir.parents and user_dir != upload_root:
        raise ValueError("Invalid upload directory resolution.")
    user_dir.mkdir(parents=True, exist_ok=True)
    randomized_name = f"{uuid.uuid4().hex}.pdf"
    target = (user_dir / randomized_name).resolve()
    if user_dir not in target.parents:
        raise ValueError("Path traversal detected while generating upload path.")
    return target


def safe_resolve_upload_path(stored_path: str) -> Path:
    """Ensure a stored file path resolves strictly inside the configured UPLOAD_DIR."""
    settings = get_settings()
    upload_root = Path(settings.UPLOAD_DIR).resolve()
    resolved = Path(stored_path).resolve()
    if upload_root not in resolved.parents:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access to requested file path is forbidden.",
        )
    return resolved


def compute_sha256(data: bytes) -> str:
    """Return SHA-256 hex digest of raw file bytes."""
    return hashlib.sha256(data).hexdigest()


async def validate_pdf_upload(upload: UploadFile) -> Tuple[str, bytes]:
    """Validate uploaded file extension, MIME type, size limit, and PDF magic header."""
    settings = get_settings()
    raw_name = upload.filename or ""
    if not raw_name.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only .pdf files are supported.",
        )

    if upload.content_type and upload.content_type.lower() not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported content type '{upload.content_type}'. Only PDF uploads are allowed.",
        )

    content = await upload.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded PDF file is empty (0 bytes).",
        )

    if len(content) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed upload size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    if not content.lstrip().startswith(PDF_MAGIC_BYTES):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF structure: missing %PDF- file signature.",
        )

    return sanitize_display_filename(raw_name), content
