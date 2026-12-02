/**
 * Recruiter Dashboard: KPIs, 4 Chart.js visualizations, Top Matching Candidates, and Recent Activity.
 */
(function () {
  let overviewData = null;
  const chartInstances = {};

  function destroyChart(id) {
    if (chartInstances[id]) {
      chartInstances[id].destroy();
      delete chartInstances[id];
    }
  }

  function renderKPIs(kpis) {
    document.getElementById("kpiTotalResumes").textContent = kpis.total_resumes ?? 0;
    document.getElementById("kpiProcessedSub").textContent = `${kpis.processed_resumes ?? 0} processed cleanly`;
    document.getElementById("kpiTotalJobs").textContent = kpis.total_jobs ?? 0;
    document.getElementById("kpiAnalyzed").textContent = kpis.candidates_analyzed ?? 0;
    document.getElementById("kpiAvgScore").textContent = `${Number(kpis.average_matching_score || 0).toFixed(1)}%`;
  }

  function renderCharts(data) {
    if (!window.Chart) return;

    // 1. Candidate Matching Distribution
    destroyChart("matchDist");
    const distCtx = document.getElementById("chartMatchDist");
    if (distCtx) {
      chartInstances.matchDist = new Chart(distCtx, {
        type: "bar",
        data: {
          labels: data.matching_distribution.map((d) => d.range),
          datasets: [
            {
              label: "Candidates",
              data: data.matching_distribution.map((d) => d.count),
              backgroundColor: "#3B82F6",
              borderRadius: 6,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
        },
      });
    }

    // 2. Most Common Skills
    destroyChart("topSkills");
    const skillsCtx = document.getElementById("chartTopSkills");
    if (skillsCtx) {
      const skills = data.top_skills.slice(0, 8);
      chartInstances.topSkills = new Chart(skillsCtx, {
        type: "bar",
        data: {
          labels: skills.length ? skills.map((s) => s.skill) : ["No skills yet"],
          datasets: [
            {
              label: "Resumes",
              data: skills.length ? skills.map((s) => s.count) : [0],
              backgroundColor: "#6366F1",
              borderRadius: 6,
            },
          ],
        },
        options: {
          indexAxis: "y",
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: { x: { beginAtZero: true, ticks: { precision: 0 } } },
        },
      });
    }

    // 3. Resume Upload Activity
    destroyChart("uploadActivity");
    const uploadCtx = document.getElementById("chartUploadActivity");
    if (uploadCtx) {
      const activity = data.upload_activity;
      chartInstances.uploadActivity = new Chart(uploadCtx, {
        type: "line",
        data: {
          labels: activity.length ? activity.map((a) => a.date) : ["Today"],
          datasets: [
            {
              label: "Resumes Uploaded",
              data: activity.length ? activity.map((a) => a.count) : [0],
              borderColor: "#10B981",
              backgroundColor: "rgba(16, 185, 129, 0.14)",
              fill: true,
              tension: 0.3,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
        },
      });
    }

    // 4. Job-wise Candidate Distribution
    destroyChart("jobDist");
    const jobCtx = document.getElementById("chartJobDist");
    if (jobCtx) {
      const jobs = data.job_distribution;
      chartInstances.jobDist = new Chart(jobCtx, {
        type: "bar",
        data: {
          labels: jobs.length ? jobs.map((j) => j.job_title) : ["No jobs yet"],
          datasets: [
            {
              label: "Analyzed Candidates",
              data: jobs.length ? jobs.map((j) => j.candidate_count) : [0],
              backgroundColor: "#F59E0B",
              borderRadius: 6,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
        },
      });
    }
  }

  function renderTopCandidates(candidates) {
    const container = document.getElementById("topCandidatesContainer");
    const { escapeHtml, scoreBadgeClass, renderSkillPills } = window.ResumeX;

    if (!candidates || candidates.length === 0) {
      container.innerHTML = `
        <div class="empty-state">
          <div class="empty-state-icon"><i data-lucide="users"></i></div>
          <h3>No candidate analyses yet</h3>
          <p>Upload resumes and create a job description, then run candidate matching to see ranked profiles.</p>
          <a href="matching.html" class="btn btn-primary btn-sm">Run Candidate Matching</a>
        </div>
      `;
      window.ResumeX.refreshIcons();
      return;
    }

    const rows = candidates
      .map(
        (c) => `
      <tr>
        <td>
          <div class="fw-600">${escapeHtml(c.candidate_name)}</div>
          <div class="text-xs text-muted">${escapeHtml(c.file_name)}</div>
        </td>
        <td>
          <div>${escapeHtml(c.job_title)}</div>
          <div class="text-xs text-muted">${escapeHtml(c.company)}</div>
        </td>
        <td>
          <span class="score-pill ${scoreBadgeClass(c.combined_score)}">${Number(c.combined_score).toFixed(1)}%</span>
        </td>
        <td>${renderSkillPills(c.matched_skills, "matched", 4)}</td>
        <td>
          <a href="candidate.html?id=${c.analysis_id}" class="btn btn-outline btn-sm">View Profile</a>
        </td>
      </tr>
    `
      )
      .join("");

    container.innerHTML = `
      <table class="data-table">
        <thead>
          <tr>
            <th>Candidate</th>
            <th>Job Title</th>
            <th>Matching Score</th>
            <th>Matched Skills</th>
            <th>Action</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>
    `;
  }

  function renderActivityTab(tabName) {
    const container = document.getElementById("recentActivityContainer");
    if (!overviewData) return;
    const { escapeHtml, formatDate, statusBadge } = window.ResumeX;
    const activity = overviewData.recent_activity || {};

    let items = [];
    if (tabName === "resumes") {
      items = (activity.resumes || []).map(
        (r) => `
        <div class="activity-item">
          <div>
            <div class="activity-item-title">${escapeHtml(r.candidate_name)}</div>
            <div class="activity-item-sub">${escapeHtml(r.file_name)} • ${r.skill_count} skills • ${formatDate(r.upload_date)}</div>
          </div>
          ${statusBadge(r.processing_status)}
        </div>
      `
      );
    } else if (tabName === "jobs") {
      items = (activity.jobs || []).map(
        (j) => `
        <div class="activity-item">
          <div>
            <div class="activity-item-title">${escapeHtml(j.title)}</div>
            <div class="activity-item-sub">${escapeHtml(j.company)} • ${j.required_skill_count} required skills • ${formatDate(j.created_at)}</div>
          </div>
          <a href="matching.html?job_id=${j.id}" class="btn btn-ghost btn-sm">Match</a>
        </div>
      `
      );
    } else {
      items = (activity.analyses || []).map(
        (a) => `
        <div class="activity-item">
          <div>
            <div class="activity-item-title">${escapeHtml(a.candidate_name)}</div>
            <div class="activity-item-sub">${escapeHtml(a.job_title)} • ${formatDate(a.created_at)}</div>
          </div>
          <a href="candidate.html?id=${a.analysis_id}" class="badge badge-primary">${Number(a.combined_score).toFixed(1)}%</a>
        </div>
      `
      );
    }

    if (items.length === 0) {
      container.innerHTML = `<p class="text-sm text-muted">No recent ${escapeHtml(tabName)} activity yet.</p>`;
      return;
    }

    container.innerHTML = `<div class="activity-list">${items.join("")}</div>`;
  }

  async function init() {
    const user = await window.ResumeX.initAppShell({
      activePage: "dashboard",
      title: "Recruiter Dashboard",
      subtitle: "Live resume pipeline, matching distribution, and hiring insights",
      topbarActionsHtml: `
        <a href="resumes.html" class="btn btn-outline btn-sm">Upload Resumes</a>
        <a href="matching.html" class="btn btn-primary btn-sm">Match Candidates</a>
      `,
    });
    if (!user) return;

    document.querySelectorAll("#activityTabs .tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#activityTabs .tab-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        renderActivityTab(btn.getAttribute("data-tab"));
      });
    });

    try {
      overviewData = await window.ResumeXApi.get("/api/analytics/overview");
      renderKPIs(overviewData.kpis);
      renderCharts(overviewData);
      renderTopCandidates(overviewData.top_candidates);
      renderActivityTab("resumes");
    } catch (err) {
      window.ResumeX.showToast(err.message || "Failed to load dashboard data.", "error");
    }
  }

  window.addEventListener("DOMContentLoaded", init);
})();
