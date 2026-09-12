import React from "react";
import { Sparkles, FileText, CheckCircle2, AlertTriangle } from "lucide-react";
import { EvidenceLink } from "@/types";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { Badge } from "@/components/ui/badge";

interface EvidencePopoverProps {
  evidence: EvidenceLink;
  index: number;
}

export const EvidencePopover: React.FC<EvidencePopoverProps> = ({ evidence, index }) => {
  const confidencePercent = Math.round(evidence.confidence * 100);

  const getConfidenceBadge = (score: number) => {
    if (score >= 85) {
      return (
        <Badge variant="safe" className="h-5 text-[10px] gap-1">
          <CheckCircle2 className="h-3 w-3" />
          {score}% High Grounding
        </Badge>
      );
    }
    if (score >= 70) {
      return (
        <Badge variant="warning" className="h-5 text-[10px] gap-1">
          <AlertTriangle className="h-3 w-3" />
          {score}% Moderate
        </Badge>
      );
    }
    return (
      <Badge variant="danger" className="h-5 text-[10px] gap-1">
        {score}% Low Confidence
      </Badge>
    );
  };

  return (
    <Popover>
      <PopoverTrigger asChild>
        <button
          type="button"
          className="inline-flex items-center justify-center font-mono text-[10px] font-bold text-blue-600 bg-blue-50 border border-blue-200 rounded px-1 py-0.2 mx-0.5 hover:bg-blue-600 hover:text-white transition-all cursor-pointer shadow-2xs"
          title={`Clinical Evidence Link [E${index + 1}] (${confidencePercent}%)`}
        >
          E{index + 1}
        </button>
      </PopoverTrigger>
      <PopoverContent className="w-80 p-3 shadow-xl bg-white border-slate-200" align="start">
        <div className="space-y-2.5">
          <div className="flex items-center justify-between border-b border-slate-100 pb-2">
            <span className="flex items-center gap-1.5 text-xs font-bold text-slate-800">
              <Sparkles className="h-3.5 w-3.5 text-blue-600" />
              Grounded Source Evidence
            </span>
            {getConfidenceBadge(confidencePercent)}
          </div>

          <div className="rounded-lg bg-slate-50 p-2.5 border border-slate-100">
            <p className="text-xs text-slate-700 italic leading-relaxed">
              "{evidence.source_text}"
            </p>
          </div>

          <div className="flex items-center justify-between text-[11px] text-slate-400">
            <span className="flex items-center gap-1">
              <FileText className="h-3 w-3" />
              {evidence.source_document_id ? `Source Doc #${evidence.source_document_id}` : "Clinical EHR Synthesis"}
            </span>
            {evidence.page_number && <span>Page {evidence.page_number}</span>}
          </div>
        </div>
      </PopoverContent>
    </Popover>
  );
};
