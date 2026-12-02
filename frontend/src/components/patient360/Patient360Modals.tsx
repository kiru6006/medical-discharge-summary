import React, { useState } from "react";
import { X, BedDouble, CheckCircle2, FilePlus2, Users, Edit3 } from "lucide-react";
import { api } from "@/services/api";
import { CareTeamMember, ClinicalNoteItem, DemoClinicianAccount } from "@/types";

interface ConvertOpdModalProps {
  encounterId: number;
  onClose: () => void;
  onConverted: (newIpdEncounterId: number) => void;
}

export const ConvertOpdToIpdModal: React.FC<ConvertOpdModalProps> = ({
  encounterId,
  onClose,
  onConverted,
}) => {
  const [reason, setReason] = useState("");
  const [admissionType, setAdmissionType] = useState("OPD-to-IPD Escalation");
  const [ward, setWard] = useState("CCU");
  const [room, setRoom] = useState("CCU-A");
  const [bed, setBed] = useState("CCU-02");
  const [assessment, setAssessment] = useState("");
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reason.trim() || !ward.trim() || !bed.trim()) {
      setErr("Reason for admission, Ward, and Bed are required.");
      return;
    }
    setSaving(true);
    setErr(null);
    try {
      const res = await api.convertOpdToIpd(encounterId, {
        admission_type: admissionType,
        reason_for_admission: reason.trim(),
        ward: ward.trim(),
        room: room.trim(),
        bed: bed.trim(),
        initial_assessment: assessment.trim() || undefined,
      });
      onConverted(res.new_ipd_encounter.id);
    } catch (error: unknown) {
      setErr(error instanceof Error ? error.message : "Failed to convert OPD to IPD");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div className="bg-white rounded-2xl border border-slate-200 max-w-lg w-full p-6 shadow-xl space-y-4">
        <div className="flex items-center justify-between border-b pb-3">
          <div className="flex items-center gap-2 font-bold text-slate-900 text-sm">
            <BedDouble className="w-4 h-4 text-indigo-600" />
            Admit from OPD (Preserve OPD & Create Linked IPD)
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-700">
            <X className="w-4 h-4" />
          </button>
        </div>
        <p className="text-xs text-slate-600">
          Original OPD consultation (#{encounterId}) remains intact and marked{" "}
          <span className="font-mono font-semibold">CONVERTED_TO_IPD</span>. A new linked IPD encounter will be created.
        </p>
        {err && <div className="p-2.5 rounded-lg bg-rose-50 text-rose-800 text-xs">{err}</div>}
        <form onSubmit={submit} className="space-y-3">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Reason for Inpatient Admission *</label>
            <input
              type="text"
              required
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              placeholder="e.g. Dynamic ST depression & rising Troponin during OPD review"
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-xs"
            />
          </div>
          <div className="grid grid-cols-3 gap-2">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Ward *</label>
              <input
                type="text"
                required
                value={ward}
                onChange={(e) => setWard(e.target.value)}
                className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Room</label>
              <input
                type="text"
                value={room}
                onChange={(e) => setRoom(e.target.value)}
                className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Bed *</label>
              <input
                type="text"
                required
                value={bed}
                onChange={(e) => setBed(e.target.value)}
                className="w-full border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Admission Type</label>
            <input
              type="text"
              value={admissionType}
              onChange={(e) => setAdmissionType(e.target.value)}
              className="w-full border border-slate-300 rounded-lg px-3 py-1.5 text-xs"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Initial IPD Assessment</label>
            <textarea
              rows={2}
              value={assessment}
              onChange={(e) => setAssessment(e.target.value)}
              placeholder="Telemetry monitoring, serial cardiac biomarkers, dual antiplatelet..."
              className="w-full border border-slate-300 rounded-lg px-3 py-1.5 text-xs"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={onClose} className="px-3 py-1.5 rounded-lg border text-xs font-semibold">
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-4 py-1.5 rounded-lg bg-indigo-600 text-white text-xs font-bold hover:bg-indigo-700"
            >
              {saving ? "Converting..." : "Confirm IPD Admission"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

interface CompleteOrDischargeModalProps {
  encounterId: number;
  mode: "IPD" | "OPD";
  onClose: () => void;
  onUpdated: () => void;
}

export const CompleteOrDischargeModal: React.FC<CompleteOrDischargeModalProps> = ({
  encounterId,
  mode,
  onClose,
  onUpdated,
}) => {
  const [conditionOrDiagnosis, setConditionOrDiagnosis] = useState(
    mode === "IPD" ? "Hemodynamically stable" : ""
  );
  const [advice, setAdvice] = useState("");
  const [followUpDate, setFollowUpDate] = useState("");
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    try {
      if (mode === "IPD") {
        await api.dischargeEncounter(encounterId, {
          discharge_condition: conditionOrDiagnosis.trim() || "Stable",
          discharge_advice: advice.trim() || undefined,
          follow_up_date: followUpDate || undefined,
        });
      } else {
        await api.completeOpdEncounter(encounterId, {
          documented_diagnosis: conditionOrDiagnosis.trim() || undefined,
          treatment_advice: advice.trim() || undefined,
          follow_up_date: followUpDate || undefined,
          visit_status: "COMPLETED",
        });
      }
      onUpdated();
    } catch (error: unknown) {
      setErr(error instanceof Error ? error.message : "Transition failed");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div className="bg-white rounded-2xl border border-slate-200 max-w-md w-full p-6 shadow-xl space-y-4">
        <div className="flex items-center justify-between border-b pb-3">
          <div className="flex items-center gap-2 font-bold text-slate-900 text-sm">
            <CheckCircle2 className="w-4 h-4 text-emerald-600" />
            {mode === "IPD" ? "Discharge Inpatient Admission" : "Complete OPD Consultation"}
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-700">
            <X className="w-4 h-4" />
          </button>
        </div>
        {err && <div className="p-2.5 rounded-lg bg-rose-50 text-rose-800 text-xs">{err}</div>}
        <form onSubmit={submit} className="space-y-3">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              {mode === "IPD" ? "Discharge Condition *" : "Documented Clinical Impression"}
            </label>
            <input
              type="text"
              required={mode === "IPD"}
              value={conditionOrDiagnosis}
              onChange={(e) => setConditionOrDiagnosis(e.target.value)}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-xs"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              {mode === "IPD" ? "Discharge Instructions & Advice" : "Treatment & Lifestyle Advice"}
            </label>
            <textarea
              rows={3}
              value={advice}
              onChange={(e) => setAdvice(e.target.value)}
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-xs"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Follow-Up Date</label>
            <input
              type="date"
              value={followUpDate}
              onChange={(e) => setFollowUpDate(e.target.value)}
              className="w-full border border-slate-300 rounded-lg px-3 py-1.5 text-xs"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={onClose} className="px-3 py-1.5 rounded-lg border text-xs font-semibold">
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-4 py-1.5 rounded-lg bg-emerald-600 text-white text-xs font-bold hover:bg-emerald-700"
            >
              {saving ? "Updating..." : mode === "IPD" ? "Finalize Discharge" : "Mark Completed"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

interface NoteModalProps {
  encounterId: number;
  amendTarget?: ClinicalNoteItem | null;
  templates: Array<{ code: string; label: string; default_category: string }>;
  onClose: () => void;
  onSaved: () => void;
}

export const ClinicalNoteModal: React.FC<NoteModalProps> = ({
  encounterId,
  amendTarget,
  templates,
  onClose,
  onSaved,
}) => {
  const [templateType, setTemplateType] = useState(
    amendTarget?.template_type || templates[0]?.code || "daily_progress_note"
  );
  const [title, setTitle] = useState(amendTarget ? `${amendTarget.title} (Addendum)` : "");
  const [content, setContent] = useState(amendTarget?.content || "");
  const [amendmentReason, setAmendmentReason] = useState("");
  const [finalize, setFinalize] = useState(true);
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!content.trim()) {
      setErr("Clinical note content cannot be empty.");
      return;
    }
    setSaving(true);
    setErr(null);
    try {
      if (amendTarget) {
        if (!amendmentReason.trim()) {
          setErr("Amendment reason is required to preserve audit trail.");
          setSaving(false);
          return;
        }
        await api.amendEncounterNote(amendTarget.id, {
          content: content.trim(),
          amendment_reason: amendmentReason.trim(),
        });
      } else {
        const tmpl = templates.find((t) => t.code === templateType);
        await api.createEncounterNote(encounterId, {
          template_type: templateType,
          title: title.trim() || tmpl?.label || "Clinical Note",
          content: content.trim(),
          finalize,
          master_category: tmpl?.default_category,
        });
      }
      onSaved();
    } catch (error: unknown) {
      setErr(error instanceof Error ? error.message : "Failed to save note");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div className="bg-white rounded-2xl border border-slate-200 max-w-xl w-full p-6 shadow-xl space-y-4">
        <div className="flex items-center justify-between border-b pb-3">
          <div className="flex items-center gap-2 font-bold text-slate-900 text-sm">
            {amendTarget ? <Edit3 className="w-4 h-4 text-amber-600" /> : <FilePlus2 className="w-4 h-4 text-blue-600" />}
            {amendTarget
              ? `Amend Finalized Note v${amendTarget.version} (Preserves Original)`
              : "Author Manual Clinical Note"}
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-700">
            <X className="w-4 h-4" />
          </button>
        </div>
        {err && <div className="p-2.5 rounded-lg bg-rose-50 text-rose-800 text-xs">{err}</div>}
        <form onSubmit={submit} className="space-y-3">
          {!amendTarget && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Note Template</label>
                <select
                  value={templateType}
                  onChange={(e) => setTemplateType(e.target.value)}
                  className="w-full border border-slate-300 rounded-lg px-3 py-1.5 text-xs"
                >
                  {templates.map((t) => (
                    <option key={t.code} value={t.code}>
                      {t.label} (Cat {t.default_category})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Title</label>
                <input
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Optional note title"
                  className="w-full border border-slate-300 rounded-lg px-3 py-1.5 text-xs"
                />
              </div>
            </div>
          )}

          {amendTarget && (
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Reason for Amendment (Immutable Audit) *
              </label>
              <input
                type="text"
                required
                value={amendmentReason}
                onChange={(e) => setAmendmentReason(e.target.value)}
                placeholder="e.g. Clarifying updated echocardiographic LVEF value"
                className="w-full border border-slate-300 rounded-lg px-3 py-1.5 text-xs"
              />
            </div>
          )}

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Clinical Documentation *</label>
            <textarea
              rows={5}
              required
              value={content}
              onChange={(e) => setContent(e.target.value)}
              placeholder="Enter structured clinical findings, assessment, and plan..."
              className="w-full border border-slate-300 rounded-lg px-3 py-2 text-xs font-sans"
            />
          </div>

          {!amendTarget && (
            <label className="inline-flex items-center gap-2 text-xs text-slate-700">
              <input
                type="checkbox"
                checked={finalize}
                onChange={(e) => setFinalize(e.target.checked)}
              />
              Sign & finalize immediately (finalized notes require versioned amendment)
            </label>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={onClose} className="px-3 py-1.5 rounded-lg border text-xs font-semibold">
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-4 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-bold hover:bg-blue-700"
            >
              {saving ? "Saving..." : amendTarget ? "Save Versioned Amendment" : "Save Clinical Note"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

interface CareTeamModalProps {
  encounterId: number;
  members: CareTeamMember[];
  accounts: DemoClinicianAccount[];
  onClose: () => void;
  onUpdated: () => void;
}

export const CareTeamModal: React.FC<CareTeamModalProps> = ({
  encounterId,
  members,
  accounts,
  onClose,
  onUpdated,
}) => {
  const [selectedProfId, setSelectedProfId] = useState<number>(accounts[1]?.id || accounts[0]?.id || 1);
  const [roleInEncounter, setRoleInEncounter] = useState("consulting_physician");
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const assign = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setErr(null);
    try {
      await api.assignClinicianToEncounter(encounterId, {
        professional_id: selectedProfId,
        role_in_encounter: roleInEncounter,
        access_scope: "FULL_CLINICAL",
      });
      onUpdated();
    } catch (error: unknown) {
      setErr(error instanceof Error ? error.message : "Assignment failed");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div className="bg-white rounded-2xl border border-slate-200 max-w-lg w-full p-6 shadow-xl space-y-4">
        <div className="flex items-center justify-between border-b pb-3">
          <div className="flex items-center gap-2 font-bold text-slate-900 text-sm">
            <Users className="w-4 h-4 text-teal-600" />
            Multidisciplinary Care Team & Encounter Authorization
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-700">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="space-y-2 max-h-48 overflow-y-auto">
          {members.map((m) => (
            <div
              key={m.id}
              className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs"
            >
              <div>
                <div className="font-bold text-slate-900">{m.clinician_name}</div>
                <div className="text-[11px] text-slate-600">
                  {m.professional_role} • {m.specialty}
                </div>
              </div>
              <span className="px-2 py-0.5 rounded bg-blue-50 text-blue-700 font-semibold text-[11px]">
                {m.role_in_encounter}
              </span>
            </div>
          ))}
        </div>

        {err && <div className="p-2.5 rounded-lg bg-rose-50 text-rose-800 text-xs">{err}</div>}

        <form onSubmit={assign} className="border-t pt-3 space-y-3">
          <div className="text-xs font-bold text-slate-800">Grant Shared Care Team Access</div>
          <div className="grid grid-cols-2 gap-2">
            <select
              value={selectedProfId}
              onChange={(e) => setSelectedProfId(Number(e.target.value))}
              className="border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs"
            >
              {accounts.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.display_name} ({a.professional_role})
                </option>
              ))}
            </select>
            <select
              value={roleInEncounter}
              onChange={(e) => setRoleInEncounter(e.target.value)}
              className="border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs"
            >
              <option value="consulting_physician">Consulting Specialist</option>
              <option value="duty_physician">Duty Physician</option>
              <option value="nursing_care">Assigned Nurse</option>
              <option value="dietitian">Clinical Dietitian</option>
              <option value="co_attending">Co-Attending Cardiologist</option>
            </select>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={onClose} className="px-3 py-1.5 rounded-lg border text-xs font-semibold">
              Close
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-4 py-1.5 rounded-lg bg-teal-600 text-white text-xs font-bold hover:bg-teal-700"
            >
              {saving ? "Assigning..." : "Assign to Encounter"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
