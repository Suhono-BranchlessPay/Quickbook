"""Simulate all 7 QuickBooks webhook event types against local collector."""

from __future__ import annotations

import json
import os
import sys
import time

import requests
from dotenv import load_dotenv

from qbo_bp_collector.signature import compute_signature

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
load_dotenv(os.path.join(ROOT, ".env"), override=True)

BASE_URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8080"
WEBHOOK_URL = "%s/webhook/quickbooks" % BASE_URL.rstrip("/")


def _build_events() -> list[tuple[str, dict]]:
    return [
        ("Invoice Create", _payload("Invoice", "Create", "101")),
        ("Invoice Update", _payload("Invoice", "Update", "101")),
        ("Invoice Void", _payload("Invoice", "Void", "101")),
        ("Payment Create", _payload("Payment", "Create", "201")),
        ("Bill Create", _payload("Bill", "Create", "301")),
        ("SalesReceipt Create", _payload("SalesReceipt", "Create", "401")),
        ("Estimate Create", _payload("Estimate", "Create", "501")),
    ]


def _payload(entity_name: str, operation: str, entity_id: str) -> dict:
    realm_id = os.getenv("QB_REALM_ID", "123456789")
    return {
        "eventNotifications": [
            {
                "realmId": realm_id,
                "dataChangeEvent": {
                    "entities": [
                        {
                            "name": entity_name,
                            "id": entity_id,
                            "operation": operation,
                            "lastUpdated": "2026-06-13T10:00:00Z",
                        }
                    ]
                },
            }
        ]
    }


def main() -> int:
    verifier = os.getenv("QB_WEBHOOK_VERIFIER_TOKEN", "").strip()
    bp_key = os.getenv("BP_LICENSE_KEY", "").strip()
    skip_sig = os.getenv("QB_SKIP_SIGNATURE_VERIFY", "1").strip() in (
        "1",
        "true",
        "yes",
    )

    results = []
    for label, payload in _build_events():
        raw = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if not skip_sig and verifier:
            headers["intuit-signature"] = compute_signature(verifier, raw)

        t0 = time.time()
        response = requests.post(WEBHOOK_URL, data=raw, headers=headers, timeout=30)
        ms = int((time.time() - t0) * 1000)
        entry = {"label": label, "http_status": response.status_code, "ms": ms}
        try:
            body = response.json()
            entry.update(
                {
                    "ok": body.get("ok"),
                    "event_type": body.get("event_type"),
                    "anchor_id": body.get("anchor_id"),
                    "verify_url": body.get("verify_url"),
                    "error": body.get("error"),
                }
            )
        except Exception:
            entry["error"] = response.text[:200]

        if entry.get("anchor_id") and bp_key:
            for _ in range(15):
                verify = requests.get(
                    "https://branchlesspay.com/api/v1/verify/%s" % entry["anchor_id"],
                    headers={"Authorization": "Bearer %s" % bp_key},
                    timeout=15,
                )
                if verify.json().get("status") == "anchored":
                    entry["bp_status"] = "anchored"
                    break
                time.sleep(2)
            else:
                entry["bp_status"] = verify.json().get("status", "unknown")

        results.append(entry)
        print(json.dumps(entry, indent=2))

    out_path = os.path.join(ROOT, "docs", "LIVE_VERIFY_URLS.json")
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2)
    print("\nSaved:", out_path)
    return 0 if all(r.get("http_status") == 202 for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
