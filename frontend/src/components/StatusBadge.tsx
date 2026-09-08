import type { TriageStatus } from "../types";

const STATUS_STYLE: Record<TriageStatus, string> = {
  "Hold — Duplicate Suspected": "badge-purple",
  "Escalate — No PO": "badge-red",
  "Escalate — Incomplete PO Data": "badge-red",
  "Escalate — Currency Mismatch": "badge-red",
  "Query — Price Mismatch": "badge-amber",
  "Query — Qty Mismatch": "badge-amber",
  "Ready for Review": "badge-green",
};

export function StatusBadge({ status }: { status: TriageStatus }) {
  return <span className={`badge ${STATUS_STYLE[status]}`}>{status}</span>;
}

const DECISION_STYLE: Record<string, string> = {
  Pending: "badge-gray",
  Approved: "badge-green",
  Rejected: "badge-red",
  "Sent Back for Query": "badge-amber",
};

export function DecisionBadge({ decision }: { decision: string }) {
  return <span className={`badge ${DECISION_STYLE[decision] ?? "badge-gray"}`}>{decision}</span>;
}
