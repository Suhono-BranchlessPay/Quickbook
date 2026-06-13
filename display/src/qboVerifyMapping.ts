/**
 * QuickBooks Online verify-page field mapping for BranchlessPay VerifyPage.tsx.
 */

export type QboStatus =
  | "Pending"
  | "Paid"
  | "Overdue"
  | "Voided"
  | "Draft"
  | "Closed"
  | string;

export type StatusBadgeVariant =
  | "unpaid"
  | "paid"
  | "overdue"
  | "draft"
  | "partial"
  | "saved"
  | "sent"
  | "unknown";

export interface QboAnchorMetadata {
  erp?: string;
  erp_system?: string;
  company_name?: string | null;
  business_name?: string | null;
  business_address?: string | null;
  realm_id?: string | null;
  document_type?: string | null;
  contact_name?: string | null;
  invoice_number?: string | null;
  bill_number?: string | null;
  estimate_number?: string | null;
  receipt_number?: string | null;
  status?: QboStatus | null;
  due_date?: string | null;
  voucher_date?: string | null;
  create_date?: string | null;
  currency_code?: string | null;
  amount_enriched?: boolean | null;
}

export interface QboAnchorRecord {
  event_type?: string;
  reference_id?: string;
  amount?: number;
  currency?: string;
  voucher_date?: string;
  timestamp?: string;
  realm_id?: string;
  business_name?: string;
  business_address?: string;
  erp_system?: string;
  metadata?: QboAnchorMetadata;
}

export interface VerifyRow {
  label: string;
  value: string;
  hidden?: boolean;
}

export interface StatusBadge {
  label: string;
  variant: StatusBadgeVariant;
}

export interface PdfEvidenceFields {
  documentNumber: string;
  clientName: string;
  dueDate: string | null;
  documentType: string;
  amountFormatted: string;
  currency: string;
}

export interface QboVerifyPageData {
  businessRows: VerifyRow[];
  transactionRows: VerifyRow[];
  statusBadge: StatusBadge;
  instructions: string;
  pdfFields: PdfEvidenceFields;
}

export const ERP_DISPLAY_LABEL = "QuickBooks Online";

export const EVENT_TYPE_LABELS: Record<string, string> = {
  qbo_invoice_created: "QuickBooks Invoice",
  qbo_invoice_updated: "QuickBooks Invoice (Updated)",
  qbo_invoice_voided: "QuickBooks Invoice (Voided)",
  qbo_payment_received: "QuickBooks Payment",
  qbo_bill_created: "QuickBooks Bill",
  qbo_salesreceipt_created: "QuickBooks Sales Receipt",
  qbo_estimate_created: "QuickBooks Estimate",
};

export const STATUS_LABELS: Record<string, string> = {
  Pending: "Pending",
  Paid: "Paid",
  Overdue: "Overdue",
  Voided: "Voided",
  Draft: "Draft",
  Closed: "Closed",
  EmailSent: "Sent",
};

export const STATUS_BADGE_VARIANTS: Record<string, StatusBadgeVariant> = {
  Pending: "sent",
  Paid: "paid",
  Overdue: "overdue",
  Voided: "unknown",
  Draft: "draft",
  Closed: "unknown",
  EmailSent: "sent",
};

const INVOICE_EVENT_TYPES = new Set([
  "qbo_invoice_created",
  "qbo_invoice_updated",
  "qbo_invoice_voided",
]);

const BILL_EVENT_TYPES = new Set(["qbo_bill_created"]);

const SUPPORTED_CURRENCIES = new Set(["USD", "CAD", "GBP", "EUR"]);

export function isQboAnchor(anchor: QboAnchorRecord): boolean {
  const erp = anchor.metadata?.erp?.toLowerCase();
  const vendor = (anchor.metadata as { vendor?: string } | undefined)?.vendor?.toLowerCase();
  const eventType = anchor.event_type ?? "";
  return (
    erp === "quickbooks" ||
    vendor === "quickbooks" ||
    eventType.startsWith("qbo_")
  );
}

export function displayOrDash(value: string | null | undefined): string {
  if (value === null || value === undefined) {
    return "-";
  }
  const trimmed = String(value).trim();
  return trimmed === "" ? "-" : trimmed;
}

export function formatCurrency(amount: number, currency = "USD"): string {
  const code = (currency || "USD").toUpperCase();
  const safeAmount = Number.isFinite(amount) ? amount : 0;
  const fixed = safeAmount.toFixed(2);
  switch (code) {
    case "USD":
      return `$${fixed}`;
    case "CAD":
      return `CA$${fixed}`;
    case "GBP":
      return `£${fixed}`;
    case "EUR":
      return `€${fixed}`;
    default:
      return `${code} ${fixed}`;
  }
}

export function formatAmountForDisplay(anchor: QboAnchorRecord): string {
  const amount = anchor.amount ?? 0;
  const currency =
    anchor.currency ?? anchor.metadata?.currency_code ?? "USD";
  return formatCurrency(amount, currency);
}

export function formatDisplayDate(value: string | null | undefined): string {
  if (!value) return "-";
  const dateOnly = value.split("T")[0].split(" ")[0];
  const parsed = new Date(`${dateOnly}T00:00:00Z`);
  if (Number.isNaN(parsed.getTime())) return value;
  return new Intl.DateTimeFormat("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  }).format(parsed);
}

export function getEventTypeLabel(eventType: string | undefined): string {
  if (!eventType) return ERP_DISPLAY_LABEL;
  return EVENT_TYPE_LABELS[eventType] ?? eventType;
}

export function isInvoiceEvent(anchor: QboAnchorRecord): boolean {
  return INVOICE_EVENT_TYPES.has(anchor.event_type ?? "");
}

export function isBillEvent(anchor: QboAnchorRecord): boolean {
  return BILL_EVENT_TYPES.has(anchor.event_type ?? "");
}

export function getStatusBadge(status: QboStatus | null | undefined): StatusBadge {
  const normalized = String(status ?? "Pending");
  const label = STATUS_LABELS[normalized] ?? displayOrDash(status ?? undefined);
  const variant = STATUS_BADGE_VARIANTS[normalized] ?? "unknown";
  return { label, variant };
}

export function getBusinessName(anchor: QboAnchorRecord): string {
  const metadata = anchor.metadata ?? {};
  return displayOrDash(
    metadata.business_name ?? metadata.company_name ?? anchor.business_name,
  );
}

export function getBusinessAddress(anchor: QboAnchorRecord): string {
  const metadata = anchor.metadata ?? {};
  return displayOrDash(metadata.business_address ?? anchor.business_address);
}

export function getReferenceId(anchor: QboAnchorRecord): string {
  const metadata = anchor.metadata ?? {};
  const eventType = anchor.event_type ?? "";
  if (eventType === "qbo_bill_created" && metadata.bill_number) {
    return displayOrDash(metadata.bill_number);
  }
  if (eventType === "qbo_estimate_created" && metadata.estimate_number) {
    return displayOrDash(metadata.estimate_number);
  }
  if (eventType === "qbo_salesreceipt_created" && metadata.receipt_number) {
    return displayOrDash(metadata.receipt_number);
  }
  if (metadata.invoice_number) {
    return displayOrDash(metadata.invoice_number);
  }
  return displayOrDash(anchor.reference_id);
}

export function getTransactionDate(anchor: QboAnchorRecord): string {
  const metadata = anchor.metadata ?? {};
  const raw =
    anchor.voucher_date ?? metadata.voucher_date ?? metadata.create_date ?? anchor.timestamp;
  return formatDisplayDate(raw);
}

export function shouldShowDueDate(anchor: QboAnchorRecord): boolean {
  if (!isInvoiceEvent(anchor) && !isBillEvent(anchor)) return false;
  const dueDate = anchor.metadata?.due_date;
  return Boolean(dueDate && String(dueDate).trim() !== "");
}

export function shouldShowStatus(anchor: QboAnchorRecord): boolean {
  const status = anchor.metadata?.status;
  return Boolean(status && String(status).trim() !== "");
}

export function getPartyLabel(anchor: QboAnchorRecord): string {
  if (isBillEvent(anchor)) return "Vendor";
  return "Contact";
}

export function getPartyValue(anchor: QboAnchorRecord): string {
  return displayOrDash(anchor.metadata?.contact_name);
}

export function mapBusinessSection(anchor: QboAnchorRecord): VerifyRow[] {
  return [
    { label: "Business", value: getBusinessName(anchor) },
    { label: "Address", value: getBusinessAddress(anchor) },
    { label: "ERP System", value: ERP_DISPLAY_LABEL },
  ];
}

export function mapTransactionSection(anchor: QboAnchorRecord): VerifyRow[] {
  const metadata = anchor.metadata ?? {};
  const rows: VerifyRow[] = [
    { label: "Reference", value: getReferenceId(anchor) },
    {
      label: "Document Type",
      value: displayOrDash(
        getEventTypeLabel(anchor.event_type) ?? metadata.document_type,
      ),
    },
    { label: getPartyLabel(anchor), value: getPartyValue(anchor) },
    { label: "Date", value: getTransactionDate(anchor) },
  ];
  if (shouldShowDueDate(anchor)) {
    rows.push({
      label: "Due Date",
      value: formatDisplayDate(metadata.due_date),
    });
  }
  rows.push({ label: "Amount", value: formatAmountForDisplay(anchor) });
  if (shouldShowStatus(anchor)) {
    rows.push({
      label: "Status",
      value: getStatusBadge(metadata.status).label,
    });
  }
  return rows;
}

export function buildVerificationInstructions(anchor: QboAnchorRecord): string {
  const metadata = anchor.metadata ?? {};
  const eventLabel = getEventTypeLabel(anchor.event_type);
  const timestamp = formatDisplayDate(anchor.timestamp);
  const realmId = displayOrDash(metadata.realm_id ?? anchor.realm_id);
  return (
    `This ${eventLabel} (${metadata.document_type ?? "document"}) from QuickBooks Online was anchored to the Monad blockchain on ${timestamp}. ` +
    `Original record in QuickBooks company ${realmId}. Verify the content hash and transaction hash below.`
  );
}

export function buildPdfEvidenceFields(anchor: QboAnchorRecord): PdfEvidenceFields {
  const metadata = anchor.metadata ?? {};
  const currency = (
    anchor.currency ?? metadata.currency_code ?? "USD"
  ).toUpperCase();
  const safeCurrency = SUPPORTED_CURRENCIES.has(currency) ? currency : "USD";
  return {
    documentNumber: getReferenceId(anchor),
    clientName: getPartyValue(anchor),
    dueDate: shouldShowDueDate(anchor)
      ? formatDisplayDate(metadata.due_date)
      : null,
    documentType: displayOrDash(
      metadata.document_type ?? getEventTypeLabel(anchor.event_type),
    ),
    amountFormatted: formatAmountForDisplay(anchor),
    currency: safeCurrency,
  };
}

export function mapQboVerifyPage(anchor: QboAnchorRecord): QboVerifyPageData {
  return {
    businessRows: mapBusinessSection(anchor),
    transactionRows: mapTransactionSection(anchor),
    statusBadge: getStatusBadge(anchor.metadata?.status),
    instructions: buildVerificationInstructions(anchor),
    pdfFields: buildPdfEvidenceFields(anchor),
  };
}
