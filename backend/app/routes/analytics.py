"""Recruitment analytics and dashboard KPI aggregation endpoints."""

from collections import Counter, defaultdict
from typing import Dict, List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.analysis import Analysis
from app.models.job import Job
from app.models.resume import Resume
from app.models.user import User
from app.services.skill_extractor import SKILL_TAXONOMY
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


def _skill_to_category_map() -> Dict[str, str]:
    mapping: Dict[str, str] = {}
    for category, skills_map in SKILL_TAXONOMY.items():
        for canonical in skills_map.keys():
            mapping[canonical.lower()] = category
    return mapping


@router.get("/overview")
def get_analytics_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Compute real database-backed KPIs, chart datasets, and recent activity for the dashboard and analytics pages."""
    resumes: List[Resume] = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.upload_date.desc(), Resume.id.desc())
        .all()
    )
    jobs: List[Job] = (
        db.query(Job)
        .filter(Job.user_id == current_user.id)
        .order_by(Job.created_at.desc(), Job.id.desc())
        .all()
    )
    analyses_rows = (
        db.query(Analysis, Resume, Job)
        .join(Resume, Analysis.resume_id == Resume.id)
        .join(Job, Analysis.job_id == Job.id)
        .filter(Analysis.user_id == current_user.id)
        .order_by(Analysis.created_at.desc(), Analysis.id.desc())
        .all()
    )

    total_resumes = len(resumes)
    processed_resumes = sum(1 for r in resumes if r.processing_status == "processed")
    total_jobs = len(jobs)
    candidates_analyzed = len(analyses_rows)

    avg_score = (
        round(
            sum(a.combined_score for a, _, _ in analyses_rows) / candidates_analyzed,
            2,
        )
        if candidates_analyzed > 0
        else 0.0
    )

    # Matching score distribution buckets
    buckets = {
        "0-20%": 0,
        "21-40%": 0,
        "41-60%": 0,
        "61-80%": 0,
        "81-100%": 0,
    }
    for analysis, _, _ in analyses_rows:
        score = analysis.combined_score
        if score <= 20:
            buckets["0-20%"] += 1
        elif score <= 40:
            buckets["21-40%"] += 1
        elif score <= 60:
            buckets["41-60%"] += 1
        elif score <= 80:
            buckets["61-80%"] += 1
        else:
            buckets["81-100%"] += 1

    # Most common skills & skill category distribution
    skill_counts: Counter = Counter()
    category_counts: Counter = Counter()
    skill_cat_map = _skill_to_category_map()

    for resume in resumes:
        for skill in (resume.extracted_skills or []):
            skill_counts[skill] += 1
            category = skill_cat_map.get(skill.lower(), "Other")
            category_counts[category] += 1

    top_skills = [{"skill": skill, "count": count} for skill, count in skill_counts.most_common(10)]
    skill_categories = [
        {"category": cat, "count": count} for cat, count in category_counts.most_common()
    ]

    # Resume upload activity grouped by YYYY-MM-DD
    upload_by_day: Dict[str, int] = defaultdict(int)
    for resume in resumes:
        day_str = resume.upload_date.strftime("%Y-%m-%d")
        upload_by_day[day_str] += 1
    upload_activity = [
        {"date": day, "count": upload_by_day[day]} for day in sorted(upload_by_day.keys())
    ]

    # Job-wise candidate stats
    job_stats_map: Dict[int, dict] = {
        job.id: {
            "job_id": job.id,
            "job_title": job.title,
            "company": job.company,
            "candidate_count": 0,
            "scores": [],
        }
        for job in jobs
    }
    for analysis, _, job in analyses_rows:
        entry = job_stats_map.get(job.id)
        if entry:
            entry["candidate_count"] += 1
            entry["scores"].append(analysis.combined_score)

    job_distribution = []
    for entry in job_stats_map.values():
        scores = entry["scores"]
        avg_job_score = round(sum(scores) / len(scores), 2) if scores else 0.0
        job_distribution.append(
            {
                "job_id": entry["job_id"],
                "job_title": entry["job_title"],
                "company": entry["company"],
                "candidate_count": entry["candidate_count"],
                "average_score": avg_job_score,
            }
        )

    # Top matching candidates across all jobs
    sorted_analyses = sorted(
        analyses_rows,
        key=lambda row: (row[0].combined_score, row[0].required_skill_score),
        reverse=True,
    )
    top_candidates = []
    for analysis, resume, job in sorted_analyses[:6]:
        parsed = resume.parsed_data or {}
        top_candidates.append(
            {
                "analysis_id": analysis.id,
                "resume_id": resume.id,
                "job_id": job.id,
                "candidate_name": parsed.get("candidate_name") or resume.file_name,
                "file_name": resume.file_name,
                "job_title": job.title,
                "company": job.company,
                "combined_score": analysis.combined_score,
                "matched_skills": analysis.matched_skills or [],
                "created_at": analysis.created_at,
            }
        )

    recent_resumes = [
        {
            "id": r.id,
            "file_name": r.file_name,
            "candidate_name": (r.parsed_data or {}).get("candidate_name") or r.file_name,
            "processing_status": r.processing_status,
            "skill_count": len(r.extracted_skills or []),
            "upload_date": r.upload_date,
        }
        for r in resumes[:5]
    ]
    recent_jobs = [
        {
            "id": j.id,
            "title": j.title,
            "company": j.company,
            "location": j.location,
            "required_skill_count": len(j.required_skills or []),
            "created_at": j.created_at,
        }
        for j in jobs[:5]
    ]
    recent_analyses = [
        {
            "analysis_id": a.id,
            "resume_id": r.id,
            "job_id": j.id,
            "candidate_name": (r.parsed_data or {}).get("candidate_name") or r.file_name,
            "job_title": j.title,
            "combined_score": a.combined_score,
            "created_at": a.created_at,
        }
        for a, r, j in analyses_rows[:5]
    ]

    return {
        "kpis": {
            "total_resumes": total_resumes,
            "processed_resumes": processed_resumes,
            "total_jobs": total_jobs,
            "candidates_analyzed": candidates_analyzed,
            "average_matching_score": avg_score,
        },
        "matching_distribution": [
            {"range": label, "count": count} for label, count in buckets.items()
        ],
        "top_skills": top_skills,
        "skill_categories": skill_categories,
        "upload_activity": upload_activity,
        "job_distribution": job_distribution,
        "top_candidates": top_candidates,
        "recent_activity": {
            "resumes": recent_resumes,
            "jobs": recent_jobs,
            "analyses": recent_analyses,
        },
    }
