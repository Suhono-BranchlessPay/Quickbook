# Production Webhook — BranchlessPay Server

When Intuit is configured with:

```
https://branchlesspay.com/api/v1/webhook/quickbooks
```

webhooks go **directly to BP production** (no local Flask collector required).

## Architecture

```mermaid
flowchart LR
  Intuit[QuickBooks Online] -->|POST + intuit-signature| BP[BP /api/v1/webhook/quickbooks]
  BP -->|fetch document| QBO[QuickBooks API]
  BP -->|POST anchor| Chain[Monad blockchain]
  BP --> Verify[branchlesspay.com/verify/uuid]
```

## Local `.env` (developer machine)

```env
BP_WEBHOOK_URL=https://branchlesspay.com/api/v1/webhook/quickbooks
WEBHOOK_TARGET=production
QB_WEBHOOK_VERIFIER_TOKEN=<same as Intuit developer portal>
QB_REALM_ID=<your company realm ID>
BP_LICENSE_KEY=<your BP test/production key>
```

Run validation:

```powershell
python scripts/check_env.py
python scripts/simulate_all_events.py production
```

## BP server env (Bos / DevOps)

These must be set on the BranchlessPay backend for enrichment + anchoring:

| Variable | Purpose |
|----------|---------|
| `QB_WEBHOOK_VERIFIER_TOKEN` | HMAC verify `intuit-signature` header |
| `QB_CLIENT_ID` / `QB_CLIENT_SECRET` | OAuth app credentials |
| `QB_ACCESS_TOKEN` / `QB_REFRESH_TOKEN` | Company connection |
| `QB_REALM_ID` | QuickBooks company ID |
| Merchant `BP_LICENSE_KEY` | Anchor authorization per tenant |

## Verify mapping (M3+M4)

Merge `display/src/qboVerifyMapping.ts` into BP `VerifyPage.tsx` (same process as Zoho/Xero).

## Troubleshooting

| HTTP | Error | Fix |
|------|-------|-----|
| 401 | `invalid_signature` | Sync `QB_WEBHOOK_VERIFIER_TOKEN` across Intuit portal, BP server, local `.env` |
| 401 | `unauthorized` | GET ping — normal without Intuit challenge; use POST test |
| 502 | `quickbooks fetch failed` | Set QB OAuth tokens on BP server; check `QB_REALM_ID` |
| 202 | ok | Check `verify_url` in response |

## Intuit developer portal

1. **Webhooks** → URL = `https://branchlesspay.com/api/v1/webhook/quickbooks`
2. Copy **Verifier Token** → `QB_WEBHOOK_VERIFIER_TOKEN`
3. Subscribe: Invoice, Payment, Bill, SalesReceipt, Estimate
