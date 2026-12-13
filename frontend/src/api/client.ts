import type {
  AnalyzeTransactionPayload,
  AuditTrailEntry,
  DashboardAnalytics,
  DashboardSummary,
  InvestigationRecord,
  TransactionRecord,
} from "../types/risk";

const API_BASE =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") ||
  "http://localhost:8000";

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    ...init,
  });

  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      // ignore non-JSON body
    }
    throw new Error(detail);
  }

  return res.json() as Promise<T>;
}

export const api = {
  baseUrl: API_BASE,
  getSummary: () => fetchJson<DashboardSummary>("/dashboard/summary"),
  getAnalytics: () => fetchJson<DashboardAnalytics>("/dashboard/analytics"),
  getTransactions: (params?: {
    risk_level?: string;
    recommendation?: string;
    decision?: string;
    customer_id?: string;
    date_from?: string;
    date_to?: string;
  }) => {
    const query = new URLSearchParams();
    if (params?.risk_level) query.set("risk_level", params.risk_level);
    if (params?.recommendation) query.set("recommendation", params.recommendation);
    if (params?.decision) query.set("decision", params.decision);
    if (params?.customer_id) query.set("customer_id", params.customer_id);
    if (params?.date_from) query.set("date_from", params.date_from);
    if (params?.date_to) query.set("date_to", params.date_to);
    const qs = query.toString();
    return fetchJson<TransactionRecord[]>(`/transactions${qs ? `?${qs}` : ""}`);
  },
  getInvestigations: () => fetchJson<InvestigationRecord[]>("/investigations"),
  getInvestigationByTx: (txId: string) =>
    fetchJson<InvestigationRecord>(`/transactions/${encodeURIComponent(txId)}/investigation`),
  getAuditTrail: () => fetchJson<AuditTrailEntry[]>("/audit-trail"),
  getAuditByTx: (txId: string) =>
    fetchJson<AuditTrailEntry>(`/transactions/${encodeURIComponent(txId)}/audit`),
  analyzeTransaction: (payload: AnalyzeTransactionPayload) =>
    fetchJson<Record<string, unknown>>("/transactions/analyze", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
