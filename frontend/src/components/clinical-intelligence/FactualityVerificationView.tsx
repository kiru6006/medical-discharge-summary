import React, { useState, useEffect } from "react";
import {
  ShieldCheck,
  AlertOctagon,
  CheckCircle2,
  XCircle,
  Clock,
  FileSearch,
  FlaskConical,
  AlertTriangle,
} from "lucide-react";
import { api } from "@/services/api";
import {
  SummaryVerificationOverview,
  SummaryClaimItem,
  VerificationExperimentItem,
} from "@/types";
import { Button } from "@/components/ui/button";

interface FactualityVerificationViewProps {
  summaryId?: number | null;
}

export const FactualityVerificationView: React.FC<FactualityVerificationViewProps> = ({
  summaryId,
}) => {
  const [overview, setOverview] = useState<SummaryVerificationOverview | null>(null);
  const [selectedClaim, setSelectedClaim] = useState<SummaryClaimItem | null>(null);
  const [experiments, setExperiments] = useState<VerificationExperimentItem[]>([]);
  const [verifying, setVerifying] = useState(false);
  const [runningExp, setRunningExp] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const loadVerification = async () => {
    const expList = await api.listExperiments().catch(() => []);
    setExperiments(expList);
    if (!summaryId) return;
    const data = await api.getSummaryVerification(summaryId).catch(() => null);
    setOverview(data);
    if (data) {
      const flat = Object.values(data.claims_by_section).flat();
      if (flat.length > 0 && !selectedClaim) setSelectedClaim(flat[0]);
    }
  };

  useEffect(() => {
    loadVerification();
  }, [summaryId]);

  const handleRunVerification = async () => {
    if (!summaryId) return;
    setVerifying(true);
    setStatusMsg(null);
    try {
      const data = await api.verifySummary(summaryId);
      setOverview(data);
      const flat = Object.values(data.claims_by_section).flat();
      setSelectedClaim(flat[0] || null);
      setStatusMsg(`Verified ${data.total_claims} atomic claims against original raw documents.`);
    } catch (err: unknown) {
      setStatusMsg(err instanceof Error ? err.message : "Verification error");
    } finally {
      setVerifying(false);
    }
  };

  const handleClaimReview = async (claimId: number, status: string) => {
    await api.reviewSummaryClaim(claimId, { doctor_review_status: status });
    await loadVerification();
  };

  const handleRunBaselineExperiment = async () => {
    setRunningExp(true);
    try {
      await api.createExperiment({
        name: `Hybrid vs Baseline Eval (${new Date().toISOString().slice(0, 10)})`,
        description: "Controlled evaluation comparing Proposed Hybrid Verifier vs Naive Baseline on frozen claims.",
        dataset_version: "cardio-eval-v1",
        dataset_split: "all",
        generator_model: "claude-3-5-sonnet",
        generator_version: "v2.5",
        verifier_model: "hybrid-deterministic-semantic-v1",
        verifier_version: "v1.0",
        prompt_version: "CLAIM_VERIFIER_V1",
      });
      await loadVerification();
    } finally {
      setRunningExp(false);
    }
  };

  const badgeStyle = (st: string) => {
    if (st === "SUPPORTED") return "bg-emerald-100 text-emerald-900 border-emerald-300";
    if (st === "CONTRADICTED" || st === "TEMPORALLY_INCONSISTENT") return "bg-rose-100 text-rose-900 border-rose-300";
    if (st === "UNSUPPORTED") return "bg-orange-100 text-orange-900 border-orange-300";
    if (st === "PARTIALLY_SUPPORTED") return "bg-amber-100 text-amber-900 border-amber-300";
    return "bg-slate-100 text-slate-700 border-slate-300";
  };

  const allClaims = overview ? Object.values(overview.claims_by_section).flat() : [];

  return (
    <div className="space-y-6">
      {/* Header & Disclaimer (Section 29 & 38) */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-blue-600" />
              Factuality Verification & Hallucination Detection (Research Layer)
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Independently traces atomic summary claims back to raw source documents. Research prototype — detects factual inconsistencies, not a clinical safety guarantee.
            </p>
          </div>
          {summaryId && (
            <Button
              size="sm"
              onClick={handleRunVerification}
              disabled={verifying}
              className="bg-blue-600 hover:bg-blue-700 text-white text-xs"
            >
              <FileSearch className="h-3.5 w-3.5 mr-1.5" />
              {verifying ? "Verifying Claims..." : "Run Independent Verification"}
            </Button>
          )}
        </div>

        {statusMsg && <p className="text-xs font-medium text-blue-700">{statusMsg}</p>}

        {/* Verification Summary Banner (Section 29) */}
        {overview && (
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2 pt-1">
            {[
              { label: "Claims", value: overview.total_claims, cls: "bg-slate-50 text-slate-900 border-slate-200" },
              { label: "Supported", value: overview.supported_claims, cls: "bg-emerald-50 text-emerald-900 border-emerald-200" },
              { label: "Unsupported", value: overview.unsupported_claims, cls: "bg-orange-50 text-orange-900 border-orange-200" },
              { label: "Contradicted", value: overview.contradicted_claims, cls: "bg-rose-50 text-rose-900 border-rose-200" },
              { label: "Temporal Err", value: overview.temporally_inconsistent_claims, cls: "bg-purple-50 text-purple-900 border-purple-200" },
              { label: "Unverifiable", value: overview.unverifiable_claims, cls: "bg-slate-50 text-slate-700 border-slate-200" },
              { label: "Critical Err", value: overview.critical_errors_count, cls: "bg-rose-100 text-rose-950 border-rose-300" },
            ].map((m) => (
              <div key={m.label} className={`rounded-lg border p-2.5 text-center ${m.cls}`}>
                <div className="text-lg font-bold leading-tight">{m.value}</div>
                <div className="text-[10px] font-semibold uppercase tracking-wide mt-0.5">{m.label}</div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Critical Omissions Panel (Separate from Hallucinations — Section 19) */}
      {overview?.omissions && overview.omissions.length > 0 && (
        <div className="rounded-xl border border-amber-300 bg-amber-50/70 p-4 space-y-2">
          <h4 className="text-xs font-bold text-amber-950 flex items-center gap-1.5">
            <AlertTriangle className="h-4 w-4 text-amber-700" />
            Critical Clinical Facts Omitted From Summary ({overview.omissions.length})
          </h4>
          <div className="space-y-1">
            {overview.omissions.map((om) => (
              <div key={om.fact_key} className="text-xs text-amber-900 flex items-center justify-between">
                <span>
                  <strong>[{om.master_category}] {om.label}:</strong> {om.message}
                </span>
                <span className="rounded bg-amber-200 px-1.5 py-0.5 text-[10px] font-bold">OMISSION</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Claim Analysis + Evidence Inspector (Section 28 & 30) */}
      {summaryId ? (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          <div className="lg:col-span-7 rounded-xl border border-slate-200 bg-white p-4 shadow-sm space-y-2.5 max-h-[480px] overflow-y-auto">
            <h4 className="text-xs font-bold text-slate-800 border-b border-slate-100 pb-2">
              Atomic Claims & Verification Badges ({allClaims.length})
            </h4>
            {allClaims.length === 0 ? (
              <p className="text-xs text-slate-500 py-8 text-center">
                Click “Run Independent Verification” to extract and verify claims against raw source documents.
              </p>
            ) : (
              allClaims.map((clm) => (
                <button
                  key={clm.id}
                  type="button"
                  onClick={() => setSelectedClaim(clm)}
                  className={`w-full text-left rounded-lg border p-3 transition-all space-y-1.5 ${
                    selectedClaim?.id === clm.id ? "border-blue-500 bg-blue-50/40" : "border-slate-200 hover:bg-slate-50"
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs font-medium text-slate-900">{clm.claim_text}</span>
                    <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold shrink-0 ${badgeStyle(clm.verification_status)}`}>
                      [{clm.verification_status}]
                    </span>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 text-[10px] text-slate-500">
                    <span>Type: <strong>{clm.claim_type}</strong></span>
                    <span>Section: {clm.section_name}</span>
                    <span>Criticality: <strong>{clm.criticality}</strong></span>
                    {clm.error_type && clm.error_type !== "NONE" && (
                      <span className="font-bold text-rose-700">Error: {clm.error_type}</span>
                    )}
                    <span>Conf: {Math.round(clm.confidence * 100)}%</span>
                  </div>
                </button>
              ))
            )}
          </div>

          <div className="lg:col-span-5 rounded-xl border border-slate-200 bg-white p-4 shadow-sm space-y-3">
            <h4 className="text-xs font-bold text-slate-800 border-b border-slate-100 pb-2">
              Source Evidence & Adjudication
            </h4>
            {selectedClaim ? (
              <div className="space-y-3 text-xs">
                <div className="rounded-lg bg-slate-50 border border-slate-200 p-3 space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-bold uppercase text-slate-500">Claim {selectedClaim.claim_id}</span>
                    <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${badgeStyle(selectedClaim.verification_status)}`}>
                      {selectedClaim.verification_status}
                    </span>
                  </div>
                  <p className="font-semibold text-slate-900">“{selectedClaim.claim_text}”</p>
                  {selectedClaim.reasoning && (
                    <p className="text-[11px] text-slate-700 pt-1">
                      <strong>Verification Reasoning:</strong> {selectedClaim.reasoning}
                    </p>
                  )}
                </div>

                <div className="space-y-2">
                  <p className="text-[10px] font-bold uppercase text-slate-500">
                    Retrieved Source Evidence ({selectedClaim.evidences.length})
                  </p>
                  {selectedClaim.evidences.length === 0 ? (
                    <p className="text-[11px] text-rose-700 bg-rose-50 border border-rose-200 rounded p-2">
                      No matching passage located in original source documents.
                    </p>
                  ) : (
                    selectedClaim.evidences.map((ev) => (
                      <div
                        key={ev.id}
                        className={`rounded-lg border p-2.5 space-y-1 ${
                          ev.is_contradictory ? "border-rose-300 bg-rose-50/60" : "border-slate-200 bg-white"
                        }`}
                      >
                        <div className="flex justify-between text-[10px] text-slate-500">
                          <span className="font-semibold text-slate-800">
                            {ev.document_title || `Doc #${ev.document_id}`} · Page {ev.page_number || 1}
                          </span>
                          <span>{ev.match_type} ({Math.round(ev.retrieval_score * 100)}%)</span>
                        </div>
                        <p className="text-[11px] text-slate-800">“{ev.source_text}”</p>
                      </div>
                    ))
                  )}
                </div>

                <div className="flex flex-wrap gap-2 pt-2 border-t border-slate-100">
                  <Button
                    size="sm"
                    variant="outline"
                    className="h-7 text-[11px] border-emerald-300 text-emerald-800"
                    onClick={() => handleClaimReview(selectedClaim.id, "CONFIRMED_SUPPORTED")}
                  >
                    <CheckCircle2 className="h-3 w-3 mr-1" /> Confirm Supported
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    className="h-7 text-[11px] border-rose-300 text-rose-800"
                    onClick={() => handleClaimReview(selectedClaim.id, "CONFIRMED_HALLUCINATION")}
                  >
                    <XCircle className="h-3 w-3 mr-1" /> Confirm Hallucination
                  </Button>
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-400 py-8 text-center">Select a claim to inspect retrieved raw source evidence.</p>
            )}
          </div>
        </div>
      ) : (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-xs text-slate-500">
          Generate or select an encounter summary to run claim-level verification.
        </div>
      )}

      {/* Experiment Metrics Dashboard (Baseline vs Proposed) */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h4 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <FlaskConical className="h-4 w-4 text-indigo-600" />
              Research Experiments — Proposed Hybrid vs. Baseline Verifier
            </h4>
            <p className="text-xs text-slate-500">
              Reproducible benchmark runs evaluated on identical frozen source records & gold-standard annotations.
            </p>
          </div>
          <Button size="sm" variant="outline" onClick={handleRunBaselineExperiment} disabled={runningExp} className="text-xs">
            {runningExp ? "Running Benchmark..." : "Run Comparative Experiment"}
          </Button>
        </div>

        {experiments.length === 0 ? (
          <p className="text-xs text-slate-400 py-4">No experiments recorded yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-200 text-[10px] uppercase text-slate-500">
                  <th className="py-2 pr-3">Experiment</th>
                  <th className="py-2 pr-3">Dataset / Split</th>
                  <th className="py-2 pr-3">Claims</th>
                  <th className="py-2 pr-3">Proposed F1</th>
                  <th className="py-2 pr-3">Baseline F1</th>
                  <th className="py-2 pr-3">Delta F1</th>
                  <th className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {experiments.map((exp) => {
                  const pF1 = Number(exp.summary_metrics_json?.proposed?.hallucination_f1 ?? 0);
                  const bF1 = Number(exp.summary_metrics_json?.baseline?.hallucination_f1 ?? 0);
                  const dF1 = Number(exp.summary_metrics_json?.delta_f1 ?? 0);
                  return (
                    <tr key={exp.id}>
                      <td className="py-2 pr-3 font-semibold text-slate-800">{exp.name}</td>
                      <td className="py-2 pr-3 text-slate-600">{exp.dataset_version} ({exp.dataset_split})</td>
                      <td className="py-2 pr-3">{exp.total_claims_evaluated || 0}</td>
                      <td className="py-2 pr-3 font-bold text-emerald-700">{(pF1 * 100).toFixed(1)}%</td>
                      <td className="py-2 pr-3 text-slate-600">{(bF1 * 100).toFixed(1)}%</td>
                      <td className="py-2 pr-3 font-bold text-blue-700">{dF1 >= 0 ? "+" : ""}{(dF1 * 100).toFixed(1)}%</td>
                      <td className="py-2">
                        <span className="inline-flex items-center gap-1 rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-700">
                          {exp.status === "completed" ? <Clock className="h-3 w-3 text-emerald-600" /> : <AlertOctagon className="h-3 w-3" />}
                          {exp.status}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
