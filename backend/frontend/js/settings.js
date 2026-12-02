/**
 * Settings Page: Update recruiter profile and change password.
 */
(function () {
  async function init() {
    const user = await window.ResumeX.initAppShell({
      activePage: "settings",
      title: "Account & Settings",
      subtitle: "Manage your recruiter profile, security, and scoring transparency",
    });
    if (!user) return;

    document.getElementById("settingsName").value = user.name || "";
    document.getElementById("settingsEmail").value = user.email || "";

    document.getElementById("profileForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const name = document.getElementById("settingsName").value.trim();
      const btn = document.getElementById("saveProfileBtn");
      btn.disabled = true;
      btn.textContent = "Saving...";
      try {
        const updated = await window.ResumeXApi.put("/api/auth/me", { name });
        window.ResumeXApi.updateStoredUser(updated);
        window.ResumeX.showToast("Profile updated.", "success");
      } catch (err) {
        window.ResumeX.showToast(err.message || "Failed to update profile.", "error");
      } finally {
        btn.disabled = false;
        btn.textContent = "Save Profile";
      }
    });

    document.getElementById("passwordForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const current_password = document.getElementById("currentPassword").value;
      const new_password = document.getElementById("newPassword").value;
      const btn = document.getElementById("changePasswordBtn");

      if (new_password.length < 8) {
        window.ResumeX.showToast("New password must be at least 8 characters.", "warning");
        return;
      }

      btn.disabled = true;
      btn.textContent = "Updating...";
      try {
        await window.ResumeXApi.post("/api/auth/change-password", { current_password, new_password });
        document.getElementById("passwordForm").reset();
        window.ResumeX.showToast("Password changed successfully.", "success");
      } catch (err) {
        window.ResumeX.showToast(err.message || "Password change failed.", "error");
      } finally {
        btn.disabled = false;
        btn.textContent = "Update Password";
      }
    });
  }

  window.addEventListener("DOMContentLoaded", init);
})();
