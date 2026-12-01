import React, { useState, useEffect } from "react";
import {
  UploadCloud,
  FileText,
  AlertTriangle,
  ShieldAlert,
  CheckCircle2,
  RefreshCw,
  Camera,
  Clock,
  Lock,
} from "lucide-react";
import { api } from "@/services/api";
import { ClinicalDocumentItem, ClinicalMetadataResponse } from "@/types";
import { Button } from "@/components/ui/button";

interface ClinicalDocumentUploadProps {
  encounterId: number;
  onUpdated?: () => void;
}

const ACCEPTED_FORMATS =
  ".pdf,.docx,.txt,.rtf,.html,.htm,.xlsx,.csv,.json,.jpg,.jpeg,.png,.tif,.tiff";

export const ClinicalDocumentUpload: React.FC<ClinicalDocumentUploadProps> = ({
  encounterId,
  onUpdated,
}) => {
  const [metadata, setMetadata] = useState<ClinicalMetadataResponse | null>(null);
  const [docs, setDocs] = useState<ClinicalDocumentItem[]>([]);
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [department, setDepartment] = useState<string>("cardiology");
  const [role, setRole] = useState<string>("cardiologist");
  const [authorName, setAuthorName] = useState<string>("");
  const [eventDate, setEventDate] = useState<string>("");
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState<{ type: "ok" | "err" | "warn"; text: string } | null>(null);

  const loadAll = async () => {
    const [meta, list] = await Promise.all([
      api.getClinicalMetadata().catch(() => null),
      api.getClinicalDocuments(encounterId).catch(() => []),
    ]);
    if (meta) setMetadata(meta);
    setDocs(list);
  };

  useEffect(() => {
    loadAll();
  }, [encounterId]);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setSelectedFiles(Array.from(e.target.files));
      setMessage(null);
    }
  };

  const handleUploadBatch = async () => {
    if (selectedFiles.length === 0) return;
    setUploading(true);
    setMessage(null);
    let okCount = 0;
    let quarantined = 0;
    let dupes = 0;
    const errors: string[] = [];

    for (const file of selectedFiles) {
      try {
        const res = await api.uploadClinicalDocument(encounterId, file, {
          clinical_department: department,
          professional_role: role,
          author_name: authorName || undefined,
          clinical_event_date: eventDate || undefined,
        });
        if (res.is_duplicate_upload) dupes += 1;
        else if (res.processing_status === "QUARANTINED") quarantined += 1;
        else okCount += 1;
      } catch (err: unknown) {
        errors.push(`${file.name}: ${err instanceof Error ? err.message : "Upload error"}`);
      }
    }

    setUploading(false);
    setSelectedFiles([]);
    await loadAll();
    onUpdated?.();

    if (errors.length > 0) {
      setMessage({ type: "err", text: errors.join(" | ") });
    } else if (quarantined > 0) {
      setMessage({
        type: "warn",
        text: `${okCount} processed, ${quarantined} QUARANTINED for patient identity confirmation, ${dupes} duplicate skipped.`,
      });
    } else {
      setMessage({
        type: "ok",
        text: `Processed ${okCount} document(s)${dupes > 0 ? ` (${dupes} duplicate checksum detected)` : ""}.`,
      });
    }
  };

  const handleQuarantineAction = async (docId: number, action: "CONFIRM_ASSIGN" | "REJECT_DELETE") => {
    const reason =
      action === "CONFIRM_ASSIGN"
        ? "Clinician verified patient identity matches encounter."
        : "Wrong patient document rejected from quarantine.";
    try {
      await api.resolveQuarantine(docId, action, reason);
      await loadAll();
      onUpdated?.();
    } catch (err: unknown) {
      setMessage({ type: "err", text: err instanceof Error ? err.message : "Failed to resolve quarantine" });
    }
  };

  const handleRetryStage = async (docId: number, stage: string) => {
    try {
      await api.retryClinicalDocumentStage(docId, stage);
      await loadAll();
      onUpdated?.();
    } catch (err: unknown) {
      setMessage({ type: "err", text: err instanceof Error ? err.message : "Retry failed" });
    }
  };

  const statusColor = (st: string) => {
    if (st === "QUARANTINED") return "bg-amber-100 text-amber-900 border-amber-300";
    if (st === "FAILED") return "bg-rose-100 text-rose-900 border-rose-300";
    if (st === "PARTIALLY_PROCESSED") return "bg-orange-100 text-orange-900 border-orange-300";
    if (st === "READY_FOR_REVIEW" || st === "REVIEW_COMPLETED") return "bg-emerald-100 text-emerald-900 border-emerald-300";
    return "bg-slate-100 text-slate-800 border-slate-300";
  };

  return (
    <div className="space-y-6">
      {/* Multiformat Ingestion Card */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
          <div>
            <h3 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <UploadCloud className="h-4 w-4 text-blue-600" />
              Multidisciplinary Clinical Document Ingestion
            </h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Supports PDF, DOCX, XLSX, CSV, TXT, RTF, HTML, JSON, JPEG, PNG, TIFF. Original files preserved immutably with SHA-256 checksum & patient-match quarantine.
            </p>
          </div>
          <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-medium text-slate-700">
            <Lock className="h-3 w-3 text-slate-500" /> Untrusted Content Guard Active
          </span>
        </div>

        {/* Metadata Controls */}
        <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div>
            <label className="block text-[11px] font-semibold text-slate-700 mb-1">Healthcare Role</label>
            <select
              aria-label="Healthcare Role"
              value={role}
              onChange={(e) => setRole(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
            >
              {(metadata?.professional_roles || [{ code: "cardiologist", label: "Cardiologist" }]).map((r) => (
                <option key={r.code} value={r.code}>
                  {r.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-slate-700 mb-1">Clinical Department</label>
            <select
              aria-label="Clinical Department"
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
            >
              {(metadata?.medical_specialties || [{ code: "cardiology", label: "Cardiology" }]).map((s) => (
                <option key={s.code} value={s.code}>
                  {s.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-slate-700 mb-1">Author Name (Optional)</label>
            <input
              type="text"
              value={authorName}
              onChange={(e) => setAuthorName(e.target.value)}
              placeholder="e.g. Dr. Mehta / RN Priya"
              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
            />
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-slate-700 mb-1">Clinical Event Date</label>
            <input
              type="date"
              value={eventDate}
              onChange={(e) => setEventDate(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
            />
          </div>
        </div>

        {/* File Picker + Mobile Camera Input */}
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <label className="flex-1 min-w-[240px] cursor-pointer rounded-lg border-2 border-dashed border-slate-300 bg-slate-50/70 px-4 py-4 text-center hover:border-blue-400 hover:bg-blue-50/30 transition-colors">
            <input
              type="file"
              multiple
              accept={ACCEPTED_FORMATS}
              onChange={handleFileChange}
              className="hidden"
            />
            <span className="text-xs font-semibold text-slate-700">
              {selectedFiles.length > 0
                ? `${selectedFiles.length} file(s) queued: ${selectedFiles.map((f) => f.name).join(", ")}`
                : "Click to select one or multiple clinical documents (PDF, Office, CSV, Images)"}
            </span>
          </label>

          <label className="cursor-pointer inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-xs font-semibold text-slate-700 hover:bg-slate-50">
            <Camera className="h-4 w-4 text-slate-600" />
            <span>Capture Photo</span>
            <input
              type="file"
              accept="image/*"
              capture="environment"
              onChange={handleFileChange}
              className="hidden"
            />
          </label>

          <Button
            onClick={handleUploadBatch}
            disabled={uploading || selectedFiles.length === 0}
            className="bg-blue-600 hover:bg-blue-700 text-white text-xs"
          >
            {uploading ? "Processing Stages..." : `Ingest & Extract (${selectedFiles.length})`}
          </Button>
        </div>

        {message && (
          <div
            className={`mt-3 rounded-lg border px-3 py-2 text-xs font-medium ${
              message.type === "err"
                ? "border-rose-200 bg-rose-50 text-rose-800"
                : message.type === "warn"
                ? "border-amber-200 bg-amber-50 text-amber-900"
                : "border-emerald-200 bg-emerald-50 text-emerald-800"
            }`}
          >
            {message.text}
          </div>
        )}
      </div>

      {/* Document Processing Lifecycle & Quarantine List */}
      <div className="space-y-3">
        <h4 className="text-xs font-bold uppercase tracking-wider text-slate-600">
          Encounter Document Pipeline ({docs.length})
        </h4>

        {docs.length === 0 ? (
          <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-xs text-slate-500">
            No clinical documents ingested for this encounter yet.
          </div>
        ) : (
          docs.map((doc) => (
            <div key={doc.id} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm space-y-3">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <FileText className="h-4 w-4 text-blue-600" />
                    <span className="text-sm font-bold text-slate-900">{doc.file_name}</span>
                    <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${statusColor(doc.processing_status)}`}>
                      {doc.processing_status}
                    </span>
                    <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-mono text-slate-600">
                      {doc.file_type.toUpperCase()} · {doc.page_count || 1}p
                    </span>
                    {doc.has_handwriting && (
                      <span className="rounded bg-amber-50 border border-amber-200 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">
                        Handwriting
                      </span>
                    )}
                    {doc.has_tables && (
                      <span className="rounded bg-indigo-50 border border-indigo-200 px-1.5 py-0.5 text-[10px] font-semibold text-indigo-800">
                        Tables
                      </span>
                    )}
                    {doc.has_charts && (
                      <span className="rounded bg-purple-50 border border-purple-200 px-1.5 py-0.5 text-[10px] font-semibold text-purple-800">
                        Charts
                      </span>
                    )}
                  </div>
                  <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-500">
                    {doc.professional_role && <span>Role: <strong className="text-slate-700">{doc.professional_role}</strong></span>}
                    {doc.clinical_department && <span>Dept: <strong className="text-slate-700">{doc.clinical_department}</strong></span>}
                    {doc.author_name && <span>Author: <strong className="text-slate-700">{doc.author_name}</strong></span>}
                    <span>Facts: <strong className="text-slate-800">{doc.facts_count}</strong></span>
                    {doc.checksum_sha256 && <span className="font-mono">SHA256: {doc.checksum_sha256.slice(0, 10)}…</span>}
                  </div>
                </div>

                <a
                  href={api.getClinicalDocumentFileUrl(doc.id)}
                  target="_blank"
                  rel="noreferrer"
                  className="text-xs font-semibold text-blue-600 hover:underline"
                >
                  Open Original
                </a>
              </div>

              {/* Security Flags Banner */}
              {doc.security_flags && doc.security_flags.length > 0 && (
                <div className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs text-rose-800">
                  <ShieldAlert className="h-4 w-4 shrink-0" />
                  <span>Security Flags: {doc.security_flags.join(", ")}</span>
                </div>
              )}

              {/* Quarantine Confirmation Banner (Scenario 10) */}
              {doc.processing_status === "QUARANTINED" && (
                <div className="rounded-lg border border-amber-300 bg-amber-50 p-3 space-y-2">
                  <div className="flex items-start gap-2 text-xs text-amber-950">
                    <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
                    <div>
                      <p className="font-bold">Patient Identity Conflict — Document Quarantined</p>
                      <p className="mt-0.5">{doc.quarantine_reason}</p>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      className="text-xs border-emerald-300 text-emerald-800 hover:bg-emerald-50"
                      onClick={() => handleQuarantineAction(doc.id, "CONFIRM_ASSIGN")}
                    >
                      Confirm Correct Patient & Process
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      className="text-xs border-rose-300 text-rose-800 hover:bg-rose-50"
                      onClick={() => handleQuarantineAction(doc.id, "REJECT_DELETE")}
                    >
                      Reject & Remove From Encounter
                    </Button>
                  </div>
                </div>
              )}

              {/* Per-Stage Processing Jobs */}
              {doc.jobs && doc.jobs.length > 0 && (
                <div className="flex flex-wrap items-center gap-1.5 pt-1">
                  {doc.jobs.map((job) => (
                    <div
                      key={job.id}
                      className="inline-flex items-center gap-1 rounded border border-slate-200 bg-slate-50 px-2 py-0.5 text-[10px]"
                    >
                      {job.status === "COMPLETED" ? (
                        <CheckCircle2 className="h-3 w-3 text-emerald-600" />
                      ) : job.status === "FAILED" || job.status === "PARTIAL" ? (
                        <AlertTriangle className="h-3 w-3 text-amber-600" />
                      ) : (
                        <Clock className="h-3 w-3 text-slate-400" />
                      )}
                      <span className="font-semibold text-slate-700">{job.stage}</span>
                      {(job.status === "FAILED" || job.status === "PARTIAL") && (
                        <button
                          type="button"
                          onClick={() => handleRetryStage(doc.id, job.stage)}
                          className="ml-1 inline-flex items-center text-blue-600 hover:underline"
                          title="Retry failed stage"
                        >
                          <RefreshCw className="h-2.5 w-2.5 mr-0.5" /> Retry
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
};
