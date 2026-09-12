import React, { useState } from "react";
import {
  FileText,
  FileCheck,
  AlertTriangle,
  Clock,
  Eye,
  Trash2,
  ChevronDown,
  ChevronUp,
  FileCode,
  RefreshCw,
  Activity,
  X,
  Database,
  AlertCircle,
} from "lucide-react";
import { DocumentItem, DocumentDiagnostic } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { api } from "@/services/api";
import { HospitalSourceTag } from "./HospitalSourceTag";
import { ExtractionReviewModal } from "./ExtractionReviewModal";

interface DocumentListProps {
  documents: DocumentItem[];
  onDeleted?: (docId: number) => void;
  onUpdated?: () => void;
}

export const DocumentList: React.FC<DocumentListProps> = ({ documents, onDeleted, onUpdated }) => {
  const [expandedDocId, setExpandedDocId] = useState<number | null>(null);
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [reExtractingId, setReExtractingId] = useState<number | null>(null);
  const [diagnosticDoc, setDiagnosticDoc] = useState<DocumentDiagnostic | null>(null);
  const [loadingDiagId, setLoadingDiagId] = useState<number | null>(null);
  const [loadedTexts, setLoadedTexts] = useState<Record<number, string>>({});
  const [loadingTextId, setLoadingTextId] = useState<number | null>(null);
  const [reviewDoc, setReviewDoc] = useState<DocumentItem | null>(null);

  const getStatusBadge = (status: string, confidence?: number | null, warningsCount: number = 0) => {
    switch (status) {
      case "completed":
        if (warningsCount > 0) {
          return (
            <Badge variant="warning" className="flex items-center gap-1">
              <AlertTriangle className="h-3 w-3" />
              Extracted ({warningsCount} warning{warningsCount > 1 ? "s" : ""})
            </Badge>
          );
        }
        return (
          <Badge variant="safe" className="flex items-center gap-1">
            <FileCheck className="h-3 w-3" />
            Extracted {confidence ? `(${Math.round(confidence * 100)}%)` : ""}
          </Badge>
        );
      case "low_quality":
        return (
          <Badge variant="warning" className="flex items-center gap-1 bg-amber-500/10 text-amber-600 border-amber-200">
            <AlertTriangle className="h-3 w-3" />
            Low Quality OCR
          </Badge>
        );
      case "failed":
        return (
          <Badge variant="danger" className="flex items-center gap-1">
            <AlertCircle className="h-3 w-3" />
            Extraction Failed
          </Badge>
        );
      case "processing":
      case "pending":
      default:
        return (
          <Badge variant="secondary" className="flex items-center gap-1">
            <Clock className="h-3 w-3 animate-spin" />
            Processing
          </Badge>
        );
    }
  };

  const formatFileSize = (bytes: number) => {
    if (!bytes) return "0 B";
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const handleDelete = async (docId: number) => {
    if (!confirm("Are you sure you want to delete this clinical document?")) return;
    setDeletingId(docId);
    try {
      await api.deleteDocument(docId);
      if (onDeleted) onDeleted(docId);
    } catch (err) {
      alert("Failed to delete document");
    } finally {
      setDeletingId(null);
    }
  };

  const handleReExtract = async (docId: number) => {
    setReExtractingId(docId);
    try {
      await api.reExtractDocument(docId);
      if (onUpdated) onUpdated();
    } catch (err: any) {
      alert(err.message || "Failed to re-extract document");
    } finally {
      setReExtractingId(null);
    }
  };

  const handleOpenDiagnostic = async (docId: number) => {
    setLoadingDiagId(docId);
    try {
      const diag = await api.getDocumentDiagnostic(docId);
      setDiagnosticDoc(diag);
    } catch (err: any) {
      alert(err.message || "Failed to load document diagnostic");
    } finally {
      setLoadingDiagId(null);
    }
  };

  const handleToggleExpand = async (doc: DocumentItem) => {
    if (expandedDocId === doc.id) {
      setExpandedDocId(null);
      return;
    }
    setExpandedDocId(doc.id);
    if (!doc.raw_text && !loadedTexts[doc.id]) {
      setLoadingTextId(doc.id);
      try {
        const textRes = await api.getDocumentText(doc.id);
        const fetchedText = textRes.raw_text || textRes.text || "";
        setLoadedTexts((prev: Record<number, string>) => ({ ...prev, [doc.id]: fetchedText }));
      } catch (err) {
        console.error("Failed to load text stream:", err);
      } finally {
        setLoadingTextId(null);
      }
    }
  };

  if (documents.length === 0) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-slate-500">
        <FileText className="mx-auto h-10 w-10 text-slate-300 mb-2" />
        <p className="text-sm font-semibold text-slate-700">No source documents uploaded yet</p>
        <p className="text-xs text-slate-400 mt-1">
          Upload clinical notes, lab reports, ECGs, Echo reports or coronary angiograms above to synthesize summary.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between px-1">
        <h4 className="text-xs font-bold text-slate-500 uppercase tracking-wider">
          Encounter Source Documents ({documents.length})
        </h4>
      </div>

      <div className="space-y-2.5">
        {documents.map((doc) => {
          const isExpanded = expandedDocId === doc.id;
          const isReExtracting = reExtractingId === doc.id;
          const isLoadingDiag = loadingDiagId === doc.id;
          const warningsCount = doc.extraction_warnings?.length || 0;
          const textContent = doc.raw_text || loadedTexts[doc.id] || "";
          const charCount = textContent.length || doc.extracted_char_count || 0;

          return (
            <Card key={doc.id} className="border-slate-200 shadow-sm overflow-hidden">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between p-4 bg-white gap-3">
                <div className="flex items-start sm:items-center gap-3">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-blue-50 text-blue-600 font-semibold border border-blue-100 mt-0.5 sm:mt-0">
                    <FileText className="h-5 w-5" />
                  </div>
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-sm text-slate-900">{doc.file_name}</span>
                      <HospitalSourceTag
                        document={doc}
                        onUpdated={() => onUpdated && onUpdated()}
                      />
                      <span className="text-[11px] font-medium px-2 py-0.5 rounded bg-slate-100 text-slate-600 capitalize">
                        {doc.document_type?.replace(/_/g, " ") || "Clinical Note"}
                      </span>
                      {doc.extraction_method && (
                        <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-100">
                          {doc.extraction_method}
                        </span>
                      )}
                    </div>
                    <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400 mt-1">
                      <span>{formatFileSize(doc.file_size_bytes)}</span>
                      {doc.page_count ? <span>• {doc.page_count} page(s)</span> : null}
                      {doc.extracted_char_count ? (
                        <span className="font-mono text-slate-600 font-medium">
                          • {doc.extracted_char_count.toLocaleString()} chars
                        </span>
                      ) : null}
                      {doc.document_date && <span>• Doc Date: {doc.document_date}</span>}
                      <span>• Uploaded: {new Date(doc.created_at).toLocaleDateString("en-IN")}</span>
                    </div>

                    {doc.extraction_error && (
                      <div className="mt-1.5 text-xs text-red-600 flex items-center gap-1">
                        <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                        <span>{doc.extraction_error}</span>
                      </div>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-2 shrink-0 self-end sm:self-center">
                  {getStatusBadge(doc.extraction_status, doc.ocr_confidence, warningsCount)}

                  {doc.extraction_status !== "failed" && (
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => setReviewDoc(doc)}
                      title="Review mapped facts and confirm acceptance"
                      className="h-8 px-2.5 text-xs text-emerald-700 border-emerald-300 bg-emerald-50 hover:bg-emerald-100 font-semibold"
                    >
                      <Database className="h-3.5 w-3.5 mr-1 text-emerald-600" />
                      Review & Map Data
                    </Button>
                  )}

                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => handleReExtract(doc.id)}
                    disabled={isReExtracting}
                    title="Re-run extraction pipeline"
                    className="h-8 px-2 text-xs text-slate-600 hover:text-blue-600 hover:bg-blue-50"
                  >
                    <RefreshCw className={`h-3.5 w-3.5 ${isReExtracting ? "animate-spin text-blue-600" : ""}`} />
                    <span className="hidden md:inline ml-1">{isReExtracting ? "Extracting..." : "Re-extract"}</span>
                  </Button>

                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => handleOpenDiagnostic(doc.id)}
                    disabled={isLoadingDiag}
                    title="View Pipeline Diagnostics"
                    className="h-8 px-2 text-xs text-slate-600 hover:text-indigo-600 hover:bg-indigo-50"
                  >
                    <Activity className={`h-3.5 w-3.5 ${isLoadingDiag ? "animate-spin text-indigo-600" : ""}`} />
                    <span className="hidden md:inline ml-1">Diagnostic</span>
                  </Button>

                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => handleToggleExpand(doc)}
                    className="h-8 gap-1 text-xs text-slate-600"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    <span className="hidden md:inline">{isExpanded ? "Hide Text" : "View Text"}</span>
                    {isExpanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                  </Button>

                  <Button
                    size="sm"
                    variant="ghost"
                    disabled={deletingId === doc.id}
                    onClick={() => handleDelete(doc.id)}
                    className="h-8 w-8 p-0 text-slate-400 hover:text-red-600 hover:bg-red-50"
                  >
                    <Trash2 className="h-4 w-4" />
                  </Button>
                </div>
              </div>

              {/* Extracted Raw OCR Text Drawer */}
              {isExpanded && (
                <div className="border-t border-slate-100 bg-slate-900 p-4 text-slate-100">
                  <div className="flex items-center justify-between mb-2">
                    <span className="flex items-center gap-1.5 text-xs font-mono text-slate-400">
                      <FileCode className="h-3.5 w-3.5 text-emerald-400" />
                      Extracted Text Stream ({doc.extraction_method || "PyMuPDF / pdfplumber"})
                    </span>
                    <span className="text-[10px] text-slate-400 font-mono">
                      Chars: {charCount.toLocaleString()}
                    </span>
                  </div>
                  {loadingTextId === doc.id ? (
                    <div className="flex items-center justify-center p-6 text-slate-400 text-xs font-mono gap-2">
                      <Clock className="h-4 w-4 animate-spin text-blue-400" />
                      Loading extracted text stream...
                    </div>
                  ) : (
                    <pre className="max-h-72 overflow-y-auto rounded-lg bg-slate-950 p-3 font-mono text-xs leading-relaxed text-slate-300 whitespace-pre-wrap selection:bg-blue-600 selection:text-white">
                      {textContent || "No text extracted from this document."}
                    </pre>
                  )}
                </div>
              )}
            </Card>
          );
        })}
      </div>

      {/* Diagnostic Modal */}
      {diagnosticDoc && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm animate-in fade-in">
          <div className="w-full max-w-2xl max-h-[90vh] overflow-y-auto rounded-2xl bg-white shadow-2xl border border-slate-200 p-6 space-y-4">
            <div className="flex items-center justify-between border-b pb-3 border-slate-100">
              <div className="flex items-center gap-2">
                <Activity className="h-5 w-5 text-indigo-600" />
                <h3 className="font-bold text-slate-900 text-base">
                  Pipeline Diagnostic: {diagnosticDoc.file_name}
                </h3>
              </div>
              <button
                onClick={() => setDiagnosticDoc(null)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {/* Quick Metrics Grid */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
              <div className="rounded-xl bg-slate-50 p-3 border border-slate-100">
                <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">Method</span>
                <p className="font-mono text-xs font-bold text-slate-800 mt-1">{diagnosticDoc.extraction_method || "N/A"}</p>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 border border-slate-100">
                <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">Extracted Chars</span>
                <p className="font-mono text-xs font-bold text-slate-800 mt-1">{diagnosticDoc.extracted_char_count?.toLocaleString() || 0}</p>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 border border-slate-100">
                <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">Tables Found</span>
                <p className="font-mono text-xs font-bold text-indigo-700 mt-1">{diagnosticDoc.structured_tables_count || 0}</p>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 border border-slate-100">
                <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">OCR Confidence</span>
                <p className="font-mono text-xs font-bold text-emerald-700 mt-1">{Math.round((diagnosticDoc.ocr_confidence || 1.0) * 100)}%</p>
              </div>
            </div>

            {/* Extraction Steps & LLM Routing */}
            <div className="space-y-2 rounded-xl bg-slate-50 p-3.5 border border-slate-100 text-xs">
              <div className="flex justify-between items-center py-1 border-b border-slate-200">
                <span className="text-slate-500">Document Type Classified:</span>
                <span className="font-semibold text-slate-800 capitalize">{diagnosticDoc.document_type_classified || "Unknown"}</span>
              </div>
              <div className="flex justify-between items-center py-1 border-b border-slate-200">
                <span className="text-slate-500">Specialized Prompt:</span>
                <span className="font-mono font-medium text-blue-700">{diagnosticDoc.extraction_prompt_used}</span>
              </div>
              <div className="flex justify-between items-center py-1 border-b border-slate-200">
                <span className="text-slate-500">PII Strip Ratio:</span>
                <span className="font-mono text-slate-700">{Math.round((diagnosticDoc.pii_strip_ratio || 0) * 100)}%</span>
              </div>
              <div className="flex justify-between items-center py-1 border-b border-slate-200">
                <span className="text-slate-500">Extracted Clinical Items:</span>
                <span className="font-bold text-emerald-700">{diagnosticDoc.extracted_data_count} items</span>
              </div>
              <div className="flex justify-between items-center py-1">
                <span className="text-slate-500">LLM Model / Engine:</span>
                <span className="font-mono text-slate-700">{diagnosticDoc.llm_model_used}</span>
              </div>
            </div>

            {/* Extraction Warnings */}
            {diagnosticDoc.extraction_warnings && diagnosticDoc.extraction_warnings.length > 0 && (
              <div className="rounded-xl bg-amber-50 p-3.5 border border-amber-200">
                <h5 className="font-bold text-xs text-amber-800 flex items-center gap-1.5 mb-2">
                  <AlertTriangle className="h-4 w-4 text-amber-600" />
                  Deterministic Validation Warnings ({diagnosticDoc.extraction_warnings.length})
                </h5>
                <ul className="space-y-1 text-xs text-amber-700 max-h-40 overflow-y-auto">
                  {diagnosticDoc.extraction_warnings.map((w: string, idx: number) => (
                    <li key={idx} className="flex items-start gap-1.5">
                      <span className="text-amber-500">•</span>
                      <span>{w}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Extracted Types Breakdown */}
            {diagnosticDoc.extracted_data_types && Object.keys(diagnosticDoc.extracted_data_types).length > 0 && (
              <div className="rounded-xl border border-slate-200 p-3">
                <h5 className="font-bold text-xs text-slate-700 mb-2 flex items-center gap-1.5">
                  <Database className="h-3.5 w-3.5 text-slate-500" />
                  Extracted Clinical Items by Type
                </h5>
                <div className="flex flex-wrap gap-2">
                  {Object.entries(diagnosticDoc.extracted_data_types).map(([dtype, count]: [string, any]) => (
                    <span
                      key={dtype}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-100 text-slate-700 text-xs font-mono"
                    >
                      <span>{dtype}:</span>
                      <strong className="text-indigo-600">{String(count)}</strong>
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Raw Text Snippet */}
            <div className="space-y-1.5">
              <span className="text-xs font-semibold text-slate-700">Raw Text Preview (First 500 Chars):</span>
              <pre className="p-3 bg-slate-900 rounded-xl text-[11px] font-mono text-slate-300 max-h-32 overflow-y-auto whitespace-pre-wrap">
                {diagnosticDoc.raw_text_preview || "No raw text preview available."}
              </pre>
            </div>

            <div className="flex justify-end pt-2">
              <Button size="sm" variant="outline" onClick={() => setDiagnosticDoc(null)}>
                Close Diagnostic
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Extraction & Category Mapping Review Modal */}
      {reviewDoc && (
        <ExtractionReviewModal
          document={reviewDoc}
          isOpen={true}
          onClose={() => setReviewDoc(null)}
          onExtractionConfirmed={() => {
            if (onUpdated) onUpdated();
          }}
        />
      )}
    </div>
  );
};


