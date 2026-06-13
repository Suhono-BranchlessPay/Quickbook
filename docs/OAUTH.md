# QuickBooks Online OAuth Setup

## Required environment variables

```env
QB_CLIENT_ID=
QB_CLIENT_SECRET=
QB_ACCESS_TOKEN=
QB_REFRESH_TOKEN=
QB_REALM_ID=
QB_COMPANY_NAME=
QB_WEBHOOK_VERIFIER_TOKEN=
```

## OAuth flow

1. Create app at https://developer.intuit.com/
2. Add redirect URI (e.g. `https://developer.intuit.com/v2/OAuth2Playground/RedirectUrl`)
3. Connect to sandbox or production company
4. Copy access token, refresh token, and realm ID (company ID)

## Token refresh

Collector auto-refreshes on HTTP 401 from QuickBooks API using:

```
POST https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer
grant_type=refresh_token
```

## Mock mode (no OAuth)

For pipeline tests without live QuickBooks:

```env
QB_USE_MOCK_API=1
QB_SKIP_SIGNATURE_VERIFY=1
```

Mock documents are keyed by `(event_type, entity_id)` — see `qbo_client.py` MOCK_DOCUMENTS.

## API base

```
https://quickbooks.api.intuit.com/v3/company/{realmId}/{entity}/{id}
```

Entities: `invoice`, `payment`, `bill`, `salesreceipt`, `estimate`
