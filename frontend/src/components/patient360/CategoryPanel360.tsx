import React from "react";
import { AlertTriangle, Calendar, FileText, Sparkles } from "lucide-react";
import {
  ClinicalNoteItem,
  DischargeSummary,
  Medication,
  Patient360CategoryItem,
  Patient360Encounter,
} from "@/types";
import { LabSummaryView } from "@/components/summary/LabSummaryView";
import { ExaminationForm } from "@/components/examination/ExaminationForm";
import { MedicalHistoryView } from "@/components/history/MedicalHistoryView";
import { MedTable } from "@/components/medications/MedTable";
import { SummaryView } from "@/components/summary/SummaryView";

interface CategoryPanel360Props {
  category: Patient360CategoryItem;
  categoryViewMode: "summary" | "detailed";
  categoryNotes: ClinicalNoteItem[];
  generatingCatSummary: boolean;
  patientMrn: string;
  selectedEncounterId: number | null;
  currentEnc: Patient360Encounter | null | undefined;
  medications: Medication[];
  onViewModeChange: (mode: "summary" | "detailed") => void;
  onGenerateSummary: () => void;
  onRefreshWorkspace: () => void;
  onSummaryLoaded: (summary: DischargeSummary | null) => void;
}

export const CategoryPanel360: React.FC<CategoryPanel360Props> = ({
  category,
  categoryViewMode,
  categoryNotes,
  generatingCatSummary,
  patientMrn,
  selectedEncounterId,
  currentEnc,
  medications,
  onViewModeChange,
  onGenerateSummary,
  onRefreshWorkspace,
  onSummaryLoaded,
}) => {
  return (
    <div className="space-y-5">
      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
          <div>
            <div className="text-[11px] font-bold uppercase text-blue-600">
              {category.group} • Master Code(s): {category.master_codes.join(", ") || "HIS"}
            </div>
            <h2 className="text-lg font-bold text-slate-900">
              {category.order}. {category.label}
            </h2>
          </div>

          <div className="flex items-center gap-2">
            <div className="inline-flex rounded-xl border border-slate-200 bg-slate-100 p-1">
              <button
                type="button"
                onClick={() => onViewModeChange("summary")}
                className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-colors ${
                  categoryViewMode === "summary"
                    ? "bg-white text-blue-700 shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Summary View
              </button>
              <button
                type="button"
                onClick={() => onViewModeChange("detailed")}
                className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-colors ${
                  categoryViewMode === "detailed"
                    ? "bg-white text-indigo-700 shadow-sm"
                    : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Detailed View ({category.detailed_records.length})
              </button>
            </div>

            {category.has_data && category.master_codes.length > 0 && (
              <button
                type="button"
                disabled={generatingCatSummary}
                onClick={onGenerateSummary}
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-blue-50 text-blue-700 border border-blue-200 text-xs font-bold hover:bg-blue-100"
              >
                <Sparkles className="w-3.5 h-3.5" />
                {generatingCatSummary ? "Synthesizing..." : "Refresh Summary"}
              </button>
            )}
          </div>
        </div>

        {categoryViewMode === "summary" ? (
          <div className="space-y-3">
            {!category.has_data && categoryNotes.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center text-xs font-medium text-slate-600">
                No information documented for the selected encounter.
              </div>
            ) : (
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 text-xs text-slate-800 leading-relaxed whitespace-pre-wrap">
                {category.summary_text}
              </div>
            )}

            {category.conflicting_count > 0 && (
              <div className="flex items-center gap-2 p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-900 font-semibold">
                <AlertTriangle className="w-4 h-4 text-rose-600" />
                {category.conflicting_count} conflicting clinical observation(s) flagged in this
                category — inspect Detailed View for source comparison.
              </div>
            )}

            {categoryNotes.length > 0 && (
              <div className="space-y-2 pt-2">
                <div className="text-xs font-bold text-slate-700">
                  Authored Clinical Notes in Category ({categoryNotes.length})
                </div>
                {categoryNotes.map((n) => (
                  <div
                    key={n.id}
                    className="rounded-lg border border-slate-200 p-3 bg-white text-xs space-y-1"
                  >
                    <div className="flex justify-between font-semibold text-slate-900">
                      <span>
                        {n.title} (v{n.version} • {n.note_status})
                      </span>
                      <span className="text-slate-500">{n.author_name}</span>
                    </div>
                    <p className="text-slate-700 whitespace-pre-wrap">{n.content}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        ) : (
          <div className="space-y-3">
            {category.detailed_records.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center text-xs font-medium text-slate-600">
                No information documented for the selected encounter.
              </div>
            ) : (
              <div className="space-y-2.5">
                {category.detailed_records.map((rec, idx) => {
                  const title = String(
                    rec.fact_label ||
                      rec.label ||
                      rec.title ||
                      rec.drug_name ||
                      rec.test_name ||
                      `Record #${idx + 1}`
                  );
                  const dateVal = rec.clinical_event_date || rec.date;
                  const reviewVal = rec.human_review_status || rec.review_status;
                  const valueVal = rec.normalized_value || rec.original_value || rec.value;
                  const unitVal = rec.normalized_unit || rec.original_unit || rec.unit || "";
                  const sourceVal = rec.source_author || rec.source;

                  return (
                    <div
                      key={idx}
                      className="rounded-xl border border-slate-200 p-3.5 bg-white hover:border-blue-300 transition-colors space-y-1.5 text-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-bold text-slate-900">{title}</span>
                        <div className="flex items-center gap-1.5">
                          {Boolean(dateVal) && (
                            <span className="inline-flex items-center gap-1 font-mono text-[11px] text-slate-500">
                              <Calendar className="w-3 h-3" />
                              {String(dateVal).slice(0, 10)}
                            </span>
                          )}
                          {Boolean(reviewVal) && (
                            <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-[10px] font-bold">
                              {String(reviewVal)}
                            </span>
                          )}
                        </div>
                      </div>

                      {Boolean(valueVal) && (
                        <div className="text-slate-800">
                          <strong>Value:</strong> {String(valueVal)} {String(unitVal)}
                        </div>
                      )}

                      {Boolean(rec.original_text) && (
                        <div className="p-2 rounded bg-slate-50 border border-slate-100 font-mono text-[11px] text-slate-700">
                          "{String(rec.original_text)}"
                        </div>
                      )}

                      {Boolean(rec.content) && (
                        <p className="text-slate-700 whitespace-pre-wrap">{String(rec.content)}</p>
                      )}

                      <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-500">
                        {Boolean(sourceVal) && <span>Source: {String(sourceVal)}</span>}
                        {Boolean(rec.professional_role) && (
                          <span>Role: {String(rec.professional_role)}</span>
                        )}
                        {Boolean(rec.document_id) && (
                          <span className="inline-flex items-center gap-1 text-blue-700">
                            <FileText className="w-3 h-3" /> Doc #{String(rec.document_id)}
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}
      </div>

      {category.id === "laboratory_investigations" && selectedEncounterId && (
        <LabSummaryView encounterId={selectedEncounterId} />
      )}
      {category.id === "vitals" && selectedEncounterId && (
        <ExaminationForm encounterId={selectedEncounterId} onSaved={onRefreshWorkspace} />
      )}
      {category.id === "past_medical_history" && <MedicalHistoryView mrn={patientMrn} />}
      {category.id === "medications" && selectedEncounterId && (
        <MedTable medications={medications} onUpdated={onRefreshWorkspace} />
      )}
      {category.id === "discharge_followup" && selectedEncounterId && (
        <SummaryView
          encounterId={selectedEncounterId}
          encounterType={currentEnc?.encounter_type}
          onSummaryLoaded={onSummaryLoaded}
        />
      )}
    </div>
  );
};
