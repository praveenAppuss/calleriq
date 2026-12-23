import { useEffect, useRef } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { env } from '../config/env';
import { getAccessToken } from '../services/authStorage';
import {
  handleCallClaimed,
  handleCallEnded,
  receiveCallEvent,
  setWsStatus,
} from '../store/callsSlice';

/**
 * Manages the JWT-authenticated WebSocket connection for real-time CallerIQ screen-pops.
 */
export function useCallWebSocket() {
  const dispatch = useDispatch();
  const isAuthenticated = useSelector((state) => state.auth.isAuthenticated);
  const socketRef = useRef(null);
  const retryTimerRef = useRef(null);
  const retryCountRef = useRef(0);

  useEffect(() => {
    if (!isAuthenticated) {
      dispatch(setWsStatus('disconnected'));
      return undefined;
    }

    let cancelled = false;

    function connect(isRetry = false) {
      if (cancelled) return;
      const token = getAccessToken();
      if (!token) {
        dispatch(setWsStatus('disconnected'));
        return;
      }

      dispatch(setWsStatus(isRetry ? 'reconnecting' : 'connecting'));
      const wsUrl = `${env.wsBaseUrl.replace(/\/$/, '')}/calls/?token=${encodeURIComponent(token)}`;

      try {
        const socket = new WebSocket(wsUrl);
        socketRef.current = socket;

        socket.onopen = () => {
          if (cancelled) return;
          retryCountRef.current = 0;
          dispatch(setWsStatus('connected'));
        };

        socket.onmessage = (event) => {
          try {
            const payload = JSON.parse(event.data);
            if (payload.type === 'call.event' && payload.screen_pop) {
              const evt = payload.event_type;
              if (
                evt === 'call_completed' ||
                evt === 'call_rejected' ||
                evt === 'call_failed'
              ) {
                dispatch(
                  handleCallEnded({
                    call_log_id: payload.screen_pop.call?.id,
                    provider_call_id: payload.screen_pop.call?.provider_call_id,
                  })
                );
              } else {
                dispatch(
                  receiveCallEvent({
                    event_type: evt,
                    screen_pop: payload.screen_pop,
                  })
                );
              }
            } else if (payload.type === 'call.claimed') {
              dispatch(handleCallClaimed(payload));
            } else if (payload.type === 'call.ended') {
              dispatch(handleCallEnded(payload));
            }
          } catch {
            // Ignore malformed messages safely.
          }
        };

        socket.onclose = (event) => {
          if (cancelled) return;
          if (event.code === 4401) {
            dispatch(setWsStatus('disconnected'));
            return;
          }
          const delay = Math.min(1000 * 2 ** retryCountRef.current, 15000);
          retryCountRef.current += 1;
          dispatch(setWsStatus('reconnecting'));
          retryTimerRef.current = window.setTimeout(() => connect(true), delay);
        };

        socket.onerror = () => {
          socket.close();
        };
      } catch {
        dispatch(setWsStatus('disconnected'));
      }
    }

    connect(false);

    return () => {
      cancelled = true;
      if (retryTimerRef.current) {
        window.clearTimeout(retryTimerRef.current);
      }
      if (socketRef.current) {
        socketRef.current.close();
      }
      dispatch(setWsStatus('disconnected'));
    };
  }, [isAuthenticated, dispatch]);
}
