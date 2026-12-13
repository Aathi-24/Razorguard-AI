import { Filter, Search, X } from "lucide-react";
import type { TransactionRecord } from "../types/risk";

interface Props {
  transactions: TransactionRecord[];
  selectedTxId: string | null;
  onSelectTransaction: (tx: TransactionRecord) => void;
  filters: {
    risk_level: string;
    decision: string;
    customer_id: string;
    date_from: string;
    date_to: string;
  };
  onFiltersChange: (next: Props["filters"]) => void;
  onResetFilters: () => void;
}

const riskBadge: Record<string, string> = {
  LOW: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  MEDIUM: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  HIGH: "bg-rose-500/15 text-rose-300 border-rose-500/30",
};

const decisionBadge: Record<string, string> = {
  ALLOW: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  REVIEW: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  BLOCK: "bg-rose-500/15 text-rose-300 border-rose-500/30",
};

export function TransactionsTable({
  transactions,
  selectedTxId,
  onSelectTransaction,
  filters,
  onFiltersChange,
  onResetFilters,
}: Props) {
  const hasFilters =
    filters.risk_level ||
    filters.decision ||
    filters.customer_id ||
    filters.date_from ||
    filters.date_to;

  return (
    <div className="rounded-xl border border-[#1E2942] bg-[#0D1322] shadow-lg shadow-black/20">
      <div className="border-b border-[#1E2942] p-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex shrink-0 items-center gap-2 whitespace-nowrap">
            <Filter className="h-4 w-4 text-sky-400" />
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
              Transaction Monitoring
            </h2>
            <span className="rounded-full bg-[#121A2E] px-2.5 py-0.5 text-xs text-slate-400">
              {transactions.length} records
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-400" />
              <input
                type="text"
                placeholder="Filter customer..."
                value={filters.customer_id}
                onChange={(e) =>
                  onFiltersChange({ ...filters, customer_id: e.target.value })
                }
                className="w-44 rounded-lg border border-[#1E2942] bg-[#121A2E] py-1.5 pl-8 pr-3 text-xs text-slate-100 placeholder-slate-500 focus:border-sky-500 focus:outline-none"
              />
            </div>

            <select
              value={filters.risk_level}
              onChange={(e) =>
                onFiltersChange({ ...filters, risk_level: e.target.value })
              }
              className="rounded-lg border border-[#1E2942] bg-[#121A2E] px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
            >
              <option value="">All Risk Levels</option>
              <option value="LOW">LOW</option>
              <option value="MEDIUM">MEDIUM</option>
              <option value="HIGH">HIGH</option>
            </select>

            <select
              value={filters.decision}
              onChange={(e) =>
                onFiltersChange({ ...filters, decision: e.target.value })
              }
              className="rounded-lg border border-[#1E2942] bg-[#121A2E] px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
            >
              <option value="">All Decisions</option>
              <option value="ALLOW">ALLOW</option>
              <option value="REVIEW">REVIEW</option>
              <option value="BLOCK">BLOCK</option>
            </select>

            <input
              type="date"
              value={filters.date_from}
              onChange={(e) =>
                onFiltersChange({ ...filters, date_from: e.target.value })
              }
              title="From date"
              className="rounded-lg border border-[#1E2942] bg-[#121A2E] px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
            />

            <input
              type="date"
              value={filters.date_to}
              onChange={(e) =>
                onFiltersChange({ ...filters, date_to: e.target.value })
              }
              title="To date"
              className="rounded-lg border border-[#1E2942] bg-[#121A2E] px-2.5 py-1.5 text-xs text-slate-200 focus:border-sky-500 focus:outline-none"
            />

            {hasFilters && (
              <button
                onClick={onResetFilters}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs text-slate-300 hover:bg-slate-700"
              >
                <X className="h-3 w-3" />
                Reset
              </button>
            )}
          </div>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[#1E2942] bg-[#0B101D] text-[11px] uppercase tracking-wider text-slate-400">
            <tr>
              <th className="px-4 py-3">Transaction ID</th>
              <th className="px-4 py-3">Customer</th>
              <th className="px-4 py-3">Device / Location</th>
              <th className="px-4 py-3 text-right">Amount</th>
              <th className="px-4 py-3 text-center">Score</th>
              <th className="px-4 py-3">Risk Level</th>
              <th className="px-4 py-3">Decision</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3">Timestamp</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1E2942]/70">
            {transactions.length === 0 ? (
              <tr>
                <td colSpan={9} className="px-4 py-8 text-center text-slate-400">
                  No transactions match the selected filters.
                </td>
              </tr>
            ) : (
              transactions.map((tx) => {
                const isSelected = tx.transaction_id === selectedTxId;
                const decision = tx.final_decision || tx.recommendation;
                const status = tx.payment_status || "SUCCESS";
                return (
                  <tr
                    key={tx.id}
                    onClick={() => onSelectTransaction(tx)}
                    className={`cursor-pointer transition-colors ${
                      isSelected
                        ? "bg-sky-500/10"
                        : "hover:bg-[#121A2E]"
                    }`}
                  >
                    <td className="px-4 py-3 font-mono font-medium text-sky-300">
                      {tx.transaction_id}
                    </td>
                    <td className="px-4 py-3 text-slate-200">
                      {tx.customer_id || <span className="text-slate-500">N/A</span>}
                    </td>
                    <td className="px-4 py-3 text-slate-400">
                      <div className="flex flex-col">
                        <span className="font-mono text-[11px]">
                          {tx.device_id || "—"}
                          {tx.device_reused && (
                            <span className="ml-1.5 rounded bg-rose-500/20 px-1.5 py-0.5 text-[10px] text-rose-300">
                              REUSED
                            </span>
                          )}
                        </span>
                        {tx.location && (
                          <span className="text-[11px] text-slate-500">
                            {tx.location}
                            {tx.location_anomaly ? " (Anomaly)" : ""}
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right font-semibold text-white">
                      ₹{Number(tx.amount).toLocaleString("en-IN")}
                    </td>
                    <td className="px-4 py-3 text-center">
                      <span className="font-mono font-bold text-slate-100">
                        {tx.risk_score}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex rounded-full border px-2 py-0.5 text-[11px] font-medium ${
                          riskBadge[tx.risk_level] || riskBadge.LOW
                        }`}
                      >
                        {tx.risk_level}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex rounded-full border px-2 py-0.5 text-[11px] font-medium ${
                          decisionBadge[decision] || decisionBadge.ALLOW
                        }`}
                      >
                        {decision}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                          status === "FAILED"
                            ? "bg-rose-500/20 text-rose-300"
                            : "bg-emerald-500/10 text-emerald-300"
                        }`}
                      >
                        {status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-slate-400">
                      {tx.created_at
                        ? new Date(tx.created_at).toLocaleString()
                        : "—"}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
