import { createAsyncThunk, createSlice } from '@reduxjs/toolkit';
import { apiClient } from '../services/api';
import {
  clearAuthTokens,
  getRefreshToken,
  setAccessToken,
  setRefreshToken,
} from '../services/authStorage';

function extractErrorMessage(error, fallback) {
  const errData = error.response?.data;
  if (errData?.error?.message) return errData.error.message;
  if (errData?.non_field_errors?.[0]) return errData.non_field_errors[0];
  if (typeof errData?.detail === 'string') return errData.detail;
  return fallback;
}

export const loginUser = createAsyncThunk(
  'auth/loginUser',
  async ({ email, password }, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.post('/auth/login/', { email, password });
      setAccessToken(data.access);
      setRefreshToken(data.refresh);
      return data.user;
    } catch (error) {
      return rejectWithValue(
        extractErrorMessage(error, 'Invalid email or password.')
      );
    }
  }
);

export const bootstrapAuth = createAsyncThunk(
  'auth/bootstrapAuth',
  async (_, { rejectWithValue }) => {
    const refreshToken = getRefreshToken();
    if (!refreshToken) {
      return rejectWithValue('NO_SESSION');
    }
    try {
      const { data: tokenData } = await apiClient.post('/auth/token/refresh/', {
        refresh: refreshToken,
      });
      setAccessToken(tokenData.access);
      if (tokenData.refresh) {
        setRefreshToken(tokenData.refresh);
      }
      const { data: user } = await apiClient.get('/auth/me/');
      return user;
    } catch {
      clearAuthTokens();
      return rejectWithValue('SESSION_EXPIRED');
    }
  }
);

export const logoutUser = createAsyncThunk('auth/logoutUser', async () => {
  const refresh = getRefreshToken();
  try {
    if (refresh) {
      await apiClient.post('/auth/logout/', { refresh });
    }
  } catch {
    // Even if server logout fails (e.g. expired token), clear local session.
  } finally {
    clearAuthTokens();
  }
});

const initialState = {
  user: null,
  isAuthenticated: false,
  isBootstrapping: true,
  isSubmitting: false,
  error: null,
};

const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {
    clearAuthError(state) {
      state.error = null;
    },
    forceLogout(state) {
      clearAuthTokens();
      state.user = null;
      state.isAuthenticated = false;
      state.isBootstrapping = false;
      state.error = 'Your session has expired. Please sign in again.';
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(bootstrapAuth.pending, (state) => {
        state.isBootstrapping = true;
      })
      .addCase(bootstrapAuth.fulfilled, (state, action) => {
        state.isBootstrapping = false;
        state.isAuthenticated = true;
        state.user = action.payload;
        state.error = null;
      })
      .addCase(bootstrapAuth.rejected, (state) => {
        state.isBootstrapping = false;
        state.isAuthenticated = false;
        state.user = null;
      })
      .addCase(loginUser.pending, (state) => {
        state.isSubmitting = true;
        state.error = null;
      })
      .addCase(loginUser.fulfilled, (state, action) => {
        state.isSubmitting = false;
        state.isAuthenticated = true;
        state.user = action.payload;
        state.error = null;
      })
      .addCase(loginUser.rejected, (state, action) => {
        state.isSubmitting = false;
        state.isAuthenticated = false;
        state.user = null;
        state.error = action.payload || 'Unable to sign in.';
      })
      .addCase(logoutUser.fulfilled, (state) => {
        state.user = null;
        state.isAuthenticated = false;
        state.error = null;
      });
  },
});

export const { clearAuthError, forceLogout } = authSlice.actions;
export default authSlice.reducer;
