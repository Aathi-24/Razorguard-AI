export type RiskLevel = "LOW" | "MEDIUM" | "HIGH";
export type DecisionType = "ALLOW" | "REVIEW" | "BLOCK";

export interface TransactionRecord {
  id: number;
  transaction_id: string;
  order_id?: string | null;
  amount: number;
  currency: string;
  customer_id?: string | null;
  payment_status?: string | null;
  failure_reason?: string | null;
  device_id?: string | null;
  device_reused: boolean;
  location?: string | null;
  location_anomaly?: boolean;
  account_age_days: number;
  failed_attempts: number;
  risk_score: number;
  risk_level: RiskLevel;
  recommendation: DecisionType;
  final_decision?: DecisionType | null;
  decision_confidence?: number | null;
  created_at: string;
}

export interface AgentToolCall {
  tool: string;
  arguments: Record<string, unknown>;
  result?: Record<string, unknown>;
}

export interface StructuredEvidence {
  customer_history?: {
    transaction_count: number;
    total_attempts?: number;
    average_amount: number;
    account_age_days: number;
    is_new_customer: boolean;
  };
  velocity?: {
    recent_transactions: number;
    previous_recent_transactions?: number;
    window_minutes?: number;
    velocity_risk: boolean;
  };
  device?: {
    device_id: string | null;
    device_found: boolean;
    device_reused: boolean;
    accounts_using_device: number;
    associated_customers?: string[];
  };
  amount_analysis?: {
    amount_anomaly: boolean;
    amount_ratio: number;
  };
  failure_analysis?: {
    total_failed_attempts: number;
    recent_failed_attempts: number;
    failed_then_success_pattern: boolean;
    high_failure_frequency: boolean;
    failure_rate: number;
    failure_risk: boolean;
  };
  location_analysis?: {
    location: string | null;
    location_available: boolean;
    location_anomaly: boolean;
    location_changed?: boolean;
    previous_locations: string[];
    reason?: string;
  };
}

export interface InvestigationRecord {
  id: number;
  transaction_id: string;
  risk_score: number;
  risk_level: RiskLevel;
  risk_factors: string[];
  summary: string;
  evidence: string;
  evidence_items: string[];
  structured_evidence: StructuredEvidence | null;
  tool_calls: AgentToolCall[];
  agent_response?: string | null;
  reasoning: string;
  recommendation: DecisionType;
  final_decision?: DecisionType | null;
  decision_policy?: string | null;
  decision_reason?: string | null;
  decision_confidence?: number | null;
  created_at: string | null;
}

export interface AuditTrailEntry {
  id: number;
  transaction_id: string;
  customer_id?: string | null;
  device_id?: string | null;
  payment_status: string;
  risk_score: number;
  risk_level: RiskLevel;
  detected_risk_factors: string[];
  agent_tool_calls: AgentToolCall[];
  collected_evidence: StructuredEvidence;
  ai_investigation: {
    summary?: string;
    evidence?: string[];
    reasoning?: string;
    recommendation?: DecisionType;
  };
  final_decision: {
    decision?: DecisionType;
    policy_triggered?: string;
    reason?: string;
    confidence?: number;
    active_signals?: string[];
    action_status?: string;
  };
  processing_timestamp: string | null;
}

export interface DashboardSummary {
  total_transactions: number;
  allowed_transactions: number;
  review_transactions: number;
  blocked_transactions: number;
  high_risk_transactions: number;
  failed_payments: number;
  average_risk_score: number;
  total_volume_inr: number;
}

export interface DashboardAnalytics {
  risk_distribution: Array<{ level: string; count: number }>;
  decision_distribution: Array<{ decision: string; count: number }>;
  score_distribution: Array<{ range: string; count: number }>;
  daily_volume: Array<{
    date: string;
    transactions: number;
    volume: number;
    failed: number;
    high_risk: number;
  }>;
  top_risk_factors: Array<{ factor: string; count: number }>;
}

export interface AnalyzeTransactionPayload {
  transaction_id: string;
  amount: number;
  currency: string;
  customer_id: string;
  device_id: string;
  location?: string;
  payment_status?: string;
  account_age_days?: number;
  failed_attempts?: number;
}
