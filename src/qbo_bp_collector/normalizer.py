"""Map QuickBooks documents to BranchlessPay anchor payload."""

from datetime import datetime, timezone
from typing import Any

EVENT_TYPE_MAP = {
    "invoice.created": "qbo_invoice_created",
    "invoice.updated": "qbo_invoice_updated",
    "invoice.voided": "qbo_invoice_voided",
    "payment.created": "qbo_payment_received",
    "bill.created": "qbo_bill_created",
    "salesreceipt.created": "qbo_salesreceipt_created",
    "estimate.created": "qbo_estimate_created",
}

DOCUMENT_TYPE_MAP = {
    "invoice.created": "Invoice",
    "invoice.updated": "Invoice",
    "invoice.voided": "Invoice",
    "payment.created": "Payment",
    "bill.created": "Bill",
    "salesreceipt.created": "Sales Receipt",
    "estimate.created": "Estimate",
}

ERP_DISPLAY_LABEL = "QuickBooks Online"


def map_event_type(qbo_event: str) -> str:
    mapped = EVENT_TYPE_MAP.get(qbo_event)
    if not mapped:
        raise ValueError("Unsupported QuickBooks event: %s" % qbo_event)
    return mapped


def normalize_to_bp_payload(
    qbo_event: str,
    document: dict[str, Any],
    *,
    realm_id: str = "",
    company_name: str = "",
    company_address: str = "",
    webhook_timestamp: str = "",
) -> dict[str, Any]:
    event_type = map_event_type(qbo_event)
    document_type = DOCUMENT_TYPE_MAP[qbo_event]
    amount, currency = _extract_amount(document, qbo_event)
    reference_id = _extract_reference_id(document, qbo_event)
    contact_name = _extract_contact_name(document)
    status = _extract_status(document, qbo_event)
    business = company_name or str(document.get("company_name") or "QuickBooks Company")
    address = company_address or str(document.get("company_address") or "")
    voucher_date = _extract_voucher_date(document)
    timestamp = _extract_timestamp(document, webhook_timestamp, voucher_date)
    resolved_realm = realm_id or str(document.get("realm_id") or "")

    metadata: dict[str, Any] = {
        "erp": "quickbooks",
        "erp_system": ERP_DISPLAY_LABEL,
        "company_name": business,
        "business_name": business,
        "business_address": address,
        "realm_id": resolved_realm,
        "document_type": document_type,
        "contact_name": contact_name,
        "status": status,
        "qbo_id": str(document.get("Id") or document.get("id") or ""),
        "qbo_event": qbo_event,
        "voucher_date": voucher_date,
        "create_date": voucher_date,
        "currency_code": currency,
        "amount_enriched": True,
    }

    if qbo_event.startswith("invoice."):
        metadata["invoice_number"] = reference_id
        metadata["due_date"] = _extract_due_date(document)
    elif qbo_event.startswith("bill."):
        metadata["bill_number"] = reference_id
        metadata["due_date"] = _extract_due_date(document)
    elif qbo_event.startswith("estimate."):
        metadata["estimate_number"] = reference_id
    elif qbo_event.startswith("salesreceipt."):
        metadata["receipt_number"] = reference_id

    enriched_metadata: dict[str, Any] = {
        "erp_system": "quickbooks",
        "contact_name": contact_name,
        "status": status,
        "business_name": business,
        "document_type": document_type,
        "currency_code": currency,
        "realm_id": resolved_realm,
    }
    if qbo_event.startswith("invoice."):
        enriched_metadata["invoice_number"] = reference_id
        due = _extract_due_date(document)
        if due:
            enriched_metadata["due_date"] = due
    elif qbo_event.startswith("bill."):
        enriched_metadata["bill_number"] = reference_id

    payload: dict[str, Any] = {
        "event_type": event_type,
        "reference_id": reference_id,
        "amount": amount,
        "currency": currency,
        "voucher_date": voucher_date,
        "timestamp": timestamp,
        "vendor": "quickbooks",
        "merchant_id": resolved_realm,
        "metadata": metadata,
        "enriched_metadata": enriched_metadata,
    }

    if business:
        payload["business_name"] = business
    if address:
        payload["business_address"] = address
    if resolved_realm:
        payload["realm_id"] = resolved_realm
    payload["erp_system"] = ERP_DISPLAY_LABEL

    return payload


def _parse_amount(raw: Any) -> float:
    if raw is None:
        return 0.0
    return float(str(raw).strip().replace(",", "") or 0)


def _extract_amount(document: dict[str, Any], event_type: str) -> tuple[float, str]:
    currency = "USD"
    currency_ref = document.get("CurrencyRef")
    if isinstance(currency_ref, dict) and currency_ref.get("value"):
        currency = str(currency_ref["value"]).upper()

    for key in ("TotalAmt", "Amount", "Balance", "Total"):
        if document.get(key) is not None:
            return _parse_amount(document[key]), currency
    return 0.0, currency


def _extract_reference_id(document: dict[str, Any], event_type: str) -> str:
    for key in ("DocNumber", "PaymentRefNum", "Id"):
        value = document.get(key)
        if value:
            return str(value)
    return "unknown"


def _extract_contact_name(document: dict[str, Any]) -> str:
    for ref_key in ("CustomerRef", "VendorRef"):
        ref = document.get(ref_key)
        if isinstance(ref, dict) and ref.get("name"):
            return str(ref["name"])
    return "Unknown"


def _extract_status(document: dict[str, Any], event_type: str) -> str:
    if event_type == "invoice.voided":
        return "Voided"
    email_status = str(document.get("EmailStatus") or "").strip()
    balance = document.get("Balance")
    total = document.get("TotalAmt")
    if balance is not None and total is not None:
        if _parse_amount(balance) == 0 and _parse_amount(total) > 0:
            return "Paid"
        if _parse_amount(balance) > 0:
            return "Pending"
    if email_status:
        return email_status
    return str(document.get("status") or "Pending")


def _extract_voucher_date(document: dict[str, Any]) -> str:
    for key in ("TxnDate", "MetaData", "Date"):
        value = document.get(key)
        if isinstance(value, dict):
            value = value.get("CreateTime") or value.get("LastUpdatedTime")
        if value:
            return _date_only(str(value))
    return ""


def _extract_due_date(document: dict[str, Any]) -> str:
    value = document.get("DueDate")
    if value:
        return _date_only(str(value))
    return ""


def _extract_timestamp(
    document: dict[str, Any], webhook_timestamp: str, voucher_date: str
) -> str:
    if webhook_timestamp:
        return webhook_timestamp.replace(" ", "T")
    meta = document.get("MetaData")
    if isinstance(meta, dict):
        updated = meta.get("LastUpdatedTime") or meta.get("CreateTime")
        if updated:
            return str(updated).replace(" ", "T")
    if voucher_date:
        return "%sT00:00:00Z" % voucher_date
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _date_only(value: str) -> str:
    return value.split("T")[0].split(" ")[0]
