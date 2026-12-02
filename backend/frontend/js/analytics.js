/**
 * Recruitment Analytics Page powered by live backend /api/analytics/overview data and Chart.js.
 */
(function () {
  async function init() {
    const user = await window.ResumeX.initAppShell({
      activePage: "analytics",
      title: "Recruitment Analytics",
      subtitle: "Skill trends, matching score histograms, and pipeline performance",
      topbarActionsHtml: `<a href="matching.html" class="btn btn-primary btn-sm">Run Matching</a>`,
    });
    if (!user) return;

    try {
      const data = await window.ResumeXApi.get("/api/analytics/overview");
      const kpis = data.kpis || {};

      document.getElementById("anResumes").textContent = kpis.processed_resumes ?? 0;
      document.getElementById("anResumesTotal").textContent = `${kpis.total_resumes ?? 0} total uploaded`;
      document.getElementById("anJobs").textContent = kpis.total_jobs ?? 0;
      document.getElementById("anAnalyzed").textContent = kpis.candidates_analyzed ?? 0;
      document.getElementById("anAvgScore").textContent = `${Number(kpis.average_matching_score || 0).toFixed(1)}%`;

      if (window.Chart) {
        const skills = data.top_skills || [];
        new Chart(document.getElementById("anSkillsChart"), {
          type: "bar",
          data: {
            labels: skills.length ? skills.map((s) => s.skill) : ["No data"],
            datasets: [{ label: "Candidates", data: skills.length ? skills.map((s) => s.count) : [0], backgroundColor: "#3B82F6", borderRadius: 6 }],
          },
          options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } },
        });

        const cats = data.skill_categories || [];
        new Chart(document.getElementById("anCategoryChart"), {
          type: "doughnut",
          data: {
            labels: cats.length ? cats.map((c) => c.category) : ["No data"],
            datasets: [
              {
                data: cats.length ? cats.map((c) => c.count) : [1],
                backgroundColor: ["#6D5DFB", "#2563EB", "#10B981", "#F59E0B", "#EC4899", "#06B6D4", "#8B5CF6"],
              },
            ],
          },
          options: { responsive: true, maintainAspectRatio: false },
        });

        const dist = data.matching_distribution || [];
        new Chart(document.getElementById("anMatchDistChart"), {
          type: "bar",
          data: {
            labels: dist.map((d) => d.range),
            datasets: [{ label: "Candidates", data: dist.map((d) => d.count), backgroundColor: "#6366F1", borderRadius: 6 }],
          },
          options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } },
        });

        const act = data.upload_activity || [];
        new Chart(document.getElementById("anActivityChart"), {
          type: "line",
          data: {
            labels: act.length ? act.map((a) => a.date) : ["Today"],
            datasets: [
              {
                label: "Resumes Processed",
                data: act.length ? act.map((a) => a.count) : [0],
                borderColor: "#10B981",
                backgroundColor: "rgba(16, 185, 129, 0.14)",
                fill: true,
                tension: 0.3,
              },
            ],
          },
          options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } },
        });

        const jobs = data.job_distribution || [];
        new Chart(document.getElementById("anJobStatsChart"), {
          type: "bar",
          data: {
            labels: jobs.length ? jobs.map((j) => j.job_title) : ["No jobs"],
            datasets: [
              { label: "Candidates Analyzed", data: jobs.length ? jobs.map((j) => j.candidate_count) : [0], backgroundColor: "#3B82F6", borderRadius: 6 },
              { label: "Avg Score (%)", data: jobs.length ? jobs.map((j) => j.average_score) : [0], backgroundColor: "#6366F1", borderRadius: 6 },
            ],
          },
          options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true } } },
        });
      }

      const tableWrap = document.getElementById("anJobTableWrap");
      const jobRows = data.job_distribution || [];
      if (jobRows.length === 0) {
        tableWrap.innerHTML = `<p class="text-sm text-muted">Create job descriptions and run matching to populate job-level statistics.</p>`;
      } else {
        const { escapeHtml } = window.ResumeX;
        tableWrap.innerHTML = `
          <table class="data-table">
            <thead>
              <tr>
                <th>Job Title</th>
                <th>Company</th>
                <th>Analyzed Candidates</th>
                <th>Average Matching Score</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              ${jobRows
                .map(
                  (j) => `
                <tr>
                  <td class="fw-600">${escapeHtml(j.job_title)}</td>
                  <td>${escapeHtml(j.company)}</td>
                  <td>${j.candidate_count}</td>
                  <td><span class="badge badge-primary">${Number(j.average_score).toFixed(1)}%</span></td>
                  <td><a href="matching.html?job_id=${j.job_id}" class="btn btn-outline btn-sm">View Results</a></td>
                </tr>
              `
                )
                .join("")}
            </tbody>
          </table>
        `;
      }
    } catch (err) {
      window.ResumeX.showToast(err.message || "Failed to load analytics.", "error");
    }
  }

  window.addEventListener("DOMContentLoaded", init);
})();
