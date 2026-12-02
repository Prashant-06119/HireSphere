/**
 * Authentication page behavior for login.html and register.html.
 */
(function () {
  function initPasswordToggles() {
    document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const targetId = btn.getAttribute("data-toggle-password");
        const input = document.getElementById(targetId);
        if (!input) return;
        const isPwd = input.type === "password";
        input.type = isPwd ? "text" : "password";
        btn.innerHTML = `<i data-lucide="${isPwd ? "eye-off" : "eye"}" style="width:18px;height:18px;"></i>`;
        window.ResumeX.refreshIcons();
      });
    });
  }

  function showAuthError(msg) {
    const box = document.getElementById("authError");
    if (!box) return;
    box.textContent = msg;
    box.classList.remove("hidden");
  }

  function clearAuthError() {
    const box = document.getElementById("authError");
    if (!box) return;
    box.textContent = "";
    box.classList.add("hidden");
  }

  async function redirectIfAuthenticated() {
    const token = window.ResumeXApi.getToken();
    if (!token) return;
    try {
      await window.ResumeXApi.get("/api/auth/me", { skipAuthRedirect: true });
      window.location.href = "dashboard.html";
    } catch {
      window.ResumeXApi.clearSession();
    }
  }

  function initLogin() {
    const form = document.getElementById("loginForm");
    if (!form) return;

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      clearAuthError();

      const email = document.getElementById("email").value.trim();
      const password = document.getElementById("password").value;
      const rememberMe = document.getElementById("rememberMe").checked;
      const btn = document.getElementById("loginBtn");

      if (!email || !password) {
        showAuthError("Please enter both email and password.");
        return;
      }

      btn.disabled = true;
      btn.textContent = "Signing in...";
      try {
        const res = await window.ResumeXApi.post(
          "/api/auth/login",
          { email, password, remember_me: rememberMe },
          { skipAuth: true, skipAuthRedirect: true }
        );
        window.ResumeXApi.setSession(res.access_token, res.user, rememberMe);
        window.location.href = "dashboard.html";
      } catch (err) {
        showAuthError(err.message || "Unable to sign in. Please check your credentials.");
      } finally {
        btn.disabled = false;
        btn.textContent = "Sign In";
      }
    });
  }

  function initRegister() {
    const form = document.getElementById("registerForm");
    if (!form) return;

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      clearAuthError();

      const name = document.getElementById("fullName").value.trim();
      const email = document.getElementById("email").value.trim();
      const password = document.getElementById("password").value;
      const confirmPassword = document.getElementById("confirmPassword").value;
      const btn = document.getElementById("registerBtn");

      if (name.length < 2) {
        showAuthError("Please enter your full name (at least 2 characters).");
        return;
      }
      if (password.length < 8) {
        showAuthError("Password must be at least 8 characters long.");
        return;
      }
      if (password !== confirmPassword) {
        showAuthError("Passwords do not match.");
        return;
      }

      btn.disabled = true;
      btn.textContent = "Creating account...";
      try {
        const res = await window.ResumeXApi.post(
          "/api/auth/register",
          { name, email, password },
          { skipAuth: true, skipAuthRedirect: true }
        );
        window.ResumeXApi.setSession(res.access_token, res.user, true);
        window.location.href = "dashboard.html";
      } catch (err) {
        showAuthError(err.message || "Registration failed.");
      } finally {
        btn.disabled = false;
        btn.textContent = "Create Account";
      }
    });
  }

  window.addEventListener("DOMContentLoaded", () => {
    window.ResumeX.refreshIcons();
    initPasswordToggles();
    redirectIfAuthenticated();
    initLogin();
    initRegister();
  });
})();
