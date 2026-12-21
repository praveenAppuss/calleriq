import { createSlice } from '@reduxjs/toolkit';

const initialState = {
  sidebarCollapsed: false,
  mobileMenuOpen: false,
  globalSearchQuery: '',
};

const uiSlice = createSlice({
  name: 'ui',
  initialState,
  reducers: {
    toggleSidebar(state) {
      state.sidebarCollapsed = !state.sidebarCollapsed;
    },
    setMobileMenuOpen(state, action) {
      state.mobileMenuOpen = Boolean(action.payload);
    },
    setGlobalSearchQuery(state, action) {
      state.globalSearchQuery = action.payload;
    },
  },
});

export const { toggleSidebar, setMobileMenuOpen, setGlobalSearchQuery } =
  uiSlice.actions;

export default uiSlice.reducer;
