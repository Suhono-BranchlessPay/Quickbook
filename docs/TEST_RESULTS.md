# Test Results — QuickBooks Online Collector

Last run: 2026-06-13

## Unit tests

| Suite | Result |
|-------|--------|
| pytest | **38/38 PASS** |
| display (M3+M4) | **11/11 PASS** |

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_tests.ps1
```

## Live E2E (mock QB API + real BP)

All 7 event types → HTTP 202 → `bp_status: anchored`

| Event | Verify URL |
|-------|------------|
| Invoice Create | https://branchlesspay.com/verify/884e2522-5680-4ba0-9696-d49ba62bbc19 |
| Invoice Update | https://branchlesspay.com/verify/8205ddf0-2aa9-441e-81e6-941f7e1ce147 |
| Invoice Void | https://branchlesspay.com/verify/9ac8944a-e499-4b44-8e34-709cf169178b |
| Payment | https://branchlesspay.com/verify/fee7e5bb-4159-48db-83ca-c1ed12948776 |
| Bill | https://branchlesspay.com/verify/9d30e664-0e7c-4032-845d-02061bdf5e92 |
| Sales Receipt | https://branchlesspay.com/verify/a5386741-533d-4da8-9291-6fdd898decbf |
| Estimate | https://branchlesspay.com/verify/6a1bd636-ddf1-4857-b91d-b20b7ef464b3 |

Full JSON: `docs/LIVE_VERIFY_URLS.json`

**Note:** Live QuickBooks OAuth E2E pending Intuit developer credentials (`QB_USE_MOCK_API=0`).
