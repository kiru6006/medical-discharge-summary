import React from "react";
import { Edit3, Stethoscope } from "lucide-react";
import { ClinicalNoteItem, Patient360CategoryItem, Patient360Overview } from "@/types";

interface OverviewPanel360Props {
  overview: Patient360Overview;
  categories: Patient360CategoryItem[];
  notes: ClinicalNoteItem[];
  selectedEncounterId: number | null;
  onSelectCategory: (categoryId: string) => void;
  onAuthorNote: () => void;
  onAmendNote: (note: ClinicalNoteItem) => void;
}

export const OverviewPanel360: React.FC<OverviewPanel360Props> = ({
  overview,
  categories,
  notes,
  selectedEncounterId,
  onSelectCategory,
  onAuthorNote,
  onAmendNote,
}) => {
  const { patient, current_encounter: currentEnc, encounters, care_team: careTeam } = overview;

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between border-b border-slate-100 pb-2.5">
            <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <Stethoscope className="w-4 h-4 text-blue-600" />
              Selected Encounter Summary {currentEnc ? `(#${currentEnc.id})` : ""}
            </div>
            {currentEnc && (
              <span className="text-[11px] font-mono text-slate-500">
                {String(currentEnc.admission_date).slice(0, 10)}
              </span>
            )}
          </div>
          {currentEnc ? (
            <div className="space-y-2 text-xs text-slate-700">
              <div>
                <span className="font-semibold text-slate-900">Mode & Status:</span>{" "}
                {currentEnc.encounter_mode} ({currentEnc.clinical_status_code})
              </div>
              <div>
                <span className="font-semibold text-slate-900">Reason / Complaint:</span>{" "}
                {currentEnc.reason_for_visit ||
                  currentEnc.chief_complaint ||
                  "No presenting complaint documented."}
              </div>
              <div>
                <span className="font-semibold text-slate-900">Documented Diagnosis:</span>{" "}
                {currentEnc.primary_diagnosis || "Not yet finalized by physician"}
              </div>
              {currentEnc.inpatient_details && (
                <div className="p-2.5 rounded-lg bg-indigo-50/70 border border-indigo-100 text-indigo-950">
                  <strong>IPD Unit:</strong> {currentEnc.inpatient_details.ward || "N/A"} • Room{" "}
                  {currentEnc.inpatient_details.room || "-"} • Bed{" "}
                  {currentEnc.inpatient_details.bed || "-"} (
                  {currentEnc.inpatient_details.admission_type})
                </div>
              )}
              {currentEnc.outpatient_details && (
                <div className="p-2.5 rounded-lg bg-blue-50/70 border border-blue-100 text-blue-950">
                  <strong>OPD Visit:</strong> {currentEnc.outpatient_details.visit_type}
                  {currentEnc.outpatient_details.follow_up_date
                    ? ` • Follow-up: ${String(currentEnc.outpatient_details.follow_up_date).slice(0, 10)}`
                    : ""}
                </div>
              )}
            </div>
          ) : (
            <p className="text-xs text-slate-500">
              No information documented for the selected encounter.
            </p>
          )}
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between border-b border-slate-100 pb-2.5">
            <div className="text-sm font-bold text-slate-900">
              Permanent Clinical Background & Care Team
            </div>
            <span className="text-[11px] text-slate-500">{encounters.length} Total Encounter(s)</span>
          </div>
          <div className="space-y-2 text-xs text-slate-700">
            <div>
              <span className="font-semibold text-slate-900">Past Medical History:</span>{" "}
              {patient.past_medical_history_summary || "Not documented"}
            </div>
            <div>
              <span className="font-semibold text-slate-900">Past Surgical / Cardiac:</span>{" "}
              {patient.past_surgical_history_summary || "Not documented"}
            </div>
            <div>
              <span className="font-semibold text-slate-900">Risk Factors:</span>{" "}
              {patient.risk_factors_summary && patient.risk_factors_summary.length > 0
                ? patient.risk_factors_summary.join(", ")
                : "Not documented"}
            </div>
            <div className="pt-1 flex flex-wrap gap-1.5">
              {careTeam.map((member) => (
                <span
                  key={member.id}
                  className="px-2.5 py-1 rounded-full bg-slate-100 text-slate-800 border border-slate-200 text-[11px] font-medium"
                >
                  {member.clinician_name} ({member.role_in_encounter})
                </span>
              ))}
            </div>
          </div>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-slate-900">
            Latest Documented Clinical Measurements (With Exact Date & Encounter Source)
          </h3>
          <button
            type="button"
            onClick={() => onSelectCategory("longitudinal_timeline")}
            className="text-xs font-semibold text-blue-600 hover:underline"
          >
            Open Trend Charts →
          </button>
        </div>
        {overview.latest_measurements.length === 0 ? (
          <p className="text-xs text-slate-500">
            No quantitative measurements extracted yet for this patient.
          </p>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-4 gap-3">
            {overview.latest_measurements.map((m, i) => (
              <div
                key={i}
                className="rounded-xl border border-slate-200 p-3 bg-slate-50/60 space-y-1"
              >
                <div className="text-[11px] font-semibold text-slate-500 truncate">{m.metric}</div>
                <div className="text-base font-extrabold text-slate-900">
                  {m.value || "-"}{" "}
                  <span className="text-xs font-normal text-slate-600">{m.unit || ""}</span>
                </div>
                <div className="flex flex-wrap items-center justify-between gap-1 text-[10px]">
                  <span className="font-mono text-slate-600">
                    {m.date ? String(m.date).slice(0, 10) : "Date N/A"}
                  </span>
                  <span
                    className={`px-1.5 py-0.5 rounded font-semibold ${
                      m.is_current_encounter
                        ? "bg-emerald-100 text-emerald-800"
                        : "bg-amber-100 text-amber-900"
                    }`}
                  >
                    {m.is_current_encounter ? "Current Enc" : `Prior Enc #${m.encounter_id}`}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-slate-900">
            Encounter Clinical Notes & Amendments ({notes.length})
          </h3>
          {selectedEncounterId && (
            <button
              type="button"
              onClick={onAuthorNote}
              className="text-xs font-bold text-blue-600 hover:underline"
            >
              + Author Note
            </button>
          )}
        </div>
        {notes.length === 0 ? (
          <p className="text-xs text-slate-500">
            No manual clinical notes authored for the selected encounter yet.
          </p>
        ) : (
          <div className="space-y-2.5">
            {notes.map((n) => (
              <div
                key={n.id}
                className="rounded-xl border border-slate-200 p-3.5 bg-white space-y-1.5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-slate-900">{n.title}</span>
                    <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-mono text-[10px] font-bold">
                      v{n.version} • {n.note_status}
                    </span>
                    <span className="text-[11px] text-slate-500">Cat {n.master_category}</span>
                  </div>
                  <div className="flex items-center gap-2 text-[11px] text-slate-500">
                    <span>
                      {n.author_name} ({n.professional_role}) •{" "}
                      {String(n.event_datetime).slice(0, 16).replace("T", " ")}
                    </span>
                    {n.note_status === "FINALIZED" && (
                      <button
                        type="button"
                        onClick={() => onAmendNote(n)}
                        className="inline-flex items-center gap-1 px-2 py-0.5 rounded border border-amber-300 bg-amber-50 text-amber-900 font-semibold hover:bg-amber-100"
                      >
                        <Edit3 className="w-3 h-3" /> Amend
                      </button>
                    )}
                  </div>
                </div>
                {n.amendment_reason && (
                  <div className="text-[11px] text-amber-800 bg-amber-50 px-2.5 py-1 rounded">
                    <strong>Amendment Reason:</strong> {n.amendment_reason}
                  </div>
                )}
                <p className="text-xs text-slate-700 whitespace-pre-wrap">{n.content}</p>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-3">
        <h3 className="text-sm font-bold text-slate-900">Patient 360° Clinical Category Coverage</h3>
        <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-4 gap-2.5">
          {categories
            .filter((c) => c.id !== "overview")
            .map((c) => (
              <button
                key={c.id}
                type="button"
                onClick={() => onSelectCategory(c.id)}
                className={`p-3 rounded-xl border text-left transition-all ${
                  c.has_data
                    ? "bg-blue-50/40 border-blue-200 hover:border-blue-400"
                    : "bg-slate-50/60 border-slate-200 hover:border-slate-300 opacity-75"
                }`}
              >
                <div className="flex items-center justify-between gap-1">
                  <span className="text-xs font-bold text-slate-900 truncate">
                    {c.order}. {c.label}
                  </span>
                  {c.fact_count > 0 && (
                    <span className="px-1.5 py-0.5 rounded bg-blue-600 text-white text-[10px] font-bold">
                      {c.fact_count}
                    </span>
                  )}
                </div>
                <div className="text-[11px] text-slate-500 mt-1 truncate">
                  {c.has_data
                    ? `${c.document_count} doc(s) • ${c.pending_review_count} pending`
                    : "No information documented"}
                </div>
              </button>
            ))}
        </div>
      </div>
    </div>
  );
};
