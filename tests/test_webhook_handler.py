import json
from unittest.mock import patch

import pytest

from qbo_bp_collector.app import create_app
from qbo_bp_collector.config import Settings
from qbo_bp_collector.signature import compute_signature


def _settings(**overrides):
    base = dict(
        bp_license_key="bp_test_dummy",
        bp_api_url="https://branchlesspay.com/api/v1/anchor",
        bp_webhook_url="https://branchlesspay.com/api/v1/webhook/quickbooks",
        webhook_target="local",
        qb_client_id="cid",
        qb_client_secret="sec",
        qb_access_token="",
        qb_refresh_token="refresh",
        qb_realm_id="123456789",
        qb_company_name="Test Company LLC",
        qb_company_address="123 Main St",
        qb_webhook_verifier_token="qb_test_verifier",
        host="127.0.0.1",
        port=8080,
        skip_signature_verify=True,
        use_mock_api=True,
        failed_queue_dir="data/failed_queue",
    )
    base.update(overrides)
    return Settings(**base)


def _qb_webhook_body(entity_name: str, operation: str, entity_id: str):
    return {
        "eventNotifications": [
            {
                "realmId": "123456789",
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


EVENT_CASES = [
    ("Invoice", "Create", "101", "qbo_invoice_created"),
    ("Invoice", "Update", "101", "qbo_invoice_updated"),
    ("Invoice", "Void", "101", "qbo_invoice_voided"),
    ("Payment", "Create", "201", "qbo_payment_received"),
    ("Bill", "Create", "301", "qbo_bill_created"),
    ("SalesReceipt", "Create", "401", "qbo_salesreceipt_created"),
    ("Estimate", "Create", "501", "qbo_estimate_created"),
]


@pytest.mark.parametrize(
    "entity_name,operation,entity_id,expected_event",
    EVENT_CASES,
)
@patch("qbo_bp_collector.app.AnchorIdempotencyStore")
@patch("qbo_bp_collector.app.BPPoster.post_anchor")
def test_webhook_pipeline_all_events(
    mock_post, mock_idem_cls, entity_name, operation, entity_id, expected_event
):
    mock_idem_cls.return_value.get.return_value = None
    mock_post.return_value = {
        "ok": True,
        "anchor_id": "test-anchor-%s" % expected_event,
        "status": "queued",
    }

    app = create_app(_settings())
    client = app.test_client()
    payload = _qb_webhook_body(entity_name, operation, entity_id)
    response = client.post(
        "/webhook/quickbooks",
        data=json.dumps(payload),
        content_type="application/json",
    )

    assert response.status_code == 202
    body = response.get_json()
    assert body["ok"] is True
    assert body["event_type"] == expected_event
    assert body["anchor_id"]


def test_invalid_signature_returns_401():
    app = create_app(_settings(skip_signature_verify=False))
    client = app.test_client()
    payload = _qb_webhook_body("Invoice", "Create", "101")
    raw = json.dumps(payload)
    response = client.post(
        "/webhook/quickbooks",
        data=raw,
        content_type="application/json",
        headers={"intuit-signature": "wrong"},
    )
    assert response.status_code == 401


def test_valid_signature_returns_202():
    app = create_app(_settings(skip_signature_verify=False))
    client = app.test_client()
    payload = _qb_webhook_body("Invoice", "Create", "101")
    raw = json.dumps(payload)
    signature = compute_signature("qb_test_verifier", raw.encode("utf-8"))
    with patch("qbo_bp_collector.app.AnchorIdempotencyStore") as mock_idem_cls, patch(
        "qbo_bp_collector.app.BPPoster.post_anchor"
    ) as mock_post:
        mock_idem_cls.return_value.get.return_value = None
        mock_post.return_value = {
            "ok": True,
            "anchor_id": "anchor-signature-test",
            "status": "queued",
        }
        response = client.post(
            "/webhook/quickbooks",
            data=raw,
            content_type="application/json",
            headers={"intuit-signature": signature},
        )
    assert response.status_code == 202


def test_health_endpoint():
    app = create_app(_settings())
    client = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["service"] == "qbo-bp-collector"
