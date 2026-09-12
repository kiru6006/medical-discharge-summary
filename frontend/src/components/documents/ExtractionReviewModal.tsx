import React, { useEffect, useState } from "react";
import { DocumentItem, ExtractedData } from "../../types";
import { api } from "../../services/api";
import { HospitalSourceTag } from "./HospitalSourceTag";

interface ExtractionReviewModalProps {
  document: DocumentItem;
  isOpen: boolean;
  onClose: () => void;
  onExtractionConfirmed?: () => void;
}

const CATEGORY_OPTIONS = [
  { key: "primary_diagnosis", label: "Primary Diagnosis (🔴 Critical)" },
  { key: "critical_labs", label: "Critical Lab Values (🔴 Critical)" },
  { key: "medications", label: "Medications (🔴 Critical)" },
  { key: "secondary_diagnoses", label: "Secondary Diagnoses (🟠 High)" },
  { key: "comorbidities", label: "Comorbidities & Past History (🟠 High)" },
  { key: "key_imaging", label: "Key Imaging & Diagnostics (🟠 High)" },
  { key: "procedures", label: "Procedures & Interventions (🟠 High)" },
  { key: "lab_summary", label: "Lab Summary (🟡 Medium)" },
  { key: "hospital_course", label: "Hospital Course & Narrative (🟡 Medium)" },
  { key: "follow_up_plan", label: "Follow-up & Instructions (🟢 Standard)" },
  { key: "condition", label: "Condition at Discharge (🟢 Standard)" },
];

export const ExtractionReviewModal: React.FC<ExtractionReviewModalProps> = ({
  document,
  isOpen,
  onClose,
  onExtractionConfirmed,
}) => {
  const [items, setItems] = useState<ExtractedData[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [editingItemId, setEditingItemId] = useState<number | null>(null);
  const [editJsonText, setEditJsonText] = useState("");
  const [editCategory, setEditCategory] = useState("");

  const fetchExtractions = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getDocumentExtractedData(document.id);
      setItems(data);
    } catch (err: any) {
      setError(err?.message || "Failed to load extracted clinical items");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      fetchExtractions();
    }
  }, [isOpen, document.id]);

  if (!isOpen) return null;

  const handleAcceptItem = async (itemId: number) => {
    try {
      await api.acceptExtraction(document.id, {
        accepted_items: [itemId],
        rejected_items: [],
        modified_items: [],
      });
      setItems((prev) =>
        prev.map((it) => (it.id === itemId ? { ...it, acceptance_status: "accepted" } : it))
      );
    } catch (err: any) {
      setError(err?.message || "Failed to accept item");
    }
  };

  const handleRejectItem = async (itemId: number) => {
    try {
      await api.acceptExtraction(document.id, {
        accepted_items: [],
        rejected_items: [itemId],
        modified_items: [],
      });
      setItems((prev) =>
        prev.map((it) => (it.id === itemId ? { ...it, acceptance_status: "rejected" } : it))
      );
    } catch (err: any) {
      setError(err?.message || "Failed to reject item");
    }
  };

  const startEditing = (item: ExtractedData) => {
    setEditingItemId(item.id);
    setEditJsonText(JSON.stringify(item.data, null, 2));
    setEditCategory(item.target_category || "hospital_course");
  };

  const handleSaveEdit = async (itemId: number) => {
    try {
      let parsedData = {};
      try {
        parsedData = JSON.parse(editJsonText);
      } catch {
        setError("Invalid JSON format in edit payload");
        return;
      }

      await api.acceptExtraction(document.id, {
        accepted_items: [],
        rejected_items: [],
        modified_items: [
          {
            id: itemId,
            data: parsedData,
            target_category: editCategory,
          },
        ],
      });

      setItems((prev) =>
        prev.map((it) =>
          it.id === itemId
            ? {
                ...it,
                data: parsedData,
                target_category: editCategory,
                acceptance_status: "modified",
              }
            : it
        )
      );
      setEditingItemId(null);
    } catch (err: any) {
      setError(err?.message || "Failed to save modification");
    }
  };

  const handleAcceptAllPending = async () => {
    const pendingIds = items
      .filter((i) => i.acceptance_status === "pending")
      .map((i) => i.id);
    if (pendingIds.length === 0) return;

    setSaving(true);
    try {
      await api.acceptExtraction(document.id, {
        accepted_items: pendingIds,
        rejected_items: [],
        modified_items: [],
      });
      setItems((prev) =>
        prev.map((it) =>
          pendingIds.includes(it.id) ? { ...it, acceptance_status: "accepted" } : it
        )
      );
    } catch (err: any) {
      setError(err?.message || "Failed to accept all items");
    } finally {
      setSaving(false);
    }
  };

  const acceptedCount = items.filter((i) => i.acceptance_status === "accepted" || i.acceptance_status === "modified").length;
  const pendingCount = items.filter((i) => i.acceptance_status === "pending").length;
  const rejectedCount = items.filter((i) => i.acceptance_status === "rejected").length;

  // Group items by target_category
  const groupedItems: Record<string, ExtractedData[]> = {};
  items.forEach((item) => {
    const cat = item.target_category || "hospital_course";
    if (!groupedItems[cat]) groupedItems[cat] = [];
    groupedItems[cat].push(item);
  });

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-xs p-4">
      <div className="bg-white rounded-2xl shadow-2xl border border-gray-200 w-full max-w-4xl max-h-[90vh] flex flex-col overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        {/* Header */}
        <div className="px-6 py-4 border-b border-gray-200 bg-gray-50/80 flex items-center justify-between">
          <div className="space-y-1">
            <div className="flex items-center gap-3">
              <h2 className="text-base font-bold text-gray-900">
                Extraction & Category Auto-Mapping Review
              </h2>
              <HospitalSourceTag document={document} interactive={false} />
            </div>
            <p className="text-xs text-gray-500">
              Document: <span className="font-semibold text-gray-700">{document.file_name}</span> (
              {document.document_type || "Unclassified"}) · Doctor confirmation gate controls what enters summary cards.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 text-xl font-bold p-1 leading-none"
          >
            ✕
          </button>
        </div>

        {/* Action Status Ribbon */}
        <div className="px-6 py-2.5 bg-indigo-50/60 border-b border-indigo-100 flex items-center justify-between text-xs">
          <div className="flex items-center gap-4">
            <span className="font-medium text-gray-700">
              Total Points: <strong className="text-gray-900">{items.length}</strong>
            </span>
            <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold bg-emerald-100 px-2 py-0.5 rounded-full">
              ✓ {acceptedCount} Accepted / Modified
            </span>
            <span className="inline-flex items-center gap-1 text-amber-700 font-semibold bg-amber-100 px-2 py-0.5 rounded-full">
              ⏳ {pendingCount} Pending Review
            </span>
            {rejectedCount > 0 && (
              <span className="inline-flex items-center gap-1 text-red-700 font-semibold bg-red-100 px-2 py-0.5 rounded-full">
                ✕ {rejectedCount} Rejected
              </span>
            )}
          </div>

          <div className="flex items-center gap-2">
            {pendingCount > 0 && (
              <button
                type="button"
                onClick={handleAcceptAllPending}
                disabled={saving}
                className="px-3 py-1 bg-emerald-600 hover:bg-emerald-700 text-white font-medium rounded-lg shadow-xs transition-colors"
              >
                {saving ? "Accepting..." : "✓ Accept All Pending"}
              </button>
            )}
          </div>
        </div>

        {error && (
          <div className="mx-6 mt-3 p-3 bg-red-50 text-red-700 text-xs rounded-lg border border-red-200">
            {error}
          </div>
        )}

        {/* Body content */}
        <div className="flex-1 overflow-y-auto px-6 py-4 space-y-6">
          {loading ? (
            <div className="py-16 text-center text-gray-400 text-sm animate-pulse">
              Loading extracted data mappings...
            </div>
          ) : items.length === 0 ? (
            <div className="py-16 text-center text-gray-500 text-sm">
              <div className="text-3xl mb-2">📋</div>
              <p className="font-semibold text-gray-700">No clinical extractions found for this document.</p>
              <p className="text-xs text-gray-400 mt-1">
                Verify document text or trigger a Re-extract to extract clinical facts.
              </p>
            </div>
          ) : (
            Object.entries(groupedItems).map(([catKey, catItems]) => {
              const catMeta = CATEGORY_OPTIONS.find((c) => c.key === catKey) || {
                key: catKey,
                label: catKey.replace("_", " ").toUpperCase(),
              };

              return (
                <div key={catKey} className="space-y-3">
                  <div className="flex items-center justify-between pb-1.5 border-b border-gray-200">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-gray-900 tracking-wide uppercase">
                        {catMeta.label}
                      </span>
                      <span className="text-[11px] text-gray-400">({catItems.length} item{catItems.length > 1 ? "s" : ""})</span>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 gap-3">
                    {catItems.map((item) => {
                      const isEditing = editingItemId === item.id;
                      const statusColor =
                        item.acceptance_status === "accepted"
                          ? "border-emerald-300 bg-emerald-50/20"
                          : item.acceptance_status === "modified"
                          ? "border-blue-300 bg-blue-50/20"
                          : item.acceptance_status === "rejected"
                          ? "border-red-200 bg-red-50/20 opacity-60"
                          : "border-amber-200 bg-amber-50/10";

                      return (
                        <div
                          key={item.id}
                          className={`p-3.5 rounded-xl border transition-all text-xs ${statusColor}`}
                        >
                          <div className="flex items-start justify-between gap-3">
                            <div className="space-y-1 flex-1">
                              <div className="flex items-center gap-2">
                                <span className="font-bold text-gray-800 uppercase text-[10px] tracking-wider px-2 py-0.5 bg-gray-100 rounded">
                                  {item.data_type}
                                </span>
                                <span
                                  className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                                    item.acceptance_status === "accepted"
                                      ? "bg-emerald-100 text-emerald-800"
                                      : item.acceptance_status === "modified"
                                      ? "bg-blue-100 text-blue-800"
                                      : item.acceptance_status === "rejected"
                                      ? "bg-red-100 text-red-800"
                                      : "bg-amber-100 text-amber-800"
                                  }`}
                                >
                                  ● {item.acceptance_status.toUpperCase()}
                                </span>
                                {item.confidence && (
                                  <span className="text-[10px] text-gray-400">
                                    Conf: {Math.round(item.confidence * 100)}%
                                  </span>
                                )}
                              </div>

                              {isEditing ? (
                                <div className="mt-2 space-y-2">
                                  <div>
                                    <label className="block text-[11px] font-semibold text-gray-700 mb-0.5">
                                      Target Summary Card:
                                    </label>
                                    <select
                                      value={editCategory}
                                      onChange={(e) => setEditCategory(e.target.value)}
                                      className="w-full px-2 py-1 text-xs border border-gray-300 rounded bg-white"
                                    >
                                      {CATEGORY_OPTIONS.map((opt) => (
                                        <option key={opt.key} value={opt.key}>
                                          {opt.label}
                                        </option>
                                      ))}
                                    </select>
                                  </div>
                                  <div>
                                    <label className="block text-[11px] font-semibold text-gray-700 mb-0.5">
                                      Data JSON:
                                    </label>
                                    <textarea
                                      value={editJsonText}
                                      onChange={(e) => setEditJsonText(e.target.value)}
                                      rows={4}
                                      className="w-full font-mono text-[11px] p-2 border border-gray-300 rounded bg-white"
                                    />
                                  </div>
                                  <div className="flex gap-2">
                                    <button
                                      type="button"
                                      onClick={() => handleSaveEdit(item.id)}
                                      className="px-3 py-1 bg-blue-600 text-white font-medium rounded text-xs"
                                    >
                                      Save Modifications
                                    </button>
                                    <button
                                      type="button"
                                      onClick={() => setEditingItemId(null)}
                                      className="px-2.5 py-1 bg-gray-200 text-gray-700 rounded text-xs"
                                    >
                                      Cancel
                                    </button>
                                  </div>
                                </div>
                              ) : (
                                <div className="mt-1.5">
                                  <div className="bg-white p-2.5 rounded-lg border border-gray-200 font-mono text-[11px] text-gray-800 whitespace-pre-wrap">
                                    {JSON.stringify(item.data, null, 2)}
                                  </div>
                                  {item.original_text_snippet && (
                                    <p className="mt-1 text-[11px] text-gray-500 italic">
                                      Snippet: &quot;{item.original_text_snippet}&quot;
                                    </p>
                                  )}
                                </div>
                              )}
                            </div>

                            {/* Actions */}
                            {!isEditing && (
                              <div className="flex flex-col gap-1.5 shrink-0">
                                {item.acceptance_status !== "accepted" && (
                                  <button
                                    type="button"
                                    onClick={() => handleAcceptItem(item.id)}
                                    className="px-2.5 py-1 bg-emerald-50 hover:bg-emerald-100 text-emerald-700 border border-emerald-300 rounded font-medium text-xs transition-colors flex items-center gap-1"
                                  >
                                    <span>✓</span> Accept
                                  </button>
                                )}
                                <button
                                  type="button"
                                  onClick={() => startEditing(item)}
                                  className="px-2.5 py-1 bg-blue-50 hover:bg-blue-100 text-blue-700 border border-blue-300 rounded font-medium text-xs transition-colors flex items-center gap-1"
                                >
                                  <span>✎</span> Edit
                                </button>
                                {item.acceptance_status !== "rejected" && (
                                  <button
                                    type="button"
                                    onClick={() => handleRejectItem(item.id)}
                                    className="px-2.5 py-1 bg-red-50 hover:bg-red-100 text-red-700 border border-red-200 rounded font-medium text-xs transition-colors flex items-center gap-1"
                                  >
                                    <span>✕</span> Reject
                                  </button>
                                )}
                              </div>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-3.5 border-t border-gray-200 bg-gray-50 flex items-center justify-between">
          <span className="text-xs text-gray-500">
            Only <strong>Accepted / Modified</strong> items are fed into summary generation cards.
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => {
                if (onExtractionConfirmed) onExtractionConfirmed();
                onClose();
              }}
              className="px-4 py-2 text-xs font-semibold text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg shadow-sm transition-colors"
            >
              Done Reviewing
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
