import React, { useState, useEffect } from "react";
import {
  Activity,
  Heart,
  Wind,
  CheckCircle2,
  AlertCircle,
  Save,
  RefreshCw,
} from "lucide-react";
import { api } from "../../services/api";
import { ExaminationFindings } from "../../types";

interface Props {
  encounterId: number;
  onSaved?: () => void;
}

export const ExaminationForm: React.FC<Props> = ({ encounterId, onSaved }) => {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [findings, setFindings] = useState<Partial<ExaminationFindings>>({
    bp_systolic: undefined,
    bp_diastolic: undefined,
    heart_rate: undefined,
    spo2: undefined,
    respiratory_rate: undefined,
    temperature: undefined,
    weight_kg: undefined,
    height_cm: undefined,
    bmi: undefined,
    heart_sounds: "S1 S2 heard normally, regular rhythm",
    murmurs: "None",
    jvp: "Normal (< 3 cm)",
    pedal_edema: "None",
    breath_sounds: "Bilateral vesicular breath sounds",
    added_sounds: "None",
    pallor: false,
    cyanosis: false,
    clubbing: false,
    lymphadenopathy: false,
    additional_findings: "",
  });

  useEffect(() => {
    loadFindings();
  }, [encounterId]);

  const loadFindings = async () => {
    try {
      setLoading(true);
      const data = await api.getExaminationFindings(encounterId);
      if (data) {
        setFindings(data);
      }
    } catch (err: any) {
      console.error("Failed to load examination findings:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (
    e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>
  ) => {
    const { name, value, type } = e.target;
    if (type === "checkbox") {
      const checked = (e.target as HTMLInputElement).checked;
      setFindings((prev) => ({ ...prev, [name]: checked }));
    } else if (type === "number") {
      const numVal = value === "" ? undefined : Number(value);
      setFindings((prev) => {
        const next = { ...prev, [name]: numVal };
        // Recalculate preview BMI
        if (name === "weight_kg" || name === "height_cm") {
          const w = name === "weight_kg" ? numVal : prev.weight_kg;
          const h = name === "height_cm" ? numVal : prev.height_cm;
          if (w && h && h > 0) {
            const hm = h / 100.0;
            next.bmi = Number((w / (hm * hm)).toFixed(1));
          } else {
            next.bmi = undefined;
          }
        }
        return next;
      });
    } else {
      setFindings((prev) => ({ ...prev, [name]: value }));
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSuccessMsg(null);
    setErrorMsg(null);

    try {
      const res = await api.saveExaminationFindings(encounterId, findings);
      setFindings(res);
      setSuccessMsg("Physical examination findings saved successfully!");
      if (onSaved) onSaved();
      setTimeout(() => setSuccessMsg(null), 4000);
    } catch (err: any) {
      setErrorMsg(err.message || "Failed to save examination findings.");
    } finally {
      setSaving(false);
    }
  };

  const getBmiBadge = (bmi?: number | null) => {
    if (!bmi) return null;
    if (bmi < 18.5) {
      return (
        <span className="px-2 py-0.5 rounded text-xs font-semibold bg-sky-950 text-sky-400 border border-sky-800">
          Underweight ({bmi})
        </span>
      );
    } else if (bmi < 24.9) {
      return (
        <span className="px-2 py-0.5 rounded text-xs font-semibold bg-emerald-950 text-emerald-400 border border-emerald-800">
          Normal BMI ({bmi})
        </span>
      );
    } else if (bmi < 29.9) {
      return (
        <span className="px-2 py-0.5 rounded text-xs font-semibold bg-amber-950 text-amber-400 border border-amber-800">
          Overweight ({bmi})
        </span>
      );
    } else {
      return (
        <span className="px-2 py-0.5 rounded text-xs font-semibold bg-rose-950 text-rose-400 border border-rose-800">
          Obese ({bmi})
        </span>
      );
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center p-12 text-slate-400 gap-2">
        <RefreshCw className="w-5 h-5 animate-spin text-indigo-400" />
        Loading examination findings...
      </div>
    );
  }

  return (
    <form onSubmit={handleSave} className="space-y-6">
      {/* Alert Notifications */}
      {successMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-950/80 border border-emerald-800 text-emerald-200 text-xs flex items-center gap-2 shadow-lg">
          <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
          {successMsg}
        </div>
      )}
      {errorMsg && (
        <div className="p-3.5 rounded-xl bg-rose-950/80 border border-rose-800 text-rose-200 text-xs flex items-center gap-2 shadow-lg">
          <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
          {errorMsg}
        </div>
      )}

      {/* 1. Vital Signs & Anthropometry */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 pb-2 border-b border-slate-800">
          <div className="flex items-center gap-2 text-indigo-400 font-semibold text-xs uppercase tracking-wider">
            <Activity className="w-4 h-4" />
            1. Vitals & Anthropometry
          </div>
          {getBmiBadge(findings.bmi)}
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">
              Heart Rate (bpm)
            </label>
            <input
              type="number"
              name="heart_rate"
              placeholder="e.g. 76"
              value={findings.heart_rate ?? ""}
              onChange={handleChange}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-indigo-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">
              BP Systolic (mmHg)
            </label>
            <input
              type="number"
              name="bp_systolic"
              placeholder="e.g. 120"
              value={findings.bp_systolic ?? ""}
              onChange={handleChange}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-indigo-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">
              BP Diastolic (mmHg)
            </label>
            <input
              type="number"
              name="bp_diastolic"
              placeholder="e.g. 80"
              value={findings.bp_diastolic ?? ""}
              onChange={handleChange}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-indigo-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">SpO2 (%)</label>
            <input
              type="number"
              step="0.1"
              name="spo2"
              placeholder="e.g. 98.5"
              value={findings.spo2 ?? ""}
              onChange={handleChange}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-indigo-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">
              Resp Rate (/min)
            </label>
            <input
              type="number"
              name="respiratory_rate"
              placeholder="e.g. 16"
              value={findings.respiratory_rate ?? ""}
              onChange={handleChange}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-indigo-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">
              Temperature (°F)
            </label>
            <input
              type="number"
              step="0.1"
              name="temperature"
              placeholder="e.g. 98.4"
              value={findings.temperature ?? ""}
              onChange={handleChange}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-indigo-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">
              Weight (kg)
            </label>
            <input
              type="number"
              step="0.5"
              name="weight_kg"
              placeholder="e.g. 70.0"
              value={findings.weight_kg ?? ""}
              onChange={handleChange}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-indigo-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">
              Height (cm)
            </label>
            <input
              type="number"
              step="1"
              name="height_cm"
              placeholder="e.g. 175"
              value={findings.height_cm ?? ""}
              onChange={handleChange}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-indigo-500"
            />
          </div>
        </div>
      </div>

      {/* 2. Cardiovascular Examination */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 shadow-sm">
        <div className="flex items-center gap-2 text-rose-400 font-semibold text-xs uppercase tracking-wider mb-4 pb-2 border-b border-slate-800">
          <Heart className="w-4 h-4" />
          2. Cardiovascular Examination (CVS)
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Heart Sounds</label>
            <input
              type="text"
              name="heart_sounds"
              placeholder="e.g. S1 S2 heard normally, regular rhythm"
              value={findings.heart_sounds || ""}
              onChange={handleChange}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-rose-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Murmurs / Clicks / Rubs</label>
            <input
              type="text"
              name="murmurs"
              placeholder="e.g. No murmurs / Grade II systolic murmur at apex"
              value={findings.murmurs || ""}
              onChange={handleChange}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-rose-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Jugular Venous Pressure (JVP)</label>
            <input
              type="text"
              name="jvp"
              placeholder="e.g. Normal (< 3 cm above sternal angle)"
              value={findings.jvp || ""}
              onChange={handleChange}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-rose-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Pedal Edema</label>
            <input
              type="text"
              name="pedal_edema"
              placeholder="e.g. None / Mild bilateral pitting pedal edema"
              value={findings.pedal_edema || ""}
              onChange={handleChange}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-rose-500"
            />
          </div>
        </div>
      </div>

      {/* 3. Respiratory & General Examination */}
      <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 shadow-sm">
        <div className="flex items-center gap-2 text-teal-400 font-semibold text-xs uppercase tracking-wider mb-4 pb-2 border-b border-slate-800">
          <Wind className="w-4 h-4" />
          3. Respiratory & General Physical Examination
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-4">
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Breath Sounds</label>
            <input
              type="text"
              name="breath_sounds"
              placeholder="e.g. Bilateral vesicular breath sounds"
              value={findings.breath_sounds || ""}
              onChange={handleChange}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-teal-500"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Added Sounds (Wheeze / Crepitations)</label>
            <input
              type="text"
              name="added_sounds"
              placeholder="e.g. None / Basal crepitations present"
              value={findings.added_sounds || ""}
              onChange={handleChange}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-teal-500"
            />
          </div>
        </div>

        {/* General Physical Flags */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-3 border-t border-slate-800/80">
          <label className="flex items-center gap-2 cursor-pointer text-xs text-slate-300">
            <input
              type="checkbox"
              name="pallor"
              checked={findings.pallor || false}
              onChange={handleChange}
              className="w-4 h-4 rounded border-slate-700 text-indigo-600 focus:ring-indigo-500 bg-slate-950"
            />
            Pallor Present
          </label>

          <label className="flex items-center gap-2 cursor-pointer text-xs text-slate-300">
            <input
              type="checkbox"
              name="cyanosis"
              checked={findings.cyanosis || false}
              onChange={handleChange}
              className="w-4 h-4 rounded border-slate-700 text-indigo-600 focus:ring-indigo-500 bg-slate-950"
            />
            Cyanosis Present
          </label>

          <label className="flex items-center gap-2 cursor-pointer text-xs text-slate-300">
            <input
              type="checkbox"
              name="clubbing"
              checked={findings.clubbing || false}
              onChange={handleChange}
              className="w-4 h-4 rounded border-slate-700 text-indigo-600 focus:ring-indigo-500 bg-slate-950"
            />
            Clubbing Present
          </label>

          <label className="flex items-center gap-2 cursor-pointer text-xs text-slate-300">
            <input
              type="checkbox"
              name="lymphadenopathy"
              checked={findings.lymphadenopathy || false}
              onChange={handleChange}
              className="w-4 h-4 rounded border-slate-700 text-indigo-600 focus:ring-indigo-500 bg-slate-950"
            />
            Lymphadenopathy Present
          </label>
        </div>

        <div className="mt-4 pt-3 border-t border-slate-800">
          <label className="block text-xs font-medium text-slate-400 mb-1">
            Additional Examination Findings & Notes
          </label>
          <textarea
            name="additional_findings"
            rows={2}
            placeholder="e.g. Abdomen soft, non-tender. Peripheral pulses palpable and symmetric in all 4 limbs."
            value={findings.additional_findings || ""}
            onChange={handleChange}
            className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-teal-500 resize-none"
          />
        </div>
      </div>

      {/* Save Action */}
      <div className="flex justify-end gap-3">
        <button
          type="submit"
          disabled={saving}
          className="px-5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-xs shadow-md shadow-indigo-600/30 flex items-center gap-2 disabled:opacity-50 transition-all"
        >
          {saving ? (
            <>
              <RefreshCw className="w-3.5 h-3.5 animate-spin" />
              Saving Examination...
            </>
          ) : (
            <>
              <Save className="w-3.5 h-3.5" />
              Save Examination Findings
            </>
          )}
        </button>
      </div>
    </form>
  );
};
