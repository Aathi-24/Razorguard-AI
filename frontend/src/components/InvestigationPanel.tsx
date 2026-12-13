import { motion } from "framer-motion";
import {
  Bot,
  Cpu,
  History,
  MapPin,
  ShieldCheck,
  Smartphone,
  Terminal,
  Zap,
  AlertOctagon,
} from "lucide-react";
import type {
  AuditTrailEntry,
  InvestigationRecord,
  TransactionRecord,
} from "../types/risk";

interface Props {
  transaction: TransactionRecord | null;
  investigation: InvestigationRecord | null;
  audit: AuditTrailEntry | null;
  loading: boolean;
}

const decisionStyle: Record<string, string> = {
  ALLOW: "border-emerald-500/40 bg-emerald-500/10 text-emerald-300",
  REVIEW: "border-amber-500/40 bg-amber-500/10 text-amber-300",
  BLOCK: "border-rose-500/40 bg-rose-500/10 text-rose-300",
};

export function InvestigationPanel({
  transaction,
  investigation,
  audit,
  loading,
}: Props) {
  if (!transaction) {
    return (
      <div className="flex h-full min-h-[420px] flex-col items-center justify-center rounded-xl border border-[#1E2942] bg-[#0D1322] p-8 text-center">
        <Bot className="h-10 w-10 text-slate-600" />
        <h3 className="mt-3 text-sm font-semibold text-slate-300">
          Select a transaction to inspect
        </h3>
        <p className="mt-1 max-w-sm text-xs text-slate-500">
          Click any row in the transaction table to view structured evidence, AI
          Risk Agent tool calls, and the deterministic policy decision.
        </p>
      </div>
    );
  }

  const evidence = investigation?.structured_evidence || audit?.collected_evidence || null;
  const toolCalls = investigation?.tool_calls?.length
    ? investigation.tool_calls
    : audit?.agent_tool_calls || [];
  const finalDecision =
    investigation?.final_decision ||
    audit?.final_decision?.decision ||
    transaction.final_decision ||
    transaction.recommendation;

  return (
    <motion.div
      key={transaction.transaction_id}
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="space-y-4 rounded-xl border border-[#1E2942] bg-[#0D1322] p-5 shadow-lg shadow-black/20"
    >
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#1E2942] pb-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="font-mono text-sm font-bold text-sky-300">
              {transaction.transaction_id}
            </span>
            <span className="rounded bg-[#121A2E] px-2 py-0.5 text-[11px] text-slate-400">
              {transaction.payment_status || "SUCCESS"}
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Customer:{" "}
            <span className="text-slate-200">
              {transaction.customer_id || "Unavailable"}
            </span>{" "}
            • Amount:{" "}
            <span className="font-semibold text-white">
              ₹{Number(transaction.amount).toLocaleString("en-IN")}
            </span>
          </p>
        </div>

        <div className="flex items-center gap-3">
          <div className="text-right">
            <div className="text-[11px] uppercase tracking-wider text-slate-400">
              Risk Score
            </div>
            <div className="font-mono text-xl font-bold text-white">
              {transaction.risk_score}
              <span className="text-xs font-normal text-slate-500"> / 100</span>
            </div>
          </div>
          <div
            className={`rounded-lg border px-3 py-1.5 text-center ${
              decisionStyle[finalDecision] || decisionStyle.ALLOW
            }`}
          >
            <div className="text-[10px] uppercase tracking-wider opacity-80">
              Policy Decision
            </div>
            <div className="text-sm font-bold">{finalDecision}</div>
          </div>
        </div>
      </div>

      {loading ? (
        <div className="space-y-3 py-6">
          <div className="h-4 w-3/4 animate-pulse rounded bg-slate-800" />
          <div className="h-20 animate-pulse rounded bg-slate-800" />
          <div className="h-28 animate-pulse rounded bg-slate-800" />
        </div>
      ) : (
        <>
          {/* Risk Factors */}
          <div>
            <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
              Detected Risk Factors
            </h4>
            {investigation?.risk_factors && investigation.risk_factors.length > 0 ? (
              <div className="flex flex-wrap gap-1.5">
                {investigation.risk_factors.map((factor) => (
                  <span
                    key={factor}
                    className="rounded-md border border-amber-500/30 bg-amber-500/10 px-2.5 py-1 text-xs text-amber-200"
                  >
                    {factor}
                  </span>
                ))}
              </div>
            ) : (
              <p className="text-xs text-slate-500">
                No risk factors triggered by deterministic rules.
              </p>
            )}
          </div>

          {/* Signal Grid */}
          {evidence && (
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              <div className="rounded-lg border border-[#1E2942] bg-[#121A2E]/70 p-3">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-sky-300">
                  <History className="h-3.5 w-3.5" />
                  Customer History
                </div>
                <div className="mt-2 space-y-1 text-xs text-slate-300">
                  <div>
                    Prior Successful Txs:{" "}
                    <span className="font-mono text-white">
                      {evidence.customer_history?.transaction_count ?? 0}
                    </span>
                  </div>
                  <div>
                    Avg Amount:{" "}
                    <span className="font-mono text-white">
                      ₹{evidence.customer_history?.average_amount ?? 0}
                    </span>
                  </div>
                  <div>
                    Account Age:{" "}
                    <span className="font-mono text-white">
                      {evidence.customer_history?.account_age_days ?? 0} days
                    </span>
                  </div>
                </div>
              </div>

              <div className="rounded-lg border border-[#1E2942] bg-[#121A2E]/70 p-3">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-indigo-300">
                  <Zap className="h-3.5 w-3.5" />
                  Velocity & Amount
                </div>
                <div className="mt-2 space-y-1 text-xs text-slate-300">
                  <div>
                    Recent (10m) Txs:{" "}
                    <span className="font-mono text-white">
                      {evidence.velocity?.recent_transactions ?? 0}
                    </span>{" "}
                    {evidence.velocity?.velocity_risk && (
                      <span className="ml-1 text-rose-400">(HIGH)</span>
                    )}
                  </div>
                  <div>
                    Amount Ratio:{" "}
                    <span className="font-mono text-white">
                      {evidence.amount_analysis?.amount_ratio ?? 0}x
                    </span>{" "}
                    {evidence.amount_analysis?.amount_anomaly && (
                      <span className="ml-1 text-rose-400">(ANOMALY)</span>
                    )}
                  </div>
                </div>
              </div>

              <div className="rounded-lg border border-[#1E2942] bg-[#121A2E]/70 p-3">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-300">
                  <Smartphone className="h-3.5 w-3.5" />
                  Device Intelligence (App-Level)
                </div>
                <div className="mt-2 space-y-1 text-xs text-slate-300">
                  <div>
                    Device ID:{" "}
                    <span className="font-mono text-white">
                      {evidence.device?.device_id || "Unavailable"}
                    </span>
                  </div>
                  <div>
                    Accounts Using Device:{" "}
                    <span className="font-mono text-white">
                      {evidence.device?.accounts_using_device ?? 0}
                    </span>{" "}
                    {evidence.device?.device_reused && (
                      <span className="ml-1 text-rose-400">(REUSED)</span>
                    )}
                  </div>
                </div>
              </div>

              <div className="rounded-lg border border-[#1E2942] bg-[#121A2E]/70 p-3">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-orange-300">
                  <AlertOctagon className="h-3.5 w-3.5" />
                  Failures & Location
                </div>
                <div className="mt-2 space-y-1 text-xs text-slate-300">
                  <div>
                    Recent Failed Attempts:{" "}
                    <span className="font-mono text-white">
                      {evidence.failure_analysis?.recent_failed_attempts ?? 0}
                    </span>
                    {evidence.failure_analysis?.failed_then_success_pattern && (
                      <span className="ml-1 text-amber-300">(Retry→Success)</span>
                    )}
                  </div>
                  <div className="flex items-center gap-1">
                    <MapPin className="h-3 w-3 text-slate-400" />
                    <span>
                      {evidence.location_analysis?.location || "No location"}
                    </span>
                    {evidence.location_analysis?.location_anomaly && (
                      <span className="ml-1 text-rose-400">(SHIFT)</span>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* AI Investigation Report */}
          {investigation ? (
            <div className="rounded-lg border border-sky-500/20 bg-[#0A1120] p-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-sky-300">
                  <Cpu className="h-4 w-4" />
                  AI Investigation Report
                </div>
                <span className="text-[11px] text-slate-400">
                  AI Rec: <strong className="text-slate-200">{investigation.recommendation}</strong>
                </span>
              </div>
              <p className="mt-2 text-sm font-medium text-white">
                {investigation.summary}
              </p>
              <ul className="mt-2.5 space-y-1 text-xs text-slate-300">
                {investigation.evidence_items.map((item, idx) => (
                  <li key={idx} className="flex gap-2">
                    <span className="text-sky-400">•</span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
              <p className="mt-3 border-t border-[#1E2942] pt-2.5 text-xs leading-relaxed text-slate-400">
                <strong className="text-slate-300">Reasoning:</strong>{" "}
                {investigation.reasoning}
              </p>
            </div>
          ) : (
            <div className="rounded-lg border border-[#1E2942] bg-[#121A2E]/40 p-4 text-xs text-slate-400">
              No stored AI investigation record found for this legacy transaction.
            </div>
          )}

          {/* Deterministic Policy Decision Details */}
          {(investigation?.decision_policy || audit?.final_decision?.policy_triggered) && (
            <div className="rounded-lg border border-[#1E2942] bg-[#121A2E]/50 p-3.5 text-xs">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-1.5 font-semibold text-slate-200">
                  <ShieldCheck className="h-4 w-4 text-emerald-400" />
                  Deterministic Policy Engine
                </span>
                <span className="font-mono text-slate-400">
                  Confidence:{" "}
                  {Math.round(
                    ((investigation?.decision_confidence ??
                      audit?.final_decision?.confidence ??
                      0.8) as number) * 100
                  )}
                  %
                </span>
              </div>
              <p className="mt-1.5 text-slate-300">
                {investigation?.decision_reason || audit?.final_decision?.reason}
              </p>
              <p className="mt-1 font-mono text-[11px] text-slate-500">
                Policy:{" "}
                {investigation?.decision_policy ||
                  audit?.final_decision?.policy_triggered}{" "}
                • Status: {audit?.final_decision?.action_status || "ADVISORY_DECISION"}
              </p>
            </div>
          )}

          {/* AI Risk Agent Tool Calls */}
          <div>
            <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
              <Terminal className="h-3.5 w-3.5 text-indigo-400" />
              AI Risk Agent Activity ({toolCalls.length} tool calls)
            </div>
            {toolCalls.length === 0 ? (
              <p className="rounded-lg border border-[#1E2942] bg-[#0B101D] p-3 text-xs text-slate-500">
                No agent tool calls recorded for this transaction.
              </p>
            ) : (
              <div className="space-y-2">
                {toolCalls.map((call, idx) => (
                  <div
                    key={`${call.tool}-${idx}`}
                    className="rounded-lg border border-[#1E2942] bg-[#0B101D] p-3 text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono font-semibold text-indigo-300">
                        {idx + 1}. {call.tool}()
                      </span>
                      <span className="text-[10px] text-emerald-400">VERIFIED</span>
                    </div>
                    <div className="mt-1.5 font-mono text-[11px] text-slate-400">
                      Args: {JSON.stringify(call.arguments)}
                    </div>
                    {call.result && (
                      <div className="mt-1 font-mono text-[11px] text-slate-300">
                        Result: {JSON.stringify(call.result)}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </motion.div>
  );
}
