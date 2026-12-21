import { createAsyncThunk, createSlice } from '@reduxjs/toolkit';
import { apiClient } from '../services/api';

function getApiError(error, fallback) {
  const data = error.response?.data;
  if (data?.error?.details && typeof data.error.details === 'object') {
    const firstKey = Object.keys(data.error.details)[0];
    if (firstKey) {
      const val = data.error.details[firstKey];
      return Array.isArray(val) ? `${firstKey}: ${val[0]}` : String(val);
    }
  }
  if (data?.error?.message) return data.error.message;
  return fallback;
}

export const fetchPipelines = createAsyncThunk(
  'pipelines/fetchPipelines',
  async (params = {}, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get('/pipelines/', {
        params: { page_size: 100, ...params },
      });
      return data.results || [];
    } catch (err) {
      return rejectWithValue(getApiError(err, 'Failed to load pipelines.'));
    }
  }
);

export const createPipeline = createAsyncThunk(
  'pipelines/createPipeline',
  async (payload, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.post('/pipelines/', payload);
      return data;
    } catch (err) {
      return rejectWithValue(getApiError(err, 'Failed to create pipeline.'));
    }
  }
);

export const updatePipeline = createAsyncThunk(
  'pipelines/updatePipeline',
  async ({ id, payload }, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.patch(`/pipelines/${id}/`, payload);
      return data;
    } catch (err) {
      return rejectWithValue(getApiError(err, 'Failed to update pipeline.'));
    }
  }
);

const initialState = {
  items: [],
  loading: false,
  error: null,
};

const pipelinesSlice = createSlice({
  name: 'pipelines',
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchPipelines.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchPipelines.fulfilled, (state, action) => {
        state.loading = false;
        state.items = action.payload;
      })
      .addCase(fetchPipelines.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      .addCase(createPipeline.fulfilled, (state, action) => {
        state.items = [...state.items, action.payload];
      })
      .addCase(updatePipeline.fulfilled, (state, action) => {
        state.items = state.items.map((item) =>
          item.id === action.payload.id ? action.payload : item
        );
      });
  },
});

export default pipelinesSlice.reducer;
