import { FileCheck2 } from "lucide-react";
import type { AuditTrailEntry } from "../types/risk";

interface Props {
  entries: AuditTrailEntry[];
  onInspectTransaction: (txId: string) => void;
}

export function AuditTrailView({ entries, onInspectTransaction }: Props) {
  return (
    <div className="rounded-xl border border-[#1E2942] bg-[#0D1322] shadow-lg shadow-black/20">
      <div className="flex items-center justify-between border-b border-[#1E2942] p-4">
        <div className="flex items-center gap-2">
          <FileCheck2 className="h-4 w-4 text-emerald-400" />
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
            Investigation Audit Trail
          </h2>
        </div>
        <span className="text-xs text-slate-400">
          {entries.length} traceable decision records
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[#1E2942] bg-[#0B101D] text-[11px] uppercase tracking-wider text-slate-400">
            <tr>
              <th className="px-4 py-3">Transaction ID</th>
              <th className="px-4 py-3">Customer / Device</th>
              <th className="px-4 py-3">Score</th>
              <th className="px-4 py-3">Tool Calls</th>
              <th className="px-4 py-3">Policy & Decision</th>
              <th className="px-4 py-3">Timestamp</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1E2942]/70">
            {entries.length === 0 ? (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-slate-400">
                  No audit trail entries recorded yet. Analyze or process a
                  payment to generate an entry.
                </td>
              </tr>
            ) : (
              entries.map((entry) => (
                <tr
                  key={entry.id}
                  onClick={() => onInspectTransaction(entry.transaction_id)}
                  className="cursor-pointer transition-colors hover:bg-[#121A2E]"
                >
                  <td className="px-4 py-3 font-mono font-medium text-sky-300">
                    {entry.transaction_id}
                  </td>
                  <td className="px-4 py-3">
                    <div className="text-slate-200">
                      {entry.customer_id || "Unknown"}
                    </div>
                    <div className="font-mono text-[11px] text-slate-500">
                      {entry.device_id || "No device"}
                    </div>
                  </td>
                  <td className="px-4 py-3 font-mono font-bold text-white">
                    {entry.risk_score}{" "}
                    <span className="font-normal text-slate-400">
                      ({entry.risk_level})
                    </span>
                  </td>
                  <td className="px-4 py-3 text-slate-300">
                    {entry.agent_tool_calls.length} calls
                  </td>
                  <td className="px-4 py-3">
                    <div className="font-semibold text-white">
                      {entry.final_decision?.decision || "ALLOW"}
                    </div>
                    <div className="font-mono text-[11px] text-slate-500">
                      {entry.final_decision?.policy_triggered || "—"}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-slate-400">
                    {entry.processing_timestamp
                      ? new Date(entry.processing_timestamp).toLocaleString()
                      : "—"}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
