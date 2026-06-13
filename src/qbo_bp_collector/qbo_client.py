"""QuickBooks Online REST API client with OAuth refresh and mock mode."""

import logging
import time
from typing import Any

import requests

from .config import QBO_API_BASE, QBO_TOKEN_URL

_logger = logging.getLogger(__name__)
MAX_RETRIES = 3
RETRY_BACKOFF_SEC = 1.5

MOCK_DOCUMENTS: dict[tuple[str, str], dict[str, Any]] = {
    ("invoice.created", "101"): {
        "Id": "101",
        "DocNumber": "INV-1001",
        "TotalAmt": 1000.0,
        "Balance": 1000.0,
        "DueDate": "2026-07-13",
        "TxnDate": "2026-06-13",
        "EmailStatus": "EmailSent",
        "CustomerRef": {"name": "John Smith", "value": "1"},
        "CurrencyRef": {"value": "USD"},
        "MetaData": {"LastUpdatedTime": "2026-06-13T10:00:00Z"},
    },
    ("invoice.updated", "101"): {
        "Id": "101",
        "DocNumber": "INV-1001",
        "TotalAmt": 1000.0,
        "Balance": 500.0,
        "DueDate": "2026-07-13",
        "TxnDate": "2026-06-13",
        "EmailStatus": "EmailSent",
        "CustomerRef": {"name": "John Smith", "value": "1"},
        "CurrencyRef": {"value": "USD"},
    },
    ("invoice.voided", "101"): {
        "Id": "101",
        "DocNumber": "INV-1001",
        "TotalAmt": 1000.0,
        "Balance": 0.0,
        "TxnDate": "2026-06-13",
        "CustomerRef": {"name": "John Smith", "value": "1"},
        "CurrencyRef": {"value": "USD"},
    },
    ("payment.created", "201"): {
        "Id": "201",
        "TotalAmt": 500.0,
        "TxnDate": "2026-06-13",
        "CustomerRef": {"name": "John Smith", "value": "1"},
        "CurrencyRef": {"value": "USD"},
    },
    ("bill.created", "301"): {
        "Id": "301",
        "DocNumber": "BILL-2001",
        "TotalAmt": 350.0,
        "DueDate": "2026-07-20",
        "TxnDate": "2026-06-13",
        "VendorRef": {"name": "Acme Supplies", "value": "2"},
        "CurrencyRef": {"value": "USD"},
    },
    ("salesreceipt.created", "401"): {
        "Id": "401",
        "DocNumber": "SR-5001",
        "TotalAmt": 125.0,
        "TxnDate": "2026-06-13",
        "CustomerRef": {"name": "Walk-in Customer", "value": "3"},
        "CurrencyRef": {"value": "USD"},
    },
    ("estimate.created", "501"): {
        "Id": "501",
        "DocNumber": "EST-9001",
        "TotalAmt": 2500.0,
        "TxnDate": "2026-06-13",
        "CustomerRef": {"name": "Prospect Co", "value": "4"},
        "CurrencyRef": {"value": "USD"},
    },
}

ENTITY_PATH_MAP = {
    "invoice.created": "invoice",
    "invoice.updated": "invoice",
    "invoice.voided": "invoice",
    "payment.created": "payment",
    "bill.created": "bill",
    "salesreceipt.created": "salesreceipt",
    "estimate.created": "estimate",
}


class QuickBooksClient:
    def __init__(
        self,
        access_token: str,
        realm_id: str,
        *,
        refresh_token: str = "",
        client_id: str = "",
        client_secret: str = "",
        use_mock: bool = False,
    ):
        self.access_token = access_token
        self.realm_id = realm_id
        self.refresh_token = refresh_token
        self.client_id = client_id
        self.client_secret = client_secret
        self.use_mock = use_mock

    @property
    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": "Bearer %s" % self.access_token,
            "Accept": "application/json",
        }

    def refresh_access_token(self) -> None:
        if not all([self.refresh_token, self.client_id, self.client_secret]):
            raise RuntimeError("QuickBooks OAuth refresh credentials not configured")
        response = requests.post(
            QBO_TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": self.refresh_token,
            },
            auth=(self.client_id, self.client_secret),
            headers={"Accept": "application/json"},
            timeout=15,
        )
        response.raise_for_status()
        data = response.json()
        self.access_token = data["access_token"]
        if data.get("refresh_token"):
            self.refresh_token = data["refresh_token"]
        _logger.info("QuickBooks access token refreshed")

    def fetch_document(
        self, event_type: str, realm_id: str, entity_id: str
    ) -> dict[str, Any]:
        if self.use_mock or not self.access_token:
            mock = MOCK_DOCUMENTS.get((event_type, entity_id))
            if mock:
                merged = dict(mock)
                merged["realm_id"] = realm_id
                return merged
            raise ValueError(
                "QuickBooks mock document not found: %s/%s" % (event_type, entity_id)
            )

        path_segment = ENTITY_PATH_MAP.get(event_type)
        if not path_segment:
            raise ValueError("Unsupported event type for fetch: %s" % event_type)

        url = "%s/%s/%s/%s" % (QBO_API_BASE, realm_id, path_segment, entity_id)
        last_error: Exception | None = None
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = requests.get(url, headers=self._headers, timeout=20)
                if response.status_code == 401 and attempt == 1:
                    self.refresh_access_token()
                    continue
                response.raise_for_status()
                payload = response.json()
                key = path_segment.capitalize()
                if key == "Salesreceipt":
                    key = "SalesReceipt"
                document = payload.get(key) or payload.get(key.lower()) or payload
                if not isinstance(document, dict):
                    raise ValueError("QuickBooks document not found: %s" % entity_id)
                merged = dict(document)
                merged["realm_id"] = realm_id
                return merged
            except Exception as exc:
                last_error = exc
                _logger.warning(
                    "QuickBooks API attempt %s/%s failed: %s", attempt, MAX_RETRIES, exc
                )
                if attempt < MAX_RETRIES:
                    time.sleep(RETRY_BACKOFF_SEC * attempt)

        raise RuntimeError(
            "QuickBooks API failed after %s retries: %s" % (MAX_RETRIES, last_error)
        )
