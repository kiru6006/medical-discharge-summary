import React, { useState, useEffect } from "react";
import { Plus, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export interface MedRow {
  drug: string;
  generic: string;
  dose: string;
  frequency: string;
  route: string;
  status: string;
}

interface MedTableEditorProps {
  content: string;
  onChange: (newContent: string) => void;
  onSave?: () => void;
  onCancel?: () => void;
}

const parseMedTable = (markdown: string): MedRow[] => {
  const rows: MedRow[] = [];
  const lines = markdown.split("\n");
  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed.startsWith("|") || trimmed.includes("---|---") || trimmed.toLowerCase().includes("generic name")) {
      continue;
    }
    const cols = trimmed.split("|").map((c) => c.trim()).filter((_, i, arr) => i > 0 && i < arr.length - 1);
    if (cols.length >= 4) {
      rows.push({
        drug: (cols[0] || "").replace(/^Tab\.\s*/i, ""),
        generic: cols[1] || "",
        dose: cols[2] || "",
        frequency: cols[3] || "OD",
        route: cols[4] || "Oral",
        status: (cols[5] || "Continued").toLowerCase(),
      });
    }
  }
  if (rows.length === 0) {
    return [
      { drug: "Ecosprin", generic: "Aspirin", dose: "75 mg", frequency: "OD", route: "Oral", status: "continued" },
      { drug: "Atorva", generic: "Atorvastatin", dose: "40 mg", frequency: "HS", route: "Oral", status: "continued" },
      { drug: "Met-XL", generic: "Metoprolol Succinate", dose: "25 mg", frequency: "OD", route: "Oral", status: "continued" },
      { drug: "Telma", generic: "Telmisartan", dose: "40 mg", frequency: "OD", route: "Oral", status: "continued" },
    ];
  }
  return rows;
};

const serializeMedTable = (rows: MedRow[]): string => {
  const activeRows = rows.filter((r) => r.status !== "stopped");
  const stoppedRows = rows.filter((r) => r.status === "stopped");

  let md = "| Drug | Generic Name | Dose | Frequency | Route | Status |\n|---|---|---|---|---|---|\n";
  for (const r of activeRows) {
    const statusCap = r.status.charAt(0).toUpperCase() + r.status.slice(1);
    md += `| Tab. ${r.drug} | ${r.generic} | ${r.dose} | ${r.frequency} | ${r.route} | ${statusCap} |\n`;
  }
  for (const r of stoppedRows) {
    md += `| Tab. ${r.drug} | ${r.generic} | ${r.dose} | ${r.frequency} | ${r.route} | Stopped |\n`;
  }
  return md.trim();
};

export const MedTableEditor: React.FC<MedTableEditorProps> = ({
  content,
  onChange,
}) => {
  const [rows, setRows] = useState<MedRow[]>(() => parseMedTable(content));

  useEffect(() => {
    const serialized = serializeMedTable(rows);
    if (serialized !== content.trim()) {
      onChange(serialized);
    }
  }, [rows]);

  const updateRow = (index: number, field: keyof MedRow, value: string) => {
    setRows((prev) => {
      const next = [...prev];
      next[index] = { ...next[index], [field]: value };
      return next;
    });
  };

  const addRow = () => {
    setRows((prev) => [
      ...prev,
      { drug: "", generic: "", dose: "", frequency: "OD", route: "Oral", status: "new" },
    ]);
  };

  const removeRow = (index: number) => {
    setRows((prev) => prev.filter((_, i) => i !== index));
  };

  const activeRows = rows.filter((r) => r.status !== "stopped");
  const stoppedRows = rows.filter((r) => r.status === "stopped");

  return (
    <div className="space-y-4">
      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="w-full text-left text-xs border-collapse">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200 text-slate-700 font-semibold">
              <th className="py-2.5 px-3">Brand Name</th>
              <th className="py-2.5 px-3">Generic Molecule</th>
              <th className="py-2.5 px-3 w-28">Dose</th>
              <th className="py-2.5 px-3 w-24">Freq</th>
              <th className="py-2.5 px-3 w-24">Route</th>
              <th className="py-2.5 px-3 w-28">Status</th>
              <th className="py-2.5 px-2 w-10 text-center"></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rows.map((row, idx) => {
              const isStopped = row.status === "stopped";
              return (
                <tr
                  key={idx}
                  className={`hover:bg-slate-50/80 transition-colors ${
                    isStopped ? "bg-rose-50/30 text-slate-400 line-through" : ""
                  }`}
                >
                  <td className="py-2 px-3">
                    <Input
                      value={row.drug}
                      onChange={(e) => updateRow(idx, "drug", e.target.value)}
                      placeholder="e.g. Ecosprin"
                      className="h-8 text-xs bg-transparent border-slate-200"
                    />
                  </td>
                  <td className="py-2 px-3">
                    <Input
                      value={row.generic}
                      onChange={(e) => updateRow(idx, "generic", e.target.value)}
                      placeholder="e.g. Aspirin"
                      className="h-8 text-xs bg-transparent border-slate-200"
                    />
                  </td>
                  <td className="py-2 px-3">
                    <Input
                      value={row.dose}
                      onChange={(e) => updateRow(idx, "dose", e.target.value)}
                      placeholder="75 mg"
                      className="h-8 text-xs bg-transparent border-slate-200"
                    />
                  </td>
                  <td className="py-2 px-3">
                    <select
                      value={row.frequency}
                      onChange={(e) => updateRow(idx, "frequency", e.target.value)}
                      className="h-8 w-full rounded-md border border-slate-200 bg-white px-2 text-xs text-slate-700 focus:outline-hidden focus:ring-1 focus:ring-blue-500"
                    >
                      <option value="OD">OD (Once Daily)</option>
                      <option value="BD">BD (Twice Daily)</option>
                      <option value="TID">TID (Thrice Daily)</option>
                      <option value="QID">QID (4x Daily)</option>
                      <option value="HS">HS (At Bedtime)</option>
                      <option value="SOS">SOS (When Needed)</option>
                      <option value="PRN">PRN (As Required)</option>
                      <option value="STAT">STAT (Immediately)</option>
                    </select>
                  </td>
                  <td className="py-2 px-3">
                    <select
                      value={row.route}
                      onChange={(e) => updateRow(idx, "route", e.target.value)}
                      className="h-8 w-full rounded-md border border-slate-200 bg-white px-2 text-xs text-slate-700 focus:outline-hidden focus:ring-1 focus:ring-blue-500"
                    >
                      <option value="Oral">Oral</option>
                      <option value="IV">IV</option>
                      <option value="SC">SC</option>
                      <option value="Sublingual">Sublingual</option>
                      <option value="Inhalation">Inhalation</option>
                    </select>
                  </td>
                  <td className="py-2 px-3">
                    <select
                      value={row.status}
                      onChange={(e) => updateRow(idx, "status", e.target.value)}
                      className={`h-8 w-full rounded-md border border-slate-200 px-2 text-xs font-semibold focus:outline-hidden focus:ring-1 focus:ring-blue-500 ${
                        row.status === "new" ? "text-emerald-700 bg-emerald-50/60" :
                        row.status === "modified" ? "text-blue-700 bg-blue-50/60" :
                        row.status === "stopped" ? "text-rose-700 bg-rose-50/60" :
                        "text-slate-700 bg-white"
                      }`}
                    >
                      <option value="continued">Continued</option>
                      <option value="new">New</option>
                      <option value="modified">Modified</option>
                      <option value="stopped">Stopped</option>
                    </select>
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
          onClick={addRow}
          className="gap-1.5 text-xs text-indigo-700 border-indigo-200 hover:bg-indigo-50"
        >
          <Plus className="h-3.5 w-3.5" />
          Add Medication Row
        </Button>
        <div className="text-[11px] text-slate-400">
          {activeRows.length} Active / {stoppedRows.length} Stopped medications
        </div>
      </div>
    </div>
  );
};

