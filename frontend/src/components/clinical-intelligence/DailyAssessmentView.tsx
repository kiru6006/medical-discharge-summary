import React, { useState, useEffect } from "react";
import { Calendar, Filter, AlertTriangle, HelpCircle } from "lucide-react";
import { api } from "@/services/api";
import { DailyRecordGroup, ClinicalMetadataResponse } from "@/types";

interface DailyAssessmentViewProps {
  encounterId: number;
}

export const DailyAssessmentView: React.FC<DailyAssessmentViewProps> = ({ encounterId }) => {
  const [days, setDays] = useState<DailyRecordGroup[]>([]);
  const [meta, setMeta] = useState<ClinicalMetadataResponse | null>(null);
  const [roleFilter, setRoleFilter] = useState("");
  const [deptFilter, setDeptFilter] = useState("");
  const [catFilter, setCatFilter] = useState("");
  const [reviewFilter, setReviewFilter] = useState("");

  useEffect(() => {
    api.getClinicalMetadata().then(setMeta).catch(() => null);
  }, []);

  useEffect(() => {
    api
      .getDailyClinicalRecords(encounterId, {
        role: roleFilter || undefined,
        department: deptFilter || undefined,
        category: catFilter || undefined,
        review_status: reviewFilter || undefined,
      })
      .then(setDays)
      .catch(() => setDays([]));
  }, [encounterId, roleFilter, deptFilter, catFilter, reviewFilter]);

  return (
    <div className="space-y-4">
      {/* Multi-Dimensional Clinical Filters (Section 16) */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div className="flex items-center gap-2 text-xs font-bold text-slate-800 mb-3">
          <Filter className="h-4 w-4 text-blue-600" />
          Daily Multidisciplinary Clinical Assessment Filters
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <select
            aria-label="Filter by role"
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
          >
            <option value="">All Healthcare Roles</option>
            {(meta?.professional_roles || []).map((r) => (
              <option key={r.code} value={r.code}>{r.label}</option>
            ))}
          </select>

          <select
            aria-label="Filter by department"
            value={deptFilter}
            onChange={(e) => setDeptFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
          >
            <option value="">All Departments</option>
            {(meta?.medical_specialties || []).map((s) => (
              <option key={s.code} value={s.code}>{s.label}</option>
            ))}
          </select>

          <select
            aria-label="Filter by category"
            value={catFilter}
            onChange={(e) => setCatFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
          >
            <option value="">All Clinical Categories (A–W)</option>
            {(meta?.master_categories || []).map((c) => (
              <option key={c.code} value={c.code}>{c.code}. {c.title}</option>
            ))}
          </select>

          <select
            aria-label="Filter by review status"
            value={reviewFilter}
            onChange={(e) => setReviewFilter(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
          >
            <option value="">All Review Statuses</option>
            <option value="PENDING_REVIEW">Pending Review</option>
            <option value="ACCEPTED">Accepted</option>
            <option value="CORRECTED">Corrected</option>
            <option value="CLARIFICATION_REQUIRED">Clarification Required</option>
            <option value="RE_REVIEW_REQUIRED">Re-Review Required</option>
          </select>
        </div>
      </div>

      {/* Day-by-Day Multidisciplinary Timeline */}
      {days.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-xs text-slate-500">
          No daily clinical records match the current filters. Upload clinical documents to populate daily assessments.
        </div>
      ) : (
        <div className="space-y-4">
          {days.map((day) => (
            <div key={day.day_date} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2">
                <div className="flex items-center gap-2">
                  <Calendar className="h-4 w-4 text-blue-600" />
                  <h4 className="text-sm font-bold text-slate-900">
                    Day {day.day_number}: {day.day_date}
                  </h4>
                  <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                    {day.entries.length} clinical item(s)
                  </span>
                </div>
                <div className="flex flex-wrap items-center gap-1.5">
                  {day.roles_represented.map((r) => (
                    <span key={r} className="rounded bg-blue-50 border border-blue-100 px-2 py-0.5 text-[10px] font-semibold text-blue-800">
                      {r}
                    </span>
                  ))}
                  {day.conflicts_count > 0 && (
                    <span className="inline-flex items-center gap-0.5 rounded bg-rose-100 px-2 py-0.5 text-[10px] font-bold text-rose-800">
                      <AlertTriangle className="h-3 w-3" /> {day.conflicts_count} Conflict
                    </span>
                  )}
                  {day.uncertain_count > 0 && (
                    <span className="inline-flex items-center gap-0.5 rounded bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-900">
                      <HelpCircle className="h-3 w-3" /> {day.uncertain_count} Uncertain
                    </span>
                  )}
                </div>
              </div>

              <div className="divide-y divide-slate-100">
                {day.entries.map((entry) => (
                  <div key={entry.id} className="py-2 flex flex-wrap items-start justify-between gap-2 text-xs">
                    <div className="space-y-0.5 max-w-3xl">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="font-bold text-slate-900">
                          [{entry.master_category}] {entry.fact_label}
                        </span>
                        <span className="text-[10px] rounded bg-indigo-50 px-1.5 py-0.5 text-indigo-800 font-semibold">
                          {entry.clinical_event_status}
                        </span>
                        {entry.professional_role && (
                          <span className="text-[10px] text-slate-500">by {entry.professional_role}</span>
                        )}
                      </div>
                      <p className="text-slate-700">
                        {entry.reviewed_value || entry.original_value || entry.original_text}
                        {entry.original_unit ? ` ${entry.original_unit}` : ""}
                      </p>
                      <p className="text-[10px] text-slate-400">
                        Source: {entry.document_name || `Doc #${entry.document_id}`} · p.{entry.evidence_span?.page_number || 1}
                      </p>
                    </div>
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-700">
                      {entry.human_review_status}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
