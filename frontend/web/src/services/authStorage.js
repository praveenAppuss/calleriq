/**
 * Token storage helper for CallerIQ Web.
 *
 * Security strategy:
 * - Access token is stored strictly in memory (never written to web storage).
 * - Refresh token is stored in `sessionStorage` (tab-scoped, cleared on tab close or logout).
 *
 * Production hardening note:
 * In a same-site HTTPS production deployment, migrate refresh tokens to HttpOnly,
 * Secure, SameSite cookies for stronger XSS defense.
 */

const REFRESH_TOKEN_KEY = 'calleriq_refresh_token';

let inMemoryAccessToken = null;

export function getAccessToken() {
  return inMemoryAccessToken;
}

export function setAccessToken(token) {
  inMemoryAccessToken = token || null;
}

export function getRefreshToken() {
  try {
    return window.sessionStorage.getItem(REFRESH_TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setRefreshToken(token) {
  try {
    if (token) {
      window.sessionStorage.setItem(REFRESH_TOKEN_KEY, token);
    } else {
      window.sessionStorage.removeItem(REFRESH_TOKEN_KEY);
    }
  } catch {
    // Ignore storage errors in restricted contexts.
  }
}

export function clearAuthTokens() {
  inMemoryAccessToken = null;
  setRefreshToken(null);
}
