"""Probe BranchlessPay production QuickBooks webhook endpoint."""

from __future__ import annotations

import json
import os
import sys

import requests
from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
load_dotenv(os.path.join(ROOT, ".env"), override=True)

from qbo_bp_collector.signature import compute_signature

BP_WEBHOOK_URL = os.getenv(
    "BP_WEBHOOK_URL", "https://branchlesspay.com/api/v1/webhook/quickbooks"
).strip()
BP_LICENSE_KEY = os.getenv("BP_LICENSE_KEY", "").strip()
QB_VERIFIER = os.getenv("QB_WEBHOOK_VERIFIER_TOKEN", "").strip()

PAYLOAD = {
    "eventNotifications": [
        {
            "realmId": os.getenv("QB_REALM_ID", "123456789"),
            "dataChangeEvent": {
                "entities": [
                    {
                        "name": "Invoice",
                        "id": "101",
                        "operation": "Create",
                        "lastUpdated": "2026-06-13T10:00:00Z",
                    }
                ]
            },
        }
    ]
}


def probe(method: str, headers: dict, body: bytes | None = None) -> None:
    response = requests.request(
        method,
        BP_WEBHOOK_URL,
        data=body,
        headers=headers,
        timeout=20,
    )
    print("%s %s -> HTTP %s" % (method, BP_WEBHOOK_URL, response.status_code))
    print(response.text[:500] or "(empty body)")
    print()


def main() -> int:
    print("BP_WEBHOOK_URL:", BP_WEBHOOK_URL)
    print("BP_LICENSE_KEY set:", bool(BP_LICENSE_KEY))
    print("QB_WEBHOOK_VERIFIER_TOKEN set:", bool(QB_VERIFIER))
    print()

    probe("GET", {})
    if BP_LICENSE_KEY:
        probe("GET", {"Authorization": "Bearer %s" % BP_LICENSE_KEY})

    raw = json.dumps(PAYLOAD).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if BP_LICENSE_KEY:
        headers["Authorization"] = "Bearer %s" % BP_LICENSE_KEY
    if QB_VERIFIER:
        headers["intuit-signature"] = compute_signature(QB_VERIFIER, raw)
    probe("POST", headers, raw)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
