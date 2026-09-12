import React, { useState } from "react";
import { Check, CheckCircle2, ShieldAlert, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api } from "@/services/api";
import { VerifyFlagResponse } from "@/types";

interface VerifyFlagResolverProps {
  summaryId: number;
  sectionKey: string;
  content: string;
  onResolved: (res: VerifyFlagResponse) => void;
}

export const VerifyFlagResolver: React.FC<VerifyFlagResolverProps> = ({
  summaryId,
  sectionKey,
  content,
  onResolved,
}) => {
  // Extract all [VERIFY: ...] tags
  const verifyMatches = content.match(/\[VERIFY:[^\]]+\]/g) || [];
  const [resolvingTag, setResolvingTag] = useState<string | null>(null);
  const [resolutionNote, setResolutionNote] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (verifyMatches.length === 0) {
    return null;
  }

  const handleStartResolve = (tag: string) => {
    setResolvingTag(tag);
    // Extract default hint text if any
    const inner = tag.replace(/^\[VERIFY:\s*/, "").replace(/\]$/, "");
    setResolutionNote(inner);
    setError(null);
  };

  const handleConfirmResolve = async (tag: string) => {
    setIsSubmitting(true);
    setError(null);
    try {
      const res = await api.verifySummaryFlag(summaryId, sectionKey, tag, resolutionNote);
      setResolvingTag(null);
      setResolutionNote("");
      onResolved(res);
    } catch (err: any) {
      setError(err.message || "Failed to resolve verify flag");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="rounded-xl border border-rose-200 bg-rose-50/60 p-3.5 mb-4 shadow-sm">
      <div className="flex items-center gap-2 mb-2 text-rose-800">
        <ShieldAlert className="h-4 w-4 text-rose-600 animate-pulse shrink-0" />
        <h4 className="text-xs font-bold uppercase tracking-wider">
          Unresolved [VERIFY] Clinical Flags ({verifyMatches.length})
        </h4>
      </div>
      <p className="text-[11px] text-rose-700 mb-3">
        The AI identified ambiguous or missing values that require clinician verification before summary approval.
      </p>

      {error && (
        <div className="rounded-md bg-rose-100 p-2 text-xs text-rose-800 mb-2 border border-rose-300">
          {error}
        </div>
      )}

      <div className="space-y-2">
        {verifyMatches.map((tag, idx) => {
          const isCurrent = resolvingTag === tag;
          return (
            <div
              key={idx}
              className="rounded-lg border border-rose-200/90 bg-white p-2.5 transition-all shadow-sm"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="flex h-5 w-5 items-center justify-center rounded-full bg-rose-100 text-rose-700 text-[10px] font-bold">
                    {idx + 1}
                  </span>
                  <code className="text-xs font-semibold text-rose-900 bg-rose-50 px-2 py-0.5 rounded border border-rose-200">
                    {tag}
                  </code>
                </div>

                {!isCurrent && (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => handleStartResolve(tag)}
                    className="h-7 text-xs border-rose-300 text-rose-700 hover:bg-rose-50 gap-1 font-medium"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5 text-rose-600" />
                    Resolve Flag
                  </Button>
                )}
              </div>

              {isCurrent && (
                <div className="mt-3 pt-2.5 border-t border-rose-100 space-y-2">
                  <label className="text-[11px] font-semibold text-slate-700">
                    Enter confirmed clinician correction or value:
                  </label>
                  <div className="flex items-center gap-2">
                    <Input
                      value={resolutionNote}
                      onChange={(e) => setResolutionNote(e.target.value)}
                      placeholder="e.g. Day 14 Serum Creatinine check confirmed"
                      className="h-8 text-xs bg-slate-50 border-slate-300 focus:bg-white"
                      autoFocus
                    />
                    <Button
                      size="sm"
                      onClick={() => handleConfirmResolve(tag)}
                      loading={isSubmitting}
                      className="h-8 gap-1 bg-emerald-600 hover:bg-emerald-700 text-white shrink-0 text-xs shadow-sm"
                    >
                      <Check className="h-3.5 w-3.5" />
                      Apply & Clear Flag
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => setResolvingTag(null)}
                      disabled={isSubmitting}
                      className="h-8 w-8 p-0 text-slate-500 hover:text-slate-800 shrink-0"
                    >
                      <X className="h-4 w-4" />
                    </Button>
                  </div>
                  <p className="text-[10px] text-slate-500 italic">
                    Applying will replace the [VERIFY] tag with this value and demote card from CRITICAL if no other flags remain.
                  </p>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
