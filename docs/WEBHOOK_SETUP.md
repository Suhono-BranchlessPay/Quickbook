# QuickBooks Online Webhook Setup

## Endpoint

| Environment | URL |
|-------------|-----|
| Local dev (collector) | `http://127.0.0.1:8080/webhook/quickbooks` |
| **Production (BP)** | **`https://branchlesspay.com/api/v1/webhook/quickbooks`** |

Use **cloudflared** only for local collector testing. For live QuickBooks, point Intuit directly to the BP production URL.

---

## Configure in Intuit Developer Portal

1. Open https://developer.intuit.com/app/developer/dashboard
2. Select your app → **Webhooks**
3. Set URL to **`https://branchlesspay.com/api/v1/webhook/quickbooks`**
4. Copy the **Verifier Token** into `.env` and BP server:

```env
BP_WEBHOOK_URL=https://branchlesspay.com/api/v1/webhook/quickbooks
WEBHOOK_TARGET=production
QB_WEBHOOK_VERIFIER_TOKEN=your_intuit_verifier_token
QB_SKIP_SIGNATURE_VERIFY=0
```

5. Subscribe to entities: Invoice, Payment, Bill, SalesReceipt, Estimate

See also: `docs/PRODUCTION_WEBHOOK.md`

---

## Signature verification

Intuit sends header `intuit-signature`:

```
Base64(HMAC-SHA256(QB_WEBHOOK_VERIFIER_TOKEN, raw_request_body))
```

The token must match on **Intuit portal**, **BP server**, and **local `.env`**.

Local dev collector: set `QB_SKIP_SIGNATURE_VERIFY=1` to bypass.

---

## Validate setup

```powershell
python scripts/check_env.py
python scripts/test_bp_webhook.py
python scripts/simulate_all_events.py production
```

Expected production POST: HTTP **202** with `anchor_id` and `verify_url`.

If HTTP **401** + `invalid_signature` → verifier token mismatch.

---

## Sample payload

```json
{
  "eventNotifications": [
    {
      "realmId": "123456789",
      "dataChangeEvent": {
        "entities": [
          {
            "name": "Invoice",
            "id": "101",
            "operation": "Create",
            "lastUpdated": "2026-06-13T10:00:00Z"
          }
        ]
      }
    }
  ]
}
```

Webhook does **not** include amount — BP server or local collector fetches document via QuickBooks API.

---

## Local collector tunnel (dev only)

```powershell
cloudflared tunnel --url http://127.0.0.1:8080
```

Use tunnel URL + `/webhook/quickbooks` only when testing the **local** Flask collector.
