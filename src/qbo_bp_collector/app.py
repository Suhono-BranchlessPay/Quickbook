"""Flask webhook receiver — M1 + M2 pipeline for QuickBooks Online."""

import json
import logging
from typing import Any

from flask import Flask, Request, jsonify, request

from .bp_poster import BPPoster
from .config import get_settings
from .idempotency import AnchorIdempotencyStore
from .normalizer import normalize_to_bp_payload
from .qbo_client import QuickBooksClient
from .queue_store import FailedQueue
from .signature import get_signature_header, verify_signature
from .webhook_parser import parse_webhook_events

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
_logger = logging.getLogger(__name__)


def create_app(settings=None) -> Flask:
    settings = settings or get_settings()
    app = Flask(__name__)
    app.config["SETTINGS"] = settings

    @app.get("/health")
    def health():
        return jsonify({"ok": True, "service": "qbo-bp-collector"}), 200

    @app.get("/webhook/quickbooks")
    @app.post("/webhook/quickbooks")
    def quickbooks_webhook():
        if request.method == "GET":
            return jsonify({"ok": True, "verification": "ping"}), 200
        return _handle_webhook(request, settings)

    return app


def _handle_webhook(req: Request, settings) -> tuple[Any, int]:
    raw_body = req.get_data(cache=True)

    try:
        body = json.loads(raw_body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        _logger.warning("Webhook received invalid JSON")
        return jsonify({"ok": False, "error": "invalid json"}), 400

    if not settings.skip_signature_verify and settings.qb_webhook_verifier_token:
        signature_header = get_signature_header(req.headers)
        if not verify_signature(
            settings.qb_webhook_verifier_token, raw_body, signature_header
        ):
            _logger.warning("Invalid QuickBooks webhook signature")
            return jsonify({"ok": False, "error": "unauthorized"}), 401
    elif settings.skip_signature_verify:
        _logger.warning("Signature verification skipped (dev mode)")

    try:
        events = parse_webhook_events(body)
    except ValueError as exc:
        _logger.warning("Webhook parse error: %s", exc)
        return jsonify({"ok": False, "error": str(exc)}), 400

    results = []
    for event in events:
        result, status = _process_event(event, settings)
        results.append(result)
        if status >= 400:
            return jsonify(result), status

    if len(results) == 1:
        return jsonify(results[0]), 202
    return jsonify({"ok": True, "results": results}), 202


def _process_event(event, settings) -> tuple[dict[str, Any], int]:
    _logger.info(
        "Webhook received event=%s entity=%s id=%s realm=%s",
        event.event_type,
        event.entity_name,
        event.entity_id,
        event.realm_id,
    )

    idempotency = AnchorIdempotencyStore()
    idem_key = AnchorIdempotencyStore.make_key(
        event.realm_id, event.event_type, event.entity_id
    )
    cached = idempotency.get(idem_key)
    if cached:
        return cached, 202

    realm_id = event.realm_id or settings.qb_realm_id
    client = QuickBooksClient(
        access_token=settings.qb_access_token,
        realm_id=realm_id,
        refresh_token=settings.qb_refresh_token,
        client_id=settings.qb_client_id,
        client_secret=settings.qb_client_secret,
        use_mock=settings.use_mock_api,
    )

    try:
        document = client.fetch_document(event.event_type, realm_id, event.entity_id)
    except Exception as exc:
        _logger.exception("QuickBooks fetch failed: %s", exc)
        return {"ok": False, "error": "quickbooks fetch failed"}, 502

    try:
        bp_payload = normalize_to_bp_payload(
            event.event_type,
            document,
            realm_id=realm_id,
            company_name=settings.qb_company_name,
            company_address=settings.qb_company_address,
            webhook_timestamp=event.last_updated,
        )
    except (TypeError, ValueError) as exc:
        _logger.exception("Normalize failed: %s", exc)
        return {"ok": False, "error": "normalize failed", "detail": str(exc)}, 422

    poster = BPPoster(
        license_key=settings.bp_license_key,
        api_url=settings.bp_api_url,
        queue=FailedQueue(settings.failed_queue_dir),
    )

    try:
        result = poster.post_anchor(bp_payload)
    except Exception as exc:
        _logger.exception("BP post failed: %s", exc)
        return {"ok": False, "error": str(exc)}, 502

    if not result.get("ok"):
        return result, 502

    anchor_id = result.get("anchor_id")
    response = {
        "ok": True,
        "event_type": bp_payload["event_type"],
        "reference_id": bp_payload["reference_id"],
        "anchor_id": anchor_id,
        "verify_url": "https://branchlesspay.com/verify/%s" % anchor_id if anchor_id else None,
        "status": result.get("status"),
        "idempotent": False,
    }
    idempotency.save(idem_key, {**response, "idempotent": True})
    _logger.info("Pipeline complete verify_url=%s", response.get("verify_url"))
    return response, 202


if __name__ == "__main__":
    cfg = get_settings()
    create_app(cfg).run(host=cfg.host, port=cfg.port, debug=False)
