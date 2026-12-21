import { configureStore } from '@reduxjs/toolkit';
import authReducer from './authSlice';
import leadsReducer from './leadsSlice';
import pipelinesReducer from './pipelinesSlice';
import uiReducer from './uiSlice';

export const store = configureStore({
  reducer: {
    auth: authReducer,
    leads: leadsReducer,
    pipelines: pipelinesReducer,
    ui: uiReducer,
  },
});
