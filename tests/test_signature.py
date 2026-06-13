"""QuickBooks webhook signature tests."""

import json

from qbo_bp_collector.signature import (
    compute_signature,
    get_signature_header,
    verify_signature,
)


def test_compute_and_verify_signature():
    token = "qb_verifier_secret"
    body = json.dumps({"eventNotifications": []}).encode("utf-8")
    signature = compute_signature(token, body)
    assert verify_signature(token, body, signature)
    assert not verify_signature(token, body, "invalid")


def test_get_signature_header_case_insensitive():
    headers = {"intuit-signature": "abc123"}
    assert get_signature_header(headers) == "abc123"
