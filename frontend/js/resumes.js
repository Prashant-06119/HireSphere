/**
 * Resume Management: Multi-PDF drag-and-drop upload, progress bar, search/filters, preview modal, and deletion.
 */
(function () {
  let resumesList = [];
  let previewResumeId = null;

  function renderResumesTable() {
    const wrap = document.getElementById("resumesTableWrap");
    const countText = document.getElementById("resumeCountText");
    const { escapeHtml, formatDate, statusBadge, renderSkillPills } = window.ResumeX;

    countText.textContent = `${resumesList.length} resume${resumesList.length === 1 ? "" : "s"} in workspace`;

    if (resumesList.length === 0) {
      wrap.innerHTML = `
        <div class="empty-state">
          <div class="empty-state-icon"><i data-lucide="file-text"></i></div>
          <h3>No resumes found</h3>
          <p>Upload candidate PDF resumes above or adjust your search and filter criteria.</p>
        </div>
      `;
      window.ResumeX.refreshIcons();
      return;
    }

    const rows = resumesList
      .map((r) => {
        const parsed = r.parsed_data || {};
        const candName = parsed.candidate_name || "Unidentified Candidate";
        const email = parsed.email ? `<div class="text-xs text-muted">${escapeHtml(parsed.email)}</div>` : "";
        return `
          <tr>
            <td>
              <div class="fw-600">${escapeHtml(candName)}</div>
              ${email}
            </td>
            <td>
              <div class="fw-600" style="font-size:0.84rem;">${escapeHtml(r.file_name)}</div>
              <div class="text-xs text-muted">${parsed.page_count || 0} page(s) • ${parsed.word_count || 0} words</div>
            </td>
            <td>${renderSkillPills(r.extracted_skills, "", 5)}</td>
            <td class="text-sm text-muted">${formatDate(r.upload_date)}</td>
            <td>${statusBadge(r.processing_status)}</td>
            <td>
              <div style="display:flex;gap:6px;">
                <button type="button" class="btn btn-outline btn-sm" data-preview-id="${r.id}">Preview</button>
                <button type="button" class="btn btn-danger btn-sm" data-delete-id="${r.id}">Delete</button>
              </div>
            </td>
          </tr>
        `;
      })
      .join("");

    wrap.innerHTML = `
      <table class="data-table">
        <thead>
          <tr>
            <th>Candidate Name</th>
            <th>Resume File</th>
            <th>Skills</th>
            <th>Upload Date</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    `;

    wrap.querySelectorAll("[data-preview-id]").forEach((btn) => {
      btn.addEventListener("click", () => openPreviewModal(Number(btn.getAttribute("data-preview-id"))));
    });
    wrap.querySelectorAll("[data-delete-id]").forEach((btn) => {
      btn.addEventListener("click", () => handleDeleteResume(Number(btn.getAttribute("data-delete-id"))));
    });
  }

  async function loadResumes() {
    const search = document.getElementById("resumeSearch").value.trim();
    const status = document.getElementById("resumeStatusFilter").value;
    const skill = document.getElementById("resumeSkillFilter").value.trim();

    const params = new URLSearchParams();
    if (search) params.set("search", search);
    if (status) params.set("status", status);
    if (skill) params.set("skill", skill);

    const qs = params.toString() ? `?${params.toString()}` : "";
    try {
      resumesList = await window.ResumeXApi.get(`/api/resumes/${qs}`);
      renderResumesTable();
    } catch (err) {
      window.ResumeX.showToast(err.message || "Failed to load resumes.", "error");
    }
  }

  function uploadFilesWithProgress(files) {
    const validFiles = Array.from(files).filter((f) => f.name.toLowerCase().endsWith(".pdf"));
    if (validFiles.length === 0) {
      window.ResumeX.showToast("Please select valid PDF (.pdf) files only.", "warning");
      return;
    }

    const oversized = validFiles.find((f) => f.size > 10 * 1024 * 1024);
    if (oversized) {
      window.ResumeX.showToast(`'${oversized.name}' exceeds the 10 MB upload limit.`, "error");
      return;
    }

    const formData = new FormData();
    validFiles.forEach((f) => formData.append("files", f));

    const progressWrap = document.getElementById("uploadProgressWrap");
    const progressBar = document.getElementById("uploadProgressBar");
    const progressPct = document.getElementById("uploadProgressPct");
    const progressLabel = document.getElementById("uploadProgressLabel");
    const resultsWrap = document.getElementById("uploadResultsWrap");

    progressWrap.classList.remove("hidden");
    resultsWrap.classList.add("hidden");
    progressBar.style.width = "10%";
    progressPct.textContent = "10%";
    progressLabel.textContent = `Uploading ${validFiles.length} PDF file(s)...`;

    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${window.RESUMEX_CONFIG.API_BASE_URL}/api/resumes/upload`);
    const token = window.ResumeXApi.getToken();
    if (token) {
      xhr.setRequestHeader("Authorization", `Bearer ${token}`);
    }

    xhr.upload.addEventListener("progress", (evt) => {
      if (evt.lengthComputable) {
        const pct = Math.min(90, Math.round((evt.loaded / evt.total) * 90));
        progressBar.style.width = `${pct}%`;
        progressPct.textContent = `${pct}%`;
      }
    });

    xhr.addEventListener("load", async () => {
      progressBar.style.width = "100%";
      progressPct.textContent = "100%";
      progressLabel.textContent = "Processing complete.";

      let data = null;
      try {
        data = JSON.parse(xhr.responseText);
      } catch {
        data = null;
      }

      if (xhr.status === 401) {
        window.ResumeXApi.clearSession();
        window.location.href = "login.html";
        return;
      }

      if (xhr.status >= 400) {
        const detail = (data && data.detail) || "Upload failed.";
        window.ResumeX.showToast(detail, "error");
        resultsWrap.innerHTML = `<div class="alert alert-danger">${window.ResumeX.escapeHtml(detail)}</div>`;
        resultsWrap.classList.remove("hidden");
        return;
      }

      const itemsHtml = (data.items || [])
        .map((item) => {
          let cls = "alert-success";
          if (item.is_duplicate || item.status === "scanned_unsupported") cls = "alert-warning";
          if (item.status === "invalid" || item.status === "empty" || item.status === "corrupted") cls = "alert-danger";
          return `<div class="alert ${cls}" style="margin-bottom:8px;"><strong>${window.ResumeX.escapeHtml(item.file_name)}:</strong> ${window.ResumeX.escapeHtml(item.message)}</div>`;
        })
        .join("");
      resultsWrap.innerHTML = itemsHtml;
      resultsWrap.classList.remove("hidden");

      if (data.uploaded_count > 0) {
        window.ResumeX.showToast(`Uploaded ${data.uploaded_count} resume(s).`, "success");
      }
      await loadResumes();
    });

    xhr.addEventListener("error", () => {
      window.ResumeX.showToast("Network error during upload.", "error");
    });

    xhr.send(formData);
  }

  async function openPreviewModal(resumeId) {
    previewResumeId = resumeId;
    const modal = document.getElementById("resumeModal");
    const body = document.getElementById("resumeModalBody");
    const title = document.getElementById("resumeModalTitle");
    modal.classList.remove("hidden");
    body.innerHTML = `<div class="loading-state"><div class="spinner"></div><span>Loading resume details...</span></div>`;

    try {
      const r = await window.ResumeXApi.get(`/api/resumes/${resumeId}`);
      const parsed = r.parsed_data || {};
      const { escapeHtml, renderSkillPills, statusBadge } = window.ResumeX;
      title.textContent = parsed.candidate_name || r.file_name;

      const listHtml = (items) =>
        items && items.length
          ? `<ul class="bullet-list">${items.map((i) => `<li>${escapeHtml(i)}</li>`).join("")}</ul>`
          : `<p class="text-sm text-muted">Not detected in resume.</p>`;

      body.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;flex-wrap:wrap;gap:10px;">
          <div>
            <div class="text-sm text-muted">File: <strong>${escapeHtml(r.file_name)}</strong></div>
            <div class="text-sm text-muted">Email: ${escapeHtml(parsed.email || "Not found")} • Phone: ${escapeHtml(parsed.phone || "Not found")}</div>
          </div>
          ${statusBadge(r.processing_status)}
        </div>
        ${parsed.error_message ? `<div class="alert alert-warning" style="margin-bottom:16px;">${escapeHtml(parsed.error_message)}</div>` : ""}
        <div style="margin-bottom:16px;">
          <h4 style="font-size:0.9rem;margin-bottom:8px;">Extracted Technical Skills</h4>
          ${renderSkillPills(r.extracted_skills, "", 30)}
        </div>
        <div style="margin-bottom:16px;">
          <h4 style="font-size:0.9rem;margin-bottom:6px;">Education</h4>
          ${listHtml(parsed.education)}
        </div>
        <div style="margin-bottom:16px;">
          <h4 style="font-size:0.9rem;margin-bottom:6px;">Experience</h4>
          ${listHtml((parsed.experience || []).slice(0, 8))}
        </div>
        <div>
          <h4 style="font-size:0.9rem;margin-bottom:6px;">Projects</h4>
          ${listHtml((parsed.projects || []).slice(0, 6))}
        </div>
      `;
    } catch (err) {
      body.innerHTML = `<div class="alert alert-danger">${window.ResumeX.escapeHtml(err.message)}</div>`;
    }
  }

  function closeModal() {
    document.getElementById("resumeModal").classList.add("hidden");
    previewResumeId = null;
  }

  async function handleDeleteResume(resumeId) {
    if (!window.confirm("Delete this resume and its associated analyses?")) return;
    try {
      await window.ResumeXApi.del(`/api/resumes/${resumeId}`);
      window.ResumeX.showToast("Resume deleted.", "success");
      await loadResumes();
    } catch (err) {
      window.ResumeX.showToast(err.message || "Failed to delete resume.", "error");
    }
  }

  async function init() {
    const user = await window.ResumeX.initAppShell({
      activePage: "resumes",
      title: "Resume Management",
      subtitle: "Upload PDFs, validate text extraction, and inspect parsed candidate skills",
      topbarActionsHtml: `<a href="matching.html" class="btn btn-primary btn-sm">Match Candidates</a>`,
    });
    if (!user) return;

    const dropzone = document.getElementById("dropzone");
    const fileInput = document.getElementById("resumeFileInput");
    const browseBtn = document.getElementById("browseFilesBtn");

    browseBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      fileInput.click();
    });
    dropzone.addEventListener("click", () => fileInput.click());
    fileInput.addEventListener("change", () => {
      if (fileInput.files && fileInput.files.length) {
        uploadFilesWithProgress(fileInput.files);
        fileInput.value = "";
      }
    });

    dropzone.addEventListener("dragover", (e) => {
      e.preventDefault();
      dropzone.classList.add("dragover");
    });
    dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
    dropzone.addEventListener("drop", (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
      if (e.dataTransfer && e.dataTransfer.files.length) {
        uploadFilesWithProgress(e.dataTransfer.files);
      }
    });

    document.getElementById("resumeSearch").addEventListener("input", loadResumes);
    document.getElementById("resumeStatusFilter").addEventListener("change", loadResumes);
    document.getElementById("resumeSkillFilter").addEventListener("input", loadResumes);
    document.getElementById("refreshResumesBtn").addEventListener("click", loadResumes);

    document.getElementById("closeResumeModal").addEventListener("click", closeModal);
    document.getElementById("closeResumeModalFooter").addEventListener("click", closeModal);
    document.getElementById("downloadResumePdfBtn").addEventListener("click", async () => {
      if (!previewResumeId) return;
      try {
        await window.ResumeXApi.downloadFile(`/api/resumes/${previewResumeId}/download`, `resume_${previewResumeId}.pdf`);
      } catch (err) {
        window.ResumeX.showToast(err.message || "Download failed.", "error");
      }
    });

    await loadResumes();
  }

  window.addEventListener("DOMContentLoaded", init);
})();
