/**
 * Job Description Management: Create, edit, view, search, filter, and delete job openings.
 */
(function () {
  let jobsList = [];
  let activeDetailJobId = null;

  function parseSkillsInput(text) {
    return text
      .split(",")
      .map((s) => s.trim())
      .filter((s) => s.length > 0);
  }

  function renderJobs() {
    const container = document.getElementById("jobsGridContainer");
    const { escapeHtml, formatDate, renderSkillPills } = window.ResumeX;

    if (jobsList.length === 0) {
      container.innerHTML = `
        <div class="card">
          <div class="empty-state">
            <div class="empty-state-icon"><i data-lucide="briefcase"></i></div>
            <h3>No job descriptions yet</h3>
            <p>Create a structured job description with required and preferred skills to start matching candidates.</p>
            <button type="button" class="btn btn-primary btn-sm" id="emptyCreateJobBtn">Create Job Description</button>
          </div>
        </div>
      `;
      const btn = document.getElementById("emptyCreateJobBtn");
      if (btn) btn.addEventListener("click", () => openJobFormModal(null));
      window.ResumeX.refreshIcons();
      return;
    }

    const cards = jobsList
      .map(
        (job) => `
      <article class="job-card">
        <div>
          <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;margin-bottom:8px;">
            <div>
              <h3 style="font-size:1.05rem;font-weight:700;">${escapeHtml(job.title)}</h3>
              <div class="text-sm text-muted">${escapeHtml(job.company)}</div>
            </div>
            <span class="badge badge-primary">${Number(job.minimum_experience || 0)}+ yrs</span>
          </div>

          <div class="job-card-meta" style="margin-bottom:12px;">
            <span><i data-lucide="map-pin" style="width:13px;height:13px;"></i> ${escapeHtml(job.location || "Location flexible")}</span>
            <span><i data-lucide="calendar" style="width:13px;height:13px;"></i> ${formatDate(job.created_at)}</span>
          </div>

          <p class="text-sm text-muted" style="margin-bottom:12px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;">
            ${escapeHtml(job.description)}
          </p>

          <div style="margin-bottom:8px;">
            <div class="text-xs fw-600 text-muted" style="margin-bottom:4px;">Required Skills</div>
            ${renderSkillPills(job.required_skills, "", 5)}
          </div>
          <div>
            <div class="text-xs fw-600 text-muted" style="margin-bottom:4px;">Preferred Skills</div>
            ${renderSkillPills(job.preferred_skills, "", 4)}
          </div>
        </div>

        <div class="job-card-actions">
          <div style="display:flex;gap:6px;">
            <button type="button" class="btn btn-outline btn-sm" data-view-job="${job.id}">Details</button>
            <button type="button" class="btn btn-ghost btn-sm" data-edit-job="${job.id}">Edit</button>
            <button type="button" class="btn btn-danger btn-sm" data-delete-job="${job.id}">Delete</button>
          </div>
          <a href="matching.html?job_id=${job.id}" class="btn btn-primary btn-sm">Match</a>
        </div>
      </article>
    `
      )
      .join("");

    container.innerHTML = `<div class="jobs-grid">${cards}</div>`;

    container.querySelectorAll("[data-view-job]").forEach((btn) => {
      btn.addEventListener("click", () => openJobDetailModal(Number(btn.getAttribute("data-view-job"))));
    });
    container.querySelectorAll("[data-edit-job]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = Number(btn.getAttribute("data-edit-job"));
        const job = jobsList.find((j) => j.id === id);
        if (job) openJobFormModal(job);
      });
    });
    container.querySelectorAll("[data-delete-job]").forEach((btn) => {
      btn.addEventListener("click", () => handleDeleteJob(Number(btn.getAttribute("data-delete-job"))));
    });

    window.ResumeX.refreshIcons();
  }

  async function loadJobs() {
    const search = document.getElementById("jobSearch").value.trim();
    const location = document.getElementById("jobLocationFilter").value.trim();
    const skill = document.getElementById("jobSkillFilter").value.trim();

    const params = new URLSearchParams();
    if (search) params.set("search", search);
    if (location) params.set("location", location);
    if (skill) params.set("skill", skill);
    const qs = params.toString() ? `?${params.toString()}` : "";

    try {
      jobsList = await window.ResumeXApi.get(`/api/jobs/${qs}`);
      renderJobs();
    } catch (err) {
      window.ResumeX.showToast(err.message || "Failed to load jobs.", "error");
    }
  }

  function openJobFormModal(job) {
    const modal = document.getElementById("jobFormModal");
    document.getElementById("jobModalTitle").textContent = job ? "Edit Job Description" : "Create Job Description";
    document.getElementById("editingJobId").value = job ? String(job.id) : "";
    document.getElementById("jobTitle").value = job ? job.title : "";
    document.getElementById("jobCompany").value = job ? job.company : "";
    document.getElementById("jobLocation").value = job && job.location ? job.location : "";
    document.getElementById("jobExperience").value = job ? job.minimum_experience : 2;
    document.getElementById("jobRequiredSkills").value = job ? (job.required_skills || []).join(", ") : "";
    document.getElementById("jobPreferredSkills").value = job ? (job.preferred_skills || []).join(", ") : "";
    document.getElementById("jobDescription").value = job ? job.description : "";
    modal.classList.remove("hidden");
  }

  function closeJobFormModal() {
    document.getElementById("jobFormModal").classList.add("hidden");
  }

  async function openJobDetailModal(jobId) {
    activeDetailJobId = jobId;
    const modal = document.getElementById("jobDetailModal");
    const body = document.getElementById("jobDetailBody");
    const title = document.getElementById("jobDetailTitle");
    const matchBtn = document.getElementById("goMatchJobBtn");

    modal.classList.remove("hidden");
    body.innerHTML = `<div class="loading-state"><div class="spinner"></div><span>Loading job details...</span></div>`;

    try {
      const job = await window.ResumeXApi.get(`/api/jobs/${jobId}`);
      const { escapeHtml, renderSkillPills, formatDate } = window.ResumeX;
      title.textContent = job.title;
      matchBtn.href = `matching.html?job_id=${job.id}`;

      body.innerHTML = `
        <div style="margin-bottom:14px;">
          <div class="fw-600">${escapeHtml(job.company)}</div>
          <div class="text-sm text-muted">${escapeHtml(job.location || "Flexible")} • Min ${job.minimum_experience} yrs • Created ${formatDate(job.created_at)}</div>
        </div>
        <div style="margin-bottom:14px;">
          <h4 style="font-size:0.88rem;margin-bottom:6px;">Required Skills (60% Weight)</h4>
          ${renderSkillPills(job.required_skills, "", 30)}
        </div>
        <div style="margin-bottom:14px;">
          <h4 style="font-size:0.88rem;margin-bottom:6px;">Preferred Skills (15% Weight)</h4>
          ${renderSkillPills(job.preferred_skills, "", 30)}
        </div>
        <div>
          <h4 style="font-size:0.88rem;margin-bottom:6px;">Description</h4>
          <p class="text-sm" style="white-space:pre-line;">${escapeHtml(job.description)}</p>
        </div>
      `;
    } catch (err) {
      body.innerHTML = `<div class="alert alert-danger">${window.ResumeX.escapeHtml(err.message)}</div>`;
    }
  }

  async function handleSaveJob(e) {
    e.preventDefault();
    const editingId = document.getElementById("editingJobId").value;
    const saveBtn = document.getElementById("saveJobBtn");

    const payload = {
      title: document.getElementById("jobTitle").value.trim(),
      company: document.getElementById("jobCompany").value.trim(),
      location: document.getElementById("jobLocation").value.trim() || null,
      minimum_experience: Number(document.getElementById("jobExperience").value) || 0,
      required_skills: parseSkillsInput(document.getElementById("jobRequiredSkills").value),
      preferred_skills: parseSkillsInput(document.getElementById("jobPreferredSkills").value),
      description: document.getElementById("jobDescription").value.trim(),
    };

    if (payload.description.length < 10) {
      window.ResumeX.showToast("Job description must be at least 10 characters.", "warning");
      return;
    }

    saveBtn.disabled = true;
    saveBtn.textContent = "Saving...";
    try {
      if (editingId) {
        await window.ResumeXApi.put(`/api/jobs/${editingId}`, payload);
        window.ResumeX.showToast("Job updated successfully.", "success");
      } else {
        await window.ResumeXApi.post("/api/jobs/", payload);
        window.ResumeX.showToast("Job created successfully.", "success");
      }
      closeJobFormModal();
      await loadJobs();
    } catch (err) {
      window.ResumeX.showToast(err.message || "Failed to save job.", "error");
    } finally {
      saveBtn.disabled = false;
      saveBtn.textContent = "Save Job Description";
    }
  }

  async function handleDeleteJob(jobId) {
    if (!window.confirm("Delete this job and all of its matching analyses?")) return;
    try {
      await window.ResumeXApi.del(`/api/jobs/${jobId}`);
      window.ResumeX.showToast("Job deleted.", "success");
      await loadJobs();
    } catch (err) {
      window.ResumeX.showToast(err.message || "Failed to delete job.", "error");
    }
  }

  async function init() {
    const user = await window.ResumeX.initAppShell({
      activePage: "jobs",
      title: "Job Descriptions",
      subtitle: "Define required skills, preferred qualifications, and role criteria",
      topbarActionsHtml: `<a href="matching.html" class="btn btn-outline btn-sm">Candidate Matching</a>`,
    });
    if (!user) return;

    document.getElementById("openCreateJobBtn").addEventListener("click", () => openJobFormModal(null));
    document.getElementById("closeJobFormModal").addEventListener("click", closeJobFormModal);
    document.getElementById("cancelJobFormBtn").addEventListener("click", closeJobFormModal);
    document.getElementById("jobForm").addEventListener("submit", handleSaveJob);

    document.getElementById("closeJobDetailModal").addEventListener("click", () => {
      document.getElementById("jobDetailModal").classList.add("hidden");
    });
    document.getElementById("downloadJobReportBtn").addEventListener("click", async () => {
      if (!activeDetailJobId) return;
      try {
        await window.ResumeXApi.downloadFile(`/api/reports/job/${activeDetailJobId}`, `hiresphere_job_${activeDetailJobId}.pdf`);
      } catch (err) {
        window.ResumeX.showToast(err.message || "Failed to download report.", "error");
      }
    });

    document.getElementById("jobSearch").addEventListener("input", loadJobs);
    document.getElementById("jobLocationFilter").addEventListener("input", loadJobs);
    document.getElementById("jobSkillFilter").addEventListener("input", loadJobs);

    await loadJobs();
  }

  window.addEventListener("DOMContentLoaded", init);
})();
