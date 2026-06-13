"""Parse QuickBooks Online webhook JSON (eventNotifications batch)."""

from dataclasses import dataclass
from typing import Any


ANCHOR_OPERATIONS = frozenset({"Create", "Update", "Void"})

ENTITY_EVENT_MAP = {
    ("Invoice", "Create"): "invoice.created",
    ("Invoice", "Update"): "invoice.updated",
    ("Invoice", "Void"): "invoice.voided",
    ("Payment", "Create"): "payment.created",
    ("Bill", "Create"): "bill.created",
    ("SalesReceipt", "Create"): "salesreceipt.created",
    ("Estimate", "Create"): "estimate.created",
}


@dataclass(frozen=True)
class WebhookEvent:
    event_type: str
    entity_name: str
    entity_id: str
    operation: str
    realm_id: str
    last_updated: str
    raw: dict[str, Any]


def map_qbo_event(entity_name: str, operation: str) -> str | None:
    key = (entity_name.strip(), operation.strip())
    return ENTITY_EVENT_MAP.get(key)


def parse_webhook_events(body: dict[str, Any]) -> list[WebhookEvent]:
    notifications = body.get("eventNotifications")
    if not isinstance(notifications, list):
        raise ValueError("Missing QuickBooks eventNotifications array")

    parsed: list[WebhookEvent] = []
    for notification in notifications:
        if not isinstance(notification, dict):
            continue
        realm_id = str(notification.get("realmId") or "").strip()
        if not realm_id:
            raise ValueError("Missing realmId in QuickBooks notification")

        change = notification.get("dataChangeEvent") or {}
        entities = change.get("entities")
        if not isinstance(entities, list):
            continue

        for entity in entities:
            if not isinstance(entity, dict):
                continue
            name = str(entity.get("name") or "").strip()
            operation = str(entity.get("operation") or "").strip()
            entity_id = str(entity.get("id") or "").strip()
            if not name or not operation or not entity_id:
                continue
            if operation not in ANCHOR_OPERATIONS:
                continue

            mapped = map_qbo_event(name, operation)
            if not mapped:
                continue

            parsed.append(
                WebhookEvent(
                    event_type=mapped,
                    entity_name=name,
                    entity_id=entity_id,
                    operation=operation,
                    realm_id=realm_id,
                    last_updated=str(entity.get("lastUpdated") or "").strip(),
                    raw=entity,
                )
            )

    if not parsed:
        raise ValueError("No anchorable QuickBooks entities in payload")
    return parsed
