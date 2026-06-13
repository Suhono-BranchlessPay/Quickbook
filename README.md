# BranchlessPay Audit Shield — QuickBooks Online Collector

Immutable audit trail for QuickBooks Online invoices, payments, bills, sales receipts, and estimates.

| Item | Value |
|------|-------|
| Scope | **M1 + M2** webhook/collector · **M3 + M4** verify display mapping |
| Local webhook | `POST http://127.0.0.1:8080/webhook/quickbooks` |
| **Production webhook (BP)** | **`POST https://branchlesspay.com/api/v1/webhook/quickbooks`** |
| BP anchor API | `POST https://branchlesspay.com/api/v1/anchor` |
| GitHub | https://github.com/Suhono-BranchlessPay/Quickbook |
| Branch | **`dev` only** |

---

## What this does

1. QuickBooks Online fires a webhook (`eventNotifications[]` batch).
2. Collector verifies `intuit-signature` = Base64(HMAC-SHA256(`QB_WEBHOOK_VERIFIER_TOKEN`, raw body)).
3. Fetches full document from QuickBooks API (webhook has no amount).
4. Normalizes to BranchlessPay anchor format (`vendor: quickbooks`, `enriched_metadata`).
5. POSTs to BranchlessPay → verify at `https://branchlesspay.com/verify/[anchor_id]`.
6. **M3+M4:** `display/src/qboVerifyMapping.ts` for verify page sections.

---

## Event mapping

| QB entity + operation | BP `event_type` | Document |
|-----------------------|-----------------|----------|
| Invoice Create | `qbo_invoice_created` | Invoice |
| Invoice Update | `qbo_invoice_updated` | Invoice |
| Invoice Void | `qbo_invoice_voided` | Invoice |
| Payment Create | `qbo_payment_received` | Payment |
| Bill Create | `qbo_bill_created` | Bill |
| SalesReceipt Create | `qbo_salesreceipt_created` | Sales Receipt |
| Estimate Create | `qbo_estimate_created` | Estimate |

---

## Quick start

```powershell
cd Quickbook
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit .env — BP_LICENSE_KEY, QB OAuth tokens, QB_WEBHOOK_VERIFIER_TOKEN

$env:PYTHONPATH = "src"
python -m qbo_bp_collector.app
```

Health: http://127.0.0.1:8080/health

**Dev without OAuth:** set `QB_USE_MOCK_API=1` and `QB_SKIP_SIGNATURE_VERIFY=1`.

---

## Tests

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_tests.ps1
```

Target: pytest + display tests (11+ PASS).

---

## Validate production webhook

```powershell
python scripts/check_env.py
python scripts/simulate_all_events.py production
```

Set `WEBHOOK_TARGET=production` and real `QB_WEBHOOK_VERIFIER_TOKEN` from Intuit portal.
See `docs/PRODUCTION_WEBHOOK.md`.

---

## Live E2E (requires Intuit developer credentials)

1. Register app at https://developer.intuit.com/
2. Configure webhook URL (Cloudflare tunnel or production host)
3. Set `QB_USE_MOCK_API=0`, OAuth tokens, `QB_WEBHOOK_VERIFIER_TOKEN`
4. Run `python scripts/simulate_all_events.py http://127.0.0.1:8080`

See `docs/WEBHOOK_SETUP.md` and `docs/OAUTH.md`.

---

## Milestones

| Milestone | Status | Notes |
|-----------|--------|-------|
| M1 Webhook receiver | ✅ | `POST /webhook/quickbooks`, signature verify |
| M2 Event mapping + enrichment | ✅ | 7 event types, QB API fetch |
| M3 Verify display mapping | ✅ | `qboVerifyMapping.ts` |
| M4 Status badges + currencies | ✅ | Pending/Paid/Overdue/Voided/Draft/Closed, USD/CAD/GBP/EUR |
| Live E2E | ⏳ | Blocked until QB OAuth + webhook token |
