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
} from "lucide-react";
import { DocumentItem } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { api } from "@/services/api";

interface DocumentListProps {
  documents: DocumentItem[];
  onDeleted?: (docId: number) => void;
}

export const DocumentList: React.FC<DocumentListProps> = ({ documents, onDeleted }) => {
  const [expandedDocId, setExpandedDocId] = useState<number | null>(null);
  const [deletingId, setDeletingId] = useState<number | null>(null);

  const getStatusBadge = (status: string, confidence?: number | null) => {
    switch (status) {
      case "completed":
        return (
          <Badge variant="safe" className="flex items-center gap-1">
            <FileCheck className="h-3 w-3" />
            Extracted {confidence ? `(${Math.round(confidence * 100)}%)` : ""}
          </Badge>
        );
      case "low_quality":
        return (
          <Badge variant="warning" className="flex items-center gap-1">
            <AlertTriangle className="h-3 w-3" />
            Low Quality OCR
          </Badge>
        );
      case "failed":
        return <Badge variant="danger">Extraction Failed</Badge>;
      case "processing":
      case "pending":
      default:
        return (
          <Badge variant="secondary" className="flex items-center gap-1">
            <Clock className="h-3 w-3" />
            Processing
          </Badge>
        );
    }
  };

  const formatFileSize = (bytes: number) => {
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

  if (documents.length === 0) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-slate-500">
        <FileText className="mx-auto h-10 w-10 text-slate-300 mb-2" />
        <p className="text-sm font-semibold text-slate-700">No source documents uploaded yet</p>
        <p className="text-xs text-slate-400 mt-1">
          Upload clinical notes, ECGs, Echo reports or coronary angiograms above to synthesize summary.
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
          return (
            <Card key={doc.id} className="border-slate-200 shadow-sm overflow-hidden">
              <div className="flex items-center justify-between p-4 bg-white">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-600 font-semibold border border-blue-100">
                    <FileText className="h-5 w-5" />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-sm text-slate-900">{doc.file_name}</span>
                      {doc.is_external ? (
                        <span className="text-[11px] font-bold px-2 py-0.5 rounded bg-purple-100 text-purple-700 border border-purple-200">
                          External ({doc.source_hospital || "Outside Facility"})
                        </span>
                      ) : (
                        <span className="text-[11px] font-medium px-2 py-0.5 rounded bg-slate-100 text-slate-600 capitalize">
                          {doc.document_type?.replace(/_/g, " ") || "Clinical Note"}
                        </span>
                      )}
                    </div>
                    <div className="flex items-center gap-3 text-xs text-slate-400 mt-0.5">
                      <span>{formatFileSize(doc.file_size_bytes)}</span>
                      {doc.page_count && <span>• {doc.page_count} page(s)</span>}
                      {doc.document_date && <span>• Doc Date: {doc.document_date}</span>}
                      <span>• Uploaded: {new Date(doc.created_at).toLocaleDateString("en-IN")}</span>
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-3">
                  {getStatusBadge(doc.extraction_status, doc.ocr_confidence)}

                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => setExpandedDocId(isExpanded ? null : doc.id)}
                    className="h-8 gap-1 text-xs text-slate-600"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    {isExpanded ? "Hide Text" : "View Extracted Text"}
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
                      Extracted Text Stream (PyMuPDF & Tesseract)
                    </span>
                    <span className="text-[10px] text-slate-400">
                      Chars: {doc.raw_text?.length || 0}
                    </span>
                  </div>
                  <pre className="max-h-64 overflow-y-auto rounded-lg bg-slate-950 p-3 font-mono text-xs leading-relaxed text-slate-300 whitespace-pre-wrap selection:bg-blue-600 selection:text-white">
                    {doc.raw_text || "No text extracted from this document."}
                  </pre>
                </div>
              )}
            </Card>
          );
        })}
      </div>
    </div>
  );
};
