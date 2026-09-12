import React, { useState, useEffect } from "react";
import { Stethoscope } from "lucide-react";
import { Input } from "@/components/ui/input";

interface ProcedureFormEditorProps {
  content: string;
  onChange: (newContent: string) => void;
  onSave?: () => void;
  onCancel?: () => void;
}

export const ProcedureFormEditor: React.FC<ProcedureFormEditorProps> = ({
  content,
  onChange,
}) => {
  const [procName, setProcName] = useState("Primary PCI to LAD");
  const [access, setAccess] = useState("Right Radial Artery (6F)");
  const [lesion, setLesion] = useState("95% thrombotic occlusion proximal-mid LAD");
  const [device, setDevice] = useState("Drug-Eluting Stent (Promus Premier 3.0 x 38 mm)");
  const [outcome, setOutcome] = useState("Successful deployment at 14 atm, TIMI 3 final flow, 0% residual stenosis");

  useEffect(() => {
    const nameMatch = content.match(/\*\*([^\*]+)\*\*/);
    if (nameMatch) setProcName(nameMatch[1]);
    const accessMatch = content.match(/Vascular Access:\s*([^\n]+)/i);
    if (accessMatch) setAccess(accessMatch[1]);
    const lesionMatch = content.match(/Lesion:\s*([^\n]+)/i);
    if (lesionMatch) setLesion(lesionMatch[1]);
    const deviceMatch = content.match(/Device:\s*([^\n]+)/i);
    if (deviceMatch) setDevice(deviceMatch[1]);
    const outcomeMatch = content.match(/Outcome:\s*([^\n]+)/i);
    if (outcomeMatch) setOutcome(outcomeMatch[1]);
  }, []);

  const serializeForm = () => {
    return `**${procName}**
- Vascular Access: ${access}
- Lesion: ${lesion}
- Device: ${device}
- Outcome: ${outcome}.`;
  };

  const handleFieldChange = () => {
    setTimeout(() => {
      onChange(serializeForm());
    }, 0);
  };

  return (
    <div className="rounded-xl border border-purple-100 bg-purple-50/20 p-3.5 space-y-3">
      <div className="flex items-center gap-2 text-xs font-bold text-purple-900 uppercase tracking-wider">
        <Stethoscope className="h-4 w-4 text-purple-600" />
        <span>Interventional Cardiology Procedure Details</span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        <div>
          <label className="text-[11px] font-semibold text-slate-700 block mb-1">
            Procedure Name
          </label>
          <Input
            value={procName}
            onChange={(e) => {
              setProcName(e.target.value);
              handleFieldChange();
            }}
            placeholder="e.g. Primary PCI to LAD"
            className="h-8 text-xs bg-white border-slate-300 font-semibold"
          />
        </div>
        <div>
          <label className="text-[11px] font-semibold text-slate-700 block mb-1">
            Vascular Access & Sheath
          </label>
          <Input
            value={access}
            onChange={(e) => {
              setAccess(e.target.value);
              handleFieldChange();
            }}
            placeholder="e.g. Right Radial Artery (6F)"
            className="h-8 text-xs bg-white border-slate-300"
          />
        </div>
      </div>

      <div>
        <label className="text-[11px] font-semibold text-slate-700 block mb-1">
          Culprit Lesion Description
        </label>
        <Input
          value={lesion}
          onChange={(e) => {
            setLesion(e.target.value);
            handleFieldChange();
          }}
          placeholder="e.g. 95% thrombotic occlusion proximal-mid LAD"
          className="h-8 text-xs bg-white border-slate-300"
        />
      </div>

      <div>
        <label className="text-[11px] font-semibold text-slate-700 block mb-1">
          Device / Stent Deployed
        </label>
        <Input
          value={device}
          onChange={(e) => {
            setDevice(e.target.value);
            handleFieldChange();
          }}
          placeholder="e.g. Drug-Eluting Stent (Promus Premier 3.0 x 38 mm)"
          className="h-8 text-xs bg-white border-slate-300"
        />
      </div>

      <div>
        <label className="text-[11px] font-semibold text-slate-700 block mb-1">
          Angiographic Outcome & Final Flow
        </label>
        <Input
          value={outcome}
          onChange={(e) => {
            setOutcome(e.target.value);
            handleFieldChange();
          }}
          placeholder="e.g. Successful deployment at 14 atm, TIMI 3 final flow"
          className="h-8 text-xs bg-white border-slate-300"
        />
      </div>
    </div>
  );
};
