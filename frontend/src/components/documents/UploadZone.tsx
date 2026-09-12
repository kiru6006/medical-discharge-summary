import React, { useState, useRef } from "react";
import { UploadCloud, AlertCircle, CheckCircle2, Loader2 } from "lucide-react";
import { api } from "@/services/api";
import { DocumentItem } from "@/types";

interface UploadZoneProps {
  encounterId: number;
  onUploaded?: (doc: DocumentItem) => void;
}

const DOCUMENT_TYPES = [
  { value: "clinical_note", label: "Clinical Note / Case Sheet" },
  { value: "ecg", label: "ECG Report" },
  { value: "echo", label: "2D Echocardiogram" },
  { value: "angiography", label: "Coronary Angiogram / PCI Report" },
  { value: "lab_report", label: "Biochemistry & Cardiac Labs" },
  { value: "discharge_summary", label: "Previous Discharge Summary" },
];

export const UploadZone: React.FC<UploadZoneProps> = ({ encounterId, onUploaded }) => {
  const [dragOver, setDragOver] = useState(false);
  const [selectedType, setSelectedType] = useState("clinical_note");
  const [isExternal, setIsExternal] = useState(false);
  const [sourceHospital, setSourceHospital] = useState("");
  const [documentDate, setDocumentDate] = useState("");
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFile = async (file: File) => {
    setError(null);
    setSuccess(null);
    setUploading(true);

    try {
      const doc = await api.uploadDocument(
        encounterId,
        file,
        selectedType,
        isExternal ? sourceHospital || "External Hospital" : undefined,
        documentDate || undefined,
        isExternal
      );
      setSuccess(`Successfully uploaded and parsed "${file.name}"${isExternal ? ` (${sourceHospital || "External"})` : ""}`);
      if (onUploaded) onUploaded(doc);
      if (fileInputRef.current) fileInputRef.current.value = "";
    } catch (err: any) {
      setError(err.message || "Failed to upload document");
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleFile(e.dataTransfer.files[0]);
    }
  };

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
        <div>
          <h3 className="font-semibold text-slate-900 text-sm">Upload Clinical Source Documents</h3>
          <p className="text-xs text-slate-500">
            Upload PDFs or images for automated OCR text extraction & AI clinical synthesis.
          </p>
        </div>

        {/* Document type selector */}
        <div className="flex items-center gap-2">
          <span className="text-xs font-medium text-slate-500">Doc Type:</span>
          <select
            value={selectedType}
            onChange={(e) => setSelectedType(e.target.value)}
            disabled={uploading}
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

      {/* External Document Controls (v2.1) */}
      <div className="mb-4 p-3 rounded-xl bg-slate-50 border border-slate-200 grid grid-cols-1 sm:grid-cols-3 gap-3 items-center">
        <label className="flex items-center gap-2 cursor-pointer text-xs font-semibold text-slate-700">
          <input
            type="checkbox"
            checked={isExternal}
            onChange={(e) => setIsExternal(e.target.checked)}
            className="w-4 h-4 rounded border-slate-300 text-purple-600 focus:ring-purple-500"
          />
          External Hospital Record
        </label>

        {isExternal && (
          <>
            <div>
              <input
                type="text"
                placeholder="Source Hospital (e.g. Apollo Chennai)"
                value={sourceHospital}
                onChange={(e) => setSourceHospital(e.target.value)}
                className="w-full h-8 text-xs bg-white border border-slate-200 rounded-lg px-2.5 text-slate-800 focus:outline-none focus:border-purple-500"
              />
            </div>
            <div>
              <input
                type="date"
                value={documentDate}
                onChange={(e) => setDocumentDate(e.target.value)}
                className="w-full h-8 text-xs bg-white border border-slate-200 rounded-lg px-2.5 text-slate-800 focus:outline-none focus:border-purple-500"
              />
            </div>
          </>
        )}
      </div>

      {/* Drag & Drop Box */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => !uploading && fileInputRef.current?.click()}
        className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 text-center cursor-pointer transition-all ${
          dragOver
            ? "border-blue-500 bg-blue-50/50"
            : "border-slate-200 bg-slate-50/50 hover:bg-slate-50 hover:border-slate-300"
        } ${uploading ? "opacity-60 cursor-not-allowed" : ""}`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.png,.jpg,.jpeg,.tiff"
          onChange={(e) => {
            if (e.target.files && e.target.files.length > 0) {
              handleFile(e.target.files[0]);
            }
          }}
          className="hidden"
        />

        {uploading ? (
          <div className="flex flex-col items-center gap-2">
            <Loader2 className="h-8 w-8 animate-spin text-blue-600" />
            <p className="text-sm font-semibold text-slate-700">Processing Document & Extracting Text...</p>
            <p className="text-xs text-slate-400">Running PyMuPDF parsing & Tesseract OCR pipeline</p>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-2">
            <div className="flex h-12 w-12 items-center justify-center rounded-full bg-blue-100/60 text-blue-600">
              <UploadCloud className="h-6 w-6" />
            </div>
            <div>
              <p className="text-sm font-semibold text-slate-800">
                Click to browse or drag and drop clinical files
              </p>
              <p className="text-xs text-slate-400 mt-0.5">
                Supports PDF, Scanned Images (PNG, JPG) up to 25MB
              </p>
            </div>
          </div>
        )}
      </div>

      {/* Error & Success Toasts */}
      {error && (
        <div className="mt-3 flex items-center gap-2 rounded-lg bg-red-50 p-3 text-xs text-red-700 border border-red-200">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {success && (
        <div className="mt-3 flex items-center gap-2 rounded-lg bg-emerald-50 p-3 text-xs text-emerald-700 border border-emerald-200">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{success}</span>
        </div>
      )}
    </div>
  );
};
