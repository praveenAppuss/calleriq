import { describe, expect, it } from 'vitest';
import callsReducer, {
  handleCallClaimed,
  handleCallEnded,
  receiveCallEvent,
  resetCallsState,
} from '../store/callsSlice';

describe('callsSlice lifecycle and dedup', () => {
  it('deduplicates identical (provider_call_id, event_type) entries in recentScreenPops', () => {
    const event = {
      event_type: 'incoming_call',
      screen_pop: {
        caller_name: 'Demo Caller',
        call: { id: 'c1', provider_call_id: 'call-dup-1', status: 'RINGING' },
      },
    };
    let state = callsReducer(undefined, receiveCallEvent(event));
    state = callsReducer(state, receiveCallEvent(event));
    expect(state.recentScreenPops).toHaveLength(1);

    state = callsReducer(state, resetCallsState());
    expect(state.activeScreenPop).toBeNull();
    expect(state.recentScreenPops).toHaveLength(0);
  });

  it('keeps popup active when claimed by self, clears when claimed by another rep or ended', () => {
    let state = callsReducer(
      undefined,
      receiveCallEvent({
        event_type: 'incoming_call',
        screen_pop: {
          caller_name: 'Lead One',
          call: { id: 'call-uuid-1', provider_call_id: 'p1', status: 'RINGING' },
        },
      })
    );

    // Winner keeps popup active with ANSWERED status
    state = callsReducer(
      state,
      handleCallClaimed({
        call_log_id: 'call-uuid-1',
        keep_active: true,
        screen_pop: {
          caller_name: 'Lead One',
          call: { id: 'call-uuid-1', provider_call_id: 'p1', status: 'ANSWERED' },
        },
      })
    );
    expect(state.activeScreenPop.call.status).toBe('ANSWERED');

    // Call ended auto-dismisses popup
    state = callsReducer(
      state,
      handleCallEnded({ call_log_id: 'call-uuid-1', provider_call_id: 'p1' })
    );
    expect(state.activeScreenPop).toBeNull();

    // Competing rep's popup clears on claim by someone else
    state = callsReducer(
      state,
      receiveCallEvent({
        event_type: 'incoming_call',
        screen_pop: {
          caller_name: 'Lead Two',
          call: { id: 'call-uuid-2', provider_call_id: 'p2', status: 'RINGING' },
        },
      })
    );
    state = callsReducer(
      state,
      handleCallClaimed({
        call_log_id: 'call-uuid-2',
        keep_active: false,
        screen_pop: null,
      })
    );
    expect(state.activeScreenPop).toBeNull();
  });
});
