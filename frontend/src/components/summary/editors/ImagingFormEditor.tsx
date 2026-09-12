import React, { useState, useEffect } from "react";
import { Activity, Heart } from "lucide-react";
import { Input } from "@/components/ui/input";

interface ImagingFormEditorProps {
  content: string;
  onChange: (newContent: string) => void;
  onSave?: () => void;
  onCancel?: () => void;
}

export const ImagingFormEditor: React.FC<ImagingFormEditorProps> = ({
  content,
  onChange,
}) => {
  // Parse initial fields from markdown or defaults
  const [echoLvef, setEchoLvef] = useState("45");
  const [wallMotion, setWallMotion] = useState("Anterior wall hypokinesia");
  const [valves, setValves] = useState("Normal, no significant MR/AR");
  const [lad, setLad] = useState("95% stenosis in proximal segment (stented)");
  const [lcx, setLcx] = useState("Minor luminal irregularities (20-30%)");
  const [rca, setRca] = useState("Dominant vessel with 40% mid lesion");

  useEffect(() => {
    // Check if initial content has specifics
    const efMatch = content.match(/LVEF\s*([0-9]+)%/i);
    if (efMatch) setEchoLvef(efMatch[1]);
    const ladMatch = content.match(/LAD:\s*([^\n]+)/i);
    if (ladMatch) setLad(ladMatch[1]);
    const lcxMatch = content.match(/LCX:\s*([^\n]+)/i);
    if (lcxMatch) setLcx(lcxMatch[1]);
    const rcaMatch = content.match(/RCA:\s*([^\n]+)/i);
    if (rcaMatch) setRca(rcaMatch[1]);
  }, []);

  const serializeForm = () => {
    return `**Echocardiography Report**
• 2D Echocardiogram (LVEF ${echoLvef}%): ${wallMotion}, Valves: ${valves}.

**Coronary Angiography Summary**
- LAD: ${lad}
- LCX: ${lcx}
- RCA: ${rca}`;
  };

  const handleFieldChange = () => {
    setTimeout(() => {
      onChange(serializeForm());
    }, 0);
  };

  return (
    <div className="space-y-4">
      {/* 2D Echocardiogram Section */}
      <div className="rounded-xl border border-blue-100 bg-blue-50/20 p-3.5 space-y-3">
        <div className="flex items-center gap-2 text-xs font-bold text-blue-900 uppercase tracking-wider">
          <Heart className="h-4 w-4 text-rose-500" />
          <span>2D Echocardiography Parameters</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="text-[11px] font-semibold text-slate-700 block mb-1">
              LVEF (%)
            </label>
            <Input
              value={echoLvef}
              onChange={(e) => {
                setEchoLvef(e.target.value);
                handleFieldChange();
              }}
              placeholder="e.g. 45"
              className="h-8 text-xs bg-white border-slate-300"
            />
          </div>
          <div className="md:col-span-2">
            <label className="text-[11px] font-semibold text-slate-700 block mb-1">
              Regional Wall Motion
            </label>
            <Input
              value={wallMotion}
              onChange={(e) => {
                setWallMotion(e.target.value);
                handleFieldChange();
              }}
              placeholder="e.g. Anterior wall hypokinesia"
              className="h-8 text-xs bg-white border-slate-300"
            />
          </div>
        </div>

        <div>
          <label className="text-[11px] font-semibold text-slate-700 block mb-1">
            Valvular Assessment
          </label>
          <Input
            value={valves}
            onChange={(e) => {
              setValves(e.target.value);
              handleFieldChange();
            }}
            placeholder="e.g. Normal, mild MR"
            className="h-8 text-xs bg-white border-slate-300"
          />
        </div>
      </div>

      {/* Coronary Angiography Section */}
      <div className="rounded-xl border border-indigo-100 bg-indigo-50/20 p-3.5 space-y-3">
        <div className="flex items-center gap-2 text-xs font-bold text-indigo-900 uppercase tracking-wider">
          <Activity className="h-4 w-4 text-indigo-600" />
          <span>Coronary Angiography Findings</span>
        </div>

        <div className="space-y-2.5">
          <div>
            <label className="text-[11px] font-semibold text-slate-700 block mb-1">
              LAD (Left Anterior Descending)
            </label>
            <Input
              value={lad}
              onChange={(e) => {
                setLad(e.target.value);
                handleFieldChange();
              }}
              placeholder="e.g. 95% proximal stenosis (stented)"
              className="h-8 text-xs bg-white border-slate-300"
            />
          </div>

          <div>
            <label className="text-[11px] font-semibold text-slate-700 block mb-1">
              LCX (Left Circumflex)
            </label>
            <Input
              value={lcx}
              onChange={(e) => {
                setLcx(e.target.value);
                handleFieldChange();
              }}
              placeholder="e.g. Minor luminal irregularities"
              className="h-8 text-xs bg-white border-slate-300"
            />
          </div>

          <div>
            <label className="text-[11px] font-semibold text-slate-700 block mb-1">
              RCA (Right Coronary Artery)
            </label>
            <Input
              value={rca}
              onChange={(e) => {
                setRca(e.target.value);
                handleFieldChange();
              }}
              placeholder="e.g. Dominant vessel with 40% mid lesion"
              className="h-8 text-xs bg-white border-slate-300"
            />
          </div>
        </div>
      </div>
    </div>
  );
};
