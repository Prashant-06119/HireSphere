"""Comprehensive end-to-end Pytest suite for ResumeX."""

import io

import pymupdf as fitz  # PyMuPDF
from PIL import Image


def _make_text_pdf(lines: list[str]) -> bytes:
    """Create a valid selectable-text PDF using PyMuPDF."""
    doc = fitz.open()
    page = doc.new_page()
    y = 60
    for line in lines:
        page.insert_text((50, y), line, fontsize=11)
        y += 18
        if y > 740:
            page = doc.new_page()
            y = 60
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def _make_scanned_image_pdf() -> bytes:
    """Create an image-only PDF with zero selectable text to simulate a scanned resume."""
    img = Image.new("RGB", (400, 300), color=(240, 240, 240))
    img_buf = io.BytesIO()
    img.save(img_buf, format="PNG")

    doc = fitz.open()
    page = doc.new_page()
    page.insert_image(fitz.Rect(50, 50, 350, 250), stream=img_buf.getvalue())
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def _make_empty_pdf() -> bytes:
    """Create a blank PDF with a page containing zero text and zero images."""
    doc = fitz.open()
    doc.new_page()
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def _register_and_headers(client, name="Recruiter One", email="recruiter1@example.com", password="Password123!"):
    resp = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, resp.json()["user"]


def test_auth_lifecycle_and_validation(client):
    # Register
    headers, user = _register_and_headers(client)
    assert user["email"] == "recruiter1@example.com"

    # Duplicate email conflict
    dup = client.post(
        "/api/auth/register",
        json={"name": "Dup", "email": "recruiter1@example.com", "password": "Password123!"},
    )
    assert dup.status_code == 409

    # Login success & wrong password
    ok_login = client.post(
        "/api/auth/login",
        json={"email": "recruiter1@example.com", "password": "Password123!", "remember_me": True},
    )
    assert ok_login.status_code == 200
    assert ok_login.json()["expires_in_minutes"] == 7 * 24 * 60

    bad_login = client.post(
        "/api/auth/login",
        json={"email": "recruiter1@example.com", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Protected /me
    assert client.get("/api/auth/me").status_code == 401
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["name"] == "Recruiter One"

    # Update profile and change password
    upd = client.put("/api/auth/me", json={"name": "Lead Recruiter"}, headers=headers)
    assert upd.status_code == 200
    assert upd.json()["name"] == "Lead Recruiter"

    chg = client.post(
        "/api/auth/change-password",
        json={"current_password": "Password123!", "new_password": "NewPassword456!"},
        headers=headers,
    )
    assert chg.status_code == 200

    relogin = client.post(
        "/api/auth/login",
        json={"email": "recruiter1@example.com", "password": "NewPassword456!"},
    )
    assert relogin.status_code == 200


def test_pdf_upload_extraction_edge_cases_and_duplicates(client):
    headers, _ = _register_and_headers(client)

    # 1. Valid resume with technical symbols (C++, Node.js, Scikit-learn, FastAPI, NLP, LLM)
    resume_pdf = _make_text_pdf(
        [
            "Jane Doe",
            "jane.doe@example.com | +1 555-234-5678",
            "Technical Skills",
            "Python, C++, JavaScript, Node.js, FastAPI, SQL, PostgreSQL, Scikit-learn, NLP, LLM, Docker, Git",
            "Education",
            "B.S. in Computer Science, State University (2018 - 2022)",
            "Experience",
            "Backend ML Engineer at TechCorp (2022 - 2025)",
            "Built RAG and NLP resume pipelines with FastAPI and PostgreSQL.",
            "Projects",
            "Resume Intelligence Engine using Scikit-learn TF-IDF and Docker.",
        ]
    )
    resp = client.post(
        "/api/resumes/upload",
        files=[("files", ("jane_doe.pdf", resume_pdf, "application/pdf"))],
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    payload = resp.json()
    assert payload["uploaded_count"] == 1
    item = payload["items"][0]
    assert item["status"] == "processed"
    resume = item["resume"]
    assert resume["parsed_data"]["candidate_name"] == "Jane Doe"
    assert resume["parsed_data"]["email"] == "jane.doe@example.com"
    for expected_skill in ["Python", "C++", "Node.js", "FastAPI", "PostgreSQL", "Scikit-learn", "NLP", "LLM"]:
        assert expected_skill in resume["extracted_skills"]

    # 2. Duplicate upload detection
    dup_resp = client.post(
        "/api/resumes/upload",
        files=[("files", ("jane_copy.pdf", resume_pdf, "application/pdf"))],
        headers=headers,
    )
    assert dup_resp.status_code == 201
    assert dup_resp.json()["duplicate_count"] == 1
    assert dup_resp.json()["items"][0]["is_duplicate"] is True

    # 3. Invalid non-PDF file
    bad_ext = client.post(
        "/api/resumes/upload",
        files=[("files", ("notes.txt", b"plain text", "text/plain"))],
        headers=headers,
    )
    assert bad_ext.status_code == 400

    # 4. Corrupted PDF bytes with .pdf extension and fake header
    corrupted = client.post(
        "/api/resumes/upload",
        files=[("files", ("corrupt.pdf", b"%PDF-1.4\nnot-actually-valid-xref", "application/pdf"))],
        headers=headers,
    )
    assert corrupted.status_code == 400

    # 5. Empty 0-byte PDF
    zero_byte = client.post(
        "/api/resumes/upload",
        files=[("files", ("zero.pdf", b"", "application/pdf"))],
        headers=headers,
    )
    assert zero_byte.status_code == 400

    # 6. Scanned image-only PDF -> clearly flagged without fabricated skills
    scanned_pdf = _make_scanned_image_pdf()
    scanned_resp = client.post(
        "/api/resumes/upload",
        files=[("files", ("scanned.pdf", scanned_pdf, "application/pdf"))],
        headers=headers,
    )
    assert scanned_resp.status_code == 201
    scanned_item = scanned_resp.json()["items"][0]
    assert scanned_item["status"] == "scanned_unsupported"
    assert scanned_item["resume"]["extracted_skills"] == []
    assert "scanned" in scanned_item["message"].lower()

    # 7. Blank PDF page -> empty status
    blank_pdf = _make_empty_pdf()
    blank_resp = client.post(
        "/api/resumes/upload",
        files=[("files", ("blank.pdf", blank_pdf, "application/pdf"))],
        headers=headers,
    )
    assert blank_resp.status_code == 201
    assert blank_resp.json()["items"][0]["status"] == "empty"


def test_ml_matching_ranking_reports_analytics_and_isolation(client):
    headers_a, _ = _register_and_headers(client, "Alice Recruiter", "alice@example.com")
    headers_b, _ = _register_and_headers(client, "Bob Recruiter", "bob@example.com")

    strong_pdf = _make_text_pdf(
        [
            "Elena Vance",
            "elena@example.com",
            "Skills: Python, FastAPI, SQL, PostgreSQL, Docker, Scikit-learn, NLP, Pytest",
            "Experience: 4 years building Python FastAPI microservices, SQL pipelines, and NLP matching systems.",
        ]
    )
    partial_pdf = _make_text_pdf(
        [
            "Mark Taylor",
            "mark@example.com",
            "Skills: Python, HTML, CSS",
            "Experience: Junior frontend developer working on marketing websites.",
        ]
    )

    upload_resp = client.post(
        "/api/resumes/upload",
        files=[
            ("files", ("elena.pdf", strong_pdf, "application/pdf")),
            ("files", ("mark.pdf", partial_pdf, "application/pdf")),
        ],
        headers=headers_a,
    )
    assert upload_resp.status_code == 201
    assert upload_resp.json()["uploaded_count"] == 2
    resume_ids = [item["resume"]["id"] for item in upload_resp.json()["items"]]

    # Create job
    job_resp = client.post(
        "/api/jobs/",
        json={
            "title": "Senior Python ML Engineer",
            "company": "ResumeX Labs",
            "description": "Build Python FastAPI APIs, SQL databases, Docker deployments, and NLP pipelines with Scikit-learn.",
            "required_skills": ["Python", "FastAPI", "SQL", "Docker"],
            "preferred_skills": ["PostgreSQL", "Scikit-learn"],
            "minimum_experience": 3,
            "location": "Remote",
        },
        headers=headers_a,
    )
    assert job_resp.status_code == 201
    job_id = job_resp.json()["id"]

    # Run matching
    match_resp = client.post(
        f"/api/matching/analyze/{job_id}",
        json={"resume_ids": resume_ids},
        headers=headers_a,
    )
    assert match_resp.status_code == 200, match_resp.text
    results = match_resp.json()["results"]
    assert len(results) == 2
    assert results[0]["rank"] == 1
    assert results[0]["candidate_name"] == "Elena Vance"
    assert results[0]["required_skill_score"] == 100.0
    assert results[0]["preferred_skill_score"] == 100.0
    assert results[0]["tfidf_score"] > 0.0
    assert results[0]["combined_score"] > results[1]["combined_score"]
    assert "FastAPI" in results[1]["missing_skills"]

    # Candidate detail endpoint
    top_analysis_id = results[0]["id"]
    cand_detail = client.get(f"/api/matching/candidate/{top_analysis_id}", headers=headers_a)
    assert cand_detail.status_code == 200
    assert cand_detail.json()["combined_score"] == results[0]["combined_score"]

    # PDF reports
    cand_pdf = client.get(f"/api/reports/candidate/{top_analysis_id}", headers=headers_a)
    assert cand_pdf.status_code == 200
    assert cand_pdf.headers["content-type"] == "application/pdf"
    assert cand_pdf.content.startswith(b"%PDF-")

    job_pdf = client.get(f"/api/reports/job/{job_id}", headers=headers_a)
    assert job_pdf.status_code == 200
    assert job_pdf.content.startswith(b"%PDF-")

    # Analytics overview
    analytics_resp = client.get("/api/analytics/overview", headers=headers_a)
    assert analytics_resp.status_code == 200
    kpis = analytics_resp.json()["kpis"]
    assert kpis["total_resumes"] == 2
    assert kpis["total_jobs"] == 1
    assert kpis["candidates_analyzed"] == 2
    assert kpis["average_matching_score"] > 0

    # Strict user-level isolation: Recruiter Bob cannot access Alice's job, resumes, results, or reports
    assert client.get(f"/api/jobs/{job_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/resumes/{resume_ids[0]}", headers=headers_b).status_code == 404
    assert client.get(f"/api/matching/results/{job_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/matching/candidate/{top_analysis_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/reports/candidate/{top_analysis_id}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/resumes/{resume_ids[0]}", headers=headers_b).status_code == 404


def test_tfidf_empty_documents_and_missing_skills(client):
    from app.ml.tfidf_matcher import TfidfMatcher

    matcher = TfidfMatcher()
    assert matcher.compute_similarity("", "Python FastAPI") == 0.0
    assert matcher.compute_similarity("Python FastAPI", "") == 0.0
    assert matcher.compute_similarity("the and of", "with from for") == 0.0
    assert matcher.compute_similarity("Python FastAPI SQL", "Python FastAPI SQL") > 80.0


def test_jobs_crud_resume_download_delete_and_filters(client):
    headers, _ = _register_and_headers(client, "Crud User", "crud@example.com")

    # Upload a resume and verify download & delete
    pdf_bytes = _make_text_pdf(["Samira Khan", "samira@example.com", "Skills: Python, SQL, Git, Docker"])
    up = client.post(
        "/api/resumes/upload",
        files=[("files", ("samira.pdf", pdf_bytes, "application/pdf"))],
        headers=headers,
    )
    assert up.status_code == 201
    resume_id = up.json()["items"][0]["resume"]["id"]

    listed = client.get("/api/resumes/?search=Samira&skill=Python", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    dl = client.get(f"/api/resumes/{resume_id}/download", headers=headers)
    assert dl.status_code == 200
    assert dl.content.startswith(b"%PDF-")

    # Job CRUD
    j_create = client.post(
        "/api/jobs/",
        json={
            "title": "Data Engineer",
            "company": "DataFlow",
            "description": "Build SQL and Python ETL pipelines in Docker containers.",
            "required_skills": ["Python", "SQL"],
            "preferred_skills": ["Docker"],
            "minimum_experience": 2,
            "location": "New York",
        },
        headers=headers,
    )
    assert j_create.status_code == 201
    job_id = j_create.json()["id"]

    j_update = client.put(
        f"/api/jobs/{job_id}",
        json={"title": "Senior Data Engineer", "location": "Hybrid - NYC"},
        headers=headers,
    )
    assert j_update.status_code == 200
    assert j_update.json()["title"] == "Senior Data Engineer"

    j_filter = client.get("/api/jobs/?location=NYC&skill=Python", headers=headers)
    assert j_filter.status_code == 200
    assert len(j_filter.json()) == 1

    # Non-existent job matching -> 404
    missing_job_match = client.post(
        "/api/matching/analyze/99999",
        json={"resume_ids": [resume_id]},
        headers=headers,
    )
    assert missing_job_match.status_code == 404

    # Delete resume and job
    assert client.delete(f"/api/resumes/{resume_id}", headers=headers).status_code == 200
    assert client.get(f"/api/resumes/{resume_id}", headers=headers).status_code == 404
    assert client.delete(f"/api/jobs/{job_id}", headers=headers).status_code == 200
    assert client.get(f"/api/jobs/{job_id}", headers=headers).status_code == 404


def test_frontend_routes_served(client):
    assert client.get("/").status_code == 200
    for page in ["login.html", "register.html", "dashboard.html", "resumes.html", "jobs.html", "matching.html", "candidate.html", "analytics.html", "settings.html"]:
        resp = client.get(f"/pages/{page}")
        assert resp.status_code == 200, f"Missing frontend page: {page}"
    assert client.get("/css/style.css").status_code == 200
    assert client.get("/js/api.js").status_code == 200
