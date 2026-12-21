import axios from 'axios';
import { env } from '../config/env';

/**
 * Shared Axios instance for CallerIQ Django Core REST API.
 * Authentication token injection and refresh handling will be wired in Stage 02.
 */
export const apiClient = axios.create({
  baseURL: env.apiBaseUrl,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const gatewayClient = axios.create({
  baseURL: env.gatewayBaseUrl,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});
