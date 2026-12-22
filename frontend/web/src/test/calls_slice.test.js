import { describe, expect, it } from 'vitest';
import callsReducer, {
  receiveCallEvent,
  resetCallsState,
} from '../store/callsSlice';

describe('callsSlice duplicate event protection', () => {
  it('deduplicates identical (provider_call_id, event_type) entries in recentScreenPops', () => {
    const event = {
      event_type: 'incoming_call',
      screen_pop: {
        caller_name: 'Demo Caller',
        call: { provider_call_id: 'call-dup-1', status: 'RINGING' },
      },
    };
    let state = callsReducer(undefined, receiveCallEvent(event));
    state = callsReducer(state, receiveCallEvent(event));
    expect(state.recentScreenPops).toHaveLength(1);

    state = callsReducer(state, resetCallsState());
    expect(state.activeScreenPop).toBeNull();
    expect(state.recentScreenPops).toHaveLength(0);
  });
});
