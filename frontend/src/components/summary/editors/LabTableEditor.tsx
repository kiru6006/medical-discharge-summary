import React, { useState, useEffect } from "react";
import { Plus, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export interface LabRow {
  test: string;
  admission: string;
  discharge: string;
  reference: string;
}

interface LabTableEditorProps {
  content: string;
  onChange: (newContent: string) => void;
  onSave?: () => void;
  onCancel?: () => void;
}

const parseLabTable = (markdown: string): LabRow[] => {
  const rows: LabRow[] = [];
  const lines = markdown.split("\n");
  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed.startsWith("|") || trimmed.includes("---|---") || trimmed.toLowerCase().includes("reference")) {
      continue;
    }
    const cols = trimmed.split("|").map((c) => c.trim()).filter((_, i, arr) => i > 0 && i < arr.length - 1);
    if (cols.length >= 3) {
      rows.push({
        test: cols[0] || "",
        admission: cols[1] || "",
        discharge: cols[2] || "—",
        reference: cols[3] || "",
      });
    }
  }
  if (rows.length === 0) {
    return [
      { test: "Troponin I", admission: "3.4 ng/mL (High)", discharge: "0.12 ng/mL", reference: "< 0.04 ng/mL" },
      { test: "Hemoglobin", admission: "13.8 g/dL", discharge: "13.5 g/dL", reference: "13.0 - 17.0 g/dL" },
      { test: "Serum Creatinine", admission: "1.0 mg/dL", discharge: "0.9 mg/dL", reference: "0.7 - 1.2 mg/dL" },
      { test: "Total Cholesterol", admission: "210 mg/dL", discharge: "—", reference: "< 200 mg/dL" },
      { test: "HbA1c", admission: "7.2%", discharge: "—", reference: "< 6.5%" },
    ];
  }
  return rows;
};

const serializeLabTable = (rows: LabRow[]): string => {
  let md = "| Test | Admission | Discharge | Reference |\n|---|---|---|---|\n";
  for (const r of rows) {
    md += `| ${r.test} | ${r.admission || "—"} | ${r.discharge || "—"} | ${r.reference || "—"} |\n`;
  }
  return md.trim();
};

const COMMON_CARDIAC_TESTS = [
  { name: "Troponin I", unit: "ng/mL", ref: "< 0.04 ng/mL" },
  { name: "NT-proBNP", unit: "pg/mL", ref: "< 125 pg/mL" },
  { name: "CK-MB", unit: "ng/mL", ref: "< 5.0 ng/mL" },
  { name: "Serum Creatinine", unit: "mg/dL", ref: "0.7 - 1.2 mg/dL" },
  { name: "Serum Potassium", unit: "mEq/L", ref: "3.5 - 5.0 mEq/L" },
  { name: "Serum Sodium", unit: "mEq/L", ref: "135 - 145 mEq/L" },
  { name: "Hemoglobin", unit: "g/dL", ref: "13.0 - 17.0 g/dL" },
  { name: "HbA1c", unit: "%", ref: "< 6.5 %" },
  { name: "Total Cholesterol", unit: "mg/dL", ref: "< 200 mg/dL" },
  { name: "LDL Cholesterol", unit: "mg/dL", ref: "< 70 mg/dL (post-ACS)" },
  { name: "PT / INR", unit: "", ref: "0.8 - 1.2" },
];

export const LabTableEditor: React.FC<LabTableEditorProps> = ({
  content,
  onChange,
}) => {
  const [rows, setRows] = useState<LabRow[]>(() => parseLabTable(content));

  useEffect(() => {
    const serialized = serializeLabTable(rows);
    if (serialized !== content.trim()) {
      onChange(serialized);
    }
  }, [rows]);

  const updateRow = (index: number, field: keyof LabRow, value: string) => {
    setRows((prev) => {
      const next = [...prev];
      next[index] = { ...next[index], [field]: value };
      return next;
    });
  };

  const addRow = (testName = "", refRange = "") => {
    setRows((prev) => [
      ...prev,
      { test: testName, admission: "", discharge: "—", reference: refRange },
    ]);
  };

  const removeRow = (index: number) => {
    setRows((prev) => prev.filter((_, i) => i !== index));
  };

  return (
    <div className="space-y-4">
      {/* Quick Add Common Cardiac Tests */}
      <div className="flex flex-wrap items-center gap-1.5 p-2.5 bg-slate-50 rounded-xl border border-slate-200">
        <span className="text-[11px] font-semibold text-slate-500 mr-1">Quick Add:</span>
        {COMMON_CARDIAC_TESTS.map((t) => {
          const alreadyAdded = rows.some((r) => r.test.toLowerCase().includes(t.name.toLowerCase()));
          return (
            <button
              key={t.name}
              disabled={alreadyAdded}
              onClick={() => addRow(t.name, t.ref)}
              className={`text-[11px] px-2 py-0.5 rounded-md font-medium transition-all ${
                alreadyAdded
                  ? "bg-slate-200 text-slate-400 cursor-not-allowed"
                  : "bg-white text-slate-700 border border-slate-300 hover:border-blue-500 hover:text-blue-600 shadow-2xs"
              }`}
            >
              + {t.name}
            </button>
          );
        })}
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="w-full text-left text-xs border-collapse">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200 text-slate-700 font-semibold">
              <th className="py-2.5 px-3">Laboratory Investigation</th>
              <th className="py-2.5 px-3 w-40">Admission Value</th>
              <th className="py-2.5 px-3 w-40">Discharge Value</th>
              <th className="py-2.5 px-3 w-40">Reference Range</th>
              <th className="py-2.5 px-2 w-10 text-center"></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rows.map((row, idx) => {
              const isHigh =
                row.admission.toLowerCase().includes("high") ||
                row.admission.toLowerCase().includes("elevated") ||
                row.admission.includes("▲") ||
                row.discharge.toLowerCase().includes("high") ||
                row.discharge.includes("▲");

              const isLow =
                row.admission.toLowerCase().includes("low") ||
                row.admission.includes("▼") ||
                row.discharge.toLowerCase().includes("low") ||
                row.discharge.includes("▼");

              return (
                <tr
                  key={idx}
                  className={`hover:bg-slate-50/80 transition-colors ${
                    isHigh ? "bg-rose-50/20" : isLow ? "bg-blue-50/20" : ""
                  }`}
                >
                  <td className="py-2 px-3">
                    <Input
                      value={row.test}
                      onChange={(e) => updateRow(idx, "test", e.target.value)}
                      placeholder="e.g. Troponin I"
                      className="h-8 text-xs bg-transparent border-slate-200 font-medium"
                    />
                  </td>
                  <td className="py-2 px-3">
                    <Input
                      value={row.admission}
                      onChange={(e) => updateRow(idx, "admission", e.target.value)}
                      placeholder="e.g. 3.4 ng/mL"
                      className={`h-8 text-xs bg-transparent border-slate-200 ${
                        isHigh ? "text-rose-700 font-semibold" : isLow ? "text-blue-700 font-semibold" : ""
                      }`}
                    />
                  </td>
                  <td className="py-2 px-3">
                    <Input
                      value={row.discharge}
                      onChange={(e) => updateRow(idx, "discharge", e.target.value)}
                      placeholder="e.g. 0.12 ng/mL"
                      className="h-8 text-xs bg-transparent border-slate-200"
                    />
                  </td>
                  <td className="py-2 px-3">
                    <Input
                      value={row.reference}
                      onChange={(e) => updateRow(idx, "reference", e.target.value)}
                      placeholder="< 0.04 ng/mL"
                      className="h-8 text-xs bg-transparent border-slate-200 text-slate-500"
                    />
                  </td>
                  <td className="py-2 px-2 text-center">
                    <button
                      onClick={() => removeRow(idx)}
                      className="p-1.5 text-slate-400 hover:text-rose-600 rounded hover:bg-rose-50 transition-colors"
                      title="Remove Row"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="flex items-center justify-between">
        <Button
          size="sm"
          variant="outline"
          onClick={() => addRow()}
          className="gap-1.5 text-xs text-sky-700 border-sky-200 hover:bg-sky-50"
        >
          <Plus className="h-3.5 w-3.5" />
          Add Custom Lab Row
        </Button>
        <div className="text-[11px] text-slate-400">
          {rows.length} Lab investigations documented
        </div>
      </div>
    </div>
  );
};
