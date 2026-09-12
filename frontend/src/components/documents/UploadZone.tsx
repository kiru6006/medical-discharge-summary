import React, { useState, useRef } from "react";
import {
  UploadCloud,
  AlertCircle,
  CheckCircle2,
  Loader2,
  FileText,
  FileImage,
  X,
  CheckSquare,
  Square,
  Building2,
  Layers,
  Sparkles,
  Trash2,
  ArrowRight
} from "lucide-react";
import { api } from "@/services/api";
import { DocumentItem } from "@/types";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

interface UploadZoneProps {
  encounterId: number;
  onUploaded?: (doc?: DocumentItem) => void;
}

export const DOCUMENT_TYPES = [
  { value: "lab_report", label: "Lab / Blood Investigation Report" },
  { value: "clinical_note", label: "Clinical Note / Case Sheet" },
  { value: "echo", label: "2D Echocardiogram (Echo)" },
  { value: "angiography", label: "Cath / Coronary Angiogram / PCI" },
  { value: "ecg", label: "ECG Text / Holter Report" },
  { value: "prescription", label: "Prescription / Medication Chart" },
  { value: "progress_note", label: "ICU / Ward Progress Note" },
  { value: "operative_note", label: "Surgical / Operative Note" },
  { value: "discharge_summary", label: "Previous Discharge Summary" },
  { value: "referral_letter", label: "Referral / Consultation Note" },
  { value: "imaging", label: "Chest X-Ray / CT / MRI Imaging" },
];

export interface StagedFile {
  id: string;
  file: File;
  selected: boolean;
  documentType: string;
  isExternal: boolean;
  sourceHospital: string;
  documentDate: string;
  status: "idle" | "uploading" | "success" | "error";
  errorMessage?: string;
  extractedChars?: number;
  resultDoc?: DocumentItem;
}

function guessDocumentType(fileName: string): string {
  const lower = fileName.toLowerCase();
  if (
    lower.includes("lab") ||
    lower.includes("blood") ||
    lower.includes("cbc") ||
    lower.includes("lft") ||
    lower.includes("kft") ||
    lower.includes("lipid") ||
    lower.includes("trop") ||
    lower.includes("test")
  ) {
    return "lab_report";
  }
  if (lower.includes("echo") || lower.includes("2d")) return "echo";
  if (lower.includes("ecg") || lower.includes("ekg") || lower.includes("holter")) return "ecg";
  if (lower.includes("angio") || lower.includes("cath") || lower.includes("pci") || lower.includes("stent") || lower.includes("coronary")) return "angiography";
  if (lower.includes("rx") || lower.includes("prescrip") || lower.includes("med") || lower.includes("tab")) return "prescription";
  if (lower.includes("discharge")) return "discharge_summary";
  if (lower.includes("operat") || lower.includes("surg") || lower.includes("cabg") || lower.includes("procedure")) return "operative_note";
  if (lower.includes("referral") || lower.includes("consult")) return "referral_letter";
  if (lower.includes("xray") || lower.includes("cxr") || lower.includes("ct") || lower.includes("mri") || lower.includes("scan")) return "imaging";
  return "clinical_note";
}

function formatFileSize(bytes: number): string {
  if (!bytes) return "0 B";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export const UploadZone: React.FC<UploadZoneProps> = ({ encounterId, onUploaded }) => {
  const [dragOver, setDragOver] = useState(false);
  const [defaultType, setDefaultType] = useState("clinical_note");
  const [defaultIsExternal, setDefaultIsExternal] = useState(false);
  const [defaultHospital, setDefaultHospital] = useState("");
  const [defaultDate, setDefaultDate] = useState("");
  
  // Multi-file staging modal state
  const [stagedFiles, setStagedFiles] = useState<StagedFile[]>([]);
  const [showModal, setShowModal] = useState(false);
  const [isUploadingBatch, setIsUploadingBatch] = useState(false);
  const [uploadIndex, setUploadIndex] = useState(0);
  const [batchCompleted, setBatchCompleted] = useState(false);
  
  const [notification, setNotification] = useState<{ type: "success" | "error"; message: string } | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const addFilesToStaging = (files: FileList | File[]) => {
    const fileArray = Array.from(files);
    if (fileArray.length === 0) return;

    const newItems: StagedFile[] = fileArray.map((file) => ({
      id: `${file.name}-${file.size}-${Date.now()}-${Math.random().toString(36).substring(2, 7)}`,
      file,
      selected: true,
      documentType: guessDocumentType(file.name) || defaultType,
      isExternal: defaultIsExternal,
      sourceHospital: defaultHospital,
      documentDate: defaultDate || new Date().toISOString().split("T")[0],
      status: "idle",
    }));

    setStagedFiles((prev) => [...prev, ...newItems]);
    setShowModal(true);
    setBatchCompleted(false);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      addFilesToStaging(e.dataTransfer.files);
    }
  };

  // Toggle selection of single file
  const toggleSelect = (id: string) => {
    if (isUploadingBatch) return;
    setStagedFiles((prev) =>
      prev.map((item) => (item.id === id ? { ...item, selected: !item.selected } : item))
    );
  };

  // Select all / Deselect all
  const selectAll = (select: boolean) => {
    if (isUploadingBatch) return;
    setStagedFiles((prev) => prev.map((item) => ({ ...item, selected: select })));
  };

  // Remove single file from queue
  const removeStagedFile = (id: string) => {
    if (isUploadingBatch) return;
    setStagedFiles((prev) => prev.filter((item) => item.id !== id));
  };

  // Update attributes of staged item
  const updateStagedItem = (id: string, updates: Partial<StagedFile>) => {
    if (isUploadingBatch) return;
    setStagedFiles((prev) =>
      prev.map((item) => (item.id === id ? { ...item, ...updates } : item))
    );
  };

  // Bulk set document type for all selected
  const applyBulkDocumentType = (type: string) => {
    if (isUploadingBatch) return;
    setStagedFiles((prev) =>
      prev.map((item) => (item.selected ? { ...item, documentType: type } : item))
    );
  };

  // Execute sequential batch upload
  const handleStartUpload = async () => {
    const toUpload = stagedFiles.filter((f) => f.selected && f.status !== "success");
    if (toUpload.length === 0) return;

    setIsUploadingBatch(true);
    setNotification(null);
    let successCount = 0;
    let failCount = 0;
    let lastSuccessDoc: DocumentItem | undefined = undefined;

    for (let i = 0; i < stagedFiles.length; i++) {
      const item = stagedFiles[i];
      if (!item.selected || item.status === "success") continue;

      setUploadIndex(i + 1);
      // Mark as uploading
      setStagedFiles((prev) =>
        prev.map((f, idx) => (idx === i ? { ...f, status: "uploading", errorMessage: undefined } : f))
      );

      try {
        const doc = await api.uploadDocument(
          encounterId,
          item.file,
          item.documentType,
          item.isExternal ? item.sourceHospital || "External Facility" : undefined,
          item.documentDate || undefined,
          item.isExternal
        );
        successCount++;
        lastSuccessDoc = doc;
        setStagedFiles((prev) =>
          prev.map((f, idx) =>
            idx === i
              ? {
                  ...f,
                  status: "success",
                  resultDoc: doc,
                  extractedChars: doc.extracted_char_count || 0,
                }
              : f
          )
        );
      } catch (err: any) {
        failCount++;
        const errMsg = err.message || "Extraction or verification failed";
        setStagedFiles((prev) =>
          prev.map((f, idx) =>
            idx === i ? { ...f, status: "error", errorMessage: errMsg } : f
          )
        );
      }
    }

    setIsUploadingBatch(false);
    setBatchCompleted(true);

    if (successCount > 0) {
      setNotification({
        type: "success",
        message: `Successfully uploaded & parsed ${successCount} document${successCount > 1 ? "s" : ""}${
          failCount > 0 ? ` (${failCount} failed)` : ""
        }.`,
      });
      if (onUploaded) onUploaded(lastSuccessDoc);
    } else if (failCount > 0) {
      setNotification({
        type: "error",
        message: `Failed to upload ${failCount} document${failCount > 1 ? "s" : ""}. Please check error notes.`,
      });
    }
  };

  const handleCloseModal = () => {
    if (isUploadingBatch) return;
    setShowModal(false);
    if (batchCompleted) {
      setStagedFiles([]);
    }
  };

  const selectedCount = stagedFiles.filter((f) => f.selected).length;
  const totalSelectedBytes = stagedFiles
    .filter((f) => f.selected)
    .reduce((acc, item) => acc + item.file.size, 0);

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="font-semibold text-slate-900 text-sm">Upload Clinical Source Documents</h3>
            <Badge variant="outline" className="text-[10px] bg-blue-50 text-blue-700 border-blue-200">
              Multi-File Support
            </Badge>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            Upload single or multiple PDFs/images with automated classification, verification & OCR text extraction.
          </p>
        </div>

        {/* Quick Default Selector */}
        <div className="flex items-center gap-2">
          <span className="text-xs font-medium text-slate-500">Default Type:</span>
          <select
            value={defaultType}
            onChange={(e) => setDefaultType(e.target.value)}
            disabled={isUploadingBatch}
            className="h-8 rounded-lg border border-slate-200 bg-slate-50 px-2.5 text-xs font-medium text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
          >
            {DOCUMENT_TYPES.map((dt) => (
              <option key={dt.value} value={dt.value}>
                {dt.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* External Document Defaults */}
      <div className="mb-4 p-3 rounded-xl bg-slate-50 border border-slate-200 grid grid-cols-1 sm:grid-cols-3 gap-3 items-center">
        <label className="flex items-center gap-2 cursor-pointer text-xs font-semibold text-slate-700">
          <input
            type="checkbox"
            checked={defaultIsExternal}
            onChange={(e) => setDefaultIsExternal(e.target.checked)}
            className="w-4 h-4 rounded border-slate-300 text-purple-600 focus:ring-purple-500"
          />
          External Hospital Record
        </label>

        {defaultIsExternal && (
          <>
            <div>
              <input
                type="text"
                placeholder="Source Hospital (e.g. Apollo Chennai)"
                value={defaultHospital}
                onChange={(e) => setDefaultHospital(e.target.value)}
                className="w-full h-8 text-xs bg-white border border-slate-200 rounded-lg px-2.5 text-slate-800 focus:outline-none focus:border-purple-500"
              />
            </div>
            <div>
              <input
                type="date"
                value={defaultDate}
                onChange={(e) => setDefaultDate(e.target.value)}
                className="w-full h-8 text-xs bg-white border border-slate-200 rounded-lg px-2.5 text-slate-800 focus:outline-none focus:border-purple-500"
              />
            </div>
          </>
        )}
      </div>

      {/* Drag & Drop Box with Multi-file selection */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => !isUploadingBatch && fileInputRef.current?.click()}
        className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 text-center cursor-pointer transition-all ${
          dragOver
            ? "border-blue-500 bg-blue-50/50"
            : "border-slate-200 bg-slate-50/50 hover:bg-slate-50 hover:border-slate-300"
        } ${isUploadingBatch ? "opacity-60 cursor-not-allowed" : ""}`}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.png,.jpg,.jpeg,.tiff"
          onChange={(e) => {
            if (e.target.files && e.target.files.length > 0) {
              addFilesToStaging(e.target.files);
            }
          }}
          className="hidden"
        />

        <div className="flex flex-col items-center gap-2">
          <div className="flex h-12 w-12 items-center justify-center rounded-full bg-blue-100/70 text-blue-600 shadow-sm">
            <UploadCloud className="h-6 w-6" />
          </div>
          <div>
            <p className="text-sm font-semibold text-slate-800">
              Click to browse or drag and drop multiple clinical files
            </p>
            <p className="text-xs text-slate-400 mt-0.5">
              Select multiple PDFs or images at once • Up to 25MB each
            </p>
          </div>
        </div>
      </div>

      {/* Notifications */}
      {notification && (
        <div
          className={`mt-3 flex items-center justify-between gap-2 rounded-lg p-3 text-xs border animate-in fade-in ${
            notification.type === "success"
              ? "bg-emerald-50 text-emerald-800 border-emerald-200"
              : "bg-red-50 text-red-800 border-red-200"
          }`}
        >
          <div className="flex items-center gap-2">
            {notification.type === "success" ? (
              <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
            ) : (
              <AlertCircle className="h-4 w-4 shrink-0 text-red-600" />
            )}
            <span>{notification.message}</span>
          </div>
          <button
            onClick={() => setNotification(null)}
            className="text-slate-400 hover:text-slate-600 p-0.5"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {/* ========================================================================= */}
      {/* MULTI-FILE CONFIRMATION & STAGING POPUP MODAL */}
      {/* ========================================================================= */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm animate-in fade-in">
          <div className="w-full max-w-3xl max-h-[90vh] flex flex-col rounded-2xl bg-white shadow-2xl border border-slate-200 overflow-hidden">
            {/* Modal Header */}
            <div className="flex items-center justify-between border-b px-6 py-4 bg-slate-50/80 border-slate-200">
              <div className="flex items-center gap-3">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-100 text-blue-600 font-bold">
                  <Layers className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="font-bold text-slate-900 text-base">
                    Confirm & Configure Documents for Upload
                  </h3>
                  <p className="text-xs text-slate-500">
                    Review and customize classification before running OCR text extraction.
                  </p>
                </div>
              </div>
              <button
                onClick={handleCloseModal}
                disabled={isUploadingBatch}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-200 hover:text-slate-700 disabled:opacity-50"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {/* Selection & Batch Actions Toolbar */}
            <div className="flex flex-wrap items-center justify-between gap-3 px-6 py-3 bg-slate-100/60 border-b border-slate-200 text-xs">
              <div className="flex items-center gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => selectAll(true)}
                  disabled={isUploadingBatch || stagedFiles.every((f) => f.selected)}
                  className="h-7 text-xs gap-1.5"
                >
                  <CheckSquare className="h-3.5 w-3.5 text-blue-600" />
                  Select All
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => selectAll(false)}
                  disabled={isUploadingBatch || stagedFiles.every((f) => !f.selected)}
                  className="h-7 text-xs gap-1.5"
                >
                  <Square className="h-3.5 w-3.5 text-slate-400" />
                  Deselect All
                </Button>
                <span className="text-slate-400">|</span>
                <span className="font-semibold text-slate-700">
                  {selectedCount} of {stagedFiles.length} file{stagedFiles.length > 1 ? "s" : ""} selected
                </span>
                <span className="text-slate-400 font-mono">({formatFileSize(totalSelectedBytes)})</span>
              </div>

              {/* Bulk Change Document Type */}
              <div className="flex items-center gap-1.5">
                <span className="text-slate-500 font-medium">Set all selected to:</span>
                <select
                  disabled={isUploadingBatch || selectedCount === 0}
                  onChange={(e) => e.target.value && applyBulkDocumentType(e.target.value)}
                  defaultValue=""
                  className="h-7 rounded-md border border-slate-300 bg-white px-2 text-xs font-medium text-slate-700 focus:outline-none focus:ring-1 focus:ring-blue-500"
                >
                  <option value="" disabled>
                    Choose Type...
                  </option>
                  {DOCUMENT_TYPES.map((dt) => (
                    <option key={dt.value} value={dt.value}>
                      {dt.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* Scrollable File List */}
            <div className="flex-1 overflow-y-auto p-6 space-y-3">
              {stagedFiles.map((item) => {
                const isPdf = item.file.name.toLowerCase().endsWith(".pdf");
                return (
                  <div
                    key={item.id}
                    className={`rounded-xl border p-4 transition-all ${
                      item.selected
                        ? "border-slate-300 bg-white shadow-sm"
                        : "border-slate-200 bg-slate-50/70 opacity-60"
                    } ${
                      item.status === "error"
                        ? "border-red-300 bg-red-50/20"
                        : item.status === "success"
                        ? "border-emerald-300 bg-emerald-50/20"
                        : ""
                    }`}
                  >
                    <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
                      {/* Checkbox & File Title */}
                      <div className="flex items-start gap-3 flex-1 min-w-0">
                        <button
                          type="button"
                          onClick={() => toggleSelect(item.id)}
                          disabled={isUploadingBatch || item.status === "success"}
                          className="mt-1 text-slate-500 hover:text-blue-600 disabled:opacity-50"
                        >
                          {item.selected ? (
                            <CheckSquare className="h-5 w-5 text-blue-600" />
                          ) : (
                            <Square className="h-5 w-5 text-slate-300" />
                          )}
                        </button>

                        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-slate-100 text-slate-700 border border-slate-200">
                          {isPdf ? <FileText className="h-5 w-5 text-red-500" /> : <FileImage className="h-5 w-5 text-blue-500" />}
                        </div>

                        <div className="min-w-0 flex-1">
                          <div className="flex items-center gap-2">
                            <h4 className="text-sm font-bold text-slate-900 truncate" title={item.file.name}>
                              {item.file.name}
                            </h4>
                            <span className="text-[11px] font-mono text-slate-400 shrink-0">
                              {formatFileSize(item.file.size)}
                            </span>
                          </div>

                          {/* Quick detected pill */}
                          <div className="flex items-center gap-2 mt-1">
                            <span className="inline-flex items-center gap-1 text-[10px] font-medium text-slate-500">
                              <Sparkles className="h-3 w-3 text-amber-500" />
                              Auto-classified:
                            </span>
                            <span className="text-[10px] font-semibold text-slate-700 bg-slate-100 px-1.5 py-0.5 rounded capitalize">
                              {item.documentType.replace(/_/g, " ")}
                            </span>
                          </div>

                          {/* Error or Success feedback inside card */}
                          {item.status === "error" && (
                            <div className="mt-1.5 text-xs text-red-600 flex items-center gap-1">
                              <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                              <span>{item.errorMessage || "Extraction failed"}</span>
                            </div>
                          )}
                          {item.status === "success" && (
                            <div className="mt-1.5 text-xs text-emerald-700 flex items-center gap-1">
                              <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
                              <span>
                                Extracted & Verified ({item.extractedChars?.toLocaleString() || 0} chars)
                              </span>
                            </div>
                          )}
                        </div>
                      </div>

                      {/* Config Form for this file */}
                      <div className="flex flex-wrap items-center gap-2 md:justify-end">
                        {/* Status Icon */}
                        {item.status === "uploading" && (
                          <div className="flex items-center gap-1.5 px-2 py-1 rounded bg-blue-50 text-blue-700 text-xs font-medium">
                            <Loader2 className="h-3.5 w-3.5 animate-spin" />
                            <span>Extracting...</span>
                          </div>
                        )}

                        {/* Doc Type Selector */}
                        <select
                          value={item.documentType}
                          onChange={(e) => updateStagedItem(item.id, { documentType: e.target.value })}
                          disabled={isUploadingBatch || item.status === "success"}
                          className="h-8 rounded-lg border border-slate-200 bg-white px-2 text-xs font-medium text-slate-800 focus:outline-none focus:ring-1 focus:ring-blue-500"
                        >
                          {DOCUMENT_TYPES.map((dt) => (
                            <option key={dt.value} value={dt.value}>
                              {dt.label}
                            </option>
                          ))}
                        </select>

                        {/* Document Date */}
                        <div className="relative">
                          <input
                            type="date"
                            value={item.documentDate}
                            onChange={(e) => updateStagedItem(item.id, { documentDate: e.target.value })}
                            disabled={isUploadingBatch || item.status === "success"}
                            className="h-8 rounded-lg border border-slate-200 bg-white px-2 text-xs text-slate-700 focus:outline-none focus:ring-1 focus:ring-blue-500"
                          />
                        </div>

                        {/* External Hospital Toggle Button */}
                        <Button
                          type="button"
                          size="sm"
                          variant={item.isExternal ? "default" : "outline"}
                          onClick={() => updateStagedItem(item.id, { isExternal: !item.isExternal })}
                          disabled={isUploadingBatch || item.status === "success"}
                          className={`h-8 text-xs gap-1 ${
                            item.isExternal ? "bg-purple-600 hover:bg-purple-700 text-white" : "text-slate-600"
                          }`}
                        >
                          <Building2 className="h-3.5 w-3.5" />
                          <span>{item.isExternal ? "External" : "Internal"}</span>
                        </Button>

                        {/* Delete / Dismiss */}
                        <Button
                          type="button"
                          size="sm"
                          variant="ghost"
                          onClick={() => removeStagedFile(item.id)}
                          disabled={isUploadingBatch || item.status === "success"}
                          className="h-8 w-8 p-0 text-slate-400 hover:text-red-600 hover:bg-red-50"
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>

                    {/* Extended External Hospital Input */}
                    {item.isExternal && (
                      <div className="mt-3 pt-3 border-t border-slate-100 flex items-center gap-2">
                        <span className="text-[11px] font-semibold text-purple-700">Hospital/Lab Facility:</span>
                        <input
                          type="text"
                          placeholder="e.g. Apollo Hospitals Greams Road, Chennai"
                          value={item.sourceHospital}
                          onChange={(e) => updateStagedItem(item.id, { sourceHospital: e.target.value })}
                          disabled={isUploadingBatch || item.status === "success"}
                          className="flex-1 h-7 text-xs bg-white border border-purple-200 rounded px-2 text-slate-800 focus:outline-none focus:border-purple-500"
                        />
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            {/* Modal Footer */}
            <div className="border-t px-6 py-4 bg-slate-50 flex flex-col sm:flex-row items-center justify-between gap-3 border-slate-200">
              <div className="text-xs text-slate-500">
                {isUploadingBatch ? (
                  <div className="flex items-center gap-2 text-blue-700 font-medium">
                    <Loader2 className="h-4 w-4 animate-spin" />
                    <span>
                      Processing file {uploadIndex} of {selectedCount}... running verification & OCR
                    </span>
                  </div>
                ) : batchCompleted ? (
                  <span className="text-emerald-700 font-semibold flex items-center gap-1">
                    <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                    Batch processing finished. Review status above.
                  </span>
                ) : (
                  <span>
                    Clicking upload will trigger pre-LLM table parsing, verification gate, and lab normalization.
                  </span>
                )}
              </div>

              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={handleCloseModal}
                  disabled={isUploadingBatch}
                  className="text-xs h-9"
                >
                  {batchCompleted ? "Close" : "Cancel"}
                </Button>

                {!batchCompleted && (
                  <Button
                    type="button"
                    onClick={handleStartUpload}
                    disabled={isUploadingBatch || selectedCount === 0}
                    className="text-xs h-9 gap-1.5 bg-blue-600 hover:bg-blue-700 text-white font-semibold"
                  >
                    {isUploadingBatch ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" />
                        Uploading...
                      </>
                    ) : (
                      <>
                        <UploadCloud className="h-4 w-4" />
                        Upload {selectedCount} Selected Document{selectedCount > 1 ? "s" : ""}
                        <ArrowRight className="h-3.5 w-3.5 ml-0.5" />
                      </>
                    )}
                  </Button>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
