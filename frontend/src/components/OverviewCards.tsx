import { motion } from "framer-motion";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Eye,
  Gauge,
  ShieldAlert,
  ShieldX,
} from "lucide-react";
import type { DashboardSummary } from "../types/risk";

interface Props {
  summary: DashboardSummary | null;
  loading: boolean;
}

export function OverviewCards({ summary, loading }: Props) {
  const cards = [
    {
      label: "Total Transactions",
      value: summary?.total_transactions ?? 0,
      sub: `₹${(summary?.total_volume_inr ?? 0).toLocaleString("en-IN")} total volume`,
      icon: Activity,
      accent: "text-sky-400 bg-sky-500/10 border-sky-500/20",
    },
    {
      label: "Allowed",
      value: summary?.allowed_transactions ?? 0,
      sub: "Low-risk cleared payments",
      icon: CheckCircle2,
      accent: "text-emerald-400 bg-emerald-500/10 border-emerald-500/20",
    },
    {
      label: "Under Review",
      value: summary?.review_transactions ?? 0,
      sub: "Flagged for analyst check",
      icon: Eye,
      accent: "text-amber-400 bg-amber-500/10 border-amber-500/20",
    },
    {
      label: "Blocked",
      value: summary?.blocked_transactions ?? 0,
      sub: "Policy block threshold met",
      icon: ShieldX,
      accent: "text-rose-400 bg-rose-500/10 border-rose-500/20",
    },
    {
      label: "High-Risk Alerts",
      value: summary?.high_risk_transactions ?? 0,
      sub: `${summary?.failed_payments ?? 0} failed gateway attempts`,
      icon: ShieldAlert,
      accent: "text-orange-400 bg-orange-500/10 border-orange-500/20",
    },
    {
      label: "Average Risk Score",
      value: `${summary?.average_risk_score ?? 0}`,
      sub: "Scale 0 – 100 deterministic",
      icon: Gauge,
      accent: "text-indigo-400 bg-indigo-500/10 border-indigo-500/20",
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
      {cards.map((card, idx) => {
        const Icon = card.icon;
        return (
          <motion.div
            key={card.label}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.25, delay: idx * 0.04 }}
            className="rounded-xl border border-[#1E2942] bg-[#0D1322] p-4 shadow-lg shadow-black/20"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
                {card.label}
              </span>
              <span className={`rounded-lg border p-1.5 ${card.accent}`}>
                <Icon className="h-4 w-4" />
              </span>
            </div>
            <div className="mt-3 flex items-baseline gap-2">
              {loading && !summary ? (
                <div className="h-7 w-16 animate-pulse rounded bg-slate-800" />
              ) : (
                <span className="text-2xl font-bold tracking-tight text-white">
                  {card.value}
                </span>
              )}
            </div>
            <p className="mt-1.5 truncate text-xs text-slate-400">{card.sub}</p>
          </motion.div>
        );
      })}
      {summary && summary.failed_payments > 0 && (
        <div className="sr-only">
          <AlertTriangle />
        </div>
      )}
    </div>
  );
}
