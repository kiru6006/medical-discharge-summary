import React, { useState } from "react";
import {
  CheckCircle2,
  AlertTriangle,
  FileDown,
  ShieldCheck,
} from "lucide-react";
import { DischargeSummary } from "@/types";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { api } from "@/services/api";

interface ApprovalBarProps {
  summary: DischargeSummary;
  onApproved: (updatedSummary: DischargeSummary) => void;
}

export const ApprovalBar: React.FC<ApprovalBarProps> = ({ summary, onApproved }) => {
  const [doctorName, setDoctorName] = useState(summary.approved_by || "Dr. K. S. Sharma");
  const [approving, setApproving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Recalculate verify flags across all sections in real-time
  const totalVerifyFlags = (summary.sections || []).reduce((acc, sec) => {
    const matches = (sec.content || "").match(/\[VERIFY[^\]]*\]/g);
    return acc + (matches ? matches.length : 0);
  }, 0);

  const isApproved = summary.status === "approved";
  const canApprove = totalVerifyFlags === 0 && !isApproved;

  const handleApprove = async () => {
    if (!doctorName.trim()) {
      setError("Please specify the signing doctor name.");
      return;
    }
    setApproving(true);
    setError(null);
    try {
      const updated = await api.approveSummary(summary.id, doctorName.trim());
      const full = updated.sections && updated.sections.length > 0 ? updated : await api.getSummary(summary.id);
      onApproved(full);
    } catch (err: any) {
      setError(err.message || "Failed to approve summary");
    } finally {
      setApproving(false);
    }
  };

  const handleDownloadPdf = () => {
    const pdfUrl = api.getSummaryPdfUrl(summary.id);
    window.open(pdfUrl, "_blank");
  };

  return (
    <div className="sticky bottom-4 z-20 rounded-2xl border border-slate-200 bg-white/95 p-4 shadow-xl backdrop-blur-md">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        {/* Left: Status & Flags info */}
        <div className="flex flex-wrap items-center gap-3">
          {isApproved ? (
            <Badge variant="safe" className="h-7 px-3 text-xs gap-1.5 font-semibold">
              <ShieldCheck className="h-4 w-4" />
              Officially Approved & Clinically Signed
            </Badge>
          ) : (
            <Badge variant="warning" className="h-7 px-3 text-xs gap-1.5 font-semibold">
              <AlertTriangle className="h-4 w-4" />
              Summary Draft (v{summary.version}) — Pending Approval
            </Badge>
          )}

          {totalVerifyFlags > 0 ? (
            <span className="flex items-center gap-1.5 text-xs font-semibold text-rose-700 bg-rose-50 border border-rose-200 px-2.5 py-1 rounded-lg">
              <AlertTriangle className="h-3.5 w-3.5 text-rose-600" />
              {totalVerifyFlags} unresolved [VERIFY] item{totalVerifyFlags > 1 ? "s" : ""}
            </span>
          ) : (
            <span className="flex items-center gap-1.5 text-xs font-semibold text-emerald-700 bg-emerald-50 border border-emerald-200 px-2.5 py-1 rounded-lg">
              <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
              All clinical fields verified
            </span>
          )}

          {isApproved && summary.approved_by && (
            <span className="text-xs text-slate-500">
              Signed by <strong className="text-slate-800">{summary.approved_by}</strong> on{" "}
              {summary.approved_at ? new Date(summary.approved_at).toLocaleDateString("en-IN") : ""}
            </span>
          )}
        </div>

        {/* Right: Actions */}
        <div className="flex flex-wrap items-center gap-3">
          {!isApproved && (
            <div className="flex items-center gap-2">
              <input
                type="text"
                value={doctorName}
                onChange={(e) => setDoctorName(e.target.value)}
                placeholder="Doctor's Name"
                className="h-9 w-44 rounded-lg border border-slate-300 bg-white px-2.5 text-xs font-medium text-slate-800 focus:border-blue-500 focus:outline-none"
              />
              <Button
                size="sm"
                onClick={handleApprove}
                disabled={!canApprove || approving}
                loading={approving}
                className="h-9 gap-1.5 bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs shadow-sm disabled:opacity-50"
                title={
                  totalVerifyFlags > 0
                    ? `Resolve all ${totalVerifyFlags} [VERIFY] flags before approving`
                    : "Approve and seal this discharge summary"
                }
              >
                <CheckCircle2 className="h-4 w-4" />
                Approve & Sign
              </Button>
            </div>
          )}

          <Button
            size="sm"
            variant="outline"
            onClick={handleDownloadPdf}
            className="h-9 gap-1.5 text-xs font-semibold text-slate-700 border-slate-300 hover:bg-slate-100"
          >
            <FileDown className="h-4 w-4 text-blue-600" />
            Download PDF
          </Button>
        </div>
      </div>

      {error && (
        <div className="mt-2 text-xs text-rose-600 font-medium">
          {error}
        </div>
      )}
    </div>
  );
};
