import React, { useState, useEffect } from "react";
import {
  Check,
  ChevronDown,
  ChevronUp,
  Edit3,
  RotateCcw,
  Sparkles,
} from "lucide-react";
import { SummarySection, VerifyFlagResponse } from "@/types";
import { Button } from "@/components/ui/button";
import { PriorityBadge } from "./PriorityBadge";
import { CardMetadata } from "./CardMetadata";
import { VerifyFlagResolver } from "./VerifyFlagResolver";
import { GuidelineCheckDisplay } from "./GuidelineCheckDisplay";
import { SectionRenderer } from "./SectionRenderer";
import { TextEditor } from "./editors/TextEditor";
import { MedTableEditor } from "./editors/MedTableEditor";
import { LabTableEditor } from "./editors/LabTableEditor";
import { ImagingFormEditor } from "./editors/ImagingFormEditor";
import { ProcedureFormEditor } from "./editors/ProcedureFormEditor";

interface SummaryCardProps {
  summaryId: number;
  section: SummarySection;
  isEditing: boolean;
  isDimmed: boolean;
  isApproved: boolean;
  onStartEdit: (sectionKey: string) => void;
  onSaveEdit: (sectionKey: string, newContent: string) => Promise<void>;
  onCancelEdit: () => void;
  onFlagResolved: (res: VerifyFlagResponse) => void;
}

export const SummaryCard: React.FC<SummaryCardProps> = ({
  summaryId,
  section,
  isEditing,
  isDimmed,
  isApproved,
  onStartEdit,
  onSaveEdit,
  onCancelEdit,
  onFlagResolved,
}) => {
  const [draftContent, setDraftContent] = useState(section.content);
  const [isSaving, setIsSaving] = useState(false);
  const [showEvidence, setShowEvidence] = useState(false);

  useEffect(() => {
    setDraftContent(section.content);
  }, [section.content, isEditing]);

  const priorityNorm = (section.priority || "standard").toLowerCase();

  const getPriorityBorderClass = () => {
    switch (priorityNorm) {
      case "critical":
        return "border-l-4 border-l-rose-600";
      case "high":
        return "border-l-4 border-l-amber-500";
      case "medium":
        return "border-l-4 border-l-yellow-500";
      case "standard":
      default:
        return "border-l-4 border-l-emerald-500";
    }
  };

  const handleSave = async () => {
    setIsSaving(true);
    try {
      await onSaveEdit(section.section_key, draftContent);
    } finally {
      setIsSaving(false);
    }
  };

  const handleRestoreOriginal = () => {
    if (section.original_content) {
      setDraftContent(section.original_content);
    }
  };

  // Select appropriate editor
  const renderEditor = () => {
    const format = section.section_format || "text";
    const key = section.section_key;

    if (key.includes("medication") || format === "table" && key.includes("med")) {
      return (
        <MedTableEditor
          content={draftContent}
          onChange={setDraftContent}
          onSave={handleSave}
          onCancel={onCancelEdit}
        />
      );
    }

    if (key.includes("lab") || (format === "table" && !key.includes("med"))) {
      return (
        <LabTableEditor
          content={draftContent}
          onChange={setDraftContent}
          onSave={handleSave}
          onCancel={onCancelEdit}
        />
      );
    }

    if (key.includes("imaging") || key.includes("diagnostic")) {
      return (
        <ImagingFormEditor
          content={draftContent}
          onChange={setDraftContent}
          onSave={handleSave}
          onCancel={onCancelEdit}
        />
      );
    }

    if (key.includes("procedure")) {
      return (
        <ProcedureFormEditor
          content={draftContent}
          onChange={setDraftContent}
          onSave={handleSave}
          onCancel={onCancelEdit}
        />
      );
    }

    return (
      <TextEditor
        content={draftContent}
        onChange={setDraftContent}
        onSave={handleSave}
        onCancel={onCancelEdit}
      />
    );
  };

  const verifyCount = (section.content.match(/\[VERIFY[^\]]*\]/g) || []).length;
  const isMedicationSection = section.section_key.includes("medication");

  return (
    <div
      id={`card-${section.section_key}`}
      className={`rounded-2xl border transition-all duration-200 bg-white ${getPriorityBorderClass()} ${
        isEditing
          ? "ring-2 ring-blue-500 shadow-xl z-10 border-slate-300 md:col-span-2"
          : isDimmed
          ? "opacity-35 pointer-events-none scale-[0.99] border-slate-200"
          : "hover:border-slate-300 hover:shadow-md border-slate-200/90 shadow-sm"
      }`}
    >
      {/* Card Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 p-4 border-b border-slate-100 bg-slate-50/60 rounded-t-2xl">
        <div className="flex flex-wrap items-center gap-2.5">
          <PriorityBadge
            priority={section.priority}
            autoPromoted={section.auto_promoted}
          />
          <h3 className="text-sm font-bold text-slate-900 tracking-tight">
            {section.section_title}
          </h3>
          <CardMetadata
            sortOrder={section.sort_order}
            sectionFormat={section.section_format}
            isEdited={section.is_edited}
            editedAt={section.edited_at}
            flagsCount={verifyCount}
          />
        </div>

        {/* Header Actions */}
        <div className="flex items-center gap-2">
          {!isEditing && !isApproved && (
            <Button
              size="sm"
              variant="outline"
              onClick={() => onStartEdit(section.section_key)}
              className="h-7 text-xs gap-1 text-slate-700 hover:text-blue-600 hover:bg-blue-50/80 border-slate-300 shadow-2xs font-medium"
            >
              <Edit3 className="h-3 w-3" />
              Edit
            </Button>
          )}

          {isEditing && (
            <div className="flex items-center gap-2">
              {section.original_content && section.is_edited && (
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={handleRestoreOriginal}
                  className="h-7 text-xs text-slate-500 hover:text-slate-800 gap-1"
                >
                  <RotateCcw className="h-3 w-3" />
                  Restore Original
                </Button>
              )}
              <Button
                size="sm"
                variant="outline"
                onClick={onCancelEdit}
                disabled={isSaving}
                className="h-7 text-xs text-slate-600 border-slate-300"
              >
                Cancel (Esc)
              </Button>
              <Button
                size="sm"
                onClick={handleSave}
                loading={isSaving}
                className="h-7 text-xs gap-1 bg-blue-600 hover:bg-blue-700 text-white shadow-sm font-semibold"
              >
                <Check className="h-3.5 w-3.5" />
                Save (⌘S)
              </Button>
            </div>
          )}
        </div>
      </div>

      {/* Card Content Area */}
      <div className="p-4 sm:p-5">
        {isEditing ? (
          <div className="space-y-4 animate-in fade-in-50 duration-150">
            {/* Inline Verify Flag Resolver if flags exist */}
            {verifyCount > 0 && (
              <VerifyFlagResolver
                summaryId={summaryId}
                sectionKey={section.section_key}
                content={section.content}
                onResolved={onFlagResolved}
              />
            )}

            {/* 4-Pillar Guideline Checker for Medications */}
            {isMedicationSection && (
              <GuidelineCheckDisplay content={draftContent} />
            )}

            {/* Specialized Active Editor */}
            {renderEditor()}

            {/* Collapsible Evidence Panel */}
            {section.evidence_links && section.evidence_links.length > 0 && (
              <div className="pt-2 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setShowEvidence(!showEvidence)}
                  className="flex items-center gap-1.5 text-xs font-semibold text-indigo-700 hover:text-indigo-900"
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  <span>
                    {showEvidence ? "Hide" : "Show"} Grounded Evidence Links ({section.evidence_links.length})
                  </span>
                  {showEvidence ? (
                    <ChevronUp className="h-3.5 w-3.5" />
                  ) : (
                    <ChevronDown className="h-3.5 w-3.5" />
                  )}
                </button>

                {showEvidence && (
                  <div className="mt-2.5 space-y-2 rounded-xl bg-slate-50 p-3 border border-slate-200/80">
                    {section.evidence_links.map((ev, idx) => (
                      <div key={idx} className="text-xs text-slate-700 bg-white p-2.5 rounded-lg border border-slate-200">
                        <div className="flex items-center justify-between text-[11px] text-slate-400 mb-1">
                          <span>Source Page {ev.page_number || 1}</span>
                          <span className="font-semibold text-emerald-600">
                            Confidence: {Math.round(ev.confidence * 100)}%
                          </span>
                        </div>
                        <div className="font-mono text-[11px] text-slate-800 italic">
                          "{ev.source_text}"
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        ) : (
          <SectionRenderer
            content={section.content}
            evidenceLinks={section.evidence_links}
          />
        )}
      </div>
    </div>
  );
};
