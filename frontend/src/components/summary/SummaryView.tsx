import React, { useState, useEffect } from "react";
import {
  Sparkles,
  RefreshCw,
  Clock,
  Cpu,
  Layers,
  AlertTriangle,
  AlertOctagon,
} from "lucide-react";
import { DischargeSummary, VerifyFlagResponse, PipelineStatus } from "@/types";
import { api } from "@/services/api";
import { Button } from "@/components/ui/button";
import { SummaryCardGrid } from "./SummaryCardGrid";
import { ApprovalBar } from "./ApprovalBar";
import { CategoryCompletenessDashboard } from "./CategoryCompletenessDashboard";

interface SummaryViewProps {
  encounterId: number;
  encounterType?: string;
  onSummaryLoaded?: (summary: DischargeSummary | null) => void;
}

export const SummaryView: React.FC<SummaryViewProps> = ({
  encounterId,
  encounterType,
  onSummaryLoaded,
}) => {
  const [summary, setSummary] = useState<DischargeSummary | null>(null);
  const [pipelineStatus, setPipelineStatus] = useState<PipelineStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isOutpatient =
    encounterType === "outpatient" ||
    encounterType === "outpatient_consultation" ||
    summary?.summary_type === "consultation";

  const fetchSummary = async () => {
    setLoading(true);
    setError(null);
    try {
      const [enc, pStatus] = await Promise.all([
        api.getEncounter(encounterId),
        api.getPipelineStatus(encounterId).catch(() => null),
      ]);
      setPipelineStatus(pStatus);

      if (enc && (enc as any).discharge_summary_id) {
        const sumData = await api.getSummary((enc as any).discharge_summary_id);
        setSummary(sumData);
        onSummaryLoaded && onSummaryLoaded(sumData);
      } else {
        setSummary(null);
        onSummaryLoaded && onSummaryLoaded(null);
      }
    } catch (err: any) {
      console.error("Failed to load summary:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSummary();
  }, [encounterId]);

  const handleGenerate = async (regenerate = false, forceType?: "discharge" | "consultation") => {
    setGenerating(true);
    setError(null);
    try {
      const targetType = forceType || (isOutpatient ? "consultation" : "discharge");
      let res;
      if (targetType === "consultation") {
        res = await api.generateConsultationSummary(encounterId, [], regenerate);
      } else {
        res = await api.generateSummary(encounterId, [], regenerate);
      }
      const full = await api.getSummary(res.summary_id);
      setSummary(full);
      onSummaryLoaded && onSummaryLoaded(full);
    } catch (err: any) {
      setError(err.message || "Failed to generate clinical summary");
    } finally {
      setGenerating(false);
    }
  };

  const handleSaveSection = async (sectionKey: string, newContent: string) => {
    if (!summary) return;
    await api.updateSummarySection(summary.id, sectionKey, newContent);
    const refreshed = await api.getSummary(summary.id);
    setSummary(refreshed);
    onSummaryLoaded && onSummaryLoaded(refreshed);
  };

  const handleFlagResolved = async (_res: VerifyFlagResponse) => {
    if (!summary) return;
    const refreshed = await api.getSummary(summary.id);
    setSummary(refreshed);
    onSummaryLoaded && onSummaryLoaded(refreshed);
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center p-12 bg-white rounded-2xl border border-slate-200">
        <div className="h-8 w-8 animate-spin rounded-full border-3 border-blue-600 border-t-transparent mb-3" />
        <p className="text-sm font-medium text-slate-600">
          Loading Clinical {isOutpatient ? "Consultation" : "Discharge"} Summary...
        </p>
      </div>
    );
  }

  const isBlocked = pipelineStatus && !pipelineStatus.summary_generation_possible;
  const hasDocWarnings = pipelineStatus?.documents?.some(
    (d) => d.extraction_status === "low_quality" || d.warnings_count > 0
  );

  // Not generated yet
  if (!summary) {
    return (
      <div className="space-y-4">
        {/* Category Auto-Mapping Completeness Dashboard */}
        <CategoryCompletenessDashboard
          encounterId={encounterId}
          onGenerateSummary={() => handleGenerate(false)}
          isGenerating={generating}
        />

        {/* Blocker Alert if all documents failed extraction verification */}
        {isBlocked && (
          <div className="rounded-2xl border border-rose-300 bg-rose-50 p-6 text-rose-900 shadow-sm">
            <div className="flex items-start gap-3">
              <AlertOctagon className="h-6 w-6 text-rose-600 shrink-0 mt-0.5" />
              <div className="space-y-1">
                <h4 className="font-bold text-sm text-rose-900">
                  Summary Generation Blocked — Extraction Verification Failed
                </h4>
                <p className="text-xs text-rose-700 leading-relaxed">
                  {pipelineStatus.blockers?.join(" ") ||
                    "All uploaded documents failed the text extraction verification gate (insufficient length, non-medical content, or unreadable scan). Summary generation requires verified source text to prevent AI hallucinations."}
                </p>
                <p className="text-xs text-rose-800 font-medium pt-1">
                  👉 Go to the <strong>Documents</strong> tab, inspect the raw text/diagnostics, or upload clear digital PDF / high-resolution image reports.
                </p>
              </div>
            </div>
          </div>
        )}

        <div className="rounded-2xl border border-dashed border-indigo-200 bg-indigo-50/20 p-12 text-center">
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-indigo-100 text-indigo-600 mb-4 shadow-inner">
            <Sparkles className="h-8 w-8" />
          </div>
          <h3 className="text-lg font-bold text-slate-900">
            {isOutpatient ? "No Outpatient Consultation Summary Generated" : "No Discharge Summary Generated"}
          </h3>
          <p className="mx-auto max-w-lg text-xs text-slate-600 mt-1.5 leading-relaxed">
            {isOutpatient
              ? "Synthesize a 10-section outpatient consultation summary with physical examination vitals, external records baseline history, and clinical assessment."
              : "Synthesize an 11-section structured cardiology discharge summary using our LangGraph pipeline with Indian medication reconciliation and evidence grounding."}
          </p>

          {error && (
            <div className="mx-auto mt-4 max-w-md rounded-lg bg-rose-50 p-3 text-xs text-rose-700 border border-rose-200">
              {error}
            </div>
          )}

          <div className="mt-6 flex flex-wrap justify-center gap-3">
            {isOutpatient ? (
              <Button
                size="lg"
                onClick={() => handleGenerate(false, "consultation")}
                loading={generating}
                disabled={isBlocked || generating}
                className="gap-2 bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 text-white shadow-md shadow-indigo-500/20 disabled:opacity-50"
              >
                <Sparkles className="h-4 w-4" />
                Generate 10-Section Consultation Summary
              </Button>
            ) : (
              <Button
                size="lg"
                onClick={() => handleGenerate(false, "discharge")}
                loading={generating}
                disabled={isBlocked || generating}
                className="gap-2 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white shadow-md shadow-blue-500/20 disabled:opacity-50"
              >
                <Sparkles className="h-4 w-4" />
                Generate 11-Section Discharge Summary
              </Button>
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Category Auto-Mapping Completeness Dashboard */}
      <CategoryCompletenessDashboard
        encounterId={encounterId}
        onGenerateSummary={() => handleGenerate(true)}
        isGenerating={generating}
      />

      {/* Non-blocking Notice if some documents had extraction warnings */}
      {hasDocWarnings && (
        <div className="rounded-xl border border-amber-200 bg-amber-50/80 p-3.5 text-xs text-amber-800 flex items-start gap-2 shadow-2xs">
          <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
          <div>
            <span className="font-semibold text-amber-900">Partial Document Quality Notice:</span>{" "}
            Some uploaded documents had low OCR confidence or deterministic lab validation warnings. The summary was synthesized strictly using grounded data points. Check the <strong>Labs Panel</strong> and <strong>Documents</strong> tabs for specific alerts.
          </div>
        </div>
      )}

      {/* Top Meta & Action Ribbon */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500">
          <div className="flex items-center gap-1.5 font-medium text-slate-800">
            <Cpu className="h-4 w-4 text-blue-600" />
            <span>Agent: {summary.llm_model || "gemini-1.5-flash"}</span>
          </div>
          {summary.generation_time_seconds && (
            <div className="flex items-center gap-1 text-slate-500">
              <Clock className="h-3.5 w-3.5" />
              <span>Latency: {summary.generation_time_seconds.toFixed(2)}s</span>
            </div>
          )}
          <div className="flex items-center gap-1 text-slate-500">
            <Layers className="h-3.5 w-3.5" />
            <span>Sections: {summary.sections.length}</span>
          </div>
        </div>

        <Button
          size="sm"
          variant="outline"
          onClick={() => handleGenerate(true)}
          loading={generating}
          disabled={summary.status === "approved"}
          className="h-8 gap-1.5 text-xs text-slate-700 border-slate-300 hover:bg-slate-50"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Regenerate Summary
        </Button>
      </div>

      {error && (
        <div className="rounded-lg bg-rose-50 p-3 text-xs text-rose-700 border border-rose-200">
          {error}
        </div>
      )}

      {/* Priority-Based Summary Cards Grid */}
      <SummaryCardGrid
        summaryId={summary.id}
        sections={summary.sections}
        isApproved={summary.status === "approved"}
        onSaveSection={handleSaveSection}
        onFlagResolved={handleFlagResolved}
      />

      {/* Sticky Bottom Approval Bar */}
      <ApprovalBar
        summary={summary}
        onApproved={(approvedSummary) => {
          setSummary(approvedSummary);
          onSummaryLoaded && onSummaryLoaded(approvedSummary);
        }}
      />
    </div>
  );
};

