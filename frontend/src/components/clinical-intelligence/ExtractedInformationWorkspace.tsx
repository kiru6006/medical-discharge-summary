import React, { useState, useEffect } from "react";
import {
  FileText,
  AlertTriangle,
  CheckCircle2,
  Edit3,
  HelpCircle,
  ZoomIn,
  ZoomOut,
  Sparkles,
  History,
  XCircle,
  ArrowUpRight,
} from "lucide-react";
import { api } from "@/services/api";
import {
  CategorySummaryTile,
  ClinicalFactItem,
  DocumentPageItem,
  PhysicianReviewItem,
} from "@/types";
import { Button } from "@/components/ui/button";

interface ExtractedInformationWorkspaceProps {
  encounterId: number;
}

export const ExtractedInformationWorkspace: React.FC<ExtractedInformationWorkspaceProps> = ({
  encounterId,
}) => {
  const [categories, setCategories] = useState<CategorySummaryTile[]>([]);
  const [selectedCat, setSelectedCat] = useState<string>("ALL");
  const [facts, setFacts] = useState<ClinicalFactItem[]>([]);
  const [selectedFact, setSelectedFact] = useState<ClinicalFactItem | null>(null);
  const [docPages, setDocPages] = useState<DocumentPageItem[]>([]);
  const [reviews, setReviews] = useState<PhysicianReviewItem[]>([]);
  const [categorySummary, setCategorySummary] = useState<string | null>(null);
  const [zoom, setZoom] = useState<number>(100);
  const [mobilePanel, setMobilePanel] = useState<"source" | "extracted" | "review">("extracted");

  // Review form state
  const [correctedValue, setCorrectedValue] = useState("");
  const [correctionReason, setCorrectionReason] = useState("");
  const [assignRole, setAssignRole] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [generatingSummary, setGeneratingSummary] = useState(false);

  const loadWorkspace = async () => {
    const [cats, factList, revList] = await Promise.all([
      api.getClinicalCategories(encounterId).catch(() => []),
      api
        .getClinicalFacts(encounterId, selectedCat === "ALL" ? undefined : { category: selectedCat })
        .catch(() => []),
      api.getEncounterReviews(encounterId).catch(() => []),
    ]);
    setCategories(cats);
    setFacts(factList);
    setReviews(revList);
    if (factList.length > 0) {
      const keep = selectedFact ? factList.find((f) => f.id === selectedFact.id) : null;
      setSelectedFact(keep || factList[0]);
    } else {
      setSelectedFact(null);
    }
    const activeTile = cats.find((c) => c.code === selectedCat);
    setCategorySummary(activeTile?.latest_summary || null);
  };

  useEffect(() => {
    loadWorkspace();
  }, [encounterId, selectedCat]);

  useEffect(() => {
    if (!selectedFact) {
      setDocPages([]);
      return;
    }
    setCorrectedValue(selectedFact.reviewed_value || selectedFact.original_value || "");
    setCorrectionReason("");
    api
      .getClinicalDocumentPages(selectedFact.document_id)
      .then(setDocPages)
      .catch(() => setDocPages([]));
  }, [selectedFact?.id]);

  const handleReviewDecision = async (
    decision:
      | "ACCEPT"
      | "CORRECT"
      | "REJECT"
      | "MARK_UNCERTAIN"
      | "REQUEST_CLARIFICATION"
      | "ASSIGN_SPECIALIST"
      | "ESCALATE"
  ) => {
    if (!selectedFact) return;
    setFeedback(null);
    if (decision === "CORRECT" && !correctionReason.trim()) {
      setFeedback("Correction reason is required when editing a clinical value.");
      return;
    }
    try {
      await api.submitPhysicianReview({
        encounter_id: encounterId,
        target_type: "fact",
        target_id: selectedFact.id,
        decision,
        reviewed_value: decision === "CORRECT" ? { value: correctedValue } : undefined,
        correction_reason: correctionReason || undefined,
        assigned_to_role: assignRole || undefined,
      });
      setFeedback(`Recorded decision: ${decision} (original extraction preserved in Layer 2).`);
      await loadWorkspace();
    } catch (err: unknown) {
      setFeedback(err instanceof Error ? err.message : "Review failed");
    }
  };

  const handleGenerateCategorySummary = async () => {
    setGeneratingSummary(true);
    try {
      const scope = selectedCat === "ALL" ? "encounter" : "category";
      const res = await api.generateClinicalSummary(encounterId, scope, selectedCat === "ALL" ? "all" : selectedCat);
      setCategorySummary(res.summary_text);
    } finally {
      setGeneratingSummary(false);
    }
  };

  const activePage = docPages.find(
    (p) => p.page_number === (selectedFact?.evidence_span?.page_number || 1)
  ) || docPages[0];

  const factReviews = selectedFact
    ? reviews.filter((r) => r.target_type === "fact" && r.target_id === selectedFact.id)
    : [];

  return (
    <div className="space-y-4">
      {/* Fast Category Switcher (A-W) */}
      <div className="rounded-xl border border-slate-200 bg-white p-3 shadow-sm">
        <div className="flex items-center justify-between mb-2">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-600">
            Master Clinical Report Categories (A–W)
          </h3>
          <span className="text-[11px] text-slate-500">
            {categories.filter((c) => c.fact_count > 0).length} populated · {categories.filter((c) => c.conflicting_count > 0).length} conflicting
          </span>
        </div>
        <div className="flex flex-wrap gap-1.5">
          <button
            type="button"
            onClick={() => setSelectedCat("ALL")}
            className={`rounded-lg border px-2.5 py-1 text-xs font-semibold transition-colors ${
              selectedCat === "ALL"
                ? "border-blue-600 bg-blue-600 text-white"
                : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
            }`}
          >
            All Facts ({categories.reduce((acc, c) => acc + c.fact_count, 0)})
          </button>
          {categories.map((cat) => (
            <button
              key={cat.code}
              type="button"
              onClick={() => setSelectedCat(cat.code)}
              title={`${cat.code}. ${cat.title} (Primary Reviewer: ${cat.primary_reviewer})`}
              className={`inline-flex items-center gap-1 rounded-lg border px-2 py-1 text-[11px] font-medium transition-colors ${
                selectedCat === cat.code
                  ? "border-blue-600 bg-blue-50 text-blue-900 font-bold"
                  : cat.fact_count > 0
                  ? "border-slate-200 bg-white text-slate-800 hover:bg-slate-50"
                  : "border-slate-100 bg-slate-50/50 text-slate-400 hover:text-slate-600"
              }`}
            >
              <span className="font-bold">{cat.code}.</span>
              <span className="truncate max-w-[130px]">{cat.title}</span>
              <span className="rounded bg-slate-100 px-1 text-[10px] text-slate-600">{cat.fact_count}</span>
              {cat.conflicting_count > 0 && (
                <span className="rounded bg-rose-100 px-1 text-[10px] font-bold text-rose-700">!</span>
              )}
              {cat.uncertain_count > 0 && (
                <span className="rounded bg-amber-100 px-1 text-[10px] font-bold text-amber-800">?</span>
              )}
            </button>
          ))}
        </div>
      </div>

      {/* Responsive Small-Screen Panel Tabs */}
      <div className="flex lg:hidden rounded-lg border border-slate-200 bg-white p-1 gap-1" role="tablist">
        {(["source", "extracted", "review"] as const).map((tab) => (
          <button
            key={tab}
            type="button"
            role="tab"
            aria-selected={mobilePanel === tab}
            onClick={() => setMobilePanel(tab)}
            className={`flex-1 rounded-md py-1.5 text-xs font-semibold ${
              mobilePanel === tab ? "bg-blue-600 text-white" : "text-slate-600 hover:bg-slate-100"
            }`}
          >
            {tab === "source" ? "1. Original Source" : tab === "extracted" ? "2. Extracted Facts" : "3. Summary & Review"}
          </button>
        ))}
      </div>

      {/* Three Linked Viewing Areas (Section 19) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* PANEL 1: Original Document & Highlighted Source Evidence */}
        <div
          className={`lg:col-span-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm flex flex-col ${
            mobilePanel !== "source" ? "hidden lg:flex" : "flex"
          }`}
        >
          <div className="flex items-center justify-between border-b border-slate-100 pb-2 mb-3">
            <h4 className="text-xs font-bold text-slate-900 flex items-center gap-1.5">
              <FileText className="h-4 w-4 text-blue-600" />
              Panel 1: Original Source Evidence
            </h4>
            <div className="flex items-center gap-1">
              <button
                type="button"
                aria-label="Zoom out"
                onClick={() => setZoom((z) => Math.max(80, z - 10))}
                className="rounded border border-slate-200 p-1 hover:bg-slate-50"
              >
                <ZoomOut className="h-3.5 w-3.5 text-slate-600" />
              </button>
              <span className="text-[10px] font-mono text-slate-600 w-9 text-center">{zoom}%</span>
              <button
                type="button"
                aria-label="Zoom in"
                onClick={() => setZoom((z) => Math.min(140, z + 10))}
                className="rounded border border-slate-200 p-1 hover:bg-slate-50"
              >
                <ZoomIn className="h-3.5 w-3.5 text-slate-600" />
              </button>
            </div>
          </div>

          {selectedFact ? (
            <div className="space-y-3 flex-1 overflow-y-auto max-h-[540px]">
              <div className="rounded-lg bg-slate-50 border border-slate-200 p-2.5 text-[11px] space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-slate-800">{selectedFact.document_name || `Doc #${selectedFact.document_id}`}</span>
                  <a
                    href={api.getClinicalDocumentFileUrl(selectedFact.document_id)}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-0.5 text-blue-600 font-semibold hover:underline"
                  >
                    Original <ArrowUpRight className="h-3 w-3" />
                  </a>
                </div>
                <div className="text-slate-500">
                  Page {selectedFact.evidence_span?.page_number || 1} · Type: {selectedFact.evidence_span?.evidence_type || "native_text"}
                  {selectedFact.evidence_span?.table_row != null && ` · Table R${selectedFact.evidence_span.table_row}C${selectedFact.evidence_span.table_col}`}
                </div>
              </div>

              <div className="rounded-lg border-l-4 border-amber-400 bg-amber-50/70 p-3">
                <p className="text-[10px] font-bold uppercase text-amber-800 mb-1">Highlighted Source Span</p>
                <p className="text-xs text-slate-900 font-medium" style={{ fontSize: `${(12 * zoom) / 100}px` }}>
                  “{selectedFact.evidence_span?.original_text || selectedFact.original_text}”
                </p>
              </div>

              {activePage && (
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <p className="text-[10px] font-bold uppercase text-slate-500 mb-1">
                    Page {activePage.page_number} Raw Stream ({activePage.page_category})
                  </p>
                  <pre
                    className="whitespace-pre-wrap font-mono text-slate-700 leading-relaxed"
                    style={{ fontSize: `${(11 * zoom) / 100}px` }}
                  >
                    {activePage.native_text || activePage.ocr_text || "No readable text stream extracted."}
                  </pre>
                </div>
              )}
            </div>
          ) : (
            <div className="text-xs text-slate-400 py-12 text-center">Select an extracted fact to inspect its original source evidence.</div>
          )}
        </div>

        {/* PANEL 2: Extracted Clinical Facts (Layer 2 Immutable + 4 Orthogonal Statuses) */}
        <div
          className={`lg:col-span-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm flex flex-col ${
            mobilePanel !== "extracted" ? "hidden lg:flex" : "flex"
          }`}
        >
          <div className="flex items-center justify-between border-b border-slate-100 pb-2 mb-3">
            <h4 className="text-xs font-bold text-slate-900">
              Panel 2: Extracted Facts ({facts.length})
            </h4>
            <span className="text-[10px] text-slate-500">Layer 2 Immutable</span>
          </div>

          <div className="space-y-2.5 flex-1 overflow-y-auto max-h-[540px]">
            {facts.length === 0 ? (
              <div className="rounded-lg border border-dashed border-slate-200 p-8 text-center text-xs text-slate-500">
                No extracted facts in this category. Missing information is shown honestly and never fabricated.
              </div>
            ) : (
              facts.map((fact) => {
                const isSelected = selectedFact?.id === fact.id;
                return (
                  <button
                    key={fact.id}
                    type="button"
                    onClick={() => setSelectedFact(fact)}
                    className={`w-full text-left rounded-lg border p-3 transition-all space-y-1.5 ${
                      isSelected
                        ? "border-blue-500 bg-blue-50/40 ring-1 ring-blue-500"
                        : fact.is_conflicting
                        ? "border-rose-300 bg-rose-50/30 hover:bg-rose-50/60"
                        : "border-slate-200 bg-white hover:bg-slate-50"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span className="text-xs font-bold text-slate-900">
                        [{fact.master_category}] {fact.fact_label}
                      </span>
                      <span className="text-[10px] font-mono text-slate-500">
                        {Math.round(fact.extraction_confidence * 100)}%
                      </span>
                    </div>

                    <p className="text-xs text-slate-700 line-clamp-2">
                      {fact.reviewed_value ? (
                        <>
                          <span className="line-through text-slate-400 mr-1.5">{fact.original_value}</span>
                          <strong className="text-emerald-800">{fact.reviewed_value}</strong>
                        </>
                      ) : (
                        fact.original_value || fact.original_text
                      )}
                      {fact.original_unit ? ` ${fact.original_unit}` : ""}
                    </p>

                    {/* 4 Separate Orthogonal Status Badges (Section 22) */}
                    <div className="flex flex-wrap gap-1 pt-0.5">
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[9px] font-semibold text-slate-700">
                        Ext: {fact.extraction_status}
                      </span>
                      <span className="rounded bg-indigo-50 px-1.5 py-0.5 text-[9px] font-semibold text-indigo-800">
                        Event: {fact.clinical_event_status}
                      </span>
                      <span className="rounded bg-blue-50 px-1.5 py-0.5 text-[9px] font-semibold text-blue-800">
                        Verify: {fact.verification_status}
                      </span>
                      <span
                        className={`rounded px-1.5 py-0.5 text-[9px] font-bold ${
                          fact.human_review_status === "ACCEPTED" || fact.human_review_status === "CORRECTED"
                            ? "bg-emerald-100 text-emerald-800"
                            : fact.human_review_status === "RE_REVIEW_REQUIRED" || fact.human_review_status === "CLARIFICATION_REQUIRED"
                            ? "bg-amber-100 text-amber-900"
                            : "bg-slate-100 text-slate-600"
                        }`}
                      >
                        Review: {fact.human_review_status}
                      </span>
                      {fact.negation_status === "NEGATED" && (
                        <span className="rounded bg-purple-100 px-1.5 py-0.5 text-[9px] font-bold text-purple-800">
                          NEGATED
                        </span>
                      )}
                      {fact.is_conflicting && (
                        <span className="inline-flex items-center gap-0.5 rounded bg-rose-100 px-1.5 py-0.5 text-[9px] font-bold text-rose-800">
                          <AlertTriangle className="h-2.5 w-2.5" /> CONFLICT
                        </span>
                      )}
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </div>

        {/* PANEL 3: Category Summary & Physician Verification (Layer 3 & 4) */}
        <div
          className={`lg:col-span-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm flex flex-col space-y-4 ${
            mobilePanel !== "review" ? "hidden lg:flex" : "flex"
          }`}
        >
          <div className="flex items-center justify-between border-b border-slate-100 pb-2">
            <h4 className="text-xs font-bold text-slate-900">
              Panel 3: Summary & Physician Review
            </h4>
            <Button
              size="sm"
              variant="outline"
              onClick={handleGenerateCategorySummary}
              disabled={generatingSummary}
              className="h-7 text-[11px]"
            >
              <Sparkles className="h-3 w-3 mr-1 text-blue-600" />
              {generatingSummary ? "Generating..." : "Draft Summary"}
            </Button>
          </div>

          {categorySummary && (
            <div className="rounded-lg border border-blue-100 bg-blue-50/40 p-3 max-h-40 overflow-y-auto">
              <p className="text-[10px] font-bold uppercase text-blue-800 mb-1">Evidence-Linked Summary (Layer 3)</p>
              <pre className="whitespace-pre-wrap font-sans text-xs text-slate-800 leading-relaxed">
                {categorySummary}
              </pre>
            </div>
          )}

          {selectedFact ? (
            <div className="space-y-3 flex-1 overflow-y-auto">
              {selectedFact.is_conflicting && selectedFact.conflict_details && (
                <div className="rounded-lg border border-rose-300 bg-rose-50 p-2.5 text-xs text-rose-900">
                  <p className="font-bold flex items-center gap-1">
                    <AlertTriangle className="h-3.5 w-3.5" /> Conflicting Records Detected
                  </p>
                  <p className="mt-1 text-[11px]">{String(selectedFact.conflict_details.message || "Discrepancy requires physician adjudication.")}</p>
                </div>
              )}

              <div className="space-y-2 rounded-lg border border-slate-200 p-3 bg-slate-50/50">
                <p className="text-[11px] font-bold text-slate-800">
                  Review Fact #{selectedFact.id}: {selectedFact.fact_label}
                </p>
                <p className="text-[10px] text-slate-500">
                  Assigned Reviewer Role: <strong>{selectedFact.assigned_reviewer_role || "cardiologist"}</strong>
                </p>

                <div>
                  <label className="block text-[10px] font-semibold text-slate-600 mb-0.5">
                    Reviewed / Corrected Value (Layer 4 Overlay)
                  </label>
                  <input
                    type="text"
                    value={correctedValue}
                    onChange={(e) => setCorrectedValue(e.target.value)}
                    className="w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                  />
                </div>

                <div>
                  <label className="block text-[10px] font-semibold text-slate-600 mb-0.5">
                    Correction / Clarification Reason (Mandatory for Correct)
                  </label>
                  <input
                    type="text"
                    value={correctionReason}
                    onChange={(e) => setCorrectionReason(e.target.value)}
                    placeholder="e.g. Verified against original Echo page 2"
                    className="w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                  />
                </div>

                <div>
                  <label className="block text-[10px] font-semibold text-slate-600 mb-0.5">
                    Assign Specialist Role (Optional)
                  </label>
                  <input
                    type="text"
                    value={assignRole}
                    onChange={(e) => setAssignRole(e.target.value)}
                    placeholder="e.g. pharmacist, dietitian, cardiologist"
                    className="w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs"
                  />
                </div>

                <div className="flex flex-wrap gap-1.5 pt-1">
                  <Button size="sm" className="h-7 text-[11px] bg-emerald-600 hover:bg-emerald-700 text-white" onClick={() => handleReviewDecision("ACCEPT")}>
                    <CheckCircle2 className="h-3 w-3 mr-1" /> Accept
                  </Button>
                  <Button size="sm" variant="outline" className="h-7 text-[11px]" onClick={() => handleReviewDecision("CORRECT")}>
                    <Edit3 className="h-3 w-3 mr-1" /> Correct
                  </Button>
                  <Button size="sm" variant="outline" className="h-7 text-[11px] text-amber-800 border-amber-300" onClick={() => handleReviewDecision("REQUEST_CLARIFICATION")}>
                    <HelpCircle className="h-3 w-3 mr-1" /> Clarify
                  </Button>
                  <Button size="sm" variant="outline" className="h-7 text-[11px] text-rose-700 border-rose-300" onClick={() => handleReviewDecision("REJECT")}>
                    <XCircle className="h-3 w-3 mr-1" /> Reject
                  </Button>
                  <Button size="sm" variant="outline" className="h-7 text-[11px]" onClick={() => handleReviewDecision("ESCALATE")}>
                    Escalate
                  </Button>
                </div>

                {feedback && <p className="text-[11px] font-medium text-blue-700 pt-1">{feedback}</p>}
              </div>

              {/* Correction & Review Audit History */}
              <div className="space-y-1.5">
                <p className="text-[10px] font-bold uppercase text-slate-500 flex items-center gap-1">
                  <History className="h-3 w-3" /> Review History ({factReviews.length})
                </p>
                {factReviews.length === 0 ? (
                  <p className="text-[11px] text-slate-400">No physician reviews recorded for this fact yet.</p>
                ) : (
                  factReviews.map((rev) => (
                    <div key={rev.id} className="rounded border border-slate-200 bg-white p-2 text-[11px]">
                      <div className="flex justify-between font-semibold text-slate-800">
                        <span>{rev.decision} (v{rev.review_version})</span>
                        <span className="text-[10px] text-slate-500">{rev.reviewer_name}</span>
                      </div>
                      {rev.correction_reason && <p className="text-slate-600 mt-0.5">Reason: {rev.correction_reason}</p>}
                    </div>
                  ))
                )}
              </div>
            </div>
          ) : (
            <div className="text-xs text-slate-400 py-8 text-center">Select a fact to review or correct.</div>
          )}
        </div>
      </div>
    </div>
  );
};
