import React, { useState, useEffect } from "react";
import { useParams, useNavigate, useSearchParams } from "react-router-dom";
import {
  UploadCloud,
  Pill,
  Clock,
  ShieldCheck,
  Sparkles,
  AlertCircle,
  Stethoscope,
  FolderHeart,
} from "lucide-react";
import { api } from "@/services/api";
import { Patient, Encounter, DocumentItem, Medication, TimelineEvent, AuditLog as AuditLogType, DischargeSummary } from "@/types";
import { PatientHeader } from "@/components/patient/PatientHeader";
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
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";

export const PatientDetailPage: React.FC = () => {
  const { mrn } = useParams<{ mrn: string }>();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const [patient, setPatient] = useState<Patient | null>(null);
  const [encounters, setEncounters] = useState<Encounter[]>([]);
  const [selectedEncounterId, setSelectedEncounterId] = useState<number | null>(null);
  const [currentSummary, setCurrentSummary] = useState<DischargeSummary | null>(null);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [medications, setMedications] = useState<Medication[]>([]);
  const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogType[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState(searchParams.get("tab") || "summary");

  const loadPatientData = async () => {
    if (!mrn) return;
    setLoading(true);
    setError(null);
    try {
      const p = await api.getPatient(mrn);
      setPatient(p);

      const encs = await api.getPatientEncounters(mrn);
      setEncounters(Array.isArray(encs) ? encs : (encs as any).items || []);

      const encList = Array.isArray(encs) ? encs : (encs as any).items || [];
      if (encList.length > 0) {
        const initialEncId = encList[0].id;
        setSelectedEncounterId(initialEncId);
        await loadEncounterDetails(initialEncId);
      }
    } catch (err: any) {
      setError(err.message || "Failed to load patient record");
    } finally {
      setLoading(false);
    }
  };

  const loadEncounterDetails = async (encId: number) => {
    try {
      const [docs, meds, tl] = await Promise.all([
        api.getEncounterDocuments(encId).catch(() => []),
        api.getEncounterMedications(encId).catch(() => []),
        api.getEncounterTimeline(encId).catch(() => []),
      ]);
      setDocuments(docs);
      setMedications(meds);
      setTimeline(tl);

      // Fetch summary if exists
      const enc = await api.getEncounter(encId).catch(() => null);
      if (enc && (enc as any).discharge_summary_id) {
        const sumData = await api.getSummary((enc as any).discharge_summary_id).catch(() => null);
        setCurrentSummary(sumData);
      } else {
        setCurrentSummary(null);
      }

      // Also fetch audit logs for this encounter / patient
      const logs = await api.getAuditLogs(1, 30).catch(() => ({ items: [] }));
      setAuditLogs((logs as any).items || []);
    } catch (err) {
      console.error("Failed to load encounter details:", err);
    }
  };

  useEffect(() => {
    loadPatientData();
  }, [mrn]);

  const handleSelectEncounter = (encId: number) => {
    setSelectedEncounterId(encId);
    loadEncounterDetails(encId);
  };

  const handleAlertClick = (sectionKey?: string | null) => {
    if (activeTab !== "summary") {
      setActiveTab("summary");
    }
    if (sectionKey) {
      setTimeout(() => {
        const el = document.getElementById(`card-${sectionKey}`);
        if (el) {
          el.scrollIntoView({ behavior: "smooth", block: "center" });
          el.classList.add("ring-2", "ring-rose-500");
          setTimeout(() => {
            el.classList.remove("ring-2", "ring-rose-500");
          }, 2000);
        }
      }, 100);
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center p-16">
        <div className="h-10 w-10 animate-spin rounded-full border-3 border-blue-600 border-t-transparent mb-3" />
        <p className="text-sm font-semibold text-slate-700">Loading Clinical Dossier...</p>
      </div>
    );
  }

  if (error || !patient) {
    return (
      <div className="rounded-2xl border border-rose-200 bg-rose-50/50 p-12 text-center">
        <AlertCircle className="mx-auto h-12 w-12 text-rose-500 mb-3" />
        <h2 className="text-lg font-bold text-rose-900">Patient Not Found</h2>
        <p className="text-xs text-rose-700 mt-1">{error || "Could not retrieve patient records."}</p>
        <Button onClick={() => navigate("/")} className="mt-4" variant="outline">
          Return to Dashboard
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-in fade-in-50">
      {/* Patient Demographic Banner */}
      <PatientHeader
        patient={patient}
        encounters={encounters}
        selectedEncounterId={selectedEncounterId || (encounters[0]?.id ?? 0)}
        onSelectEncounter={handleSelectEncounter}
      />

      {/* Sticky Critical Alerts Bar */}
      {currentSummary?.critical_alerts && currentSummary.critical_alerts.length > 0 && (
        <CriticalAlertsBar
          alerts={currentSummary.critical_alerts}
          onAlertClick={handleAlertClick}
        />
      )}

      {/* Main Tabbed Interface */}
      {selectedEncounterId ? (
        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          <TabsList className="grid grid-cols-8 w-full max-w-5xl bg-slate-200/80 p-1 rounded-xl">
            <TabsTrigger value="summary" className="flex items-center gap-1.5 text-xs font-semibold">
              <Sparkles className="h-3.5 w-3.5 text-blue-600" />
              Summary
            </TabsTrigger>
            <TabsTrigger value="labs" className="flex items-center gap-1.5 text-xs font-semibold">
              <span className="h-3.5 w-3.5 text-teal-600 font-bold">🧪</span>
              Labs Panel
            </TabsTrigger>
            <TabsTrigger value="exam" className="flex items-center gap-1.5 text-xs font-semibold">
              <Stethoscope className="h-3.5 w-3.5 text-indigo-600" />
              Physical Exam
            </TabsTrigger>
            <TabsTrigger value="history" className="flex items-center gap-1.5 text-xs font-semibold">
              <FolderHeart className="h-3.5 w-3.5 text-purple-600" />
              History & Ext
            </TabsTrigger>
            <TabsTrigger value="documents" className="flex items-center gap-1.5 text-xs font-semibold">
              <UploadCloud className="h-3.5 w-3.5" />
              Documents ({documents.length})
            </TabsTrigger>
            <TabsTrigger value="medications" className="flex items-center gap-1.5 text-xs font-semibold">
              <Pill className="h-3.5 w-3.5" />
              Meds ({medications.length})
            </TabsTrigger>
            <TabsTrigger value="timeline" className="flex items-center gap-1.5 text-xs font-semibold">
              <Clock className="h-3.5 w-3.5" />
              Timeline ({timeline.length})
            </TabsTrigger>
            <TabsTrigger value="audit" className="flex items-center gap-1.5 text-xs font-semibold">
              <ShieldCheck className="h-3.5 w-3.5" />
              Audit Log
            </TabsTrigger>
          </TabsList>

          {/* TAB 1: Summary (Discharge / Consultation) */}
          <TabsContent value="summary" className="mt-6">
            <SummaryView
              encounterId={selectedEncounterId}
              encounterType={encounters.find((e) => e.id === selectedEncounterId)?.encounter_type}
              onSummaryLoaded={(sum) => setCurrentSummary(sum)}
            />
          </TabsContent>

          {/* TAB 2: Structured Cardiology Labs Panel */}
          <TabsContent value="labs" className="mt-6">
            <LabSummaryView encounterId={selectedEncounterId} />
          </TabsContent>

          {/* TAB 3: Physical Examination */}
          <TabsContent value="exam" className="mt-6">
            <ExaminationForm
              encounterId={selectedEncounterId}
              onSaved={() => loadEncounterDetails(selectedEncounterId)}
            />
          </TabsContent>

          {/* TAB 4: Longitudinal History & External Records */}
          <TabsContent value="history" className="mt-6">
            <MedicalHistoryView mrn={patient.mrn} />
          </TabsContent>

          {/* TAB 5: Documents */}
          <TabsContent value="documents" className="mt-6 space-y-6">
            <UploadZone
              encounterId={selectedEncounterId}
              onUploaded={() => loadEncounterDetails(selectedEncounterId)}
            />
            <DocumentList
              documents={documents}
              onDeleted={() => loadEncounterDetails(selectedEncounterId)}
              onUpdated={() => loadEncounterDetails(selectedEncounterId)}
            />
          </TabsContent>

          {/* TAB 6: Medications */}
          <TabsContent value="medications" className="mt-6">
            <MedTable
              medications={medications}
              onUpdated={() => loadEncounterDetails(selectedEncounterId)}
            />
          </TabsContent>

          {/* TAB 7: Timeline */}
          <TabsContent value="timeline" className="mt-6">
            <TimelineView events={timeline} />
          </TabsContent>

          {/* TAB 8: Audit Log */}
          <TabsContent value="audit" className="mt-6">
            <AuditLog logs={auditLogs} />
          </TabsContent>
        </Tabs>
      ) : (
        <div className="p-8 text-center text-slate-500 bg-white rounded-2xl border border-slate-200">
          No hospital encounters found for this patient.
        </div>
      )}
    </div>
  );
};

