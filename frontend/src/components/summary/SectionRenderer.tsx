import React from "react";
import { AlertCircle, ArrowUpRight, ArrowDownRight } from "lucide-react";
import { EvidenceLink } from "@/types";
import { EvidencePopover } from "./EvidencePopover";

interface SectionRendererProps {
  content: string;
  evidenceLinks?: EvidenceLink[];
}

export const SectionRenderer: React.FC<SectionRendererProps> = ({ content, evidenceLinks = [] }) => {
  // Parse inline text with bolding and [VERIFY...] blocks
  const renderInlineFormatted = (text: string) => {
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

      // Check for bold markdown **text**
      const boldRegex = /(\*\*[^*]+\*\*)/g;
      const boldParts = part.split(boldRegex);
      return (
        <React.Fragment key={i}>
          {boldParts.map((bp, bIdx) => {
            if (bp.startsWith("**") && bp.endsWith("**")) {
              return <strong key={bIdx} className="font-semibold text-slate-900">{bp.slice(2, -2)}</strong>;
            }
            return bp;
          })}
        </React.Fragment>
      );
    });
  };

  // Check if content contains markdown table
  const lines = content.split("\n");
  const isTableLine = (line: string) => line.trim().startsWith("|") && line.trim().endsWith("|");

  const tableBlocks: Array<{ type: "text" | "table"; lines: string[] }> = [];
  let currentBlock: { type: "text" | "table"; lines: string[] } | null = null;

  for (const line of lines) {
    const isTbl = isTableLine(line);
    const targetType = isTbl ? "table" : "text";

    if (!currentBlock || currentBlock.type !== targetType) {
      if (currentBlock) tableBlocks.push(currentBlock);
      currentBlock = { type: targetType, lines: [line] };
    } else {
      currentBlock.lines.push(line);
    }
  }
  if (currentBlock) tableBlocks.push(currentBlock);

  const renderTableBlock = (tblLines: string[], blockIdx: number) => {
    const rows = tblLines
      .map((l) => l.trim())
      .filter((l) => l.startsWith("|") && !l.includes("---|---"));

    if (rows.length === 0) return null;

    const headerCols = rows[0]
      .split("|")
      .map((c) => c.trim())
      .filter((_, i, arr) => i > 0 && i < arr.length - 1);

    const bodyRows = rows.slice(1).map((r) =>
      r
        .split("|")
        .map((c) => c.trim())
        .filter((_, i, arr) => i > 0 && i < arr.length - 1)
    );

    return (
      <div key={`tbl-${blockIdx}`} className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-2xs my-3">
        <table className="w-full text-left text-xs border-collapse">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-200 text-slate-700 font-semibold">
              {headerCols.map((col, idx) => (
                <th key={idx} className="py-2.5 px-3 whitespace-nowrap">
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {bodyRows.map((row, rIdx) => {
              const rowText = row.join(" ").toLowerCase();
              const isHigh = rowText.includes("(high)") || rowText.includes("elevated") || rowText.includes("▲");
              const isLow = rowText.includes("(low)") || rowText.includes("decreased") || rowText.includes("▼");

              return (
                <tr
                  key={rIdx}
                  className={`hover:bg-slate-50/70 transition-colors ${
                    isHigh ? "bg-rose-50/20" : isLow ? "bg-blue-50/20" : ""
                  }`}
                >
                  {row.map((cell, cIdx) => {
                    const isCellHigh = cell.toLowerCase().includes("high") || cell.includes("▲");
                    const isCellLow = cell.toLowerCase().includes("low") || cell.includes("▼");

                    return (
                      <td key={cIdx} className="py-2 px-3 text-slate-700 leading-normal">
                        {isCellHigh ? (
                          <span className="inline-flex items-center gap-1 font-semibold text-rose-700">
                            <ArrowUpRight className="h-3 w-3 inline text-rose-600" />
                            {renderInlineFormatted(cell)}
                          </span>
                        ) : isCellLow ? (
                          <span className="inline-flex items-center gap-1 font-semibold text-blue-700">
                            <ArrowDownRight className="h-3 w-3 inline text-blue-600" />
                            {renderInlineFormatted(cell)}
                          </span>
                        ) : (
                          renderInlineFormatted(cell)
                        )}
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    );
  };

  return (
    <div className="space-y-2 text-sm text-slate-800 leading-relaxed font-sans">
      {tableBlocks.map((block, bIdx) => {
        if (block.type === "table") {
          return renderTableBlock(block.lines, bIdx);
        }

        return (
          <div key={`txt-${bIdx}`} className="space-y-1.5">
            {block.lines.map((line, lIdx) => {
              const trimmed = line.trim();
              if (!trimmed) {
                return <div key={lIdx} className="h-1" />;
              }

              if (trimmed.startsWith("•") || trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
                const bulletText = trimmed.replace(/^[-*•]\s*/, "");
                return (
                  <div key={lIdx} className="flex items-start gap-2 pl-2">
                    <span className="text-blue-500 font-bold">•</span>
                    <div className="flex-1">{renderInlineFormatted(bulletText)}</div>
                  </div>
                );
              }

              return <p key={lIdx}>{renderInlineFormatted(line)}</p>;
            })}
          </div>
        );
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

