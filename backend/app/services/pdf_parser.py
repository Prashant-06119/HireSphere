"""PDF text extraction using PyMuPDF with explicit handling for invalid, empty, and scanned PDFs."""

from dataclasses import dataclass
from typing import Optional

import pymupdf as fitz  # PyMuPDF


@dataclass
class PDFExtractionResult:
    status: str  # "processed" | "empty" | "scanned_unsupported" | "corrupted" | "encrypted_unsupported"
    text: str
    page_count: int
    word_count: int
    has_images: bool
    error_message: Optional[str] = None


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> PDFExtractionResult:
    """Extract selectable text from raw PDF bytes safely using PyMuPDF.

    Treats PDF bytes as untrusted input. Never fabricates text for scanned or corrupted files.
    """
    if not pdf_bytes:
        return PDFExtractionResult(
            status="empty",
            text="",
            page_count=0,
            word_count=0,
            has_images=False,
            error_message="The uploaded PDF file contains 0 bytes.",
        )

    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception:
        return PDFExtractionResult(
            status="corrupted",
            text="",
            page_count=0,
            word_count=0,
            has_images=False,
            error_message="Unable to parse PDF file. The document appears corrupted or malformed.",
        )

    try:
        if doc.is_encrypted and not doc.authenticate(""):
            return PDFExtractionResult(
                status="encrypted_unsupported",
                text="",
                page_count=len(doc),
                word_count=0,
                has_images=False,
                error_message="This PDF is password-protected. Please upload an unlocked PDF.",
            )

        page_count = len(doc)
        if page_count == 0:
            return PDFExtractionResult(
                status="empty",
                text="",
                page_count=0,
                word_count=0,
                has_images=False,
                error_message="The PDF document contains zero pages.",
            )

        pages_text: list[str] = []
        has_images = False
        for page in doc:
            page_text = page.get_text("text") or ""
            if page_text.strip():
                pages_text.append(page_text.strip())
            if not has_images and page.get_images(full=False):
                has_images = True

        combined_text = "\n\n".join(pages_text).strip()
        words = [w for w in combined_text.split() if any(ch.isalnum() for ch in w)]
        word_count = len(words)

        if word_count == 0:
            if has_images:
                return PDFExtractionResult(
                    status="scanned_unsupported",
                    text="",
                    page_count=page_count,
                    word_count=0,
                    has_images=True,
                    error_message=(
                        "This PDF appears to be a scanned or image-only document with no selectable text. "
                        "OCR is not enabled, so candidate information cannot be extracted."
                    ),
                )
            return PDFExtractionResult(
                status="empty",
                text="",
                page_count=page_count,
                word_count=0,
                has_images=False,
                error_message="No extractable text was found in this PDF document.",
            )

        if word_count < 8 and has_images:
            return PDFExtractionResult(
                status="scanned_unsupported",
                text=combined_text,
                page_count=page_count,
                word_count=word_count,
                has_images=True,
                error_message=(
                    "Very little selectable text was detected alongside embedded images. "
                    "The document appears to be scanned and is unsupported without OCR."
                ),
            )

        return PDFExtractionResult(
            status="processed",
            text=combined_text,
            page_count=page_count,
            word_count=word_count,
            has_images=has_images,
            error_message=None,
        )
    finally:
        doc.close()
