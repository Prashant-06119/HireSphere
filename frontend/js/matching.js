/**
 * Candidate Matching Dashboard: Select job & resumes, run backend ML matching, filter & rank results.
 */
(function () {
  let jobs = [];
  let resumes = [];
  let currentJobId = null;

  function updateSelectedJobSummary() {
    const box = document.getElementById("selectedJobSummary");
    const { escapeHtml, renderSkillPills } = window.ResumeX;
    const job = jobs.find((j) => j.id === currentJobId);
    if (!job) {
      box.innerHTML = `<span class="text-sm text-muted">Select a job to inspect required and preferred skills.</span>`;
      return;
    }
    box.innerHTML = `
      <div style="margin-bottom:8px;">
        <strong>${escapeHtml(job.title)}</strong> at ${escapeHtml(job.company)}
        ${job.location ? ` • ${escapeHtml(job.location)}` : ""}
      </div>
      <div style="margin-bottom:8px;">
        <div class="text-xs fw-600 text-muted" style="margin-bottom:4px;">Required Skills</div>
        ${renderSkillPills(job.required_skills, "", 10)}
      </div>
      <div>
        <div class="text-xs fw-600 text-muted" style="margin-bottom:4px;">Preferred Skills</div>
        ${renderSkillPills(job.preferred_skills, "", 8)}
      </div>
    `;
  }

  function updateSelectedCount() {
    const checked = document.querySelectorAll(".resume-checkbox:checked").length;
    document.getElementById("selectedResumeCount").textContent = `${checked} resume${checked === 1 ? "" : "s"} selected`;
  }

  function renderResumeSelector() {
    const list = document.getElementById("resumeSelectList");
    const { escapeHtml, statusBadge } = window.ResumeX;

    if (resumes.length === 0) {
      list.innerHTML = `
        <div class="empty-state" style="padding:24px;">
          <p>No resumes uploaded yet. <a href="resumes.html" style="color:var(--primary);font-weight:600;">Upload PDFs</a> first.</p>
        </div>
      `;
      updateSelectedCount();
      return;
    }

    list.innerHTML = resumes
      .map((r) => {
        const parsed = r.parsed_data || {};
        const name = parsed.candidate_name || r.file_name;
        const disabled = r.processing_status !== "processed";
        return `
          <label class="resume-select-item" style="${disabled ? "opacity:0.6;" : ""}">
            <div style="display:flex;align-items:center;gap:10px;min-width:0;">
              <input type="checkbox" class="resume-checkbox" value="${r.id}" ${disabled ? "disabled" : "checked"} />
              <div style="min-width:0;">
                <div class="fw-600 text-sm">${escapeHtml(name)}</div>
                <div class="text-xs text-muted">${escapeHtml(r.file_name)} • ${(r.extracted_skills || []).length} skills</div>
              </div>
            </div>
            ${statusBadge(r.processing_status)}
          </label>
        `;
      })
      .join("");

    list.querySelectorAll(".resume-checkbox").forEach((cb) => {
      cb.addEventListener("change", updateSelectedCount);
    });
    updateSelectedCount();
  }

  function renderResultsTable(data) {
    const wrap = document.getElementById("matchingResultsWrap");
    const subtitle = document.getElementById("resultsSubtitle");
    const exportBtn = document.getElementById("downloadJobShortlistBtn");
    const { escapeHtml, scoreBadgeClass, renderSkillPills } = window.ResumeX;

    subtitle.textContent = `${data.job_title} (${data.company}) — ${data.total_candidates} ranked candidate(s)`;
    exportBtn.disabled = data.total_candidates === 0;

    if (!data.results || data.results.length === 0) {
      wrap.innerHTML = `
        <div class="empty-state">
          <div class="empty-state-icon"><i data-lucide="search"></i></div>
          <h3>No matching analyses for this view</h3>
          <p>Select processed resumes above and click Analyze Candidates, or relax your active filters.</p>
        </div>
      `;
      window.ResumeX.refreshIcons();
      return;
    }

    const rows = data.results
      .map(
        (item) => `
      <tr>
        <td><span class="badge badge-neutral">#${item.rank}</span></td>
        <td>
          <div class="fw-600">${escapeHtml(item.candidate_name)}</div>
          <div class="text-xs text-muted">${escapeHtml(item.file_name)}</div>
        </td>
        <td>
          <span class="score-pill ${scoreBadgeClass(item.combined_score)}">${Number(item.combined_score).toFixed(1)}%</span>
        </td>
        <td class="fw-600">${Number(item.required_skill_score).toFixed(1)}%</td>
        <td class="fw-600">${Number(item.preferred_skill_score).toFixed(1)}%</td>
        <td class="fw-600">${Number(item.tfidf_score).toFixed(1)}%</td>
        <td>${renderSkillPills(item.matched_skills, "matched", 4)}</td>
        <td>${renderSkillPills(item.missing_skills, "missing", 4)}</td>
        <td>
          <a href="candidate.html?id=${item.id}" class="btn btn-outline btn-sm">Detailed Analysis</a>
        </td>
      </tr>
    `
      )
      .join("");

    wrap.innerHTML = `
      <table class="data-table">
        <thead>
          <tr>
            <th>Rank</th>
            <th>Candidate</th>
            <th>Overall Score</th>
            <th>Req. Skills</th>
            <th>Pref. Skills</th>
            <th>TF-IDF</th>
            <th>Matched Skills</th>
            <th>Missing Required</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  }

  async function loadResults() {
    if (!currentJobId) return;
    const minScore = document.getElementById("matchScoreFilter").value;
    const skill = document.getElementById("matchSkillFilter").value.trim();
    const search = document.getElementById("matchNameFilter").value.trim();

    const params = new URLSearchParams();
    if (minScore) params.set("min_score", minScore);
    if (skill) params.set("skill", skill);
    if (search) params.set("search", search);
    const qs = params.toString() ? `?${params.toString()}` : "";

    try {
      const data = await window.ResumeXApi.get(`/api/matching/results/${currentJobId}${qs}`);
      renderResultsTable(data);
    } catch (err) {
      window.ResumeX.showToast(err.message || "Failed to load matching results.", "error");
    }
  }

  async function runAnalysis() {
    if (!currentJobId) {
      window.ResumeX.showToast("Please select a job description first.", "warning");
      return;
    }

    const resumeIds = Array.from(document.querySelectorAll(".resume-checkbox:checked")).map((cb) =>
      Number(cb.value)
    );
    if (resumeIds.length === 0) {
      window.ResumeX.showToast("Select at least one processed resume to analyze.", "warning");
      return;
    }

    const btn = document.getElementById("analyzeBtn");
    btn.disabled = true;
    btn.innerHTML = `<span class="spinner spinner-sm"></span> Analyzing...`;

    try {
      const data = await window.ResumeXApi.post(`/api/matching/analyze/${currentJobId}`, {
        resume_ids: resumeIds,
      });
      renderResultsTable(data);
      window.ResumeX.showToast(`Analyzed ${data.total_candidates} candidate(s) against job requirements.`, "success");
    } catch (err) {
      window.ResumeX.showToast(err.message || "Analysis failed.", "error");
    } finally {
      btn.disabled = false;
      btn.innerHTML = `<i data-lucide="sparkles" style="width:17px;height:17px;"></i> Analyze Candidates`;
      window.ResumeX.refreshIcons();
    }
  }

  async function init() {
    const user = await window.ResumeX.initAppShell({
      activePage: "matching",
      title: "Candidate Matching",
      subtitle: "Evaluate resumes against job requirements with explainable ML scoring",
    });
    if (!user) return;

    const urlParams = new URLSearchParams(window.location.search);
    const requestedJobId = Number(urlParams.get("job_id")) || null;

    try {
      const [jobsResp, resumesResp] = await Promise.all([
        window.ResumeXApi.get("/api/jobs/"),
        window.ResumeXApi.get("/api/resumes/"),
      ]);
      jobs = jobsResp;
      resumes = resumesResp;

      const select = document.getElementById("matchJobSelect");
      if (jobs.length === 0) {
        select.innerHTML = `<option value="">No jobs found — create a job first</option>`;
      } else {
        select.innerHTML = jobs
          .map((j) => `<option value="${j.id}">${window.ResumeX.escapeHtml(j.title)} — ${window.ResumeX.escapeHtml(j.company)}</option>`)
          .join("");
        currentJobId = requestedJobId && jobs.some((j) => j.id === requestedJobId) ? requestedJobId : jobs[0].id;
        select.value = String(currentJobId);
      }

      updateSelectedJobSummary();
      renderResumeSelector();
      if (currentJobId) {
        await loadResults();
      }
    } catch (err) {
      window.ResumeX.showToast(err.message || "Failed to initialize matching workspace.", "error");
    }

    document.getElementById("matchJobSelect").addEventListener("change", async (e) => {
      currentJobId = Number(e.target.value) || null;
      updateSelectedJobSummary();
      if (currentJobId) {
        await loadResults();
      }
    });

    document.getElementById("selectAllResumesBtn").addEventListener("click", () => {
      document.querySelectorAll(".resume-checkbox:not(:disabled)").forEach((cb) => (cb.checked = true));
      updateSelectedCount();
    });
    document.getElementById("clearResumesBtn").addEventListener("click", () => {
      document.querySelectorAll(".resume-checkbox").forEach((cb) => (cb.checked = false));
      updateSelectedCount();
    });

    document.getElementById("analyzeBtn").addEventListener("click", runAnalysis);
    document.getElementById("matchNameFilter").addEventListener("input", loadResults);
    document.getElementById("matchSkillFilter").addEventListener("input", loadResults);
    document.getElementById("matchScoreFilter").addEventListener("change", loadResults);

    document.getElementById("downloadJobShortlistBtn").addEventListener("click", async () => {
      if (!currentJobId) return;
      try {
        await window.ResumeXApi.downloadFile(`/api/reports/job/${currentJobId}`, `hiresphere_job_report_${currentJobId}.pdf`);
      } catch (err) {
        window.ResumeX.showToast(err.message || "Report download failed.", "error");
      }
    });
  }

  window.addEventListener("DOMContentLoaded", init);
})();
