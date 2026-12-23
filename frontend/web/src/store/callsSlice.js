import { createAsyncThunk, createSlice } from '@reduxjs/toolkit';
import { apiClient } from '../services/api';

export const fetchCallHistory = createAsyncThunk(
  'calls/fetchCallHistory',
  async (params = {}, { rejectWithValue }) => {
    try {
      const { data } = await apiClient.get('/calls/', { params });
      return data;
    } catch (err) {
      return rejectWithValue(
        err.response?.data?.error?.message || 'Failed to load call history.'
      );
    }
  }
);

const initialState = {
  wsStatus: 'disconnected', // 'disconnected' | 'connecting' | 'connected' | 'reconnecting'
  activeScreenPop: null,
  activeEventType: null,
  recentScreenPops: [],
  history: [],
  historyCount: 0,
  historyPage: 1,
  historyPageSize: 20,
  historyLoading: false,
  historyError: null,
};

const callsSlice = createSlice({
  name: 'calls',
  initialState,
  reducers: {
    setWsStatus(state, action) {
      state.wsStatus = action.payload;
    },
    receiveCallEvent(state, action) {
      const { event_type, screen_pop } = action.payload;
      if (!screen_pop) return;
      state.activeEventType = event_type;
      state.activeScreenPop = screen_pop;
      const callId = screen_pop.call?.provider_call_id;
      const isDuplicate =
        callId &&
        state.recentScreenPops.some(
          (entry) =>
            entry.screen_pop?.call?.provider_call_id === callId &&
            entry.event_type === event_type
        );
      if (!isDuplicate) {
        state.recentScreenPops = [
          { event_type, screen_pop, receivedAt: new Date().toISOString() },
          ...state.recentScreenPops.slice(0, 9),
        ];
      }
    },
    dismissScreenPop(state) {
      state.activeScreenPop = null;
      state.activeEventType = null;
    },
    handleCallClaimed(state, action) {
      const { call_log_id, keep_active, screen_pop } = action.payload;
      if (keep_active && screen_pop) {
        state.activeEventType = 'call_answered';
        state.activeScreenPop = screen_pop;
      } else if (
        state.activeScreenPop?.call?.id === call_log_id ||
        !keep_active
      ) {
        state.activeScreenPop = null;
        state.activeEventType = null;
      }
    },
    handleCallEnded(state, action) {
      const { call_log_id, provider_call_id } = action.payload;
      const activeId = state.activeScreenPop?.call?.id;
      const activeProviderId = state.activeScreenPop?.call?.provider_call_id;
      if (
        (call_log_id && activeId === call_log_id) ||
        (provider_call_id && activeProviderId === provider_call_id)
      ) {
        state.activeScreenPop = null;
        state.activeEventType = null;
      }
    },
    resetCallsState() {
      return initialState;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchCallHistory.pending, (state) => {
        state.historyLoading = true;
        state.historyError = null;
      })
      .addCase(fetchCallHistory.fulfilled, (state, action) => {
        state.historyLoading = false;
        state.history = action.payload.results || [];
        state.historyCount = action.payload.count ?? 0;
        state.historyPage = action.payload.page ?? 1;
        state.historyPageSize = action.payload.page_size ?? 20;
      })
      .addCase(fetchCallHistory.rejected, (state, action) => {
        state.historyLoading = false;
        state.historyError = action.payload;
      });
  },
});

export const {
  setWsStatus,
  receiveCallEvent,
  dismissScreenPop,
  handleCallClaimed,
  handleCallEnded,
  resetCallsState,
} = callsSlice.actions;

export default callsSlice.reducer;
