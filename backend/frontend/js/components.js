/**
 * Shared UI components: Sidebar/Topbar navigation, XSS-safe escaping, Toasts, Badges, and Auth Guard.
 */
(function (global) {
  const NAV_ITEMS = [
    { key: "dashboard", label: "Dashboard", href: "dashboard.html", icon: "layout-dashboard" },
    { key: "resumes", label: "Resumes", href: "resumes.html", icon: "file-text" },
    { key: "jobs", label: "Jobs", href: "jobs.html", icon: "briefcase" },
    { key: "matching", label: "Matching", href: "matching.html", icon: "git-compare" },
    { key: "analytics", label: "Analytics", href: "analytics.html", icon: "bar-chart-3" },
    { key: "settings", label: "Settings", href: "settings.html", icon: "settings" },
  ];

  function escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showToast(message, type = "info") {
    let container = document.getElementById("toastContainer");
    if (!container) {
      container = document.createElement("div");
      container.id = "toastContainer";
      container.className = "toast-container";
      document.body.appendChild(container);
    }

    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
      <div style="flex:1;">
        <div style="font-weight:600;margin-bottom:2px;text-transform:capitalize;">${escapeHtml(type)}</div>
        <div class="text-sm text-muted">${escapeHtml(message)}</div>
      </div>
    `;
    container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = "0";
      toast.style.transition = "opacity 0.2s";
      setTimeout(() => toast.remove(), 220);
    }, 4200);
  }

  function formatDate(isoString) {
    if (!isoString) return "—";
    const date = new Date(isoString);
    if (Number.isNaN(date.getTime())) return "—";
    return date.toLocaleDateString(undefined, {
      year: "numeric",
      month: "short",
      day: "numeric",
    });
  }

  function scoreBadgeClass(score) {
    const val = Number(score) || 0;
    if (val >= 75) return "score-high";
    if (val >= 50) return "score-mid";
    return "score-low";
  }

  function statusBadge(status) {
    const map = {
      processed: { cls: "badge-success", label: "Processed" },
      scanned_unsupported: { cls: "badge-warning", label: "Scanned (Unsupported)" },
      empty: { cls: "badge-danger", label: "Empty PDF" },
      pending: { cls: "badge-neutral", label: "Pending" },
    };
    const info = map[status] || { cls: "badge-neutral", label: status || "Unknown" };
    return `<span class="badge ${info.cls}">${escapeHtml(info.label)}</span>`;
  }

  function renderSkillPills(skills, variant = "", maxCount = 6) {
    const list = Array.isArray(skills) ? skills : [];
    if (list.length === 0) {
      return `<span class="text-xs text-muted">None</span>`;
    }
    const visible = list.slice(0, maxCount);
    const remaining = list.length - visible.length;
    const pills = visible
      .map((s) => `<span class="skill-pill ${variant}">${escapeHtml(s)}</span>`)
      .join("");
    const more = remaining > 0 ? `<span class="skill-pill">+${remaining}</span>` : "";
    return `<div class="skill-pills">${pills}${more}</div>`;
  }

  function initials(name) {
    if (!name) return "HS";
    const parts = name.trim().split(/\s+/);
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
  }

  function applyChartDarkTheme() {
    if (!global.Chart) return;
    global.Chart.defaults.color = "#A1A1AA";
    global.Chart.defaults.borderColor = "rgba(255, 255, 255, 0.07)";
    if (global.Chart.defaults.plugins && global.Chart.defaults.plugins.legend && global.Chart.defaults.plugins.legend.labels) {
      global.Chart.defaults.plugins.legend.labels.color = "#D4D4D8";
    }
  }

  async function initAppShell(options) {
    const { activePage, title, subtitle, topbarActionsHtml = "" } = options;
    const token = global.ResumeXApi.getToken();
    if (!token) {
      window.location.href = "login.html";
      return null;
    }

    let user = global.ResumeXApi.getStoredUser();
    try {
      user = await global.ResumeXApi.get("/api/auth/me");
      global.ResumeXApi.updateStoredUser(user);
    } catch {
      return null;
    }

    const sidebarEl = document.getElementById("appSidebar");
    const topbarEl = document.getElementById("appTopbar");
    const overlayEl = document.getElementById("sidebarOverlay");

    if (sidebarEl) {
      const navLinksHtml = NAV_ITEMS.map((item) => {
        const activeCls = item.key === activePage ? "active" : "";
        return `
          <a href="${item.href}" class="sidebar-link ${activeCls}">
            <i data-lucide="${item.icon}" style="width:18px;height:18px;"></i>
            <span>${escapeHtml(item.label)}</span>
          </a>
        `;
      }).join("");

      sidebarEl.innerHTML = `
        <div class="sidebar-brand">
          <a href="/" class="brand-logo">
            <span class="brand-mark">HS</span>
            <span class="brand-text">HireSphere</span>
          </a>
        </div>
        <nav class="sidebar-nav" aria-label="Workspace Navigation">
          <div class="nav-section-label">Recruitment</div>
          ${navLinksHtml}
        </nav>
        <div class="sidebar-footer">
          <div class="sidebar-user">
            <div class="user-avatar">${escapeHtml(initials(user.name))}</div>
            <div class="user-meta">
              <strong>${escapeHtml(user.name)}</strong>
              <span>${escapeHtml(user.email)}</span>
            </div>
          </div>
          <button type="button" id="logoutBtn" class="btn btn-ghost btn-sm" style="width:100%;justify-content:flex-start;color:#CBD5E1;">
            <i data-lucide="log-out" style="width:16px;height:16px;"></i>
            <span>Sign Out</span>
          </button>
        </div>
      `;
    }

    if (topbarEl) {
      topbarEl.innerHTML = `
        <div class="topbar-left">
          <button type="button" id="mobileMenuBtn" class="mobile-menu-btn" aria-label="Open navigation">
            <i data-lucide="menu" style="width:20px;height:20px;"></i>
          </button>
          <div class="page-heading">
            <h1>${escapeHtml(title)}</h1>
            <p>${escapeHtml(subtitle || "")}</p>
          </div>
        </div>
        <div class="topbar-actions">
          ${topbarActionsHtml}
        </div>
      `;
    }

    const mobileBtn = document.getElementById("mobileMenuBtn");
    if (mobileBtn && sidebarEl && overlayEl) {
      mobileBtn.addEventListener("click", () => {
        sidebarEl.classList.toggle("open");
        overlayEl.classList.toggle("open");
      });
      overlayEl.addEventListener("click", () => {
        sidebarEl.classList.remove("open");
        overlayEl.classList.remove("open");
      });
    }

    const logoutBtn = document.getElementById("logoutBtn");
    if (logoutBtn) {
      logoutBtn.addEventListener("click", () => {
        global.ResumeXApi.clearSession();
        window.location.href = "login.html";
      });
    }

    applyChartDarkTheme();
    refreshIcons();
    return user;
  }

  function refreshIcons() {
    if (global.lucide && typeof global.lucide.createIcons === "function") {
      global.lucide.createIcons();
    }
  }

  const sharedComponents = {
    escapeHtml,
    showToast,
    formatDate,
    scoreBadgeClass,
    statusBadge,
    renderSkillPills,
    initAppShell,
    refreshIcons,
  };

  global.HireSphere = sharedComponents;
  global.ResumeX = sharedComponents;
})(window);
