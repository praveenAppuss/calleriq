#!/usr/bin/env python3
"""Developer simulator for CallerIQ Stage 05 end-to-end call events.

Sends real webhook payloads through:
  FastAPI -> Django -> PostgreSQL -> Redis Channels -> WebSocket -> React Screen-Pop

Examples:
  python infrastructure/scripts/simulate_call.py incoming --phone +919876500101 --rep demo.rep1@example.com
  python infrastructure/scripts/simulate_call.py unknown --phone +14155559988 --rep demo.rep1@example.com
  python infrastructure/scripts/simulate_call.py outgoing --phone +14155550202 --rep demo.rep2@example.com
  python infrastructure/scripts/simulate_call.py lifecycle --phone +919876500101 --rep demo.rep1@example.com
  python infrastructure/scripts/simulate_call.py duplicate --phone +919876500101 --rep demo.rep1@example.com
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from uuid import uuid4


def post_json(url: str, payload: dict) -> tuple[int, dict]:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        try:
            body = json.loads(raw)
        except Exception:
            body = {"raw": raw}
        return exc.code, body


def main() -> int:
    parser = argparse.ArgumentParser(description="CallerIQ Mock Call Simulator")
    parser.add_argument(
        "scenario",
        choices=["incoming", "unknown", "outgoing", "lifecycle", "duplicate"],
    )
    parser.add_argument("--gateway", default="http://127.0.0.1:8001")
    parser.add_argument("--phone", default="+919876500101")
    parser.add_argument("--rep", default="demo.rep1@example.com")
    args = parser.parse_args()

    base = args.gateway.rstrip("/")
    call_id = f"sim-{uuid4().hex[:10]}"

    if args.scenario in {"incoming", "unknown"}:
        status, body = post_json(
            f"{base}/api/v1/webhooks/mock/incoming/",
            {
                "call_id": call_id,
                "phone_number": args.phone,
                "representative_email": args.rep,
                "metadata": {"source": "simulate_call.py", "scenario": args.scenario},
            },
        )
        print(f"HTTP {status}:", json.dumps(body, indent=2))
        return 0 if status == 200 else 1

    if args.scenario == "outgoing":
        status, body = post_json(
            f"{base}/api/v1/webhooks/mock/outgoing/",
            {
                "call_id": call_id,
                "phone_number": args.phone,
                "representative_email": args.rep,
                "metadata": {"source": "simulate_call.py", "scenario": "outgoing"},
            },
        )
        print(f"HTTP {status}:", json.dumps(body, indent=2))
        return 0 if status == 200 else 1

    if args.scenario == "lifecycle":
        steps = [
            ("incoming_call", None),
            ("call_answered", None),
            ("call_completed", 64),
        ]
        for event_type, duration in steps:
            payload = {
                "call_id": call_id,
                "phone_number": args.phone,
                "representative_email": args.rep,
                "direction": "inbound",
                "event_type": event_type,
                "duration_seconds": duration,
            }
            status, body = post_json(f"{base}/api/v1/webhooks/mock/events/", payload)
            print(f"[{event_type}] HTTP {status}:", json.dumps(body))
            time.sleep(1.0)
        return 0

    if args.scenario == "duplicate":
        fixed_event_id = f"sim-dup-{uuid4().hex[:8]}"
        payload = {
            "provider_event_id": fixed_event_id,
            "call_id": call_id,
            "phone_number": args.phone,
            "representative_email": args.rep,
        }
        s1, b1 = post_json(f"{base}/api/v1/webhooks/mock/incoming/", payload)
        s2, b2 = post_json(f"{base}/api/v1/webhooks/mock/incoming/", payload)
        print(f"[Attempt 1] HTTP {s1}: duplicate={b1.get('django', {}).get('duplicate')}")
        print(f"[Attempt 2] HTTP {s2}: duplicate={b2.get('django', {}).get('duplicate')}")
        return 0 if s1 == 200 and s2 == 200 else 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
