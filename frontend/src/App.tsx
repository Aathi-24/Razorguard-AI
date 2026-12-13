import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  Bot,
  ExternalLink,
  FileCheck2,
  Plus,
  RefreshCw,
  Shield,
} from "lucide-react";
import { api } from "./api/client";
import { AnalyzeModal } from "./components/AnalyzeModal";
import { AnalyticsView } from "./components/AnalyticsView";
import { AuditTrailView } from "./components/AuditTrailView";
import { InvestigationModal } from "./components/InvestigationModal";
import { OverviewCards } from "./components/OverviewCards";
import { TransactionsTable } from "./components/TransactionsTable";
import type {
  AuditTrailEntry,
  DashboardAnalytics,
  DashboardSummary,
  InvestigationRecord,
  TransactionRecord,
} from "./types/risk";

type TabId = "monitoring" | "agent" | "analytics" | "audit";

export default function App() {
  const [activeTab, setActiveTab] = useState<TabId>("monitoring");
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [analytics, setAnalytics] = useState<DashboardAnalytics | null>(null);
  const [transactions, setTransactions] = useState<TransactionRecord[]>([]);
  const [investigations, setInvestigations] = useState<InvestigationRecord[]>([]);
  const [auditEntries, setAuditEntries] = useState<AuditTrailEntry[]>([]);

  const [selectedTx, setSelectedTx] = useState<TransactionRecord | null>(null);
  const [selectedInvestigation, setSelectedInvestigation] =
    useState<InvestigationRecord | null>(null);
  const [selectedAudit, setSelectedAudit] = useState<AuditTrailEntry | null>(null);

  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);

  const [filters, setFilters] = useState({
    risk_level: "",
    decision: "",
    customer_id: "",
    date_from: "",
    date_to: "",
  });

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sumData, analyticsData, txData, invData, auditData] =
        await Promise.all([
          api.getSummary(),
          api.getAnalytics(),
          api.getTransactions({
            risk_level: filters.risk_level || undefined,
            decision: filters.decision || undefined,
            customer_id: filters.customer_id || undefined,
            date_from: filters.date_from || undefined,
            date_to: filters.date_to || undefined,
          }),
          api.getInvestigations(),
          api.getAuditTrail(),
        ]);

      setSummary(sumData);
      setAnalytics(analyticsData);
      setTransactions(txData);
      setInvestigations(invData);
      setAuditEntries(auditData);

      setSelectedTx((prev) => {
        if (prev && txData.some((t) => t.transaction_id === prev.transaction_id)) {
          return txData.find((t) => t.transaction_id === prev.transaction_id) || null;
        }
        return null;
      });
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to connect to RazorGuard AI backend."
      );
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  useEffect(() => {
    function handleFocus() {
      loadDashboard();
    }
    window.addEventListener("focus", handleFocus);
    const interval = window.setInterval(() => {
      if (document.visibilityState === "visible") {
        loadDashboard();
      }
    }, 10000);
    return () => {
      window.removeEventListener("focus", handleFocus);
      window.clearInterval(interval);
    };
  }, [loadDashboard]);

  const loadTransactionDetail = useCallback(async (tx: TransactionRecord | null) => {
    if (!tx) {
      setSelectedInvestigation(null);
      setSelectedAudit(null);
      return;
    }

    setDetailLoading(true);
    try {
      const [invRes, auditRes] = await Promise.allSettled([
        api.getInvestigationByTx(tx.transaction_id),
        api.getAuditByTx(tx.transaction_id),
      ]);
      setSelectedInvestigation(
        invRes.status === "fulfilled" ? invRes.value : null
      );
      setSelectedAudit(
        auditRes.status === "fulfilled" ? auditRes.value : null
      );
    } finally {
      setDetailLoading(false);
    }
  }, []);

  useEffect(() => {
    loadTransactionDetail(selectedTx);
  }, [selectedTx, loadTransactionDetail]);

  function handleInspectById(txId: string) {
    const match = transactions.find((t) => t.transaction_id === txId);
    if (match) {
      setSelectedTx(match);
      setActiveTab("monitoring");
    }
  }

  const tabs: Array<{ id: TabId; label: string; icon: typeof Activity }> = [
    { id: "monitoring", label: "Monitoring & Investigation", icon: Activity },
    { id: "agent", label: "AI Agent Activity", icon: Bot },
    { id: "analytics", label: "Analytics", icon: BarChart3 },
    { id: "audit", label: "Audit Trail", icon: FileCheck2 },
  ];

  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100">
      {/* Top Bar */}
      <header className="sticky top-0 z-30 border-b border-[#1E2942] bg-[#070B14]/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-[1600px] flex-wrap items-center justify-between gap-4 px-5 py-3.5">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-sky-500/30 bg-sky-500/10 text-sky-400">
              <Shield className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-base font-bold tracking-tight text-white">
                  RazorGuard AI
                </h1>
                <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-emerald-300">
                  Risk Manager
                </span>
              </div>
              <p className="text-xs text-slate-400">
                "RazorGuard AI doesn't just predict fraud. It investigates risk."
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <a
              href={`${api.baseUrl}/checkout`}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#1E2942] bg-[#0D1322] px-3 py-2 text-xs font-medium text-slate-200 hover:border-sky-500/50 hover:text-white"
            >
              Razorpay Test Checkout
              <ExternalLink className="h-3.5 w-3.5 text-slate-400" />
            </a>

            <button
              onClick={() => setModalOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-sky-500 px-3 py-2 text-xs font-semibold text-slate-950 hover:bg-sky-400"
            >
              <Plus className="h-3.5 w-3.5" />
              Analyze Transaction
            </button>

            <button
              onClick={loadDashboard}
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#1E2942] bg-[#0D1322] px-3 py-2 text-xs font-medium text-slate-300 hover:bg-[#121A2E]"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-[1600px] space-y-6 px-5 py-6">
        {error && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-200">
            <strong>Backend Connection Notice:</strong> {error}. Make sure
            FastAPI is running on <code className="underline">{api.baseUrl}</code>.
          </div>
        )}

        <OverviewCards summary={summary} loading={loading} />

        {/* Navigation Tabs */}
        <div className="flex flex-wrap gap-2 border-b border-[#1E2942] pb-3">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium transition-colors ${
                  active
                    ? "bg-sky-500/15 text-sky-300 border border-sky-500/30"
                    : "border border-transparent text-slate-400 hover:bg-[#0D1322] hover:text-slate-200"
                }`}
              >
                <Icon className="h-4 w-4" />
                {tab.label}
              </button>
            );
          })}
        </div>

        {/* Tab Views */}
        {activeTab === "monitoring" && (
          <div className="w-full">
            <TransactionsTable
              transactions={transactions}
              selectedTxId={selectedTx?.transaction_id ?? null}
              onSelectTransaction={setSelectedTx}
              filters={filters}
              onFiltersChange={setFilters}
              onResetFilters={() =>
                setFilters({
                  risk_level: "",
                  decision: "",
                  customer_id: "",
                  date_from: "",
                  date_to: "",
                })
              }
            />
          </div>
        )}

        {activeTab === "agent" && (
          <div className="space-y-4">
            <div className="rounded-xl border border-[#1E2942] bg-[#0D1322] p-5">
              <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
                AI Risk Agent Tool Activity Feed
              </h2>
              <p className="mt-1 text-xs text-slate-400">
                Live record of Gemini Interactions API function calls, arguments,
                and verified evidence returned by backend investigation tools.
              </p>

              <div className="mt-4 space-y-4">
                {investigations.length === 0 ? (
                  <p className="text-xs text-slate-500">
                    No investigations recorded yet.
                  </p>
                ) : (
                  investigations.map((inv) => (
                    <div
                      key={inv.id}
                      className="rounded-xl border border-[#1E2942] bg-[#121A2E]/60 p-4"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <button
                          onClick={() => handleInspectById(inv.transaction_id)}
                          className="font-mono text-xs font-bold text-sky-300 hover:underline"
                        >
                          {inv.transaction_id}
                        </button>
                        <div className="flex items-center gap-2 text-xs">
                          <span className="text-slate-400">
                            Score: <strong className="text-white">{inv.risk_score}</strong>
                          </span>
                          <span className="rounded bg-[#0D1322] px-2 py-0.5 font-semibold text-slate-200">
                            {inv.final_decision || inv.recommendation}
                          </span>
                        </div>
                      </div>

                      <p className="mt-2 text-xs text-slate-300">{inv.summary}</p>

                      {inv.agent_response && (
                        <div className="mt-2 rounded-lg border border-indigo-500/20 bg-[#0A1120] p-3 text-xs text-slate-300">
                          <span className="font-semibold text-indigo-300">
                            Agent Explanation:{" "}
                          </span>
                          {inv.agent_response}
                        </div>
                      )}

                      {inv.tool_calls && inv.tool_calls.length > 0 ? (
                        <div className="mt-3 grid grid-cols-1 gap-2 md:grid-cols-2">
                          {inv.tool_calls.map((tc, i) => (
                            <div
                              key={`${inv.id}-${tc.tool}-${i}`}
                              className="rounded-lg border border-[#1E2942] bg-[#0B101D] p-2.5 font-mono text-[11px]"
                            >
                              <div className="font-semibold text-indigo-300">
                                {i + 1}. {tc.tool}({JSON.stringify(tc.arguments)})
                              </div>
                              {tc.result && (
                                <div className="mt-1 truncate text-slate-400" title={JSON.stringify(tc.result)}>
                                  → {JSON.stringify(tc.result)}
                                </div>
                              )}
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="mt-2 text-[11px] text-slate-500">
                          Legacy or deterministic fallback record (no tool calls logged).
                        </p>
                      )}
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        )}

        {activeTab === "analytics" && <AnalyticsView analytics={analytics} />}

        {activeTab === "audit" && (
          <AuditTrailView
            entries={auditEntries}
            onInspectTransaction={handleInspectById}
          />
        )}
      </main>

      <InvestigationModal
        transaction={selectedTx}
        investigation={selectedInvestigation}
        audit={selectedAudit}
        loading={detailLoading}
        onClose={() => setSelectedTx(null)}
      />

      <AnalyzeModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onSuccess={async () => {
          await loadDashboard();
        }}
      />
    </div>
  );
}
