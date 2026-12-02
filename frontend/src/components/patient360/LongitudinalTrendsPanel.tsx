import React, { useEffect, useState } from "react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";
import { TrendingUp, Clock, AlertTriangle, Calendar } from "lucide-react";
import { api } from "@/services/api";
import { LongitudinalRecordResponse } from "@/types";

interface LongitudinalTrendsPanelProps {
  mrn: string;
  selectedEncounterId?: number | null;
}

const TIMELINE_MODES = [
  { id: "complete", label: "Complete Longitudinal" },
  { id: "encounter", label: "Selected Encounter" },
  { id: "investigations", label: "Investigations Only" },
  { id: "medications", label: "Medication History" },
  { id: "procedures", label: "Procedures & Cath" },
  { id: "documents", label: "Clinical Documents" },
];

export const LongitudinalTrendsPanel: React.FC<LongitudinalTrendsPanelProps> = ({
  mrn,
  selectedEncounterId,
}) => {
  const [mode, setMode] = useState<string>("complete");
  const [data, setData] = useState<LongitudinalRecordResponse | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const res = await api.getPatientLongitudinal(
          mrn,
          mode,
          mode === "encounter" && selectedEncounterId ? selectedEncounterId : undefined
        );
        setData(res);
      } catch (err) {
        console.error("Failed to load longitudinal record:", err);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [mrn, mode, selectedEncounterId]);

  const trendEntries = Object.entries(data?.trends || {});

  return (
    <div className="space-y-6">
      {/* Mode Selector */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
          <TrendingUp className="w-4 h-4 text-blue-600" />
          Longitudinal Clinical Trajectory & Dated Numeric Trends
        </div>
        <div className="flex flex-wrap gap-1.5">
          {TIMELINE_MODES.map((m) => (
            <button
              key={m.id}
              type="button"
              onClick={() => setMode(m.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                mode === m.id
                  ? "bg-blue-600 text-white shadow-sm"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200"
              }`}
            >
              {m.label}
            </button>
          ))}
        </div>
      </div>

      {/* Numeric Trend Charts */}
      <div className="space-y-3">
        <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
          Dated Quantitative Trends (All Authorized Encounters)
        </h3>
        {trendEntries.length === 0 ? (
          <div className="bg-white border border-slate-200 rounded-xl p-6 text-xs text-slate-500 text-center">
            No dated numeric measurements (LVEF, BP, HR, Troponin, Creatinine, LDL, HbA1c) documented yet across encounters.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {trendEntries.map(([key, series]) => (
              <div
                key={key}
                className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm space-y-3"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-sm font-bold text-slate-900">{series.metric}</div>
                    <div className="text-[11px] text-slate-500">
                      Unit: <span className="font-mono font-semibold">{series.unit || "N/A"}</span> •{" "}
                      {series.points.length} dated point(s)
                    </div>
                  </div>
                  {!series.comparable && (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200 text-[11px] font-semibold">
                      <AlertTriangle className="w-3 h-3" /> Unit Mismatch
                    </span>
                  )}
                </div>

                {!series.comparable ? (
                  <div className="rounded-lg bg-amber-50 border border-amber-200 p-3 text-xs text-amber-900 space-y-1">
                    <p className="font-semibold">Trend line suppressed for clinical safety</p>
                    <p className="text-[11px]">
                      {series.non_comparable_reason ||
                        "Measurements recorded in non-comparable units; inspect individual dated values below."}
                    </p>
                    <ul className="pt-1 space-y-0.5 font-mono text-[11px]">
                      {series.points.map((pt, i) => (
                        <li key={i}>
                          {pt.date.slice(0, 10)}: {pt.value} {pt.unit} (Enc #{pt.encounter_id})
                        </li>
                      ))}
                    </ul>
                  </div>
                ) : (
                  <div className="h-48 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={series.points}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis
                          dataKey="date"
                          tickFormatter={(v) => String(v).slice(0, 10)}
                          tick={{ fontSize: 10, fill: "#64748b" }}
                        />
                        <YAxis tick={{ fontSize: 10, fill: "#64748b" }} width={40} />
                        <Tooltip
                          labelFormatter={(v) => `Date: ${String(v).slice(0, 10)}`}
                          formatter={(val: number | string, name: string) => [
                            `${val} ${series.unit}`,
                            name === "diastolic" ? "Diastolic" : series.metric,
                          ]}
                        />
                        <Legend wrapperStyle={{ fontSize: 11 }} />
                        <Line
                          type="monotone"
                          dataKey="value"
                          name={key === "blood_pressure" ? "Systolic BP" : series.metric}
                          stroke="#2563eb"
                          strokeWidth={2}
                          dot={{ r: 3.5 }}
                        />
                        {key === "blood_pressure" && (
                          <Line
                            type="monotone"
                            dataKey="diastolic"
                            name="Diastolic BP"
                            stroke="#0d9488"
                            strokeWidth={2}
                            dot={{ r: 3.5 }}
                          />
                        )}
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Chronological Longitudinal Events */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
            <Clock className="w-4 h-4 text-indigo-600" />
            Chronological Clinical Events ({data?.events.length || 0})
          </div>
          {loading && <span className="text-xs text-slate-500">Refreshing timeline...</span>}
        </div>

        {!data || data.events.length === 0 ? (
          <div className="py-8 text-center text-xs text-slate-500">
            No information documented for the selected timeline filter.
          </div>
        ) : (
          <div className="relative border-l-2 border-slate-200 ml-3 space-y-4 pl-5">
            {data.events.map((ev, idx) => (
              <div key={idx} className="relative">
                <span className="absolute -left-[25px] top-1.5 w-3 h-3 rounded-full bg-blue-600 ring-4 ring-white" />
                <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-500">
                  <span className="inline-flex items-center gap-1 font-mono font-semibold text-slate-700">
                    <Calendar className="w-3 h-3" />
                    {String(ev.date).slice(0, 16).replace("T", " ")}
                  </span>
                  <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-semibold uppercase">
                    {ev.type}
                  </span>
                  <span className="text-slate-400">Encounter #{ev.encounter_id}</span>
                </div>
                <div className="text-xs font-bold text-slate-900 mt-0.5">{ev.title}</div>
                {ev.detail && <p className="text-xs text-slate-600 mt-0.5">{ev.detail}</p>}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
