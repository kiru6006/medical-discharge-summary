import React, { useState, useEffect } from "react";
import {
  CheckSquare,
  AlertTriangle,
  Download,
  ShieldAlert,
  FileCheck,
  Users,
} from "lucide-react";
import { api } from "@/services/api";
import {
  ClinicalFactItem,
  ExportReportResponse,
  PhysicianReviewItem,
} from "@/types";
import { Button } from "@/components/ui/button";

interface PhysicianReviewQueueProps {
  encounterId: number;
}

export const PhysicianReviewQueue: React.FC<PhysicianReviewQueueProps> = ({ encounterId }) => {
  const [facts, setFacts] = useState<ClinicalFactItem[]>([]);
  const [reviews, setReviews] = useState<PhysicianReviewItem[]>([]);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [bulkFeedback, setBulkFeedback] = useState<string | null>(null);
  const [exportType, setExportType] = useState<string>("complete_encounter");
  const [exportedReport, setExportedReport] = useState<ExportReportResponse | null>(null);

  const loadData = async () => {
    const [fList, rList] = await Promise.all([
      api.getClinicalFacts(encounterId).catch(() => []),
      api.getEncounterReviews(encounterId).catch(() => []),
    ]);
    setFacts(fList);
    setReviews(rList);
  };

  useEffect(() => {
    loadData();
  }, [encounterId]);

  const pendingFacts = facts.filter(
    (f) => !["ACCEPTED", "CORRECTED", "REJECTED"].includes(f.human_review_status)
  );

  const toggleId = (id: number) => {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const handleSafeBulkAccept = async () => {
    if (selectedIds.length === 0) return;
    setBulkFeedback(null);
    try {
      const res = await api.bulkReviewFacts(encounterId, selectedIds);
      setBulkFeedback(res.message);
      setSelectedIds([]);
      await loadData();
    } catch (err: unknown) {
      setBulkFeedback(err instanceof Error ? err.message : "Bulk review failed");
    }
  };

  const handleExport = async () => {
    const rep = await api.exportClinicalReport(encounterId, exportType);
    setExportedReport(rep);
  };

  return (
    <div className="space-y-6">
      {/* Review Queue & Safe Bulk Gate */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
          <div>
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <CheckSquare className="h-4 w-4 text-blue-600" />
              Physician Verification & Escalation Queue ({pendingFacts.length} pending)
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Bulk accept strictly blocks conflicting, uncertain, or re-review items so high-risk findings are never silently approved.
            </p>
          </div>
          <Button
            size="sm"
            onClick={handleSafeBulkAccept}
            disabled={selectedIds.length === 0}
            className="bg-emerald-600 hover:bg-emerald-700 text-white text-xs"
          >
            Safe Bulk Accept ({selectedIds.length})
          </Button>
        </div>

        {bulkFeedback && (
          <div className="rounded-lg border border-blue-200 bg-blue-50 px-3 py-2 text-xs font-medium text-blue-900">
            {bulkFeedback}
          </div>
        )}

        {pendingFacts.length === 0 ? (
          <div className="rounded-lg border border-emerald-200 bg-emerald-50/40 p-6 text-center text-xs text-emerald-800 font-medium">
            All currently extracted facts have been reviewed.
          </div>
        ) : (
          <div className="divide-y divide-slate-100 max-h-80 overflow-y-auto">
            {pendingFacts.map((f) => {
              const highRisk =
                f.is_conflicting ||
                f.extraction_status === "UNCERTAIN" ||
                f.human_review_status === "CLARIFICATION_REQUIRED" ||
                f.human_review_status === "RE_REVIEW_REQUIRED";
              return (
                <div key={f.id} className="py-2.5 flex items-start justify-between gap-3 text-xs">
                  <label className="flex items-start gap-2.5 cursor-pointer flex-1">
                    <input
                      type="checkbox"
                      checked={selectedIds.includes(f.id)}
                      onChange={() => toggleId(f.id)}
                      className="mt-1 rounded border-slate-300"
                    />
                    <div className="space-y-0.5">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="font-bold text-slate-900">
                          [{f.master_category}] {f.fact_label}
                        </span>
                        <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-700">
                          Role: {f.assigned_reviewer_role || "cardiologist"}
                        </span>
                        {highRisk && (
                          <span className="inline-flex items-center gap-0.5 rounded bg-rose-100 px-1.5 py-0.5 text-[10px] font-bold text-rose-800">
                            <AlertTriangle className="h-3 w-3" /> Individual Review Required
                          </span>
                        )}
                      </div>
                      <p className="text-slate-700">
                        {f.original_value || f.original_text} {f.original_unit || ""}
                      </p>
                      <p className="text-[10px] text-slate-400">
                        Status: {f.human_review_status} · Event: {f.clinical_event_status} · Doc #{f.document_id}
                      </p>
                    </div>
                  </label>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Report Export with Mandatory Draft Protection (Section 31) */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <FileCheck className="h-4 w-4 text-blue-600" />
              Clinical & Discrepancy Report Export
            </h3>
            <p className="text-xs text-slate-500">
              Unreviewed or conflicting reports are explicitly watermarked as DRAFTS and never exported as approved clinical records.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <select
              aria-label="Report type"
              value={exportType}
              onChange={(e) => setExportType(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
            >
              <option value="complete_encounter">Complete Encounter Summary</option>
              <option value="discrepancy">Discrepancy & Conflict Report</option>
              <option value="original_extracted_text">Original Extracted Text Report</option>
              <option value="discharge_summary_draft">Discharge Summary Draft</option>
            </select>
            <Button size="sm" variant="outline" onClick={handleExport} className="text-xs">
              <Download className="h-3.5 w-3.5 mr-1" /> Generate Report
            </Button>
          </div>
        </div>

        {exportedReport && (
          <div className="space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-4">
            {exportedReport.is_draft && (
              <div className="flex items-center gap-2 rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-xs font-bold text-amber-900">
                <ShieldAlert className="h-4 w-4 shrink-0 text-amber-600" />
                <span>{exportedReport.draft_warning}</span>
              </div>
            )}
            <pre className="whitespace-pre-wrap font-sans text-xs text-slate-800 max-h-72 overflow-y-auto">
              {exportedReport.content_markdown}
            </pre>
          </div>
        )}
      </div>

      {/* Audit History Summary */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <h4 className="text-xs font-bold text-slate-700 flex items-center gap-1.5 mb-2">
          <Users className="h-3.5 w-3.5 text-slate-500" />
          Recent Physician Review Trail ({reviews.length})
        </h4>
        <div className="space-y-1.5 max-h-48 overflow-y-auto">
          {reviews.slice(0, 10).map((r) => (
            <div key={r.id} className="flex flex-wrap justify-between gap-2 border-b border-slate-100 pb-1.5 text-[11px]">
              <span>
                <strong className="text-slate-800">{r.decision}</strong> on {r.target_type} #{r.target_id}
                {r.correction_reason ? ` — "${r.correction_reason}"` : ""}
              </span>
              <span className="text-slate-500">
                {r.reviewer_name} ({r.reviewer_role})
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
