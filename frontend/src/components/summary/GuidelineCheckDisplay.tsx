import React from "react";
import { CheckCircle2, AlertCircle, ShieldCheck } from "lucide-react";

interface GuidelineCheckDisplayProps {
  content: string;
}

export const GuidelineCheckDisplay: React.FC<GuidelineCheckDisplayProps> = ({ content }) => {
  const textLower = (content || "").toLowerCase();

  const hasAspirin = textLower.includes("aspirin") || textLower.includes("ecosprin");
  const hasP2Y12 =
    textLower.includes("ticagrelor") ||
    textLower.includes("brilinta") ||
    textLower.includes("clopidogrel") ||
    textLower.includes("clopivas") ||
    textLower.includes("prasugrel") ||
    textLower.includes("prasita");

  const isDaptSatisfied = hasAspirin && hasP2Y12;

  const hasStatin =
    textLower.includes("atorvastatin") ||
    textLower.includes("atorva") ||
    textLower.includes("rosuvastatin") ||
    textLower.includes("rosuvas");

  const hasBetaBlocker =
    textLower.includes("metoprolol") ||
    textLower.includes("metolar") ||
    textLower.includes("met-xl") ||
    textLower.includes("bisoprolol") ||
    textLower.includes("concor") ||
    textLower.includes("carvedilol") ||
    textLower.includes("carca");

  const hasAceOrArb =
    textLower.includes("ramipril") ||
    textLower.includes("cardace") ||
    textLower.includes("telmisartan") ||
    textLower.includes("telma") ||
    textLower.includes("losartan") ||
    textLower.includes("enalapril");

  const pillars = [
    {
      title: "1. Dual Antiplatelet Therapy (DAPT)",
      detail: "Aspirin + P2Y12 Inhibitor (Ticagrelor / Clopidogrel / Prasugrel)",
      satisfied: isDaptSatisfied,
      warning: !isDaptSatisfied ? "Missing Aspirin or P2Y12 inhibitor" : null,
    },
    {
      title: "2. High-Intensity Statin",
      detail: "Atorvastatin 40/80mg or Rosuvastatin 20/40mg",
      satisfied: hasStatin,
      warning: !hasStatin ? "High-intensity statin not detected" : null,
    },
    {
      title: "3. Beta-Blocker",
      detail: "Metoprolol Succinate, Bisoprolol, or Carvedilol",
      satisfied: hasBetaBlocker,
      warning: !hasBetaBlocker ? "Cardioprotective beta-blocker not detected" : null,
    },
    {
      title: "4. ACE-Inhibitor / ARB",
      detail: "Ramipril, Telmisartan, or Enalapril",
      satisfied: hasAceOrArb,
      warning: !hasAceOrArb ? "RAAS inhibitor not detected" : null,
    },
  ];

  const satisfiedCount = pillars.filter((p) => p.satisfied).length;

  return (
    <div className="rounded-xl border border-indigo-100 bg-gradient-to-br from-indigo-50/50 to-purple-50/30 p-3.5 mb-4 shadow-sm">
      <div className="flex items-center justify-between gap-2 mb-2">
        <div className="flex items-center gap-1.5 text-indigo-900 font-bold text-xs">
          <ShieldCheck className="h-4 w-4 text-indigo-600" />
          <span>4-Pillar Post-ACS Guideline Completeness</span>
        </div>
        <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-indigo-100 text-indigo-800">
          {satisfiedCount} / 4 Pillars Satisfied
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-2 mt-2">
        {pillars.map((p, idx) => (
          <div
            key={idx}
            className={`flex items-start gap-2 p-2 rounded-lg border text-xs transition-all ${
              p.satisfied
                ? "bg-emerald-50/70 border-emerald-200 text-emerald-900"
                : "bg-amber-50/70 border-amber-200 text-amber-900"
            }`}
          >
            {p.satisfied ? (
              <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0 mt-0.5" />
            ) : (
              <AlertCircle className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
            )}
            <div>
              <div className="font-semibold">{p.title}</div>
              <div className="text-[10px] text-slate-600 mt-0.5">{p.detail}</div>
              {p.warning && <div className="text-[10px] text-amber-700 font-medium mt-0.5 italic">{p.warning}</div>}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
