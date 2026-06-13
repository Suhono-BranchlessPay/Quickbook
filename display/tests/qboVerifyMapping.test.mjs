import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import test from "node:test";

import {
  formatAmountForDisplay,
  formatCurrency,
  getStatusBadge,
  isQboAnchor,
  mapBusinessSection,
  mapTransactionSection,
  mapQboVerifyPage,
  shouldShowDueDate,
} from "../src/qboVerifyMapping.ts";

const __dirname = dirname(fileURLToPath(import.meta.url));
const fixturesDir = join(__dirname, "..", "fixtures");

const sampleInvoice = JSON.parse(
  readFileSync(join(fixturesDir, "sample-invoice.json"), "utf8"),
);

test("isQboAnchor detects QuickBooks records", () => {
  assert.equal(isQboAnchor(sampleInvoice), true);
  assert.equal(isQboAnchor({ event_type: "zoho_invoice_created" }), false);
});

test("business section maps M3 fields", () => {
  const rows = mapBusinessSection(sampleInvoice);
  assert.equal(rows[0].label, "Business");
  assert.equal(rows[0].value, "Test Company LLC");
  assert.equal(rows[2].value, "QuickBooks Online");
});

test("status badges for QuickBooks statuses", () => {
  assert.deepEqual(getStatusBadge("Pending"), { label: "Pending", variant: "sent" });
  assert.deepEqual(getStatusBadge("Paid"), { label: "Paid", variant: "paid" });
  assert.deepEqual(getStatusBadge("Overdue"), {
    label: "Overdue",
    variant: "overdue",
  });
  assert.deepEqual(getStatusBadge("Voided"), {
    label: "Voided",
    variant: "unknown",
  });
  assert.deepEqual(getStatusBadge("Draft"), { label: "Draft", variant: "draft" });
});

test("mapQboVerifyPage builds full verify output", () => {
  const page = mapQboVerifyPage(sampleInvoice);
  assert.equal(
    page.transactionRows.find((r) => r.label === "Amount")?.value,
    "$1000.00",
  );
  assert.match(page.instructions, /QuickBooks Online/);
});

test("payment hides due date", () => {
  const payment = {
    ...sampleInvoice,
    event_type: "qbo_payment_received",
    metadata: { ...sampleInvoice.metadata, due_date: null, status: "Paid" },
  };
  assert.equal(shouldShowDueDate(payment), false);
});

test("formatCurrency multi-region", () => {
  assert.equal(formatCurrency(1000, "USD"), "$1000.00");
  assert.equal(formatCurrency(999, "CAD"), "CA$999.00");
  assert.equal(formatCurrency(250, "GBP"), "£250.00");
  assert.equal(formatCurrency(100, "EUR"), "€100.00");
});

test("bill event shows vendor label", () => {
  const bill = {
    ...sampleInvoice,
    event_type: "qbo_bill_created",
    reference_id: "BILL-2001",
    metadata: {
      ...sampleInvoice.metadata,
      bill_number: "BILL-2001",
      contact_name: "Acme Supplies",
      document_type: "Bill",
    },
  };
  const rows = mapTransactionSection(bill);
  assert.equal(rows.find((r) => r.label === "Vendor")?.value, "Acme Supplies");
});

test("estimate reference mapping", () => {
  const estimate = {
    ...sampleInvoice,
    event_type: "qbo_estimate_created",
    reference_id: "EST-9001",
    metadata: {
      ...sampleInvoice.metadata,
      estimate_number: "EST-9001",
      document_type: "Estimate",
    },
  };
  const page = mapQboVerifyPage(estimate);
  assert.equal(
    page.transactionRows.find((r) => r.label === "Reference")?.value,
    "EST-9001",
  );
});

test("invoice voided event label", () => {
  const voided = { ...sampleInvoice, event_type: "qbo_invoice_voided" };
  const page = mapQboVerifyPage(voided);
  assert.equal(
    page.transactionRows.find((r) => r.label === "Document Type")?.value,
    "QuickBooks Invoice (Voided)",
  );
});

test("amount displays from anchor payload", () => {
  assert.equal(formatAmountForDisplay(sampleInvoice), "$1000.00");
});

test("sales receipt reference mapping", () => {
  const receipt = {
    ...sampleInvoice,
    event_type: "qbo_salesreceipt_created",
    reference_id: "SR-5001",
    metadata: {
      ...sampleInvoice.metadata,
      receipt_number: "SR-5001",
      document_type: "Sales Receipt",
    },
  };
  const page = mapQboVerifyPage(receipt);
  assert.equal(
    page.transactionRows.find((r) => r.label === "Reference")?.value,
    "SR-5001",
  );
});
