"""Structured candidate information extraction without fabricating missing data."""

import re
from typing import Any, Dict, List, Optional

from app.services.skill_extractor import get_skill_extractor
from app.services.text_preprocessing import normalize_text


EMAIL_REGEX = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_REGEX = re.compile(
    r"(?:(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{2,4}\)?[-.\s]?)\d{3,4}[-.\s]?\d{3,4})"
)

NON_NAME_HEADERS = {
    "resume",
    "curriculum vitae",
    "cv",
    "profile",
    "summary",
    "contact",
    "professional summary",
    "objective",
    "technical skills",
    "skills",
    "experience",
    "education",
    "projects",
    "certifications",
}

SECTION_HEADERS = {
    "summary": {"summary", "professional summary", "profile", "objective", "about me"},
    "education": {"education", "academic background", "qualifications", "academic qualifications"},
    "experience": {
        "experience",
        "work experience",
        "professional experience",
        "employment history",
        "work history",
        "internships",
    },
    "projects": {"projects", "personal projects", "key projects", "academic projects"},
    "certifications": {
        "certifications",
        "certificates",
        "licenses",
        "licenses & certifications",
        "certifications & awards",
    },
    "skills": {"skills", "technical skills", "core competencies", "technologies"},
}

DEGREE_KEYWORDS = re.compile(
    r"\b(b\.?tech|b\.?e\.?|b\.?s\.?|b\.?sc|bachelor|m\.?tech|m\.?s\.?|m\.?sc|master|mba|ph\.?d|doctorate|diploma|associate)\b",
    re.IGNORECASE,
)


def _match_section_header(line: str) -> Optional[str]:
    cleaned = re.sub(r"[:|\-–—_]+$", "", line.strip()).strip().lower()
    if len(cleaned) > 45 or not cleaned:
        return None
    for section, aliases in SECTION_HEADERS.items():
        if cleaned in aliases:
            return section
    return None


def _extract_candidate_name(lines: List[str], email: Optional[str]) -> Optional[str]:
    """Infer candidate name from the top lines of a resume when confidently identifiable."""
    for line in lines[:8]:
        stripped = line.strip()
        if not stripped:
            continue
        lower = stripped.lower()
        if lower in NON_NAME_HEADERS:
            continue
        if "@" in stripped or "http" in lower or "www." in lower or "linkedin" in lower or "github" in lower:
            continue
        if any(ch.isdigit() for ch in stripped):
            continue
        if email and email.lower() in lower:
            continue
        words = [w for w in re.split(r"\s+", stripped) if w]
        if 2 <= len(words) <= 4 and all(re.match(r"^[A-Za-z.'-]+$", w) for w in words):
            # Reject lines that look like generic titles or cities if lowercase
            if all(w[0].isupper() for w in words if len(w) > 1):
                return stripped
    return None


def _extract_sections(lines: List[str]) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {
        "education": [],
        "experience": [],
        "projects": [],
        "certifications": [],
    }
    current_section: Optional[str] = None
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        detected = _match_section_header(stripped)
        if detected is not None:
            current_section = detected if detected in sections else None
            continue
        if current_section in sections:
            sections[current_section].append(stripped)
    return sections


def _extract_email(text: str) -> Optional[str]:
    match = EMAIL_REGEX.search(text)
    return match.group(0) if match else None


def _extract_phone(text: str) -> Optional[str]:
    for match in PHONE_REGEX.finditer(text):
        candidate = match.group(0).strip()
        digits = re.sub(r"\D", "", candidate)
        # Filter out year ranges like 2020-2024 (8 digits starting with 19/20)
        if len(digits) < 10 or len(digits) > 15:
            continue
        if len(digits) == 8 and (digits.startswith("19") or digits.startswith("20")):
            continue
        return candidate
    return None


def analyze_resume_text(raw_text: str) -> Dict[str, Any]:
    """Parse normalized resume text into structured candidate fields and extracted skills.

    Does not fabricate missing fields; absent fields remain None or empty lists.
    """
    normalized = normalize_text(raw_text)
    lines = [line.strip() for line in normalized.split("\n") if line.strip()]

    email = _extract_email(normalized)
    phone = _extract_phone(normalized)
    candidate_name = _extract_candidate_name(lines, email)
    sections = _extract_sections(lines)

    # Fallback education extraction from degree lines if no explicit Education header found
    education = sections["education"][:12]
    if not education:
        education = [line for line in lines if DEGREE_KEYWORDS.search(line)][:6]

    extractor = get_skill_extractor()
    flat_skills, categorized_skills = extractor.extract(normalized)

    return {
        "candidate_name": candidate_name,
        "email": email,
        "phone": phone,
        "education": education,
        "experience": sections["experience"][:20],
        "projects": sections["projects"][:15],
        "certifications": sections["certifications"][:10],
        "skills_by_category": categorized_skills,
        "extracted_skills": flat_skills,
        "word_count": len(normalized.split()),
    }
