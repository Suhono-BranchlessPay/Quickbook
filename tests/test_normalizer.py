"""QuickBooks normalizer tests."""

import pytest

from qbo_bp_collector.normalizer import map_event_type, normalize_to_bp_payload


def _invoice_doc(**overrides):
    doc = {
        "Id": "101",
        "DocNumber": "INV-1001",
        "TotalAmt": 1000.0,
        "Balance": 1000.0,
        "DueDate": "2026-07-13",
        "TxnDate": "2026-06-13",
        "CustomerRef": {"name": "John Smith"},
        "CurrencyRef": {"value": "USD"},
    }
    doc.update(overrides)
    return doc


@pytest.mark.parametrize(
    "qbo_event,bp_event",
    [
        ("invoice.created", "qbo_invoice_created"),
        ("invoice.updated", "qbo_invoice_updated"),
        ("invoice.voided", "qbo_invoice_voided"),
        ("payment.created", "qbo_payment_received"),
        ("bill.created", "qbo_bill_created"),
        ("salesreceipt.created", "qbo_salesreceipt_created"),
        ("estimate.created", "qbo_estimate_created"),
    ],
)
def test_map_event_type(qbo_event, bp_event):
    assert map_event_type(qbo_event) == bp_event


def test_normalize_invoice_includes_enriched_metadata():
    payload = normalize_to_bp_payload(
        "invoice.created",
        _invoice_doc(),
        realm_id="123456789",
        company_name="Test Company LLC",
        company_address="123 Main St",
    )
    assert payload["event_type"] == "qbo_invoice_created"
    assert payload["reference_id"] == "INV-1001"
    assert payload["amount"] == 1000.0
    assert payload["vendor"] == "quickbooks"
    assert payload["merchant_id"] == "123456789"
    assert payload["enriched_metadata"]["invoice_number"] == "INV-1001"
    assert payload["metadata"]["amount_enriched"] is True


def test_voided_invoice_status():
    payload = normalize_to_bp_payload("invoice.voided", _invoice_doc())
    assert payload["metadata"]["status"] == "Voided"


def test_paid_invoice_status():
    payload = normalize_to_bp_payload(
        "invoice.updated", _invoice_doc(Balance=0.0, TotalAmt=1000.0)
    )
    assert payload["metadata"]["status"] == "Paid"
