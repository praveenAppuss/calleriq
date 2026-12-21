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

export const fetchLeads = createAsyncThunk(
  'leads/fetchLeads',
  async (params = {}, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get('/leads/', { params });
      return data;
    } catch (err) {
      return rejectWithValue(getApiError(err, 'Failed to load leads.'));
    }
  }
);

export const fetchLeadDetail = createAsyncThunk(
  'leads/fetchLeadDetail',
  async (id, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get(`/leads/${id}/`);
      return data;
    } catch (err) {
      return rejectWithValue(getApiError(err, 'Failed to load lead details.'));
    }
  }
);

export const createLead = createAsyncThunk(
  'leads/createLead',
  async (payload, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.post('/leads/', payload);
      return data;
    } catch (err) {
      return rejectWithValue(getApiError(err, 'Failed to create lead.'));
    }
  }
);

export const updateLead = createAsyncThunk(
  'leads/updateLead',
  async ({ id, payload }, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.patch(`/leads/${id}/`, payload);
      return data;
    } catch (err) {
      return rejectWithValue(getApiError(err, 'Failed to update lead.'));
    }
  }
);

export const assignLead = createAsyncThunk(
  'leads/assignLead',
  async ({ id, assigned_to }, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.post(`/leads/${id}/assign/`, {
        assigned_to,
      });
      return data;
    } catch (err) {
      return rejectWithValue(getApiError(err, 'Failed to assign lead.'));
    }
  }
);

export const archiveLead = createAsyncThunk(
  'leads/archiveLead',
  async (id, { rejectWithValue }) => {
    try {
      await apiClient.delete(`/leads/${id}/`);
      return id;
    } catch (err) {
      return rejectWithValue(getApiError(err, 'Failed to archive lead.'));
    }
  }
);

export const fetchLeadActivities = createAsyncThunk(
  'leads/fetchLeadActivities',
  async (leadId, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get(`/leads/${leadId}/activities/`, {
        params: { page_size: 50 },
      });
      return data.results || [];
    } catch (err) {
      return rejectWithValue(getApiError(err, 'Failed to load activities.'));
    }
  }
);

export const createLeadActivity = createAsyncThunk(
  'leads/createLeadActivity',
  async ({ leadId, payload }, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.post(
        `/leads/${leadId}/activities/`,
        payload
      );
      return data;
    } catch (err) {
      return rejectWithValue(getApiError(err, 'Failed to add activity.'));
    }
  }
);

const initialState = {
  items: [],
  count: 0,
  page: 1,
  pageSize: 20,
  loading: false,
  error: null,
  selectedLead: null,
  detailLoading: false,
  detailError: null,
  activities: [],
  activitiesLoading: false,
  saving: false,
};

const leadsSlice = createSlice({
  name: 'leads',
  initialState,
  reducers: {
    clearLeadErrors(state) {
      state.error = null;
      state.detailError = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchLeads.pending, (state) => {
        state.loading = true;
        state.error = null;
      })
      .addCase(fetchLeads.fulfilled, (state, action) => {
        state.loading = false;
        state.items = action.payload.results || [];
        state.count = action.payload.count ?? 0;
        state.page = action.payload.page ?? 1;
        state.pageSize = action.payload.page_size ?? 20;
      })
      .addCase(fetchLeads.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      .addCase(fetchLeadDetail.pending, (state) => {
        state.detailLoading = true;
        state.detailError = null;
      })
      .addCase(fetchLeadDetail.fulfilled, (state, action) => {
        state.detailLoading = false;
        state.selectedLead = action.payload;
      })
      .addCase(fetchLeadDetail.rejected, (state, action) => {
        state.detailLoading = false;
        state.detailError = action.payload;
      })
      .addCase(createLead.pending, (state) => {
        state.saving = true;
      })
      .addCase(createLead.fulfilled, (state) => {
        state.saving = false;
      })
      .addCase(createLead.rejected, (state) => {
        state.saving = false;
      })
      .addCase(updateLead.fulfilled, (state, action) => {
        state.selectedLead = action.payload;
      })
      .addCase(assignLead.fulfilled, (state, action) => {
        state.selectedLead = action.payload;
      })
      .addCase(fetchLeadActivities.pending, (state) => {
        state.activitiesLoading = true;
      })
      .addCase(fetchLeadActivities.fulfilled, (state, action) => {
        state.activitiesLoading = false;
        state.activities = action.payload;
      })
      .addCase(fetchLeadActivities.rejected, (state) => {
        state.activitiesLoading = false;
      })
      .addCase(createLeadActivity.fulfilled, (state, action) => {
        state.activities = [action.payload, ...state.activities];
      });
  },
});

export const { clearLeadErrors } = leadsSlice.actions;
export default leadsSlice.reducer;
