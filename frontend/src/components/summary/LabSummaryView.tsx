import React, { useState, useEffect } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  FlaskConical,
  HelpCircle,
} from "lucide-react";
import { LabSummary, LabResultItem } from "@/types";
import { api } from "@/services/api";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";

interface LabSummaryViewProps {
  encounterId: number;
}

export const LabSummaryView: React.FC<LabSummaryViewProps> = ({ encounterId }) => {
  const [labSummary, setLabSummary] = useState<LabSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [collapsedCategories, setCollapsedCategories] = useState<Record<string, boolean>>({});

  useEffect(() => {
    loadLabSummary();
  }, [encounterId]);

  const loadLabSummary = async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await api.getLabSummary(encounterId);
      setLabSummary(data);
    } catch (err: any) {
      setError(err.message || "Failed to load laboratory summary");
    } finally {
      setLoading(false);
    }
  };

  const toggleCategory = (cat: string) => {
    setCollapsedCategories((prev) => ({ ...prev, [cat]: !prev[cat] }));
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center p-12 text-slate-400">
        <Activity className="h-6 w-6 animate-spin text-blue-600 mr-2" />
        <span className="text-sm font-medium">Synthesizing clinical laboratory investigations...</span>
      </div>
    );
  }

  if (error || !labSummary) {
    return (
      <div className="rounded-xl border border-amber-200 bg-amber-50/50 p-4 text-xs text-amber-800 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 text-amber-600" />
          <span>{error || "No structured laboratory investigations found for this encounter."}</span>
        </div>
      </div>
    );
  }

  const categoryNames = Object.keys(labSummary.categories || {});

  // Visual Reference Range Bar
  const renderRangeBar = (item: LabResultItem) => {
    if (
      item.value_numeric === null ||
      item.value_numeric === undefined ||
      item.reference_low === null ||
      item.reference_low === undefined ||
      item.reference_high === null ||
      item.reference_high === undefined ||
      item.reference_high <= item.reference_low
    ) {
      return (
        <span className="text-[11px] font-mono text-slate-400">
          {item.reference_range_text || "—"}
        </span>
      );
    }

    const min = item.reference_low * 0.7;
    const max = item.reference_high * 1.3;
    const range = max - min;
    const valPercent = Math.max(0, Math.min(100, ((item.value_numeric - min) / range) * 100));
    const lowPercent = Math.max(0, Math.min(100, ((item.reference_low - min) / range) * 100));
    const highPercent = Math.max(0, Math.min(100, ((item.reference_high - min) / range) * 100));

    const isHigh = item.abnormality_direction === "high";
    const isLow = item.abnormality_direction === "low";

    return (
      <div className="flex flex-col gap-1 w-44">
        <div className="relative h-2.5 w-full rounded-full bg-slate-100 overflow-hidden border border-slate-200">
          {/* Normal Target Range Zone */}
          <div
            className="absolute top-0 bottom-0 bg-emerald-200/70"
            style={{
              left: `${lowPercent}%`,
              width: `${highPercent - lowPercent}%`,
            }}
          />
          {/* Value Marker */}
          <div
            className={`absolute top-0 bottom-0 w-2.5 -ml-1 rounded-full shadow-xs ${
              isHigh
                ? "bg-rose-600 ring-2 ring-rose-200"
                : isLow
                ? "bg-blue-600 ring-2 ring-blue-200"
                : "bg-emerald-600 ring-2 ring-emerald-200"
            }`}
            style={{ left: `${valPercent}%` }}
          />
        </div>
        <div className="flex justify-between text-[10px] text-slate-400 font-mono">
          <span>{item.reference_low}</span>
          <span className="text-slate-500 font-medium">Ref: {item.reference_low} - {item.reference_high}</span>
          <span>{item.reference_high}</span>
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-4">
      {/* Missing Expected Tests Warning Box */}
      {labSummary.missing_expected_tests && labSummary.missing_expected_tests.length > 0 && (
        <div className="rounded-xl border border-blue-200 bg-blue-50/60 p-4 shadow-2xs">
          <div className="flex items-start gap-2.5">
            <HelpCircle className="h-4 w-4 text-blue-600 shrink-0 mt-0.5" />
            <div className="space-y-1">
              <h5 className="font-bold text-xs text-blue-900">
                Cardiology Panel Review — Missing Expected Investigations
              </h5>
              <p className="text-xs text-blue-800">
                The following expected cardiac baseline investigations were not identified in the uploaded documents:
              </p>
              <div className="flex flex-wrap gap-1.5 pt-1">
                {labSummary.missing_expected_tests.slice(0, 8).map((t, idx) => (
                  <span
                    key={idx}
                    className="inline-flex items-center px-2 py-0.5 rounded-md bg-white text-blue-800 border border-blue-200 text-[11px] font-medium"
                  >
                    {t}
                  </span>
                ))}
                {labSummary.missing_expected_tests.length > 8 && (
                  <span className="text-[11px] text-blue-600 font-medium self-center">
                    +{labSummary.missing_expected_tests.length - 8} more
                  </span>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Validation Warnings */}
      {labSummary.extraction_warnings && labSummary.extraction_warnings.length > 0 && (
        <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-3.5 shadow-2xs">
          <div className="flex items-start gap-2">
            <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
            <div>
              <h5 className="font-bold text-xs text-amber-900">
                Extraction & Deterministic Lab Validation Notes ({labSummary.extraction_warnings.length})
              </h5>
              <ul className="mt-1 space-y-0.5 text-xs text-amber-800">
                {labSummary.extraction_warnings.slice(0, 4).map((w, idx) => (
                  <li key={idx} className="flex items-start gap-1.5">
                    <span className="text-amber-500">•</span>
                    <span>{w}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* Categorized Panels */}
      {categoryNames.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-slate-500">
          <FlaskConical className="mx-auto h-8 w-8 text-slate-300 mb-1" />
          <p className="text-xs font-semibold text-slate-700">No lab items extracted</p>
          <p className="text-[11px] text-slate-400 mt-0.5">Upload a blood investigation report or re-extract existing documents.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {categoryNames.map((category) => {
            const items = labSummary.categories[category] || [];
            const isCollapsed = !!collapsedCategories[category];
            const abnormalCount = items.filter((i) => i.is_abnormal).length;

            return (
              <Card key={category} className="border-slate-200 shadow-sm overflow-hidden">
                <div
                  onClick={() => toggleCategory(category)}
                  className="flex items-center justify-between p-3.5 bg-slate-50 border-b border-slate-200 cursor-pointer select-none hover:bg-slate-100/80 transition-colors"
                >
                  <div className="flex items-center gap-2">
                    <FlaskConical className="h-4 w-4 text-blue-600" />
                    <h4 className="font-bold text-xs text-slate-900 tracking-tight">{category}</h4>
                    <span className="text-[11px] text-slate-400 font-mono">({items.length} tests)</span>
                  </div>

                  <div className="flex items-center gap-2">
                    {abnormalCount > 0 ? (
                      <span className="text-[11px] font-bold px-2 py-0.5 rounded-full bg-rose-100 text-rose-700 border border-rose-200">
                        {abnormalCount} Abnormal
                      </span>
                    ) : (
                      <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700 border border-emerald-200 flex items-center gap-1">
                        <CheckCircle2 className="h-3 w-3" /> All Normal
                      </span>
                    )}
                    {isCollapsed ? (
                      <ChevronDown className="h-4 w-4 text-slate-400" />
                    ) : (
                      <ChevronUp className="h-4 w-4 text-slate-400" />
                    )}
                  </div>
                </div>

                {!isCollapsed && (
                  <div className="overflow-x-auto bg-white">
                    <table className="w-full text-left text-xs border-collapse">
                      <thead>
                        <tr className="bg-slate-50/50 border-b border-slate-100 text-slate-500 font-semibold">
                          <th className="py-2.5 px-3.5">Investigation</th>
                          <th className="py-2.5 px-3">Result / Value</th>
                          <th className="py-2.5 px-3">Flag / Status</th>
                          <th className="py-2.5 px-3 w-48">Reference Window</th>
                          <th className="py-2.5 px-3 text-right">Source</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {items.map((item, idx) => {
                          const isHigh = item.abnormality_direction === "high";
                          const isLow = item.abnormality_direction === "low";
                          const isCritical = item.clinical_significance === "critical";

                          return (
                            <tr
                              key={idx}
                              className={`hover:bg-slate-50/80 transition-colors ${
                                isCritical
                                  ? "bg-rose-50/40"
                                  : isHigh
                                  ? "bg-rose-50/20"
                                  : isLow
                                  ? "bg-blue-50/20"
                                  : ""
                              }`}
                            >
                              <td className="py-2.5 px-3.5">
                                <div className="font-semibold text-slate-900">{item.standardized_name}</div>
                                {item.test_name && item.test_name !== item.standardized_name && (
                                  <div className="text-[10px] text-slate-400 font-mono">Original: {item.test_name}</div>
                                )}
                              </td>

                              <td className="py-2.5 px-3">
                                <span
                                  className={`font-mono text-xs ${
                                    isCritical
                                      ? "font-bold text-rose-700 underline"
                                      : isHigh
                                      ? "font-bold text-rose-600"
                                      : isLow
                                      ? "font-bold text-blue-600"
                                      : "text-slate-800"
                                  }`}
                                >
                                  {item.value} {item.unit || item.standardized_unit || ""}
                                </span>
                              </td>

                              <td className="py-2.5 px-3">
                                {isCritical ? (
                                  <Badge variant="danger" className="text-[10px] uppercase tracking-wider font-bold">
                                    Critical ▲
                                  </Badge>
                                ) : isHigh ? (
                                  <span className="inline-flex items-center gap-0.5 text-[11px] font-bold text-rose-700 bg-rose-50 px-2 py-0.5 rounded border border-rose-200">
                                    <ArrowUpRight className="h-3 w-3" /> High
                                  </span>
                                ) : isLow ? (
                                  <span className="inline-flex items-center gap-0.5 text-[11px] font-bold text-blue-700 bg-blue-50 px-2 py-0.5 rounded border border-blue-200">
                                    <ArrowDownRight className="h-3 w-3" /> Low
                                  </span>
                                ) : (
                                  <span className="text-[11px] font-medium text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded border border-emerald-200">
                                    Normal
                                  </span>
                                )}
                              </td>

                              <td className="py-2.5 px-3">
                                {renderRangeBar(item)}
                              </td>

                              <td className="py-2.5 px-3 text-right">
                                <span className="text-[10px] font-mono text-slate-400 truncate max-w-32 inline-block" title={item.source_file_name || ""}>
                                  {item.source_file_name || "Doc"}
                                </span>
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                )}
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
};
