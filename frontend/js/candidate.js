/**
 * Candidate Profile & Explainable Analysis Detail Page.
 */
(function () {
  function renderProfile(detail) {
    const root = document.getElementById("candidateProfileContent");
    const { escapeHtml, formatDate, scoreBadgeClass, renderSkillPills } = window.ResumeX;
    const parsed = detail.parsed_data || {};
    const explanation = detail.explanation || {};
    const weights = explanation.weights || { required: 60, preferred: 15, tfidf: 25 };

    const listBlock = (items, emptyMsg) =>
      items && items.length
        ? `<ul class="bullet-list">${items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>`
        : `<p class="text-sm text-muted">${escapeHtml(emptyMsg)}</p>`;

    root.innerHTML = `
      <div class="card" style="margin-bottom:20px;">
        <div class="card-body" style="display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;">
          <div>
            <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:6px;">
              <h2 style="font-size:1.45rem;font-weight:800;">${escapeHtml(detail.candidate_name)}</h2>
              <span class="score-pill ${scoreBadgeClass(detail.combined_score)}">${Number(detail.combined_score).toFixed(1)}% Match Indicator</span>
            </div>
            <div class="text-sm text-muted">
              Evaluated for <strong>${escapeHtml(detail.job_title)}</strong> at ${escapeHtml(detail.company)}
              ${detail.job_location ? ` • ${escapeHtml(detail.job_location)}` : ""}
            </div>
            <div class="text-xs text-muted" style="margin-top:4px;">
              Email: ${escapeHtml(parsed.email || "Not detected")} •
              Phone: ${escapeHtml(parsed.phone || "Not detected")} •
              Resume: ${escapeHtml(detail.file_name)} (Uploaded ${formatDate(detail.upload_date)})
            </div>
          </div>

          <div style="display:flex;gap:10px;flex-wrap:wrap;">
            <button type="button" id="downloadCandidatePdfBtn" class="btn btn-primary">
              <i data-lucide="file-down" style="width:17px;height:17px;"></i>
              Download Candidate Report (PDF)
            </button>
            <button type="button" id="downloadOriginalResumeBtn" class="btn btn-outline">
              <i data-lucide="download" style="width:17px;height:17px;"></i>
              Original Resume PDF
            </button>
          </div>
        </div>
      </div>

      <div class="profile-grid">
        <section class="card">
          <div class="card-header">
            <div>
              <h3 class="card-title">Matching Score Breakdown</h3>
              <p class="card-subtitle">${escapeHtml(explanation.formula || "")}</p>
            </div>
          </div>
          <div class="card-body">
            <div class="breakdown-row">
              <div class="breakdown-header">
                <span>Required Skill Coverage (${weights.required}% weight)</span>
                <span>${Number(detail.required_skill_score).toFixed(1)}%</span>
              </div>
              <div class="progress-bar-track"><div class="progress-bar-fill" style="width:${Math.min(100, detail.required_skill_score)}%;"></div></div>
            </div>

            <div class="breakdown-row">
              <div class="breakdown-header">
                <span>Preferred Skill Coverage (${weights.preferred}% weight)</span>
                <span>${Number(detail.preferred_skill_score).toFixed(1)}%</span>
              </div>
              <div class="progress-bar-track"><div class="progress-bar-fill" style="width:${Math.min(100, detail.preferred_skill_score)}%;"></div></div>
            </div>

            <div class="breakdown-row">
              <div class="breakdown-header">
                <span>TF-IDF Cosine Similarity (${weights.tfidf}% weight)</span>
                <span>${Number(detail.tfidf_score).toFixed(1)}%</span>
              </div>
              <div class="progress-bar-track"><div class="progress-bar-fill" style="width:${Math.min(100, detail.tfidf_score)}%;"></div></div>
            </div>

            <div class="chart-box" style="height:210px;margin-top:18px;">
              <canvas id="candidateScoreChart"></canvas>
            </div>
          </div>
        </section>

        <section class="card">
          <div class="card-header">
            <div>
              <h3 class="card-title">Skill Alignment &amp; Explanation</h3>
              <p class="card-subtitle">Transparent comparison against job requirements</p>
            </div>
          </div>
          <div class="card-body">
            <div style="margin-bottom:14px;">
              <div class="text-xs fw-600 text-muted" style="margin-bottom:6px;">Matched Job Skills</div>
              ${renderSkillPills(detail.matched_skills, "matched", 30)}
            </div>
            <div style="margin-bottom:14px;">
              <div class="text-xs fw-600 text-muted" style="margin-bottom:6px;">Missing Required Skills</div>
              ${renderSkillPills(detail.missing_skills, "missing", 30)}
            </div>
            <div style="margin-bottom:14px;">
              <div class="text-xs fw-600 text-muted" style="margin-bottom:6px;">All Extracted Resume Skills</div>
              ${renderSkillPills(detail.extracted_skills, "", 35)}
            </div>
            <div class="alert alert-info" style="margin-top:12px;">
              <div>
                <strong>Explanation:</strong> ${escapeHtml(explanation.summary || "")}
              </div>
            </div>
          </div>
        </section>
      </div>

      <div class="profile-grid">
        <section class="card">
          <div class="card-header"><h3 class="card-title">Education &amp; Certifications</h3></div>
          <div class="card-body">
            <h4 class="text-sm fw-600" style="margin-bottom:8px;">Education</h4>
            ${listBlock(parsed.education, "No education entries detected in resume.")}
            <h4 class="text-sm fw-600" style="margin:16px 0 8px;">Certifications</h4>
            ${listBlock(parsed.certifications, "No certifications detected in resume.")}
          </div>
        </section>

        <section class="card">
          <div class="card-header"><h3 class="card-title">Experience &amp; Projects</h3></div>
          <div class="card-body">
            <h4 class="text-sm fw-600" style="margin-bottom:8px;">Experience</h4>
            ${listBlock((parsed.experience || []).slice(0, 10), "No experience entries detected in resume.")}
            <h4 class="text-sm fw-600" style="margin:16px 0 8px;">Projects</h4>
            ${listBlock((parsed.projects || []).slice(0, 8), "No project entries detected in resume.")}
          </div>
        </section>
      </div>

      <section class="card">
        <div class="card-header"><h3 class="card-title">Limitations &amp; Decision-Support Notice</h3></div>
        <div class="card-body">
          ${listBlock(explanation.limitations, "Decision-support metrics require human recruiter review.")}
        </div>
      </section>
    `;

    if (window.Chart) {
      const ctx = document.getElementById("candidateScoreChart");
      if (ctx) {
        new Chart(ctx, {
          type: "bar",
          data: {
            labels: ["Required Skills", "Preferred Skills", "TF-IDF Similarity", "Combined Score"],
            datasets: [
              {
                label: "Score (%)",
                data: [
                  detail.required_skill_score,
                  detail.preferred_skill_score,
                  detail.tfidf_score,
                  detail.combined_score,
                ],
                backgroundColor: ["#6366F1", "#8B5CF6", "#10B981", "#3B82F6"],
                borderRadius: 6,
              },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { y: { beginAtZero: true, max: 100 } },
          },
        });
      }
    }

    document.getElementById("downloadCandidatePdfBtn").addEventListener("click", async () => {
      try {
        await window.ResumeXApi.downloadFile(
          `/api/reports/candidate/${detail.analysis_id}`,
          `hiresphere_candidate_report_${detail.analysis_id}.pdf`
        );
      } catch (err) {
        window.ResumeX.showToast(err.message || "Failed to download PDF report.", "error");
      }
    });

    document.getElementById("downloadOriginalResumeBtn").addEventListener("click", async () => {
      try {
        await window.ResumeXApi.downloadFile(`/api/resumes/${detail.resume_id}/download`, detail.file_name);
      } catch (err) {
        window.ResumeX.showToast(err.message || "Failed to download resume PDF.", "error");
      }
    });

    window.ResumeX.refreshIcons();
  }

  async function init() {
    const user = await window.ResumeX.initAppShell({
      activePage: "matching",
      title: "Candidate Analysis Profile",
      subtitle: "Detailed parsed resume insights and explainable matching score breakdown",
      topbarActionsHtml: `<a href="matching.html" class="btn btn-outline btn-sm">Back to Matching</a>`,
    });
    if (!user) return;

    const params = new URLSearchParams(window.location.search);
    const id = params.get("id");
    const resumeId = params.get("resume_id");
    const root = document.getElementById("candidateProfileContent");

    if (!id && !resumeId) {
      root.innerHTML = `
        <div class="card">
          <div class="empty-state">
            <div class="empty-state-icon"><i data-lucide="user-search"></i></div>
            <h3>No candidate selected</h3>
            <p>Select an analyzed candidate from the Matching page to inspect their full profile and score breakdown.</p>
            <a href="matching.html" class="btn btn-primary btn-sm">Go to Candidate Matching</a>
          </div>
        </div>
      `;
      window.ResumeX.refreshIcons();
      return;
    }

    try {
      const endpoint = id
        ? `/api/matching/candidate/${id}`
        : `/api/matching/candidate/${resumeId}?by=resume`;
      const detail = await window.ResumeXApi.get(endpoint);
      renderProfile(detail);
    } catch (err) {
      root.innerHTML = `
        <div class="card">
          <div class="empty-state">
            <div class="empty-state-icon"><i data-lucide="alert-circle"></i></div>
            <h3>Analysis unavailable</h3>
            <p>${window.ResumeX.escapeHtml(err.message || "Unable to load candidate profile.")}</p>
            <a href="matching.html" class="btn btn-primary btn-sm">Run Candidate Matching</a>
          </div>
        </div>
      `;
      window.ResumeX.refreshIcons();
    }
  }

  window.addEventListener("DOMContentLoaded", init);
})();
