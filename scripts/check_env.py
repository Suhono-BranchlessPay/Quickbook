"""Validate QuickBooks .env and probe BP production webhook."""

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

PLACEHOLDER_TOKENS = frozenset({"", "qb_dev_verifier_token", "YOUR_TOKEN"})


def _status(label: str, ok: bool, detail: str = "") -> None:
    mark = "OK" if ok else "MISSING"
    line = "[%s] %s" % (mark, label)
    if detail:
        line += " — %s" % detail
    print(line)


def main() -> int:
    bp_key = os.getenv("BP_LICENSE_KEY", "").strip()
    bp_webhook = os.getenv(
        "BP_WEBHOOK_URL", "https://branchlesspay.com/api/v1/webhook/quickbooks"
    ).strip()
    webhook_target = os.getenv("WEBHOOK_TARGET", "local").strip().lower()
    verifier = os.getenv("QB_WEBHOOK_VERIFIER_TOKEN", "").strip()
    realm_id = os.getenv("QB_REALM_ID", "").strip()
    use_mock = os.getenv("QB_USE_MOCK_API", "1").strip() in ("1", "true", "yes")

    print("=== QuickBooks env check ===\n")
    _status("BP_LICENSE_KEY", bool(bp_key) and "YOUR_TOKEN" not in bp_key)
    _status("BP_WEBHOOK_URL", bool(bp_webhook), bp_webhook)
    _status("WEBHOOK_TARGET", webhook_target in ("local", "production"), webhook_target)
    _status(
        "QB_WEBHOOK_VERIFIER_TOKEN",
        verifier not in PLACEHOLDER_TOKENS,
        "set real Intuit verifier token" if verifier in PLACEHOLDER_TOKENS else "configured",
    )
    _status("QB_REALM_ID", bool(realm_id), realm_id or "missing")

    if not use_mock:
        for key in ("QB_CLIENT_ID", "QB_CLIENT_SECRET", "QB_ACCESS_TOKEN", "QB_REFRESH_TOKEN"):
            _status(key, bool(os.getenv(key, "").strip()))
    else:
        print("[OK] QB_USE_MOCK_API=1 (local collector tests without OAuth)")

    print("\n=== BP anchor API ===")
    if bp_key:
        response = requests.get(
            "https://branchlesspay.com/api/v1/verify/00000000-0000-0000-0000-000000000000",
            headers={"Authorization": "Bearer %s" % bp_key},
            timeout=15,
        )
        auth_ok = response.status_code != 401
        _status(
            "BP license key accepted",
            auth_ok,
            "HTTP %s" % response.status_code,
        )

    print("\n=== BP production webhook ===")
    payload = {
        "eventNotifications": [
            {
                "realmId": realm_id or "123456789",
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
    raw = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if verifier and verifier not in PLACEHOLDER_TOKENS:
        headers["intuit-signature"] = compute_signature(verifier, raw)

    response = requests.post(bp_webhook, data=raw, headers=headers, timeout=20)
    print("POST %s -> HTTP %s" % (bp_webhook, response.status_code))
    print(response.text[:400])

    if response.status_code == 202:
        print("\nProduction webhook READY.")
        return 0
    if response.status_code == 401:
        body = response.json() if response.text else {}
        error = body.get("error", "unauthorized")
        if error == "invalid_signature":
            print(
                "\nACTION: Set QB_WEBHOOK_VERIFIER_TOKEN in .env to the exact "
                "verifier token from Intuit developer portal (must match BP server)."
            )
        else:
            print("\nACTION: Check BP server webhook config for this merchant.")
        return 1

    print("\nUnexpected response — contact suhono@branchlesspay.com")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
