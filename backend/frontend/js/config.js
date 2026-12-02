
/**
 * HireSphere Frontend Configuration
 * Uses the same origin as the frontend in both local and production environments.
 */

(function (global) {
    const apiBase = window.location.origin;

    const cfg = {
        APP_NAME: "HireSphere",
        API_BASE_URL: apiBase,
        TOKEN_KEY: "hiresphere_access_token",
        USER_KEY: "hiresphere_user_profile",
        REMEMBER_KEY: "hiresphere_remember_me",
    };

    global.HIRESPHERE_CONFIG = cfg;
    global.RESUMEX_CONFIG = cfg;
})(window);
