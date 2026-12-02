import React, { Suspense, lazy, useEffect, useMemo, useState } from "react";
import { useLocation, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { AlertCircle, Lock } from "lucide-react";
import { api } from "@/services/api";
import { ClinicalNoteItem, DischargeSummary, Patient360CategoryItem, PatientSearchHit } from "@/types";
import { usePatient360 } from "@/hooks/usePatient360";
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

const LongitudinalTrendsPanel = lazy(() =>
  import("@/components/patient360/LongitudinalTrendsPanel").then((m) => ({
    default: m.LongitudinalTrendsPanel,
  }))
);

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

  const [selectedEncounterId, setSelectedEncounterId] = useState<number | null>(
    routeEncounterId
      ? Number(routeEncounterId)
      : searchParams.get("encounterId")
      ? Number(searchParams.get("encounterId"))
      : null
  );
  const [activeCategory, setActiveCategory] = useState<string>(resolveInitialCategory);
  const [categoryViewMode, setCategoryViewMode] = useState<"summary" | "detailed">("summary");
  const [loadedSummaryOverride, setLoadedSummaryOverride] = useState<DischargeSummary | null>(null);

  const [searchQuery, setSearchQuery] = useState("");
  const [searchHits, setSearchHits] = useState<PatientSearchHit[] | null>(null);
  const [searching, setSearching] = useState(false);

  const [showConvertModal, setShowConvertModal] = useState(false);
  const [showDischargeModal, setShowDischargeModal] = useState(false);
  const [showNoteModal, setShowNoteModal] = useState(false);
  const [amendNoteTarget, setAmendNoteTarget] = useState<ClinicalNoteItem | null>(null);
  const [showCareTeamModal, setShowCareTeamModal] = useState(false);
  const [generatingCatSummary, setGeneratingCatSummary] = useState(false);

  const {
    overview,
    categories,
    noteTemplates,
    demoAccounts,
    resolvedEncounterId,
    documents,
    medications,
    timeline,
    notes,
    auditLogs,
    summary,
    loading,
    error,
    refreshWorkspace,
  } = usePatient360(mrn, selectedEncounterId);

  const currentSummary = loadedSummaryOverride ?? summary;

  useEffect(() => {
    setActiveCategory(resolveInitialCategory());
  }, [routeCategory, location.pathname]);

  useEffect(() => {
    if (routeEncounterId) {
      setSelectedEncounterId(Number(routeEncounterId));
    }
  }, [routeEncounterId]);

  useEffect(() => {
    setLoadedSummaryOverride(null);
  }, [resolvedEncounterId, mrn]);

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
    if (!resolvedEncounterId || !selectedCategoryObj?.master_codes[0]) return;
    setGeneratingCatSummary(true);
    try {
      await api.generateClinicalSummary(
        resolvedEncounterId,
        "category",
        selectedCategoryObj.master_codes[0]
      );
      await refreshWorkspace();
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
        selectedEncounterId={resolvedEncounterId}
        searchQuery={searchQuery}
        searchHits={searchHits}
        searching={searching}
        onSelectEncounter={setSelectedEncounterId}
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
          if (hit.encounter_id && hit.encounter_id !== resolvedEncounterId) {
            setSelectedEncounterId(hit.encounter_id);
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
              selectedEncounterId={resolvedEncounterId}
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

          {activeCategory === "clinical_documents" && resolvedEncounterId && (
            <div className="space-y-6">
              <ClinicalDocumentUpload
                encounterId={resolvedEncounterId}
                onUpdated={() => void refreshWorkspace()}
              />
              <UploadZone
                encounterId={resolvedEncounterId}
                onUploaded={() => void refreshWorkspace()}
              />
              <DocumentList
                documents={documents}
                onDeleted={() => void refreshWorkspace()}
                onUpdated={() => void refreshWorkspace()}
              />
              <ExtractedInformationWorkspace encounterId={resolvedEncounterId} />
            </div>
          )}

          {activeCategory === "longitudinal_timeline" && (
            <div className="space-y-6">
              <Suspense
                fallback={
                  <div className="bg-white border border-slate-200 rounded-xl p-8 text-center text-xs text-slate-500">
                    Loading longitudinal trend charts...
                  </div>
                }
              >
                <LongitudinalTrendsPanel
                  mrn={patient.mrn}
                  selectedEncounterId={resolvedEncounterId}
                />
              </Suspense>
              {timeline.length > 0 && <TimelineView events={timeline} />}
            </div>
          )}

          {activeCategory === "daily_clinical_assessment" && resolvedEncounterId && (
            <DailyAssessmentView encounterId={resolvedEncounterId} />
          )}

          {activeCategory === "ai_verification" && resolvedEncounterId && (
            <div className="space-y-6">
              <FactualityVerificationView summaryId={currentSummary?.id ?? null} />
              <SummaryView
                encounterId={resolvedEncounterId}
                encounterType={currentEnc?.encounter_type}
                onSummaryLoaded={setLoadedSummaryOverride}
              />
            </div>
          )}

          {activeCategory === "physician_review" && resolvedEncounterId && (
            <div className="space-y-6">
              <PhysicianReviewQueue encounterId={resolvedEncounterId} />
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
              selectedEncounterId={resolvedEncounterId}
              currentEnc={currentEnc}
              medications={medications}
              onViewModeChange={setCategoryViewMode}
              onGenerateSummary={handleGenerateCategorySummary}
              onRefreshWorkspace={() => void refreshWorkspace()}
              onSummaryLoaded={setLoadedSummaryOverride}
            />
          )}
        </main>
      </div>

      {showConvertModal && resolvedEncounterId && (
        <ConvertOpdToIpdModal
          encounterId={resolvedEncounterId}
          onClose={() => setShowConvertModal(false)}
          onConverted={async (newIpdId) => {
            setShowConvertModal(false);
            setSelectedEncounterId(newIpdId);
            await refreshWorkspace();
          }}
        />
      )}

      {showDischargeModal && resolvedEncounterId && currentEnc && (
        <CompleteOrDischargeModal
          encounterId={resolvedEncounterId}
          mode={currentEnc.encounter_mode}
          onClose={() => setShowDischargeModal(false)}
          onUpdated={async () => {
            setShowDischargeModal(false);
            await refreshWorkspace();
          }}
        />
      )}

      {showNoteModal && resolvedEncounterId && (
        <ClinicalNoteModal
          encounterId={resolvedEncounterId}
          amendTarget={amendNoteTarget}
          templates={noteTemplates}
          onClose={() => {
            setShowNoteModal(false);
            setAmendNoteTarget(null);
          }}
          onSaved={async () => {
            setShowNoteModal(false);
            setAmendNoteTarget(null);
            await refreshWorkspace();
          }}
        />
      )}

      {showCareTeamModal && resolvedEncounterId && (
        <CareTeamModal
          encounterId={resolvedEncounterId}
          members={careTeam}
          accounts={demoAccounts}
          onClose={() => setShowCareTeamModal(false)}
          onUpdated={async () => {
            await refreshWorkspace();
          }}
        />
      )}
    </div>
  );
};
