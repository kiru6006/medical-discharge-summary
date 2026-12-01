import React, { useEffect, useMemo, useState } from "react";
import { useLocation, useNavigate, useParams, useSearchParams } from "react-router-dom";
import {
  AlertCircle,
  AlertTriangle,
  ArrowRightLeft,
  BedDouble,
  Calendar,
  CheckCircle2,
  Edit3,
  FilePlus2,
  FileText,
  GitCompare,
  Lock,
  Plus,
  Search,
  ShieldAlert,
  Sparkles,
  Stethoscope,
  UploadCloud,
  Users,
  X,
} from "lucide-react";
import { api } from "@/services/api";
import {
  AuditLog as AuditLogType,
  ClinicalNoteItem,
  DemoClinicianAccount,
  DischargeSummary,
  DocumentItem,
  Medication,
  Patient360CategoryItem,
  Patient360Overview,
  PatientSearchHit,
  TimelineEvent,
} from "@/types";
import { CriticalAlertsBar } from "@/components/summary/CriticalAlertsBar";
import { SummaryView } from "@/components/summary/SummaryView";
import { UploadZone } from "@/components/documents/UploadZone";
import { DocumentList } from "@/components/documents/DocumentList";
import { MedTable } from "@/components/medications/MedTable";
import { TimelineView } from "@/components/timeline/TimelineView";
import { AuditLog } from "@/components/audit/AuditLog";
import { ExaminationForm } from "@/components/examination/ExaminationForm";
import { MedicalHistoryView } from "@/components/history/MedicalHistoryView";
import { LabSummaryView } from "@/components/summary/LabSummaryView";
import { ClinicalDocumentUpload } from "@/components/clinical-intelligence/ClinicalDocumentUpload";
import { ExtractedInformationWorkspace } from "@/components/clinical-intelligence/ExtractedInformationWorkspace";
import { DailyAssessmentView } from "@/components/clinical-intelligence/DailyAssessmentView";
import { PhysicianReviewQueue } from "@/components/clinical-intelligence/PhysicianReviewQueue";
import { FactualityVerificationView } from "@/components/clinical-intelligence/FactualityVerificationView";
import { LongitudinalTrendsPanel } from "@/components/patient360/LongitudinalTrendsPanel";
import {
  CareTeamModal,
  ClinicalNoteModal,
  CompleteOrDischargeModal,
  ConvertOpdToIpdModal,
} from "@/components/patient360/Patient360Modals";
import { Button } from "@/components/ui/button";

const LEGACY_TAB_TO_CATEGORY: Record<string, string> = {
  overview: "overview",
  summary: "discharge_followup",
  documents: "clinical_documents",
  extracted: "clinical_documents",
  daily: "daily_clinical_assessment",
  review: "physician_review",
  verification: "ai_verification",
  labs: "laboratory_investigations",
  exam: "vitals",
  history: "past_medical_history",
  medications: "medications",
  timeline: "longitudinal_timeline",
  audit: "physician_review",
};

export const PatientDetailPage: React.FC = () => {
  const { mrn, encounterId: routeEncounterId, category: routeCategory } = useParams<{
    mrn: string;
    encounterId?: string;
    category?: string;
  }>();
  const [searchParams] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();

  const resolveInitialCategory = (): string => {
    if (routeCategory) return routeCategory;
    if (location.pathname.endsWith("/documents")) return "clinical_documents";
    if (location.pathname.endsWith("/timeline")) return "longitudinal_timeline";
    if (location.pathname.endsWith("/summary-report")) return "discharge_followup";
    if (location.pathname.endsWith("/verification")) return "ai_verification";
    const legacyTab = searchParams.get("tab");
    if (legacyTab && LEGACY_TAB_TO_CATEGORY[legacyTab]) {
      return LEGACY_TAB_TO_CATEGORY[legacyTab];
    }
    return "overview";
  };

  const [overview, setOverview] = useState<Patient360Overview | null>(null);
  const [categories, setCategories] = useState<Patient360CategoryItem[]>([]);
  const [selectedEncounterId, setSelectedEncounterId] = useState<number | null>(
    routeEncounterId
      ? Number(routeEncounterId)
      : searchParams.get("encounterId")
      ? Number(searchParams.get("encounterId"))
      : null
  );
  const [activeCategory, setActiveCategory] = useState<string>(resolveInitialCategory);
  const [categoryViewMode, setCategoryViewMode] = useState<"summary" | "detailed">("summary");

  // Supporting encounter artifacts for embedded workspaces
  const [currentSummary, setCurrentSummary] = useState<DischargeSummary | null>(null);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [medications, setMedications] = useState<Medication[]>([]);
  const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
  const [notes, setNotes] = useState<ClinicalNoteItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogType[]>([]);
  const [noteTemplates, setNoteTemplates] = useState<
    Array<{ code: string; label: string; default_category: string }>
  >([]);
  const [demoAccounts, setDemoAccounts] = useState<DemoClinicianAccount[]>([]);

  // Search within Patient 360
  const [searchQuery, setSearchQuery] = useState("");
  const [searchHits, setSearchHits] = useState<PatientSearchHit[] | null>(null);
  const [searching, setSearching] = useState(false);

  // Modals
  const [showConvertModal, setShowConvertModal] = useState(false);
  const [showDischargeModal, setShowDischargeModal] = useState(false);
  const [showNoteModal, setShowNoteModal] = useState(false);
  const [amendNoteTarget, setAmendNoteTarget] = useState<ClinicalNoteItem | null>(null);
  const [showCareTeamModal, setShowCareTeamModal] = useState(false);
  const [generatingCatSummary, setGeneratingCatSummary] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setActiveCategory(resolveInitialCategory());
  }, [routeCategory, location.pathname]);

  const loadWorkspace = async (targetEncId?: number | null) => {
    if (!mrn) return;
    setLoading(true);
    setError(null);
    try {
      const effectiveEncId = targetEncId ?? selectedEncounterId ?? undefined;
      const [ov, cats, tmplRes, accts] = await Promise.all([
        api.getPatient360Overview(mrn, effectiveEncId),
        api.getPatient360Categories(mrn, effectiveEncId),
        api.getNoteTemplates().catch(() => ({ templates: [], categories_360: [] })),
        api.getDemoAccounts().catch(() => []),
      ]);
      setOverview(ov);
      setCategories(cats);
      if (tmplRes.templates?.length) setNoteTemplates(tmplRes.templates);
      setDemoAccounts(accts);

      const resolvedEncId = ov.current_encounter?.id || ov.encounters[0]?.id || null;
      setSelectedEncounterId(resolvedEncId);
      if (resolvedEncId) {
        await loadEncounterSupportingData(resolvedEncId, ov.current_encounter?.discharge_summary_id);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load Patient 360° workspace");
    } finally {
      setLoading(false);
    }
  };

  const loadEncounterSupportingData = async (encId: number, summaryId?: number | null) => {
    try {
      const [docs, meds, tl, encNotes, logs] = await Promise.all([
        api.getEncounterDocuments(encId).catch(() => []),
        api.getEncounterMedications(encId).catch(() => []),
        api.getEncounterTimeline(encId).catch(() => []),
        api.getEncounterNotes(encId).catch(() => []),
        api.getAuditLogs(1, 25).catch(() => ({ items: [] })),
      ]);
      setDocuments(docs);
      setMedications(meds);
      setTimeline(tl);
      setNotes(encNotes);
      setAuditLogs((logs as any).items || []);

      if (summaryId) {
        const sumData = await api.getSummary(summaryId).catch(() => null);
        setCurrentSummary(sumData);
      } else {
        const enc = await api.getEncounter(encId).catch(() => null);
        if (enc && (enc as any).discharge_summary_id) {
          const sumData = await api.getSummary((enc as any).discharge_summary_id).catch(() => null);
          setCurrentSummary(sumData);
        } else {
          setCurrentSummary(null);
        }
      }
    } catch (err) {
      console.error("Supporting encounter load error:", err);
    }
  };

  useEffect(() => {
    loadWorkspace(routeEncounterId ? Number(routeEncounterId) : selectedEncounterId);
    const onAuthChanged = () => loadWorkspace(selectedEncounterId);
    window.addEventListener("cardio-auth-changed", onAuthChanged);
    return () => window.removeEventListener("cardio-auth-changed", onAuthChanged);
  }, [mrn, routeEncounterId]);

  const handleSelectEncounter = async (encId: number) => {
    setSelectedEncounterId(encId);
    await loadWorkspace(encId);
  };

  const handleInPatientSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!mrn || !searchQuery.trim()) {
      setSearchHits(null);
      return;
    }
    setSearching(true);
    try {
      const hits = await api.searchPatient360(mrn, searchQuery.trim());
      setSearchHits(hits);
    } catch {
      setSearchHits([]);
    } finally {
      setSearching(false);
    }
  };

  const groupedCategories = useMemo(() => {
    const map = new Map<string, Patient360CategoryItem[]>();
    for (const c of categories) {
      const list = map.get(c.group) || [];
      list.push(c);
      map.set(c.group, list);
    }
    return Array.from(map.entries());
  }, [categories]);

  const selectedCategoryObj = useMemo(
    () => categories.find((c) => c.id === activeCategory) || null,
    [categories, activeCategory]
  );

  const categoryNotes = useMemo(() => {
    if (!selectedCategoryObj || selectedCategoryObj.master_codes.length === 0) return notes;
    return notes.filter((n) => selectedCategoryObj.master_codes.includes(n.master_category));
  }, [notes, selectedCategoryObj]);

  const handleGenerateCategorySummary = async () => {
    if (!selectedEncounterId || !selectedCategoryObj?.master_codes[0]) return;
    setGeneratingCatSummary(true);
    try {
      await api.generateClinicalSummary(
        selectedEncounterId,
        "category",
        selectedCategoryObj.master_codes[0]
      );
      await loadWorkspace(selectedEncounterId);
    } catch (err) {
      console.error("Category summary error:", err);
    } finally {
      setGeneratingCatSummary(false);
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center p-16">
        <div className="h-10 w-10 animate-spin rounded-full border-4 border-blue-600 border-t-transparent mb-3" />
        <p className="text-sm font-semibold text-slate-700">Loading Patient 360° Clinical Workspace...</p>
      </div>
    );
  }

  if (error || !overview) {
    const isForbidden = (error || "").toLowerCase().includes("authorized") || (error || "").includes("403");
    return (
      <div className="rounded-2xl border border-rose-200 bg-rose-50/70 p-12 text-center max-w-xl mx-auto mt-8">
        {isForbidden ? (
          <Lock className="mx-auto h-12 w-12 text-rose-600 mb-3" />
        ) : (
          <AlertCircle className="mx-auto h-12 w-12 text-rose-500 mb-3" />
        )}
        <h2 className="text-lg font-bold text-rose-950">
          {isForbidden ? "Access Restricted (403 Authorization Enforced)" : "Patient Record Unavailable"}
        </h2>
        <p className="text-xs text-rose-800 mt-1.5">
          {error || "Could not retrieve patient record."}
        </p>
        <Button onClick={() => navigate("/dashboard")} className="mt-5" variant="outline">
          Return to Physician Dashboard
        </Button>
      </div>
    );
  }

  const { patient, current_encounter: currentEnc, encounters, care_team: careTeam } = overview;
  const provenanceColor =
    patient.data_source === "MANUAL_ENTRY"
      ? "bg-emerald-50 text-emerald-700 border-emerald-200"
      : patient.data_source === "PUBLIC_DATASET"
      ? "bg-purple-50 text-purple-700 border-purple-200"
      : "bg-amber-50 text-amber-800 border-amber-200";

  return (
    <div className="space-y-4 pb-12">
      {/* Persistent Patient 360° Header */}
      <div className="bg-white border border-slate-200 rounded-2xl p-4 sm:p-5 shadow-sm space-y-4">
        <div className="flex flex-col xl:flex-row xl:items-center xl:justify-between gap-4">
          {/* Patient Identity */}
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
                  onClick={() => handleSelectEncounter(currentEnc.referring_encounter_id!)}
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

          {/* Encounter Switcher */}
          <div className="flex flex-wrap items-center gap-2">
            <label className="text-xs font-semibold text-slate-600">Encounter:</label>
            <select
              value={selectedEncounterId || ""}
              onChange={(e) => handleSelectEncounter(Number(e.target.value))}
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

        {/* Clinical Actions & Global Patient Search */}
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3 pt-3 border-t border-slate-100">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => navigate(`/patients/${patient.mrn}/encounters/new`)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-bold hover:bg-blue-700"
            >
              <Plus className="w-3.5 h-3.5" /> New Encounter
            </button>

            {currentEnc?.encounter_mode === "OPD" &&
              currentEnc.clinical_status_code !== "CONVERTED_TO_IPD" && (
                <button
                  type="button"
                  onClick={() => setShowConvertModal(true)}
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
                  onClick={() => setShowDischargeModal(true)}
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
                  onClick={() => {
                    setAmendNoteTarget(null);
                    setShowNoteModal(true);
                  }}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-slate-800 text-xs font-semibold hover:bg-slate-50"
                >
                  <FilePlus2 className="w-3.5 h-3.5 text-blue-600" /> Add Clinical Note
                </button>

                <button
                  type="button"
                  onClick={() => setActiveCategory("clinical_documents")}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-slate-800 text-xs font-semibold hover:bg-slate-50"
                >
                  <UploadCloud className="w-3.5 h-3.5 text-indigo-600" /> Upload Documents
                </button>

                <button
                  type="button"
                  onClick={() => setShowCareTeamModal(true)}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-slate-800 text-xs font-semibold hover:bg-slate-50"
                >
                  <Users className="w-3.5 h-3.5 text-teal-600" /> Care Team ({careTeam.length})
                </button>
              </>
            )}

            {encounters.length >= 2 && (
              <button
                type="button"
                onClick={() => navigate(`/patients/${patient.mrn}/compare`)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-slate-800 text-xs font-semibold hover:bg-slate-50"
              >
                <GitCompare className="w-3.5 h-3.5 text-purple-600" /> Compare Visits
              </button>
            )}
          </div>

          {/* Global In-Patient Search */}
          <form onSubmit={handleInPatientSearch} className="flex items-center gap-1.5 w-full lg:w-80">
            <div className="relative flex-1">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2.5" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => {
                  setSearchQuery(e.target.value);
                  if (!e.target.value.trim()) setSearchHits(null);
                }}
                placeholder="Search across all patient records..."
                className="w-full border border-slate-300 rounded-lg pl-8 pr-7 py-1.5 text-xs focus:outline-none focus:border-blue-600"
              />
              {searchQuery && (
                <button
                  type="button"
                  onClick={() => {
                    setSearchQuery("");
                    setSearchHits(null);
                  }}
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

        {/* Search Results Drawer */}
        {searchHits !== null && (
          <div className="rounded-xl border border-blue-200 bg-blue-50/50 p-3 space-y-2">
            <div className="flex items-center justify-between text-xs font-bold text-slate-900">
              <span>
                In-Patient Search Results for "{searchQuery}" ({searchHits.length})
              </span>
              <button
                type="button"
                onClick={() => setSearchHits(null)}
                className="text-slate-500 hover:text-slate-800"
              >
                Close
              </button>
            </div>
            {searchHits.length === 0 ? (
              <p className="text-xs text-slate-600">No matching clinical facts, notes, labs, or documents for this patient.</p>
            ) : (
              <div className="max-h-56 overflow-y-auto space-y-1.5">
                {searchHits.map((hit, idx) => (
                  <div
                    key={idx}
                    onClick={() => {
                      if (hit.encounter_id && hit.encounter_id !== selectedEncounterId) {
                        handleSelectEncounter(hit.encounter_id);
                      }
                      const matchingCat = categories.find(
                        (c) => c.id === hit.category || c.master_codes.includes(hit.category)
                      );
                      if (matchingCat) setActiveCategory(matchingCat.id);
                      setSearchHits(null);
                    }}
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

      {/* Critical Alerts Bar if Summary has Critical Flags */}
      {currentSummary?.critical_alerts && currentSummary.critical_alerts.length > 0 && (
        <CriticalAlertsBar
          alerts={currentSummary.critical_alerts}
          onAlertClick={() => setActiveCategory("discharge_followup")}
        />
      )}

      {/* Mobile Category Selector (Responsive <= lg) */}
      <div className="lg:hidden bg-white border border-slate-200 rounded-xl p-3 shadow-sm">
        <label className="block text-[11px] font-bold uppercase text-slate-500 mb-1">
          Patient 360° Clinical Category (31 Sections)
        </label>
        <select
          value={activeCategory}
          onChange={(e) => setActiveCategory(e.target.value)}
          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-xs font-semibold text-slate-900"
        >
          {groupedCategories.map(([groupName, items]) => (
            <optgroup key={groupName} label={groupName}>
              {items.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.order}. {c.label} {c.fact_count > 0 ? `(${c.fact_count})` : ""}
                </option>
              ))}
            </optgroup>
          ))}
        </select>
      </div>

      {/* Main Split Workspace: 31-Category Sidebar + Active Clinical Panel */}
      <div className="flex flex-col lg:flex-row gap-5 items-start">
        {/* Desktop Grouped Category Navigation */}
        <aside className="hidden lg:block w-72 shrink-0 bg-white border border-slate-200 rounded-2xl p-3 shadow-sm max-h-[calc(100vh-140px)] overflow-y-auto sticky top-4 space-y-4">
          {groupedCategories.map(([groupName, items]) => (
            <div key={groupName} className="space-y-1">
              <div className="px-2.5 text-[10px] font-extrabold uppercase tracking-wider text-slate-400">
                {groupName}
              </div>
              {items.map((cat) => {
                const active = activeCategory === cat.id;
                return (
                  <button
                    key={cat.id}
                    type="button"
                    onClick={() => setActiveCategory(cat.id)}
                    className={`w-full flex items-center justify-between gap-2 px-2.5 py-2 rounded-lg text-left text-xs transition-colors ${
                      active
                        ? "bg-blue-600 text-white font-bold shadow-sm"
                        : cat.has_data || ["overview", "clinical_documents", "longitudinal_timeline", "ai_verification", "physician_review"].includes(cat.id)
                        ? "text-slate-800 hover:bg-slate-100 font-medium"
                        : "text-slate-400 hover:bg-slate-50"
                    }`}
                  >
                    <span className="truncate">
                      <span className={active ? "text-blue-200 mr-1" : "text-slate-400 mr-1"}>
                        {cat.order}.
                      </span>
                      {cat.label}
                    </span>
                    <span className="flex items-center gap-1 shrink-0">
                      {cat.pending_review_count > 0 && (
                        <span
                          title={`${cat.pending_review_count} pending review`}
                          className={`w-2 h-2 rounded-full ${active ? "bg-amber-300" : "bg-amber-500"}`}
                        />
                      )}
                      {cat.fact_count > 0 && (
                        <span
                          className={`px-1.5 py-0.2 rounded text-[10px] font-bold ${
                            active ? "bg-blue-700 text-white" : "bg-slate-100 text-slate-700"
                          }`}
                        >
                          {cat.fact_count}
                        </span>
                      )}
                    </span>
                  </button>
                );
              })}
            </div>
          ))}
        </aside>

        {/* Right Clinical Content Area */}
        <main className="flex-1 min-w-0 w-full space-y-5">
          {/* 1. OVERVIEW CATEGORY */}
          {activeCategory === "overview" && (
            <div className="space-y-5">
              {/* Current Encounter Snapshot + Clinical Background */}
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
                            ? ` • Follow-up: ${String(
                                currentEnc.outpatient_details.follow_up_date
                              ).slice(0, 10)}`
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
                    <span className="text-[11px] text-slate-500">
                      {encounters.length} Total Encounter(s)
                    </span>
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

              {/* Latest Dated Clinical Measurements (Strict Temporal Provenance) */}
              <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-bold text-slate-900">
                    Latest Documented Clinical Measurements (With Exact Date & Encounter Source)
                  </h3>
                  <button
                    type="button"
                    onClick={() => setActiveCategory("longitudinal_timeline")}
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
                        <div className="text-[11px] font-semibold text-slate-500 truncate">
                          {m.metric}
                        </div>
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

              {/* Manual Clinical Notes in Current Encounter */}
              <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-bold text-slate-900">
                    Encounter Clinical Notes & Amendments ({notes.length})
                  </h3>
                  {selectedEncounterId && (
                    <button
                      type="button"
                      onClick={() => {
                        setAmendNoteTarget(null);
                        setShowNoteModal(true);
                      }}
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
                            <span className="text-[11px] text-slate-500">
                              Cat {n.master_category}
                            </span>
                          </div>
                          <div className="flex items-center gap-2 text-[11px] text-slate-500">
                            <span>
                              {n.author_name} ({n.professional_role}) •{" "}
                              {String(n.event_datetime).slice(0, 16).replace("T", " ")}
                            </span>
                            {n.note_status === "FINALIZED" && (
                              <button
                                type="button"
                                onClick={() => {
                                  setAmendNoteTarget(n);
                                  setShowNoteModal(true);
                                }}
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

              {/* 31-Category Availability Matrix */}
              <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-3">
                <h3 className="text-sm font-bold text-slate-900">
                  Patient 360° Clinical Category Coverage
                </h3>
                <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-4 gap-2.5">
                  {categories
                    .filter((c) => c.id !== "overview")
                    .map((c) => (
                      <button
                        key={c.id}
                        type="button"
                        onClick={() => setActiveCategory(c.id)}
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
          )}

          {/* 2. SPECIALIZED WORKSPACE: CLINICAL DOCUMENTS */}
          {activeCategory === "clinical_documents" && selectedEncounterId && (
            <div className="space-y-6">
              <ClinicalDocumentUpload
                encounterId={selectedEncounterId}
                onUpdated={() => loadWorkspace(selectedEncounterId)}
              />
              <UploadZone
                encounterId={selectedEncounterId}
                onUploaded={() => loadWorkspace(selectedEncounterId)}
              />
              <DocumentList
                documents={documents}
                onDeleted={() => loadWorkspace(selectedEncounterId)}
                onUpdated={() => loadWorkspace(selectedEncounterId)}
              />
              <ExtractedInformationWorkspace encounterId={selectedEncounterId} />
            </div>
          )}

          {/* 3. SPECIALIZED WORKSPACE: LONGITUDINAL TIMELINE & NUMERIC TRENDS */}
          {activeCategory === "longitudinal_timeline" && (
            <div className="space-y-6">
              <LongitudinalTrendsPanel
                mrn={patient.mrn}
                selectedEncounterId={selectedEncounterId}
              />
              {timeline.length > 0 && <TimelineView events={timeline} />}
            </div>
          )}

          {/* 4. SPECIALIZED WORKSPACE: DAILY MULTIDISCIPLINARY ASSESSMENT */}
          {activeCategory === "daily_clinical_assessment" && selectedEncounterId && (
            <DailyAssessmentView encounterId={selectedEncounterId} />
          )}

          {/* 5. SPECIALIZED WORKSPACE: AI VERIFICATION */}
          {activeCategory === "ai_verification" && selectedEncounterId && (
            <div className="space-y-6">
              <FactualityVerificationView summaryId={currentSummary?.id ?? null} />
              <SummaryView
                encounterId={selectedEncounterId}
                encounterType={currentEnc?.encounter_type}
                onSummaryLoaded={(sum) => setCurrentSummary(sum)}
              />
            </div>
          )}

          {/* 6. SPECIALIZED WORKSPACE: PHYSICIAN REVIEW & AUDIT */}
          {activeCategory === "physician_review" && selectedEncounterId && (
            <div className="space-y-6">
              <PhysicianReviewQueue encounterId={selectedEncounterId} />
              <AuditLog logs={auditLogs} />
            </div>
          )}

          {/* 7. STANDARD CLINICAL CATEGORIES (Summary View + Detailed View + Domain Modules) */}
          {selectedCategoryObj &&
            ![
              "overview",
              "clinical_documents",
              "longitudinal_timeline",
              "daily_clinical_assessment",
              "ai_verification",
              "physician_review",
            ].includes(activeCategory) && (
              <div className="space-y-5">
                {/* Category Header with Summary vs Detailed View Switch */}
                <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
                    <div>
                      <div className="text-[11px] font-bold uppercase text-blue-600">
                        {selectedCategoryObj.group} • Master Code(s):{" "}
                        {selectedCategoryObj.master_codes.join(", ") || "HIS"}
                      </div>
                      <h2 className="text-lg font-bold text-slate-900">
                        {selectedCategoryObj.order}. {selectedCategoryObj.label}
                      </h2>
                    </div>

                    <div className="flex items-center gap-2">
                      <div className="inline-flex rounded-xl border border-slate-200 bg-slate-100 p-1">
                        <button
                          type="button"
                          onClick={() => setCategoryViewMode("summary")}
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
                          onClick={() => setCategoryViewMode("detailed")}
                          className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-colors ${
                            categoryViewMode === "detailed"
                              ? "bg-white text-indigo-700 shadow-sm"
                              : "text-slate-600 hover:text-slate-900"
                          }`}
                        >
                          Detailed View ({selectedCategoryObj.detailed_records.length})
                        </button>
                      </div>

                      {selectedCategoryObj.has_data && selectedCategoryObj.master_codes.length > 0 && (
                        <button
                          type="button"
                          disabled={generatingCatSummary}
                          onClick={handleGenerateCategorySummary}
                          className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-blue-50 text-blue-700 border border-blue-200 text-xs font-bold hover:bg-blue-100"
                        >
                          <Sparkles className="w-3.5 h-3.5" />
                          {generatingCatSummary ? "Synthesizing..." : "Refresh Summary"}
                        </button>
                      )}
                    </div>
                  </div>

                  {/* SUMMARY VIEW */}
                  {categoryViewMode === "summary" ? (
                    <div className="space-y-3">
                      {!selectedCategoryObj.has_data && categoryNotes.length === 0 ? (
                        <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center text-xs font-medium text-slate-600">
                          No information documented for the selected encounter.
                        </div>
                      ) : (
                        <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 text-xs text-slate-800 leading-relaxed whitespace-pre-wrap">
                          {selectedCategoryObj.summary_text}
                        </div>
                      )}

                      {selectedCategoryObj.conflicting_count > 0 && (
                        <div className="flex items-center gap-2 p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-900 font-semibold">
                          <AlertTriangle className="w-4 h-4 text-rose-600" />
                          {selectedCategoryObj.conflicting_count} conflicting clinical observation(s) flagged in this category — inspect Detailed View for source comparison.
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
                    /* DETAILED VIEW */
                    <div className="space-y-3">
                      {selectedCategoryObj.detailed_records.length === 0 ? (
                        <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center text-xs font-medium text-slate-600">
                          No information documented for the selected encounter.
                        </div>
                      ) : (
                        <div className="space-y-2.5">
                          {selectedCategoryObj.detailed_records.map((rec: any, idx) => (
                            <div
                              key={idx}
                              className="rounded-xl border border-slate-200 p-3.5 bg-white hover:border-blue-300 transition-colors space-y-1.5 text-xs"
                            >
                              <div className="flex flex-wrap items-center justify-between gap-2">
                                <span className="font-bold text-slate-900">
                                  {rec.fact_label || rec.label || rec.title || rec.drug_name || rec.test_name || `Record #${idx + 1}`}
                                </span>
                                <div className="flex items-center gap-1.5">
                                  {(rec.clinical_event_date || rec.date) && (
                                    <span className="inline-flex items-center gap-1 font-mono text-[11px] text-slate-500">
                                      <Calendar className="w-3 h-3" />
                                      {String(rec.clinical_event_date || rec.date).slice(0, 10)}
                                    </span>
                                  )}
                                  {(rec.human_review_status || rec.review_status) && (
                                    <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-[10px] font-bold">
                                      {rec.human_review_status || rec.review_status}
                                    </span>
                                  )}
                                </div>
                              </div>

                              {(rec.normalized_value || rec.original_value || rec.value) && (
                                <div className="text-slate-800">
                                  <strong>Value:</strong>{" "}
                                  {rec.normalized_value || rec.original_value || rec.value}{" "}
                                  {rec.normalized_unit || rec.original_unit || rec.unit || ""}
                                </div>
                              )}

                              {rec.original_text && (
                                <div className="p-2 rounded bg-slate-50 border border-slate-100 font-mono text-[11px] text-slate-700">
                                  "{rec.original_text}"
                                </div>
                              )}

                              {rec.content && (
                                <p className="text-slate-700 whitespace-pre-wrap">{rec.content}</p>
                              )}

                              <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-500">
                                {(rec.source_author || rec.source) && (
                                  <span>Source: {rec.source_author || rec.source}</span>
                                )}
                                {rec.professional_role && <span>Role: {rec.professional_role}</span>}
                                {rec.document_id && (
                                  <span className="inline-flex items-center gap-1 text-blue-700">
                                    <FileText className="w-3 h-3" /> Doc #{rec.document_id}
                                  </span>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>

                {/* Embedded Specialized Domain Views */}
                {activeCategory === "laboratory_investigations" && selectedEncounterId && (
                  <LabSummaryView encounterId={selectedEncounterId} />
                )}
                {activeCategory === "vitals" && selectedEncounterId && (
                  <ExaminationForm
                    encounterId={selectedEncounterId}
                    onSaved={() => loadWorkspace(selectedEncounterId)}
                  />
                )}
                {activeCategory === "past_medical_history" && (
                  <MedicalHistoryView mrn={patient.mrn} />
                )}
                {activeCategory === "medications" && selectedEncounterId && (
                  <MedTable
                    medications={medications}
                    onUpdated={() => loadWorkspace(selectedEncounterId)}
                  />
                )}
                {activeCategory === "discharge_followup" && selectedEncounterId && (
                  <SummaryView
                    encounterId={selectedEncounterId}
                    encounterType={currentEnc?.encounter_type}
                    onSummaryLoaded={(sum) => setCurrentSummary(sum)}
                  />
                )}
              </div>
            )}
        </main>
      </div>

      {/* Modals */}
      {showConvertModal && selectedEncounterId && (
        <ConvertOpdToIpdModal
          encounterId={selectedEncounterId}
          onClose={() => setShowConvertModal(false)}
          onConverted={async (newIpdId) => {
            setShowConvertModal(false);
            setSelectedEncounterId(newIpdId);
            await loadWorkspace(newIpdId);
          }}
        />
      )}

      {showDischargeModal && selectedEncounterId && currentEnc && (
        <CompleteOrDischargeModal
          encounterId={selectedEncounterId}
          mode={currentEnc.encounter_mode}
          onClose={() => setShowDischargeModal(false)}
          onUpdated={async () => {
            setShowDischargeModal(false);
            await loadWorkspace(selectedEncounterId);
          }}
        />
      )}

      {showNoteModal && selectedEncounterId && (
        <ClinicalNoteModal
          encounterId={selectedEncounterId}
          amendTarget={amendNoteTarget}
          templates={noteTemplates}
          onClose={() => {
            setShowNoteModal(false);
            setAmendNoteTarget(null);
          }}
          onSaved={async () => {
            setShowNoteModal(false);
            setAmendNoteTarget(null);
            await loadWorkspace(selectedEncounterId);
          }}
        />
      )}

      {showCareTeamModal && selectedEncounterId && (
        <CareTeamModal
          encounterId={selectedEncounterId}
          members={careTeam}
          accounts={demoAccounts}
          onClose={() => setShowCareTeamModal(false)}
          onUpdated={async () => {
            await loadWorkspace(selectedEncounterId);
          }}
        />
      )}
    </div>
  );
};
