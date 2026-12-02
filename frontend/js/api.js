/**
 * Shared Fetch API client with JWT authentication, error normalization, and PDF blob downloads.
 */
(function (global) {
  const CFG = global.HIRESPHERE_CONFIG || global.RESUMEX_CONFIG;

  function getStorage() {
    if (localStorage.getItem(CFG.TOKEN_KEY)) return localStorage;
    if (sessionStorage.getItem(CFG.TOKEN_KEY)) return sessionStorage;
    return localStorage.getItem(CFG.REMEMBER_KEY) === "true" ? localStorage : sessionStorage;
  }

  function getToken() {
    return (
      localStorage.getItem(CFG.TOKEN_KEY) ||
      sessionStorage.getItem(CFG.TOKEN_KEY) ||
      null
    );
  }

  function setSession(token, user, rememberMe) {
    clearSession();
    const store = rememberMe ? localStorage : sessionStorage;
    if (rememberMe) {
      localStorage.setItem(CFG.REMEMBER_KEY, "true");
    }
    store.setItem(CFG.TOKEN_KEY, token);
    store.setItem(CFG.USER_KEY, JSON.stringify(user));
  }

  function updateStoredUser(user) {
    const store = getStorage();
    store.setItem(CFG.USER_KEY, JSON.stringify(user));
  }

  function getStoredUser() {
    const raw =
      localStorage.getItem(CFG.USER_KEY) || sessionStorage.getItem(CFG.USER_KEY);
    if (!raw) return null;
    try {
      return JSON.parse(raw);
    } catch {
      return null;
    }
  }

  function clearSession() {
    localStorage.removeItem(CFG.TOKEN_KEY);
    localStorage.removeItem(CFG.USER_KEY);
    localStorage.removeItem(CFG.REMEMBER_KEY);
    sessionStorage.removeItem(CFG.TOKEN_KEY);
    sessionStorage.removeItem(CFG.USER_KEY);
  }

  function buildUrl(path) {
    if (path.startsWith("http://") || path.startsWith("https://")) return path;
    return `${CFG.API_BASE_URL}${path}`;
  }

  function extractErrorMessage(data, fallback) {
    if (!data) return fallback;
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail) && data.detail.length > 0) {
      return data.detail.map((d) => d.msg || JSON.stringify(d)).join("; ");
    }
    if (typeof data.message === "string") return data.message;
    return fallback;
  }

  async function request(path, options = {}) {
    const token = getToken();
    const headers = { ...(options.headers || {}) };
    const isFormData = options.body instanceof FormData;

    if (!isFormData && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }
    if (token && !options.skipAuth) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const response = await fetch(buildUrl(path), {
      ...options,
      headers,
    });

    if (response.status === 401 && !options.skipAuthRedirect) {
      clearSession();
      window.location.href = "login.html";
      throw new Error("Session expired. Please sign in again.");
    }

    if (response.status === 204) {
      return null;
    }

    const contentType = response.headers.get("Content-Type") || "";
    const isJson = contentType.includes("application/json");
    const payload = isJson ? await response.json().catch(() => null) : await response.text().catch(() => null);

    if (!response.ok) {
      const msg = extractErrorMessage(payload, `Request failed with status ${response.status}`);
      throw new Error(msg);
    }

    return payload;
  }

  async function downloadFile(path, fallbackFilename) {
    const token = getToken();
    const headers = {};
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const response = await fetch(buildUrl(path), { headers });
    if (response.status === 401) {
      clearSession();
      window.location.href = "login.html";
      throw new Error("Session expired. Please sign in again.");
    }
    if (!response.ok) {
      let msg = `Download failed (${response.status})`;
      try {
        const err = await response.json();
        msg = extractErrorMessage(err, msg);
      } catch {
        // ignore non-json error
      }
      throw new Error(msg);
    }

    const blob = await response.blob();
    const disposition = response.headers.get("Content-Disposition") || "";
    const match = disposition.match(/filename="?([^";]+)"?/i);
    const filename = match ? match[1] : fallbackFilename;

    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  const apiClient = {
    getToken,
    setSession,
    getStoredUser,
    updateStoredUser,
    clearSession,
    request,
    downloadFile,
    get: (path, opts) => request(path, { ...opts, method: "GET" }),
    post: (path, body, opts) =>
      request(path, {
        ...opts,
        method: "POST",
        body: body instanceof FormData ? body : JSON.stringify(body),
      }),
    put: (path, body, opts) =>
      request(path, {
        ...opts,
        method: "PUT",
        body: JSON.stringify(body),
      }),
    del: (path, opts) => request(path, { ...opts, method: "DELETE" }),
  };

  global.HireSphereApi = apiClient;
  global.ResumeXApi = apiClient;
})(window);
