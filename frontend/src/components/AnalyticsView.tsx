import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { DashboardAnalytics } from "../types/risk";

interface Props {
  analytics: DashboardAnalytics | null;
}

const RISK_COLORS: Record<string, string> = {
  LOW: "#10b981",
  MEDIUM: "#f59e0b",
  HIGH: "#f43f5e",
};

const DECISION_COLORS: Record<string, string> = {
  ALLOW: "#10b981",
  REVIEW: "#f59e0b",
  BLOCK: "#f43f5e",
};

export function AnalyticsView({ analytics }: Props) {
  if (!analytics) {
    return (
      <div className="rounded-xl border border-[#1E2942] bg-[#0D1322] p-8 text-center text-sm text-slate-400">
        Loading analytics from backend...
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
      {/* Risk Level Distribution */}
      <div className="rounded-xl border border-[#1E2942] bg-[#0D1322] p-5">
        <h3 className="text-sm font-semibold text-slate-200">
          Transaction Risk Distribution
        </h3>
        <p className="text-xs text-slate-400">
          Breakdown across LOW, MEDIUM, and HIGH risk classifications
        </p>
        <div className="mt-4 h-64">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={analytics.risk_distribution}
                dataKey="count"
                nameKey="level"
                cx="50%"
                cy="50%"
                innerRadius={55}
                outerRadius={88}
                paddingAngle={4}
              >
                {analytics.risk_distribution.map((entry) => (
                  <Cell
                    key={entry.level}
                    fill={RISK_COLORS[entry.level] || "#38bdf8"}
                  />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{
                  backgroundColor: "#0D1322",
                  borderColor: "#1E2942",
                  borderRadius: "8px",
                  color: "#e2e8f0",
                }}
              />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Decision Distribution */}
      <div className="rounded-xl border border-[#1E2942] bg-[#0D1322] p-5">
        <h3 className="text-sm font-semibold text-slate-200">
          Allowed vs Reviewed vs Blocked
        </h3>
        <p className="text-xs text-slate-400">
          Deterministic policy decisions across processed transactions
        </p>
        <div className="mt-4 h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={analytics.decision_distribution}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1E2942" />
              <XAxis dataKey="decision" stroke="#94a3b8" fontSize={12} />
              <YAxis stroke="#94a3b8" fontSize={12} allowDecimals={false} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#0D1322",
                  borderColor: "#1E2942",
                  borderRadius: "8px",
                  color: "#e2e8f0",
                }}
              />
              <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                {analytics.decision_distribution.map((entry) => (
                  <Cell
                    key={entry.decision}
                    fill={DECISION_COLORS[entry.decision] || "#38bdf8"}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Daily Transaction Volume & Failed Payment Trends */}
      <div className="rounded-xl border border-[#1E2942] bg-[#0D1322] p-5">
        <h3 className="text-sm font-semibold text-slate-200">
          Daily Volume & Failed Payment Trends
        </h3>
        <p className="text-xs text-slate-400">
          Total transactions, high-risk flags, and gateway failures by date
        </p>
        <div className="mt-4 h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={analytics.daily_volume}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1E2942" />
              <XAxis dataKey="date" stroke="#94a3b8" fontSize={11} />
              <YAxis stroke="#94a3b8" fontSize={12} allowDecimals={false} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#0D1322",
                  borderColor: "#1E2942",
                  borderRadius: "8px",
                  color: "#e2e8f0",
                }}
              />
              <Legend />
              <Bar dataKey="transactions" name="Transactions" fill="#38bdf8" radius={[4, 4, 0, 0]} />
              <Bar dataKey="high_risk" name="High Risk" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              <Bar dataKey="failed" name="Failed" fill="#f43f5e" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Risk Score Distribution */}
      <div className="rounded-xl border border-[#1E2942] bg-[#0D1322] p-5">
        <h3 className="text-sm font-semibold text-slate-200">
          Risk Score Distribution
        </h3>
        <p className="text-xs text-slate-400">
          Score buckets across 0–100 scale
        </p>
        <div className="mt-4 h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={analytics.score_distribution}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1E2942" />
              <XAxis dataKey="range" stroke="#94a3b8" fontSize={12} />
              <YAxis stroke="#94a3b8" fontSize={12} allowDecimals={false} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#0D1322",
                  borderColor: "#1E2942",
                  borderRadius: "8px",
                  color: "#e2e8f0",
                }}
              />
              <Bar dataKey="count" name="Transactions" fill="#818cf8" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Common Risk Factors */}
      <div className="rounded-xl border border-[#1E2942] bg-[#0D1322] p-5 lg:col-span-2">
        <h3 className="text-sm font-semibold text-slate-200">
          Most Common Risk Factors
        </h3>
        <p className="text-xs text-slate-400">
          Frequency of deterministic risk signals triggered across investigations
        </p>
        {analytics.top_risk_factors.length === 0 ? (
          <p className="py-8 text-center text-xs text-slate-500">
            No risk factors triggered yet.
          </p>
        ) : (
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={analytics.top_risk_factors}
                layout="vertical"
                margin={{ left: 30 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1E2942" />
                <XAxis type="number" stroke="#94a3b8" fontSize={12} allowDecimals={false} />
                <YAxis
                  type="category"
                  dataKey="factor"
                  stroke="#cbd5e1"
                  fontSize={11}
                  width={220}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0D1322",
                    borderColor: "#1E2942",
                    borderRadius: "8px",
                    color: "#e2e8f0",
                  }}
                />
                <Bar dataKey="count" name="Occurrences" fill="#f59e0b" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </div>
  );
}
