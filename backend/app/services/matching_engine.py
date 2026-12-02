"""Explainable candidate-job matching engine combining skill coverage and TF-IDF similarity."""

from dataclasses import dataclass
from typing import Any, Dict, List

from app.config import get_settings
from app.ml.tfidf_matcher import TfidfMatcher
from app.models.job import Job
from app.models.resume import Resume
from app.services.skill_extractor import get_skill_extractor


LIMITATIONS_NOTICES: List[str] = [
    "Scores are decision-support matching indicators, not employment probabilities or hiring decisions.",
    "No protected or demographic attributes (age, gender, religion, caste, photos, or disability) are used.",
    "TF-IDF measures lexical overlap and does not capture all domain synonyms; human recruiter review is essential.",
    "ResumeX never automatically accepts or rejects candidates.",
]


@dataclass
class MatchComputation:
    resume_id: int
    job_id: int
    tfidf_score: float
    required_skill_score: float
    preferred_skill_score: float
    combined_score: float
    matched_skills: List[str]
    missing_skills: List[str]
    explanation: Dict[str, Any]


def build_job_corpus_text(job: Job) -> str:
    """Construct full job text for TF-IDF vectorization from title, description, and skills."""
    parts = [
        job.title or "",
        job.description or "",
        " ".join(job.required_skills or []),
        " ".join(job.preferred_skills or []),
    ]
    return "\n".join(part for part in parts if part.strip())


def compute_matches_for_job(job: Job, resumes: List[Resume]) -> List[MatchComputation]:
    """Evaluate a list of resumes against a job using TF-IDF and skill coverage."""
    if not resumes:
        return []

    settings = get_settings()
    weights = settings.matching_weights
    extractor = get_skill_extractor()
    tfidf_matcher = TfidfMatcher()

    job_text = build_job_corpus_text(job)
    resume_texts = [r.extracted_text or "" for r in resumes]
    tfidf_scores = tfidf_matcher.compute_batch_similarities(resume_texts, job_text)

    required_skills = list(job.required_skills or [])
    preferred_skills = list(job.preferred_skills or [])

    results: List[MatchComputation] = []
    for idx, resume in enumerate(resumes):
        resume_text = resume.extracted_text or ""
        candidate_skills = list(resume.extracted_skills or [])

        matched_required: List[str] = []
        missing_required: List[str] = []
        for req in required_skills:
            if extractor.text_contains_skill(resume_text, candidate_skills, req):
                matched_required.append(req)
            else:
                missing_required.append(req)

        matched_preferred: List[str] = []
        missing_preferred: List[str] = []
        for pref in preferred_skills:
            if extractor.text_contains_skill(resume_text, candidate_skills, pref):
                matched_preferred.append(pref)
            else:
                missing_preferred.append(pref)

        req_score = (
            round((len(matched_required) / len(required_skills)) * 100.0, 2)
            if required_skills
            else 0.0
        )
        pref_score = (
            round((len(matched_preferred) / len(preferred_skills)) * 100.0, 2)
            if preferred_skills
            else 0.0
        )
        tfidf_score = tfidf_scores[idx]

        combined = round(
            weights["required"] * req_score
            + weights["preferred"] * pref_score
            + weights["tfidf"] * tfidf_score,
            2,
        )

        # Deduplicate matched skills preserving required-first order
        seen_matched = set()
        all_matched: List[str] = []
        for skill in matched_required + matched_preferred:
            key = skill.lower()
            if key not in seen_matched:
                seen_matched.add(key)
                all_matched.append(skill)

        w_req_pct = round(weights["required"] * 100)
        w_pref_pct = round(weights["preferred"] * 100)
        w_tfidf_pct = round(weights["tfidf"] * 100)

        summary_parts = [
            f"Combined matching indicator is {combined:.1f}%.",
            (
                f"Required skill coverage is {req_score:.1f}% "
                f"({len(matched_required)} of {len(required_skills)} required skills matched)."
                if required_skills
                else "No required skills were defined for this job (0.0%)."
            ),
            (
                f"Preferred skill coverage is {pref_score:.1f}% "
                f"({len(matched_preferred)} of {len(preferred_skills)} preferred skills matched)."
                if preferred_skills
                else "No preferred skills were defined for this job (0.0%)."
            ),
            f"TF-IDF cosine similarity with the job description is {tfidf_score:.1f}%.",
        ]

        explanation: Dict[str, Any] = {
            "weights": {
                "required": w_req_pct,
                "preferred": w_pref_pct,
                "tfidf": w_tfidf_pct,
            },
            "formula": (
                f"({w_req_pct}% × Required Skill Coverage) + "
                f"({w_pref_pct}% × Preferred Skill Coverage) + "
                f"({w_tfidf_pct}% × TF-IDF Cosine Similarity)"
            ),
            "components": {
                "required_skill_score": req_score,
                "preferred_skill_score": pref_score,
                "tfidf_score": tfidf_score,
            },
            "matched_required": matched_required,
            "missing_required": missing_required,
            "matched_preferred": matched_preferred,
            "missing_preferred": missing_preferred,
            "summary": " ".join(summary_parts),
            "limitations": LIMITATIONS_NOTICES,
        }

        results.append(
            MatchComputation(
                resume_id=resume.id,
                job_id=job.id,
                tfidf_score=tfidf_score,
                required_skill_score=req_score,
                preferred_skill_score=pref_score,
                combined_score=combined,
                matched_skills=all_matched,
                missing_skills=missing_required,
                explanation=explanation,
            )
        )

    return results
