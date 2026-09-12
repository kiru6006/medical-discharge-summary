import React, { useEffect, useState } from "react";
import { CategoryCompletenessResponse } from "../../types";
import { api } from "../../services/api";

interface CategoryCompletenessDashboardProps {
  encounterId: number;
  onGenerateSummary?: () => void;
  isGenerating?: boolean;
}

export const CategoryCompletenessDashboard: React.FC<CategoryCompletenessDashboardProps> = ({
  encounterId,
  onGenerateSummary,
  isGenerating = false,
}) => {
  const [data, setData] = useState<CategoryCompletenessResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expanded, setExpanded] = useState(false);

  const fetchCompleteness = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getCategoryCompleteness(encounterId);
      setData(res);
    } catch (err: any) {
      setError(err?.message || "Failed to load category completeness");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCompleteness();
  }, [encounterId]);

  if (loading) {
    return (
      <div className="bg-white rounded-xl p-4 border border-gray-200 shadow-xs animate-pulse text-xs text-gray-500">
        Analyzing category auto-mapping & hospital provenance across documents...
      </div>
    );
  }

  if (error || !data) {
    return null;
  }

  const foundCount = data.categories.filter((c) => c.status === "found").length;
  const partialCount = data.categories.filter((c) => c.status === "partial").length;
  const missingCount = data.categories.filter((c) => c.status === "missing").length;

  return (
    <div className="bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 rounded-xl border border-indigo-800/40 p-4 text-white shadow-lg space-y-3.5">
      {/* Top Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-indigo-500/20 border border-indigo-400/30 flex items-center justify-center text-base">
            🧭
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-bold tracking-tight text-white">
                Category Auto-Mapping & Hospital Provenance
              </h3>
              <span
                className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                  data.ready_to_generate
                    ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                    : "bg-amber-500/20 text-amber-300 border border-amber-500/40"
                }`}
              >
                {data.ready_to_generate ? "✓ Ready to Generate" : "⏳ Review Mappings"}
              </span>
            </div>
            <p className="text-[11px] text-indigo-200/80">
              {foundCount} cards mapped · {partialCount} partial · {missingCount} unmapped
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setExpanded(!expanded)}
            className="px-2.5 py-1 text-xs font-medium text-indigo-200 hover:text-white bg-indigo-900/50 hover:bg-indigo-900/80 rounded-lg border border-indigo-700/50 transition-colors"
          >
            {expanded ? "Hide Details ▲" : "View Card Mappings ▼"}
          </button>
          <button
            type="button"
            onClick={fetchCompleteness}
            className="p-1.5 text-xs text-indigo-300 hover:text-white bg-indigo-900/50 rounded-lg border border-indigo-700/50 transition-colors"
            title="Refresh completeness analysis"
          >
            ↻
          </button>
          {onGenerateSummary && (
            <button
              type="button"
              onClick={onGenerateSummary}
              disabled={isGenerating}
              className="px-3.5 py-1.5 text-xs font-semibold text-white bg-gradient-to-r from-indigo-500 to-indigo-600 hover:from-indigo-600 hover:to-indigo-700 rounded-lg shadow-md transition-all disabled:opacity-50"
            >
              {isGenerating ? "Generating..." : "⚡ Generate Summary"}
            </button>
          )}
        </div>
      </div>

      {/* Summary Category Pills Row */}
      <div className="flex flex-wrap gap-1.5 pt-1">
        {data.categories.map((cat) => {
          const isFound = cat.status === "found";
          const isPartial = cat.status === "partial";
          return (
            <div
              key={cat.name}
              className={`flex items-center gap-1.5 px-2 py-1 rounded-md text-[11px] border font-medium ${
                isFound
                  ? "bg-emerald-950/40 border-emerald-500/40 text-emerald-300"
                  : isPartial
                  ? "bg-amber-950/40 border-amber-500/40 text-amber-300"
                  : "bg-slate-800/40 border-slate-700/50 text-slate-400"
              }`}
              title={`${cat.title}: ${cat.data_point_count} data point(s)`}
            >
              <span
                className={`w-1.5 h-1.5 rounded-full ${
                  isFound ? "bg-emerald-400" : isPartial ? "bg-amber-400" : "bg-slate-500"
                }`}
              />
              <span>{cat.title}</span>
              {cat.data_point_count > 0 && (
                <span className="opacity-75 text-[10px]">({cat.data_point_count})</span>
              )}
            </div>
          );
        })}
      </div>

      {/* Expanded Grid Details */}
      {expanded && (
        <div className="mt-3 pt-3 border-t border-indigo-800/40 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2.5 animate-in fade-in duration-150">
          {data.categories.map((cat) => (
            <div
              key={cat.name}
              className="p-2.5 bg-slate-900/60 rounded-lg border border-indigo-900/50 space-y-1.5"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-white truncate">{cat.title}</span>
                <span
                  className={`px-1.5 py-0.2 rounded text-[9px] font-bold uppercase tracking-wider ${
                    cat.priority === "critical"
                      ? "bg-red-500/20 text-red-300 border border-red-500/30"
                      : cat.priority === "high"
                      ? "bg-orange-500/20 text-orange-300 border border-orange-500/30"
                      : cat.priority === "medium"
                      ? "bg-yellow-500/20 text-yellow-300 border border-yellow-500/30"
                      : "bg-green-500/20 text-green-300 border border-green-500/30"
                  }`}
                >
                  {cat.priority}
                </span>
              </div>

              <div className="flex items-center justify-between text-[11px] text-indigo-200/70">
                <span>Status: <strong className="text-white capitalize">{cat.status}</strong></span>
                <span>Points: <strong className="text-white">{cat.data_point_count}</strong></span>
              </div>

              {/* Contributing Hospital Provenance */}
              {cat.sources && cat.sources.length > 0 ? (
                <div className="pt-1 flex flex-wrap gap-1">
                  {cat.sources.map((s, idx) => (
                    <span
                      key={idx}
                      className={`text-[9px] px-1.5 py-0.5 rounded border ${
                        s.is_external
                          ? "bg-purple-950/60 text-purple-300 border-purple-800/50"
                          : "bg-emerald-950/60 text-emerald-300 border-emerald-800/50"
                      }`}
                    >
                      {s.hospital} ({s.document_count} doc{s.document_count > 1 ? "s" : ""})
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-[10px] text-slate-500 italic">No document source mapped</p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
