/**
 * Centralized environment configuration for the CallerIQ web app.
 * Values are injected by Vite from `.env` variables prefixed with `VITE_`.
 */
export const env = {
  appName: import.meta.env.VITE_APP_NAME || 'CallerIQ',
  apiBaseUrl: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1',
  wsBaseUrl: import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:8000/ws',
  gatewayBaseUrl:
    import.meta.env.VITE_GATEWAY_BASE_URL || 'http://localhost:8001/api/v1',
};
