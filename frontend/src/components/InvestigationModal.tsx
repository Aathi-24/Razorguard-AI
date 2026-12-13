import { useEffect } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { X } from "lucide-react";
import { InvestigationPanel } from "./InvestigationPanel";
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
  onClose: () => void;
}

export function InvestigationModal({
  transaction,
  investigation,
  audit,
  loading,
  onClose,
}: Props) {
  useEffect(() => {
    if (!transaction) return;

    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        onClose();
      }
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [transaction, onClose]);

  return (
    <AnimatePresence>
      {transaction && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={onClose}
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.97, y: 12 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.97, y: 12 }}
            transition={{ duration: 0.18 }}
            onClick={(e) => e.stopPropagation()}
            className="flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-[#1E2942] bg-[#0D1322] shadow-2xl shadow-black/60"
          >
            <div className="flex items-center justify-between border-b border-[#1E2942] bg-[#0A0F1D] px-5 py-3.5">
              <div>
                <h3 className="text-sm font-semibold text-white">
                  Transaction Investigation Details
                </h3>
                <p className="text-xs text-slate-400">
                  Full risk signals, AI investigation report, policy decision, and agent tool calls
                </p>
              </div>
              <button
                onClick={onClose}
                aria-label="Close transaction details"
                className="rounded-lg border border-[#1E2942] bg-[#121A2E] p-1.5 text-slate-400 transition-colors hover:border-slate-600 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="overflow-y-auto p-5">
              <InvestigationPanel
                transaction={transaction}
                investigation={investigation}
                audit={audit}
                loading={loading}
              />
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
