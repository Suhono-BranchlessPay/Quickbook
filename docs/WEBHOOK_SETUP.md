# QuickBooks Online Webhook Setup

## Endpoint

```
POST https://YOUR-TUNNEL/webhook/quickbooks
GET  https://YOUR-TUNNEL/webhook/quickbooks   (verification ping)
```

## Intuit Developer Portal

1. Open https://developer.intuit.com/app/developer/dashboard
2. Select your app → **Webhooks**
3. Set webhook URL to your public tunnel or production host
4. Copy the **Verifier Token** → `QB_WEBHOOK_VERIFIER_TOKEN` in `.env`
5. Subscribe to entities: Invoice, Payment, Bill, SalesReceipt, Estimate

## Signature verification

Intuit sends header `intuit-signature`:

```
Base64(HMAC-SHA256(QB_WEBHOOK_VERIFIER_TOKEN, raw_request_body))
```

Local dev: set `QB_SKIP_SIGNATURE_VERIFY=1` to bypass.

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

Webhook does **not** include amount — collector fetches document via QuickBooks API.

## Tunnel (local dev)

```powershell
cloudflared tunnel --url http://127.0.0.1:8080
```

Use the generated HTTPS URL + `/webhook/quickbooks` in Intuit portal.
