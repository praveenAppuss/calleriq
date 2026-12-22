# CallerIQ — Telephony Integration Readiness Guide (Stage 06)

CallerIQ's call gateway (`services/call_gateway`) uses an abstract `TelephonyProviderAdapter` contract and `ProviderRegistry`. Currently, **only the Mock Simulator adapter is implemented and active**. Future vendor placeholders (`twilio`, `exotel`, `plivo`, `vonage`) are registered as unimplemented extension points.

## Scenario A: Ordinary Android SIM Calls

A web browser **cannot** independently detect normal cellular/SIM phone calls on a sales representative's mobile device.

To support ordinary Android SIM calls in a future stage:
- A dedicated **Android companion app** would be required (subject to Android call-state permissions such as `READ_CALL_LOG` / `READ_PHONE_STATE`, OS background-execution restrictions, and Play Store / enterprise MDM distribution policies).
- The companion app would authenticate as the logged-in representative and send normalized HTTPS call events (`incoming_call`, `call_answered`, `call_completed`, `call_failed`) to CallerIQ's call gateway.
- **Status in Stage 06:** Not implemented (documentation & architecture readiness only).

## Scenario B: Company PBX / Cloud Telephony

When using a cloud telephony provider (e.g., Twilio, Exotel, Plivo, Vonage) or an IP-PBX webhook bridge:

1. **Provider account:** Provision a verified account and phone number(s) with webhook support.
2. **HTTPS Webhook URL:** Point the provider's inbound/outbound status callbacks to `https://<your-gateway-domain>/api/v1/webhooks/<provider>`.
3. **Signature verification:** Implement `verify_signature(headers, raw_body)` on the concrete adapter using the vendor's signing secret stored **only** in backend environment variables.
4. **Event mapping:** Implement `normalize_event(payload)` returning `NormalizedCallEvent` with E.164 numbers and `provider_event_id` for idempotent replay safety.
5. **Representative identification:** Map agent extension/DID/email to the CRM `User` email so Django routes screen-pops to the right `rep_<user_id>` Redis channel group.
6. **Retries & duplicates:** FastAPI forwards events with `X-Internal-Service-Token`; Django deduplicates via `(provider, provider_event_id)` in `calls_call_event`.
7. **Secrets management:** Never store provider tokens in PostgreSQL or expose them to React. Admin APIs report only boolean presence / missing env var names.

| Provider Placeholder | Required Backend Env Vars (Future Work) |
| --- | --- |
| `twilio` | `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WEBHOOK_URL` |
| `exotel` | `EXOTEL_ACCOUNT_SID`, `EXOTEL_API_KEY`, `EXOTEL_API_TOKEN` |
| `plivo` | `PLIVO_AUTH_ID`, `PLIVO_AUTH_TOKEN` |
| `vonage` | `VONAGE_API_KEY`, `VONAGE_API_SECRET`, `VONAGE_SIGNATURE_SECRET` |
