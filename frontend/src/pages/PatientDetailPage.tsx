import React, { useEffect, useMemo, useState } from "react";
import { useLocation, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { AlertCircle, Lock } from "lucide-react";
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
import { TimelineView } from "@/components/timeline/TimelineView";
import { AuditLog } from "@/components/audit/AuditLog";
import { ClinicalDocumentUpload } from "@/components/clinical-intelligence/ClinicalDocumentUpload";
import { ExtractedInformationWorkspace } from "@/components/clinical-intelligence/ExtractedInformationWorkspace";
import { DailyAssessmentView } from "@/components/clinical-intelligence/DailyAssessmentView";
import { PhysicianReviewQueue } from "@/components/clinical-intelligence/PhysicianReviewQueue";
import { FactualityVerificationView } from "@/components/clinical-intelligence/FactualityVerificationView";
import { LongitudinalTrendsPanel } from "@/components/patient360/LongitudinalTrendsPanel";
import { PatientHeader360 } from "@/components/patient360/PatientHeader360";
import { CategorySidebar360 } from "@/components/patient360/CategorySidebar360";
import { OverviewPanel360 } from "@/components/patient360/OverviewPanel360";
import { CategoryPanel360 } from "@/components/patient360/CategoryPanel360";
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

const SPECIALIZED_CATEGORIES = new Set([
  "overview",
  "clinical_documents",
  "longitudinal_timeline",
  "daily_clinical_assessment",
  "ai_verification",
  "physician_review",
]);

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

  const [searchQuery, setSearchQuery] = useState("");
  const [searchHits, setSearchHits] = useState<PatientSearchHit[] | null>(null);
  const [searching, setSearching] = useState(false);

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

  const loadEncounterSupportingData = async (encId: number, summaryId?: number | null) => {
    try {
      const [docs, meds, tl, encNotes, logs] = await Promise.all([
        api.getEncounterDocuments(encId).catch(() => []),
        api.getEncounterMedications(encId).catch(() => []),
        api.getEncounterTimeline(encId).catch(() => []),
        api.getEncounterNotes(encId).catch(() => []),
        api.getAuditLogs(1, 25).catch(() => ({ items: [] as AuditLogType[] })),
      ]);
      setDocuments(docs);
      setMedications(meds);
      setTimeline(tl);
      setNotes(encNotes);
      setAuditLogs(logs.items || []);

      if (summaryId) {
        const sumData = await api.getSummary(summaryId).catch(() => null);
        setCurrentSummary(sumData);
      } else {
        const enc = await api.getEncounter(encId).catch(() => null);
        const encSumId = enc?.discharge_summary_id;
        setCurrentSummary(encSumId ? await api.getSummary(encSumId).catch(() => null) : null);
      }
    } catch (err) {
      console.error("Supporting encounter load error:", err);
    }
  };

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
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to load Patient 360° workspace");
    } finally {
      setLoading(false);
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
      setSearchHits(await api.searchPatient360(mrn, searchQuery.trim()));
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
    const isForbidden =
      (error || "").toLowerCase().includes("authorized") || (error || "").includes("403");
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
        <p className="text-xs text-rose-800 mt-1.5">{error || "Could not retrieve patient record."}</p>
        <Button onClick={() => navigate("/dashboard")} className="mt-5" variant="outline">
          Return to Physician Dashboard
        </Button>
      </div>
    );
  }

  const { patient, current_encounter: currentEnc, encounters, care_team: careTeam } = overview;

  return (
    <div className="space-y-4 pb-12">
      <PatientHeader360
        patient={patient}
        currentEnc={currentEnc}
        encounters={encounters}
        careTeam={careTeam}
        categories={categories}
        selectedEncounterId={selectedEncounterId}
        searchQuery={searchQuery}
        searchHits={searchHits}
        searching={searching}
        onSelectEncounter={handleSelectEncounter}
        onNewEncounter={() => navigate(`/patients/${patient.mrn}/encounters/new`)}
        onOpenConvertModal={() => setShowConvertModal(true)}
        onOpenDischargeModal={() => setShowDischargeModal(true)}
        onOpenNoteModal={() => {
          setAmendNoteTarget(null);
          setShowNoteModal(true);
        }}
        onOpenDocuments={() => setActiveCategory("clinical_documents")}
        onOpenCareTeamModal={() => setShowCareTeamModal(true)}
        onCompareVisits={() => navigate(`/patients/${patient.mrn}/compare`)}
        onSearchQueryChange={(val) => {
          setSearchQuery(val);
          if (!val.trim()) setSearchHits(null);
        }}
        onSearchSubmit={handleInPatientSearch}
        onClearSearch={() => {
          setSearchQuery("");
          setSearchHits(null);
        }}
        onSelectSearchHit={(hit) => {
          if (hit.encounter_id && hit.encounter_id !== selectedEncounterId) {
            handleSelectEncounter(hit.encounter_id);
          }
          const matchingCat = categories.find(
            (c) => c.id === hit.category || c.master_codes.includes(hit.category)
          );
          if (matchingCat) setActiveCategory(matchingCat.id);
          setSearchHits(null);
        }}
      />

      {currentSummary?.critical_alerts && currentSummary.critical_alerts.length > 0 && (
        <CriticalAlertsBar
          alerts={currentSummary.critical_alerts}
          onAlertClick={() => setActiveCategory("discharge_followup")}
        />
      )}

      <div className="flex flex-col lg:flex-row gap-5 items-start">
        <CategorySidebar360
          groupedCategories={groupedCategories}
          activeCategory={activeCategory}
          onSelectCategory={setActiveCategory}
        />

        <main className="flex-1 min-w-0 w-full space-y-5">
          {activeCategory === "overview" && (
            <OverviewPanel360
              overview={overview}
              categories={categories}
              notes={notes}
              selectedEncounterId={selectedEncounterId}
              onSelectCategory={setActiveCategory}
              onAuthorNote={() => {
                setAmendNoteTarget(null);
                setShowNoteModal(true);
              }}
              onAmendNote={(note) => {
                setAmendNoteTarget(note);
                setShowNoteModal(true);
              }}
            />
          )}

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

          {activeCategory === "longitudinal_timeline" && (
            <div className="space-y-6">
              <LongitudinalTrendsPanel
                mrn={patient.mrn}
                selectedEncounterId={selectedEncounterId}
              />
              {timeline.length > 0 && <TimelineView events={timeline} />}
            </div>
          )}

          {activeCategory === "daily_clinical_assessment" && selectedEncounterId && (
            <DailyAssessmentView encounterId={selectedEncounterId} />
          )}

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

          {activeCategory === "physician_review" && selectedEncounterId && (
            <div className="space-y-6">
              <PhysicianReviewQueue encounterId={selectedEncounterId} />
              <AuditLog logs={auditLogs} />
            </div>
          )}

          {selectedCategoryObj && !SPECIALIZED_CATEGORIES.has(activeCategory) && (
            <CategoryPanel360
              category={selectedCategoryObj}
              categoryViewMode={categoryViewMode}
              categoryNotes={categoryNotes}
              generatingCatSummary={generatingCatSummary}
              patientMrn={patient.mrn}
              selectedEncounterId={selectedEncounterId}
              currentEnc={currentEnc}
              medications={medications}
              onViewModeChange={setCategoryViewMode}
              onGenerateSummary={handleGenerateCategorySummary}
              onRefreshWorkspace={() => loadWorkspace(selectedEncounterId)}
              onSummaryLoaded={(sum) => setCurrentSummary(sum)}
            />
          )}
        </main>
      </div>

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
