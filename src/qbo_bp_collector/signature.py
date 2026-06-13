"""QuickBooks webhook HMAC-SHA256 verification (intuit-signature header)."""

import base64
import hashlib
import hmac
from typing import Mapping


def compute_signature(verifier_token: str, raw_body: bytes | str) -> str:
    if isinstance(raw_body, str):
        raw_body = raw_body.encode("utf-8")
    digest = hmac.new(
        verifier_token.encode("utf-8"),
        raw_body,
        digestmod=hashlib.sha256,
    ).digest()
    return base64.b64encode(digest).decode("utf-8")


def verify_signature(
    verifier_token: str,
    raw_body: bytes | str,
    signature_header: str | None,
) -> bool:
    if not verifier_token or not signature_header:
        return False
    expected = compute_signature(verifier_token, raw_body)
    return hmac.compare_digest(expected, signature_header.strip())


def get_signature_header(headers: Mapping[str, str]) -> str | None:
    for key, value in headers.items():
        if key.lower() == "intuit-signature":
            return value
    return None
