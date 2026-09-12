import React, { useState } from "react";
import { Layers } from "lucide-react";
import { SummarySection, VerifyFlagResponse } from "@/types";
import { SummaryCard } from "./SummaryCard";

interface SummaryCardGridProps {
  summaryId: number;
  sections: SummarySection[];
  isApproved: boolean;
  onSaveSection: (sectionKey: string, newContent: string) => Promise<void>;
  onFlagResolved: (res: VerifyFlagResponse) => void;
}

type SortMode = "priority" | "section_order";

export const SummaryCardGrid: React.FC<SummaryCardGridProps> = ({
  summaryId,
  sections,
  isApproved,
  onSaveSection,
  onFlagResolved,
}) => {
  const [sortMode, setSortMode] = useState<SortMode>("priority");
  const [editingSectionKey, setEditingSectionKey] = useState<string | null>(null);

  const validSections = sections || [];

  // Group sections by priority
  const criticalSections = validSections.filter((s) => (s.priority || "standard").toLowerCase() === "critical");
  const highSections = validSections.filter((s) => (s.priority || "standard").toLowerCase() === "high");
  const mediumSections = validSections.filter((s) => (s.priority || "standard").toLowerCase() === "medium");
  const standardSections = validSections.filter((s) => (s.priority || "standard").toLowerCase() === "standard");

  const orderedSections = [...validSections].sort((a, b) => a.sort_order - b.sort_order);

  const renderCard = (sec: SummarySection) => (
    <SummaryCard
      key={sec.id || sec.section_key}
      summaryId={summaryId}
      section={sec}
      isEditing={editingSectionKey === sec.section_key}
      isDimmed={editingSectionKey !== null && editingSectionKey !== sec.section_key}
      isApproved={isApproved}
      onStartEdit={(key) => setEditingSectionKey(key)}
      onSaveEdit={async (key, content) => {
        await onSaveSection(key, content);
        setEditingSectionKey(null);
      }}
      onCancelEdit={() => setEditingSectionKey(null)}
      onFlagResolved={(res) => {
        onFlagResolved(res);
      }}
    />
  );

  return (
    <div className="space-y-6">
      {/* Sort / View Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 px-1">
        <div className="flex items-center gap-2">
          <Layers className="h-4 w-4 text-slate-500" />
          <span className="text-xs font-bold text-slate-700 uppercase tracking-wider">
            Clinical Priority Cards ({sections.length} Sections)
          </span>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-500 font-medium">View Layout:</span>
          <select
            value={sortMode}
            onChange={(e) => setSortMode(e.target.value as SortMode)}
            className="h-8 rounded-lg border border-slate-300 bg-white px-2.5 text-xs font-medium text-slate-700 shadow-2xs focus:outline-hidden focus:ring-1 focus:ring-blue-500"
          >
            <option value="priority">Sort by Priority (4 Lanes)</option>
            <option value="section_order">Sort by Section Order (1 → 11)</option>
          </select>
        </div>
      </div>

      {sortMode === "priority" ? (
        <div className="space-y-6">
          {/* 🔴 CRITICAL PRIORITY LANE */}
          {criticalSections.length > 0 && (
            <div className="space-y-3">
              <div className="flex items-center gap-2 border-b border-rose-200 pb-2">
                <span className="flex h-3 w-3 rounded-full bg-rose-600 animate-pulse" />
                <h3 className="text-xs font-bold uppercase tracking-wider text-rose-900">
                  Critical Priority ({criticalSections.length})
                </h3>
                <span className="text-[11px] text-rose-600 font-normal">
                  Primary Diagnosis, Discharge Medications, Critical Labs, or Flagged Sections
                </span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {criticalSections.map(renderCard)}
              </div>
            </div>
          )}

          {/* 🟠 HIGH PRIORITY LANE */}
          {highSections.length > 0 && (
            <div className="space-y-3">
              <div className="flex items-center gap-2 border-b border-amber-200 pb-2">
                <span className="flex h-3 w-3 rounded-full bg-amber-500" />
                <h3 className="text-xs font-bold uppercase tracking-wider text-amber-900">
                  High Priority ({highSections.length})
                </h3>
                <span className="text-[11px] text-amber-600 font-normal">
                  Interventional Procedures, Echo & Cath Imaging, Comorbidities
                </span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {highSections.map(renderCard)}
              </div>
            </div>
          )}

          {/* 🟡 MEDIUM PRIORITY LANE */}
          {mediumSections.length > 0 && (
            <div className="space-y-3">
              <div className="flex items-center gap-2 border-b border-yellow-200 pb-2">
                <span className="flex h-3 w-3 rounded-full bg-yellow-400" />
                <h3 className="text-xs font-bold uppercase tracking-wider text-yellow-900">
                  Medium Priority ({mediumSections.length})
                </h3>
                <span className="text-[11px] text-yellow-700 font-normal">
                  Hospital Course, Lab Summary, Secondary Diagnoses, Physical Exam
                </span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {mediumSections.map(renderCard)}
              </div>
            </div>
          )}

          {/* 🟢 STANDARD PRIORITY LANE */}
          {standardSections.length > 0 && (
            <div className="space-y-3">
              <div className="flex items-center gap-2 border-b border-emerald-200 pb-2">
                <span className="flex h-3 w-3 rounded-full bg-emerald-500" />
                <h3 className="text-xs font-bold uppercase tracking-wider text-emerald-900">
                  Standard Priority ({standardSections.length})
                </h3>
                <span className="text-[11px] text-emerald-700 font-normal">
                  Follow-Up Advice, Warning Signs, Condition at Discharge, Referrals
                </span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {standardSections.map(renderCard)}
              </div>
            </div>
          )}
        </div>
      ) : (
        /* Sequential Section Order View */
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {orderedSections.map(renderCard)}
        </div>
      )}
    </div>
  );
};
