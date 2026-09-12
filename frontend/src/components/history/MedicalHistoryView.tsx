import React, { useState, useEffect } from "react";
import {
  FileText,
  Building2,
  Calendar,
  Pill,
  HeartPulse,
  FolderOpen,
  RefreshCw,
} from "lucide-react";
import { api } from "../../services/api";
import { MedicalHistory, DocumentItem } from "../../types";

interface Props {
  mrn: string;
}

export const MedicalHistoryView: React.FC<Props> = ({ mrn }) => {
  const [loading, setLoading] = useState(true);
  const [history, setHistory] = useState<MedicalHistory | null>(null);
  const [externalDocs, setExternalDocs] = useState<DocumentItem[]>([]);
  const [selectedDoc, setSelectedDoc] = useState<DocumentItem | null>(null);

  useEffect(() => {
    loadData();
  }, [mrn]);

  const loadData = async () => {
    try {
      setLoading(true);
      const [histData, extDocs] = await Promise.all([
        api.getMedicalHistory(mrn),
        api.getExternalRecords(mrn),
      ]);
      setHistory(histData);
      setExternalDocs(extDocs);
    } catch (err) {
      console.error("Failed to load medical history:", err);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center p-12 text-slate-400 gap-2">
        <RefreshCw className="w-5 h-5 animate-spin text-indigo-400" />
        Loading baseline medical history...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* 1. Comorbidities & Baseline Summary */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Comorbidities */}
        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 shadow-sm md:col-span-2">
          <div className="flex items-center gap-2 text-indigo-400 font-semibold text-xs uppercase tracking-wider mb-3">
            <HeartPulse className="w-4 h-4" />
            Identified Comorbidities & Risk Factors
          </div>
          {history?.comorbidities && history.comorbidities.length > 0 ? (
            <div className="flex flex-wrap gap-2">
              {history.comorbidities.map((item, idx) => (
                <span
                  key={idx}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800 text-slate-200 border border-slate-700 shadow-sm"
                >
                  {item}
                </span>
              ))}
            </div>
          ) : (
            <p className="text-xs text-slate-400 italic">
              No previous comorbidities recorded in clinical timeline.
            </p>
          )}
        </div>

        {/* External Records Count Metric */}
        <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 shadow-sm flex flex-col justify-between">
          <div className="flex items-center gap-2 text-purple-400 font-semibold text-xs uppercase tracking-wider">
            <FolderOpen className="w-4 h-4" />
            External Records
          </div>
          <div className="my-2">
            <div className="text-3xl font-bold text-purple-400">
              {history?.external_documents_count || externalDocs.length || 0}
            </div>
            <p className="text-xs text-slate-400 mt-0.5">
              Documents from outside hospitals / labs
            </p>
          </div>
          <span className="text-[11px] text-purple-300/80 font-medium">
            Aggregated into AI Summary Context
          </span>
        </div>
      </div>

      {/* 2. External Documents List */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 pb-2 border-b border-slate-800">
          <div className="flex items-center gap-2 text-purple-400 font-semibold text-xs uppercase tracking-wider">
            <Building2 className="w-4 h-4" />
            External Medical Records Intake
          </div>
          <span className="text-xs text-slate-400">
            {externalDocs.length} record(s) tagged as external
          </span>
        </div>

        {externalDocs.length > 0 ? (
          <div className="divide-y divide-slate-800/80">
            {externalDocs.map((doc) => (
              <div
                key={doc.id}
                className="py-3 flex items-center justify-between hover:bg-slate-800/30 px-2 rounded-lg transition-colors cursor-pointer"
                onClick={() => setSelectedDoc(selectedDoc?.id === doc.id ? null : doc)}
              >
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-lg bg-purple-950/80 border border-purple-800/70 flex items-center justify-center text-purple-400">
                    <FileText className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-sm text-slate-200">
                        {doc.file_name}
                      </span>
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-purple-900/60 text-purple-300 border border-purple-700/80">
                        {doc.source_hospital || "External Facility"}
                      </span>
                    </div>
                    <div className="flex items-center gap-4 text-xs text-slate-400 mt-0.5">
                      <span>Type: {doc.document_type || "Medical Record"}</span>
                      {doc.document_date && (
                        <span className="flex items-center gap-1">
                          <Calendar className="w-3 h-3 text-slate-400" />
                          Date: {doc.document_date}
                        </span>
                      )}
                      <span>OCR: {doc.ocr_confidence ? `${Math.round(doc.ocr_confidence * 100)}%` : "N/A"}</span>
                    </div>
                  </div>
                </div>

                <div className="text-right">
                  <span className="text-xs text-indigo-400 hover:text-indigo-300 font-medium">
                    {selectedDoc?.id === doc.id ? "Hide Text" : "View Text"}
                  </span>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-slate-400 italic py-3 text-center">
            No external medical documents uploaded yet for this patient.
          </p>
        )}

        {/* Selected Document Text Preview Modal / Accordion */}
        {selectedDoc && (
          <div className="mt-4 p-4 rounded-xl bg-slate-950 border border-purple-900/40 text-xs text-slate-300">
            <div className="flex items-center justify-between pb-2 mb-2 border-b border-slate-800 font-semibold text-purple-400">
              <span>Extracted Text: {selectedDoc.file_name}</span>
              <button
                type="button"
                onClick={() => setSelectedDoc(null)}
                className="text-slate-400 hover:text-white"
              >
                ✕ Close
              </button>
            </div>
            <pre className="whitespace-pre-wrap font-mono text-[11px] text-slate-300 max-h-60 overflow-y-auto leading-relaxed">
              {selectedDoc.raw_text || "[No extracted text content available]"}
            </pre>
          </div>
        )}
      </div>

      {/* 3. Baseline & Historical Medications */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 shadow-sm">
        <div className="flex items-center gap-2 text-teal-400 font-semibold text-xs uppercase tracking-wider mb-4 pb-2 border-b border-slate-800">
          <Pill className="w-4 h-4" />
          Baseline & Historical Medications Profile
        </div>

        {history?.baseline_medications && history.baseline_medications.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="bg-slate-950/60 text-slate-400 text-[11px] uppercase tracking-wider border-b border-slate-800">
                <tr>
                  <th className="py-2.5 px-3">Brand Name</th>
                  <th className="py-2.5 px-3">Generic Name</th>
                  <th className="py-2.5 px-3">Dose & Freq</th>
                  <th className="py-2.5 px-3">Route</th>
                  <th className="py-2.5 px-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {history.baseline_medications.map((med) => (
                  <tr key={med.id} className="hover:bg-slate-800/20">
                    <td className="py-2 px-3 font-semibold text-white">{med.drug_name}</td>
                    <td className="py-2 px-3 text-slate-400">{med.generic_name || "—"}</td>
                    <td className="py-2 px-3">
                      {med.dose} {med.frequency}
                    </td>
                    <td className="py-2 px-3 text-slate-400">{med.route}</td>
                    <td className="py-2 px-3">
                      <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-slate-800 text-slate-300 border border-slate-700">
                        {med.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-xs text-slate-400 italic py-2">
            No baseline medications logged yet.
          </p>
        )}
      </div>
    </div>
  );
};
