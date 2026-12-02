"""Professional PDF report generation for candidate analyses and job shortlists."""

from datetime import datetime, timezone
from io import BytesIO
from typing import List
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.models.analysis import Analysis
from app.models.job import Job
from app.models.resume import Resume
from app.services.matching_engine import LIMITATIONS_NOTICES


PRIMARY_COLOR = colors.HexColor("#6D5DFB")
DARK_COLOR = colors.HexColor("#111827")
MUTED_COLOR = colors.HexColor("#64748B")
BG_LIGHT = colors.HexColor("#F8FAFC")
BORDER_COLOR = colors.HexColor("#E2E8F0")
SUCCESS_COLOR = colors.HexColor("#10B981")
WARNING_COLOR = colors.HexColor("#F59E0B")


def _safe(text: object, fallback: str = "Not specified") -> str:
    if text is None:
        return escape(fallback)
    value = str(text).strip()
    if not value:
        return escape(fallback)
    return escape(value)


def _build_styles():
    styles = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "RXTitle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=20,
            textColor=DARK_COLOR,
            spaceAfter=4,
        ),
        "subtitle": ParagraphStyle(
            "RXSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            textColor=MUTED_COLOR,
            spaceAfter=14,
        ),
        "section": ParagraphStyle(
            "RXSection",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            textColor=PRIMARY_COLOR,
            spaceBefore=12,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "RXBody",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=14,
            textColor=DARK_COLOR,
        ),
        "muted": ParagraphStyle(
            "RXMuted",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=12,
            textColor=MUTED_COLOR,
        ),
    }


def generate_candidate_report_pdf(analysis: Analysis, resume: Resume, job: Job) -> bytes:
    """Render an explainable candidate matching report PDF as bytes."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
        title=f"HireSphere Candidate Report - {resume.file_name}",
    )
    styles = _build_styles()
    parsed = resume.parsed_data or {}
    candidate_name = parsed.get("candidate_name") or resume.file_name
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    story = [
        Paragraph("HireSphere — Candidate Analysis Report", styles["title"]),
        Paragraph(
            f"Generated on {escape(generated_at)} • Decision-Support Analytics Report",
            styles["subtitle"],
        ),
    ]

    # Candidate & Job Overview Table
    overview_data = [
        ["Candidate Information", "Job Information"],
        [
            Paragraph(
                f"<b>Name:</b> {_safe(candidate_name)}<br/>"
                f"<b>Email:</b> {_safe(parsed.get('email'))}<br/>"
                f"<b>Phone:</b> {_safe(parsed.get('phone'))}<br/>"
                f"<b>Resume File:</b> {_safe(resume.file_name)}",
                styles["body"],
            ),
            Paragraph(
                f"<b>Role:</b> {_safe(job.title)}<br/>"
                f"<b>Company:</b> {_safe(job.company)}<br/>"
                f"<b>Location:</b> {_safe(job.location)}<br/>"
                f"<b>Min Experience:</b> {job.minimum_experience:.1f} yrs",
                styles["body"],
            ),
        ],
    ]
    overview_table = Table(overview_data, colWidths=[3.55 * inch, 3.55 * inch])
    overview_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), DARK_COLOR),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 10),
                ("BACKGROUND", (0, 1), (-1, -1), BG_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.75, BORDER_COLOR),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(overview_table)

    # Matching Score Breakdown
    story.append(Paragraph("Matching Score Breakdown", styles["section"]))
    weights = (analysis.explanation or {}).get("weights", {"required": 60, "preferred": 15, "tfidf": 25})
    score_data = [
        ["Metric", "Weight", "Score"],
        ["Overall Matching Indicator", "100%", f"{analysis.combined_score:.2f}%"],
        ["Required Skill Coverage", f"{weights.get('required', 60)}%", f"{analysis.required_skill_score:.2f}%"],
        ["Preferred Skill Coverage", f"{weights.get('preferred', 15)}%", f"{analysis.preferred_skill_score:.2f}%"],
        ["TF-IDF Cosine Similarity", f"{weights.get('tfidf', 25)}%", f"{analysis.tfidf_score:.2f}%"],
    ]
    score_table = Table(score_data, colWidths=[3.6 * inch, 1.5 * inch, 2.0 * inch])
    score_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PRIMARY_COLOR),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#EEF2FF")),
                ("BOX", (0, 0), (-1, -1), 0.75, BORDER_COLOR),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                ("ALIGN", (1, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(score_table)

    # Skills Analysis
    story.append(Paragraph("Skill Comparison", styles["section"]))
    matched_text = ", ".join(analysis.matched_skills or []) or "None matched"
    missing_text = ", ".join(analysis.missing_skills or []) or "None missing"
    extracted_text = ", ".join(resume.extracted_skills or []) or "None detected"
    story.append(Paragraph(f"<b>Matched Job Skills:</b> {_safe(matched_text)}", styles["body"]))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"<b>Missing Required Skills:</b> {_safe(missing_text)}", styles["body"]))
    story.append(Spacer(1, 4))
    story.append(Paragraph(f"<b>All Extracted Candidate Skills:</b> {_safe(extracted_text)}", styles["body"]))

    # Explanation
    story.append(Paragraph("Matching Explanation", styles["section"]))
    explanation = analysis.explanation or {}
    formula = explanation.get("formula", "")
    summary = explanation.get("summary", "")
    if formula:
        story.append(Paragraph(f"<b>Formula:</b> {_safe(formula)}", styles["body"]))
        story.append(Spacer(1, 4))
    story.append(Paragraph(_safe(summary, "No explanation recorded."), styles["body"]))

    # Parsed Sections (Education & Experience preview)
    education = parsed.get("education") or []
    experience = parsed.get("experience") or []
    if education:
        story.append(Paragraph("Extracted Education", styles["section"]))
        for item in education[:6]:
            story.append(Paragraph(f"• {_safe(item)}", styles["body"]))
    if experience:
        story.append(Paragraph("Extracted Experience Highlights", styles["section"]))
        for item in experience[:8]:
            story.append(Paragraph(f"• {_safe(item)}", styles["body"]))

    # Limitations & Responsible AI Notice
    story.append(Paragraph("Limitations & Responsible Hiring Notice", styles["section"]))
    limitations = explanation.get("limitations") or LIMITATIONS_NOTICES
    for note in limitations:
        story.append(Paragraph(f"• {_safe(note)}", styles["muted"]))

    doc.build(story)
    return buffer.getvalue()


def generate_job_report_pdf(job: Job, rows: List[tuple]) -> bytes:
    """Render a ranked job matching summary PDF for all analyzed candidates.

    Each item in `rows` is a tuple of (Analysis, Resume).
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title=f"HireSphere Job Report - {job.title}",
    )
    styles = _build_styles()
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    story = [
        Paragraph(f"HireSphere — Job Matching Report: {_safe(job.title)}", styles["title"]),
        Paragraph(
            f"{_safe(job.company)} • {_safe(job.location, 'Location not specified')} • "
            f"Generated {escape(generated_at)}",
            styles["subtitle"],
        ),
        Paragraph("Job Requirements Summary", styles["section"]),
        Paragraph(
            f"<b>Required Skills:</b> {_safe(', '.join(job.required_skills or []), 'None')}<br/>"
            f"<b>Preferred Skills:</b> {_safe(', '.join(job.preferred_skills or []), 'None')}<br/>"
            f"<b>Minimum Experience:</b> {job.minimum_experience:.1f} years",
            styles["body"],
        ),
        Paragraph("Ranked Candidate Matching Indicators", styles["section"]),
    ]

    if not rows:
        story.append(Paragraph("No candidates have been analyzed for this job yet.", styles["body"]))
    else:
        table_data = [["Rank", "Candidate", "Combined", "Req. Skills", "Pref. Skills", "TF-IDF"]]
        for rank_idx, (analysis, resume) in enumerate(rows, start=1):
            parsed = resume.parsed_data or {}
            cand_name = parsed.get("candidate_name") or resume.file_name
            table_data.append(
                [
                    f"#{rank_idx}",
                    Paragraph(_safe(cand_name), styles["body"]),
                    f"{analysis.combined_score:.1f}%",
                    f"{analysis.required_skill_score:.1f}%",
                    f"{analysis.preferred_skill_score:.1f}%",
                    f"{analysis.tfidf_score:.1f}%",
                ]
            )

        table = Table(
            table_data,
            colWidths=[0.55 * inch, 2.75 * inch, 0.95 * inch, 0.95 * inch, 0.95 * inch, 0.95 * inch],
        )
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), DARK_COLOR),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 9),
                    ("ALIGN", (0, 0), (0, -1), "CENTER"),
                    ("ALIGN", (2, 0), (-1, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("BOX", (0, 0), (-1, -1), 0.75, BORDER_COLOR),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_COLOR),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, BG_LIGHT]),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(table)

    story.append(Paragraph("Limitations & Responsible Hiring Notice", styles["section"]))
    for note in LIMITATIONS_NOTICES:
        story.append(Paragraph(f"• {_safe(note)}", styles["muted"]))

    doc.build(story)
    return buffer.getvalue()
