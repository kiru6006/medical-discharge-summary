import React from "react";
import { AlertCircle } from "lucide-react";
import { EvidenceLink } from "@/types";
import { EvidencePopover } from "./EvidencePopover";

interface SectionRendererProps {
  content: string;
  evidenceLinks?: EvidenceLink[];
}

export const SectionRenderer: React.FC<SectionRendererProps> = ({ content, evidenceLinks = [] }) => {
  // Parse text for [VERIFY...] blocks and highlight them
  const renderTextWithHighlights = (text: string) => {
    // Regex matches [VERIFY: ...] or [VERIFY ...] or [VERIFY]
    const verifyRegex = /(\[VERIFY[^\]]*\])/g;
    const parts = text.split(verifyRegex);

    return parts.map((part, i) => {
      if (verifyRegex.test(part)) {
        return (
          <span
            key={i}
            className="inline-flex items-center gap-1 font-semibold text-rose-700 bg-rose-50 border border-rose-300 rounded px-1.5 py-0.5 text-xs mx-0.5 animate-pulse"
          >
            <AlertCircle className="h-3 w-3 inline shrink-0" />
            {part}
          </span>
        );
      }
      return <span key={i}>{part}</span>;
    });
  };

  // Split lines to handle markdown bullets, bolding, etc.
  const lines = content.split("\n");

  return (
    <div className="space-y-2 text-sm text-slate-800 leading-relaxed font-sans">
      {lines.map((line, lineIdx) => {
        const trimmed = line.trim();
        if (!trimmed) {
          return <div key={lineIdx} className="h-1.5" />;
        }

        if (trimmed.startsWith("•") || trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
          const bulletText = trimmed.replace(/^[-*•]\s*/, "");
          return (
            <div key={lineIdx} className="flex items-start gap-2 pl-2">
              <span className="text-blue-500 font-bold">•</span>
              <div className="flex-1">{renderTextWithHighlights(bulletText)}</div>
            </div>
          );
        }

        return <p key={lineIdx}>{renderTextWithHighlights(line)}</p>;
      })}

      {/* Evidence links list attached to section */}
      {evidenceLinks && evidenceLinks.length > 0 && (
        <div className="mt-3 pt-2.5 border-t border-slate-100 flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-semibold text-slate-400">Clinical Grounding Citations:</span>
          {evidenceLinks.map((ev, idx) => (
            <EvidencePopover key={ev.id || idx} evidence={ev} index={idx} />
          ))}
        </div>
      )}
    </div>
  );
};
