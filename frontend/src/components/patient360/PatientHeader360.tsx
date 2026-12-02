import React from "react";
import {
  ArrowRightLeft,
  BedDouble,
  CheckCircle2,
  FilePlus2,
  GitCompare,
  Plus,
  Search,
  ShieldAlert,
  UploadCloud,
  Users,
  X,
} from "lucide-react";
import {
  CareTeamMember,
  Patient360CategoryItem,
  Patient360Encounter,
  Patient360Overview,
  PatientSearchHit,
} from "@/types";

interface PatientHeader360Props {
  patient: Patient360Overview["patient"];
  currentEnc: Patient360Encounter | null | undefined;
  encounters: Patient360Encounter[];
  careTeam: CareTeamMember[];
  categories: Patient360CategoryItem[];
  selectedEncounterId: number | null;
  searchQuery: string;
  searchHits: PatientSearchHit[] | null;
  searching: boolean;
  onSelectEncounter: (encId: number) => void;
  onNewEncounter: () => void;
  onOpenConvertModal: () => void;
  onOpenDischargeModal: () => void;
  onOpenNoteModal: () => void;
  onOpenDocuments: () => void;
  onOpenCareTeamModal: () => void;
  onCompareVisits: () => void;
  onSearchQueryChange: (value: string) => void;
  onSearchSubmit: (e: React.FormEvent) => void;
  onClearSearch: () => void;
  onSelectSearchHit: (hit: PatientSearchHit) => void;
}

export const PatientHeader360: React.FC<PatientHeader360Props> = ({
  patient,
  currentEnc,
  encounters,
  careTeam,
  selectedEncounterId,
  searchQuery,
  searchHits,
  searching,
  onSelectEncounter,
  onNewEncounter,
  onOpenConvertModal,
  onOpenDischargeModal,
  onOpenNoteModal,
  onOpenDocuments,
  onOpenCareTeamModal,
  onCompareVisits,
  onSearchQueryChange,
  onSearchSubmit,
  onClearSearch,
  onSelectSearchHit,
}) => {
  const provenanceColor =
    patient.data_source === "MANUAL_ENTRY"
      ? "bg-emerald-50 text-emerald-700 border-emerald-200"
      : patient.data_source === "PUBLIC_DATASET"
      ? "bg-purple-50 text-purple-700 border-purple-200"
      : "bg-amber-50 text-amber-800 border-amber-200";

  return (
    <div className="bg-white border border-slate-200 rounded-2xl p-4 sm:p-5 shadow-sm space-y-4">
      <div className="flex flex-col xl:flex-row xl:items-center xl:justify-between gap-4">
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-xl font-bold text-slate-900">{patient.name}</h1>
            <span className="px-2.5 py-0.5 rounded-md bg-slate-100 text-slate-800 font-mono text-xs font-bold border border-slate-200">
              {patient.mrn}
            </span>
            <span className={`px-2 py-0.5 rounded-full text-[11px] font-bold border ${provenanceColor}`}>
              {patient.data_source}
              {patient.external_dataset_name ? ` (${patient.external_dataset_name})` : ""}
            </span>
            {currentEnc && (
              <span
                className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${
                  currentEnc.encounter_mode === "IPD"
                    ? "bg-indigo-50 text-indigo-700 border-indigo-200"
                    : "bg-blue-50 text-blue-700 border-blue-200"
                }`}
              >
                {currentEnc.encounter_mode} • {currentEnc.clinical_status_code}
              </span>
            )}
            {currentEnc?.referring_encounter_id && (
              <button
                type="button"
                onClick={() => onSelectEncounter(currentEnc.referring_encounter_id!)}
                className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold bg-teal-50 text-teal-800 border border-teal-200 hover:bg-teal-100"
              >
                <ArrowRightLeft className="w-3 h-3" />
                Admitted from OPD #{currentEnc.referring_encounter_id}
              </button>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-600">
            <span>
              <strong>{patient.age} yrs</strong> / {patient.gender}
            </span>
            {patient.blood_group && (
              <span>
                Blood: <strong>{patient.blood_group}</strong>
              </span>
            )}
            {currentEnc?.inpatient_details?.ward && (
              <span className="text-indigo-700 font-semibold">
                Location: {currentEnc.inpatient_details.ward}
                {currentEnc.inpatient_details.bed ? ` / Bed ${currentEnc.inpatient_details.bed}` : ""}
              </span>
            )}
            {currentEnc?.outpatient_details?.visit_type && (
              <span className="text-blue-700 font-semibold">
                Visit: {currentEnc.outpatient_details.visit_type}
              </span>
            )}
            <span>
              Attending: <strong>{currentEnc?.admitting_doctor || "Assigned Care Team"}</strong> (
              {currentEnc?.department || "cardiology"})
            </span>
            {patient.known_allergies && patient.known_allergies.length > 0 ? (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200 font-bold">
                <ShieldAlert className="w-3.5 h-3.5" />
                Allergies: {patient.known_allergies.join(", ")}
              </span>
            ) : (
              <span className="text-slate-400">Allergies: Not documented</span>
            )}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label className="text-xs font-semibold text-slate-600">Encounter:</label>
          <select
            value={selectedEncounterId || ""}
            onChange={(e) => onSelectEncounter(Number(e.target.value))}
            className="border border-slate-300 rounded-lg px-3 py-1.5 text-xs font-semibold text-slate-900 bg-slate-50"
          >
            {encounters.map((enc) => (
              <option key={enc.id} value={enc.id}>
                #{enc.id} [{enc.encounter_mode}] {String(enc.admission_date).slice(0, 10)} —{" "}
                {enc.clinical_status_code} ({enc.reason_for_visit || enc.primary_diagnosis || enc.encounter_type})
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3 pt-3 border-t border-slate-100">
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={onNewEncounter}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-bold hover:bg-blue-700"
          >
            <Plus className="w-3.5 h-3.5" /> New Encounter
          </button>

          {currentEnc?.encounter_mode === "OPD" &&
            !["CONVERTED_TO_IPD", "COMPLETED", "CANCELLED"].includes(currentEnc.clinical_status_code) && (
              <button
                type="button"
                onClick={onOpenConvertModal}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-600 text-white text-xs font-bold hover:bg-indigo-700"
              >
                <BedDouble className="w-3.5 h-3.5" /> Admit to IPD
              </button>
            )}

          {currentEnc &&
            !["DISCHARGED", "COMPLETED", "CONVERTED_TO_IPD", "CANCELLED"].includes(
              currentEnc.clinical_status_code
            ) && (
              <button
                type="button"
                onClick={onOpenDischargeModal}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 text-white text-xs font-bold hover:bg-emerald-700"
              >
                <CheckCircle2 className="w-3.5 h-3.5" />
                {currentEnc.encounter_mode === "IPD" ? "Discharge IPD" : "Complete OPD"}
              </button>
            )}

          {selectedEncounterId && (
            <>
              <button
                type="button"
                onClick={onOpenNoteModal}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-slate-800 text-xs font-semibold hover:bg-slate-50"
              >
                <FilePlus2 className="w-3.5 h-3.5 text-blue-600" /> Add Clinical Note
              </button>

              <button
                type="button"
                onClick={onOpenDocuments}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-slate-800 text-xs font-semibold hover:bg-slate-50"
              >
                <UploadCloud className="w-3.5 h-3.5 text-indigo-600" /> Upload Documents
              </button>

              <button
                type="button"
                onClick={onOpenCareTeamModal}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-slate-800 text-xs font-semibold hover:bg-slate-50"
              >
                <Users className="w-3.5 h-3.5 text-teal-600" /> Care Team ({careTeam.length})
              </button>
            </>
          )}

          {encounters.length >= 2 && (
            <button
              type="button"
              onClick={onCompareVisits}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-slate-800 text-xs font-semibold hover:bg-slate-50"
            >
              <GitCompare className="w-3.5 h-3.5 text-purple-600" /> Compare Visits
            </button>
          )}
        </div>

        <form onSubmit={onSearchSubmit} className="flex items-center gap-1.5 w-full lg:w-80">
          <div className="relative flex-1">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2.5" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => onSearchQueryChange(e.target.value)}
              placeholder="Search across all patient records..."
              className="w-full border border-slate-300 rounded-lg pl-8 pr-7 py-1.5 text-xs focus:outline-none focus:border-blue-600"
            />
            {searchQuery && (
              <button
                type="button"
                onClick={onClearSearch}
                className="absolute right-2 top-2 text-slate-400 hover:text-slate-700"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
          <button
            type="submit"
            disabled={searching}
            className="px-3 py-1.5 rounded-lg bg-slate-800 text-white text-xs font-semibold hover:bg-slate-900"
          >
            {searching ? "..." : "Find"}
          </button>
        </form>
      </div>

      {searchHits !== null && (
        <div className="rounded-xl border border-blue-200 bg-blue-50/50 p-3 space-y-2">
          <div className="flex items-center justify-between text-xs font-bold text-slate-900">
            <span>
              In-Patient Search Results for "{searchQuery}" ({searchHits.length})
            </span>
            <button type="button" onClick={onClearSearch} className="text-slate-500 hover:text-slate-800">
              Close
            </button>
          </div>
          {searchHits.length === 0 ? (
            <p className="text-xs text-slate-600">
              No matching clinical facts, notes, labs, or documents for this patient.
            </p>
          ) : (
            <div className="max-h-56 overflow-y-auto space-y-1.5">
              {searchHits.map((hit, idx) => (
                <div
                  key={idx}
                  onClick={() => onSelectSearchHit(hit)}
                  className="cursor-pointer rounded-lg bg-white border border-slate-200 px-3 py-2 hover:border-blue-400 transition-colors flex flex-wrap items-center justify-between gap-2 text-xs"
                >
                  <div className="space-y-0.5">
                    <div className="flex items-center gap-2">
                      <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-700 font-mono text-[10px] font-bold uppercase">
                        {hit.kind} • {hit.category}
                      </span>
                      {hit.is_ai_summary && (
                        <span className="px-1.5 py-0.5 rounded bg-amber-100 text-amber-900 font-bold text-[10px]">
                          [AI-GENERATED SUMMARY]
                        </span>
                      )}
                      <span className="text-[11px] text-slate-500">
                        {hit.date ? String(hit.date).slice(0, 10) : "Undated"} • Enc #{hit.encounter_id}
                      </span>
                    </div>
                    <p className="text-slate-800 font-medium">{hit.snippet}</p>
                  </div>
                  <span className="text-[10px] font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                    {hit.review_status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
