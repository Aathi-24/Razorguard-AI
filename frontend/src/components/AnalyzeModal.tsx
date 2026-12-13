import { useState, type FormEvent } from "react";
import { Loader2, Play, X } from "lucide-react";
import { api } from "../api/client";

interface Props {
  open: boolean;
  onClose: () => void;
  onSuccess: (txId: string) => void;
}

export function AnalyzeModal({ open, onClose, onSuccess }: Props) {
  const [txId, setTxId] = useState(() => `TX_${Date.now()}`);
  const [customerId, setCustomerId] = useState("alice@example.com");
  const [deviceId, setDeviceId] = useState("device_001");
  const [location, setLocation] = useState("Mumbai, IN");
  const [amount, setAmount] = useState("500");
  const [paymentStatus, setPaymentStatus] = useState("SUCCESS");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const parsedAmount = parseFloat(amount);
      if (Number.isNaN(parsedAmount) || parsedAmount <= 0) {
        throw new Error("Enter a valid positive amount.");
      }
      await api.analyzeTransaction({
        transaction_id: txId.trim(),
        amount: parsedAmount,
        currency: "INR",
        customer_id: customerId.trim(),
        device_id: deviceId.trim(),
        location: location.trim() || undefined,
        payment_status: paymentStatus,
      });
      const createdId = txId.trim();
      setTxId(`TX_${Date.now()}`);
      onSuccess(createdId);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to analyze transaction.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div className="w-full max-w-md rounded-xl border border-[#1E2942] bg-[#0D1322] p-5 shadow-2xl">
        <div className="flex items-center justify-between border-b border-[#1E2942] pb-3">
          <div>
            <h3 className="text-sm font-semibold text-white">
              Analyze Transaction via Pipeline
            </h3>
            <p className="text-xs text-slate-400">
              Runs Risk Engine → AI Risk Agent → Investigator → Decision Engine
            </p>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-[#121A2E] hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 space-y-3 text-xs">
          <div>
            <label className="mb-1 block text-slate-300">Transaction ID</label>
            <input
              value={txId}
              onChange={(e) => setTxId(e.target.value)}
              required
              className="w-full rounded-lg border border-[#1E2942] bg-[#121A2E] px-3 py-2 text-slate-100 focus:border-sky-500 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-slate-300">Amount (₹)</label>
              <input
                type="number"
                min="1"
                step="0.01"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                required
                className="w-full rounded-lg border border-[#1E2942] bg-[#121A2E] px-3 py-2 text-slate-100 focus:border-sky-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-slate-300">Payment Status</label>
              <select
                value={paymentStatus}
                onChange={(e) => setPaymentStatus(e.target.value)}
                className="w-full rounded-lg border border-[#1E2942] bg-[#121A2E] px-3 py-2 text-slate-100 focus:border-sky-500 focus:outline-none"
              >
                <option value="SUCCESS">SUCCESS</option>
                <option value="FAILED">FAILED</option>
              </select>
            </div>
          </div>

          <div>
            <label className="mb-1 block text-slate-300">Customer ID / Email</label>
            <input
              value={customerId}
              onChange={(e) => setCustomerId(e.target.value)}
              required
              className="w-full rounded-lg border border-[#1E2942] bg-[#121A2E] px-3 py-2 text-slate-100 focus:border-sky-500 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-slate-300">Device ID</label>
              <input
                value={deviceId}
                onChange={(e) => setDeviceId(e.target.value)}
                required
                className="w-full rounded-lg border border-[#1E2942] bg-[#121A2E] px-3 py-2 text-slate-100 focus:border-sky-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-slate-300">Location</label>
              <input
                value={location}
                onChange={(e) => setLocation(e.target.value)}
                placeholder="Mumbai, IN"
                className="w-full rounded-lg border border-[#1E2942] bg-[#121A2E] px-3 py-2 text-slate-100 focus:border-sky-500 focus:outline-none"
              />
            </div>
          </div>

          {error && (
            <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-rose-300">
              {error}
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-[#1E2942] px-3 py-2 text-slate-300 hover:bg-[#121A2E]"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-1.5 rounded-lg bg-sky-500 px-4 py-2 font-semibold text-slate-950 hover:bg-sky-400 disabled:opacity-60"
            >
              {submitting ? (
                <>
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  Investigating...
                </>
              ) : (
                <>
                  <Play className="h-3.5 w-3.5" />
                  Run Investigation
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
