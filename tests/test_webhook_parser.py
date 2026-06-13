"""QuickBooks webhook parser tests."""

import pytest

from qbo_bp_collector.webhook_parser import map_qbo_event, parse_webhook_events


def _qb_webhook_body(
    entity_name: str = "Invoice",
    operation: str = "Create",
    entity_id: str = "101",
    realm_id: str = "123456789",
):
    return {
        "eventNotifications": [
            {
                "realmId": realm_id,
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


@pytest.mark.parametrize(
    "entity,operation,expected",
    [
        ("Invoice", "Create", "invoice.created"),
        ("Invoice", "Update", "invoice.updated"),
        ("Invoice", "Void", "invoice.voided"),
        ("Payment", "Create", "payment.created"),
        ("Bill", "Create", "bill.created"),
        ("SalesReceipt", "Create", "salesreceipt.created"),
        ("Estimate", "Create", "estimate.created"),
    ],
)
def test_map_qbo_event(entity, operation, expected):
    assert map_qbo_event(entity, operation) == expected


@pytest.mark.parametrize(
    "entity,operation,entity_id",
    [
        ("Invoice", "Create", "101"),
        ("Invoice", "Update", "101"),
        ("Invoice", "Void", "101"),
        ("Payment", "Create", "201"),
        ("Bill", "Create", "301"),
        ("SalesReceipt", "Create", "401"),
        ("Estimate", "Create", "501"),
    ],
)
def test_parse_all_event_types(entity, operation, entity_id):
    events = parse_webhook_events(_qb_webhook_body(entity, operation, entity_id))
    assert len(events) == 1
    assert events[0].entity_id == entity_id
    assert events[0].realm_id == "123456789"


def test_missing_notifications_raises():
    with pytest.raises(ValueError, match="eventNotifications"):
        parse_webhook_events({})


def test_missing_realm_id_raises():
    body = {
        "eventNotifications": [
            {"dataChangeEvent": {"entities": [{"name": "Invoice", "id": "1", "operation": "Create"}]}}
        ]
    }
    with pytest.raises(ValueError, match="realmId"):
        parse_webhook_events(body)
