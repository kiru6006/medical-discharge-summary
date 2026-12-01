import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertTriangle, CheckCircle2, ClipboardCheck, ExternalLink, UserCheck } from "lucide-react";
import { api } from "@/services/api";
import { DirectoryPatientItem, PhysicianDashboardData } from "@/types";
import { PhysicianReviewQueue } from "@/components/clinical-intelligence/PhysicianReviewQueue";

export const ReviewsOverviewPage: React.FC = () => {
  const navigate = useNavigate();
  const [dashboard, setDashboard] = useState<PhysicianDashboardData | null>(null);
  const [patientsWithPending, setPatientsWithPending] = useState<DirectoryPatientItem[]>([]);
  const [selectedEncounterId, setSelectedEncounterId] = useState<number | null>(null);
  const [selectedMrn, setSelectedMrn] = useState<string>("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try {
      const [dash, dir] = await Promise.all([
        api.getPhysicianDashboard(),
        api.getPhysicianDirectoryPatients({ scope: "PENDING_REVIEWS", pageSize: 50 }),
      ]);
      setDashboard(dash);
      setPatientsWithPending(dir.items);
      if (dir.items.length > 0 && dir.items[0].latest_encounter_id) {
        setSelectedEncounterId(dir.items[0].latest_encounter_id);
        setSelectedMrn(dir.items[0].mrn);
      } else {
        const fallback = await api.getPhysicianDirectoryPatients({ pageSize: 10 });
        if (fallback.items.length > 0 && fallback.items[0].latest_encounter_id) {
          setSelectedEncounterId(fallback.items[0].latest_encounter_id);
          setSelectedMrn(fallback.items[0].mrn);
        }
      }
    } catch (err) {
      console.error("Reviews load failed:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    const onAuthChanged = () => load();
    window.addEventListener("cardio-auth-changed", onAuthChanged);
    return () => window.removeEventListener("cardio-auth-changed", onAuthChanged);
  }, []);

  if (loading) {
    return (
      <div className="p-12 text-center text-xs font-semibold text-slate-600">
        Loading Physician Verification Queue...
      </div>
    );
  }

  return (
    <div className="space-y-6 pb-12">
      <div className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <div className="w-11 h-11 rounded-xl bg-emerald-600 text-white flex items-center justify-center shrink-0">
            <ClipboardCheck className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-slate-900">
              Physician Verification & Discrepancy Resolution Hub
            </h1>
            <p className="text-xs text-slate-600 mt-0.5">
              Review extracted facts, resolve conflicting observations, and sign off encounter reports for authorized patients.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3 text-xs">
          <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-amber-50 text-amber-900 border border-amber-200 font-bold">
            <UserCheck className="w-4 h-4 text-amber-600" />
            Pending Reviews: {dashboard?.pending_reviews_count ?? 0}
          </span>
          <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-rose-50 text-rose-900 border border-rose-200 font-bold">
            <AlertTriangle className="w-4 h-4 text-rose-600" />
            Discrepancies: {dashboard?.unresolved_discrepancies_count ?? 0}
          </span>
        </div>
      </div>

      {/* Patient Selector Strip */}
      <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-sm space-y-3">
        <div className="flex items-center justify-between">
          <span className="text-xs font-bold text-slate-800">
            Authorized Patients Awaiting Verification ({patientsWithPending.length})
          </span>
          {selectedMrn && (
            <button
              type="button"
              onClick={() => navigate(`/patients/${selectedMrn}/overview`)}
              className="inline-flex items-center gap-1 text-xs font-bold text-blue-600 hover:underline"
            >
              Open Full Patient 360° ({selectedMrn}) <ExternalLink className="w-3.5 h-3.5" />
            </button>
          )}
        </div>

        {patientsWithPending.length === 0 ? (
          <div className="flex items-center gap-2 text-xs text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-xl p-3 font-medium">
            <CheckCircle2 className="w-4 h-4" />
            Zero unreviewed facts across your assigned encounters. Select any encounter from Patient 360° to inspect historical reviews.
          </div>
        ) : (
          <div className="flex flex-wrap gap-2">
            {patientsWithPending.map((pt) => {
              const active = pt.latest_encounter_id === selectedEncounterId;
              return (
                <button
                  key={pt.mrn}
                  type="button"
                  onClick={() => {
                    if (pt.latest_encounter_id) {
                      setSelectedEncounterId(pt.latest_encounter_id);
                      setSelectedMrn(pt.mrn);
                    }
                  }}
                  className={`px-3 py-2 rounded-xl border text-left text-xs transition-colors ${
                    active
                      ? "bg-blue-600 text-white border-blue-600 font-bold"
                      : "bg-slate-50 text-slate-800 border-slate-200 hover:bg-slate-100"
                  }`}
                >
                  <div>
                    {pt.name} ({pt.mrn})
                  </div>
                  <div className={`text-[10px] ${active ? "text-blue-100" : "text-slate-500"}`}>
                    {pt.encounter_type || "OPD"} • {pt.review_status}
                  </div>
                </button>
              );
            })}
          </div>
        )}
      </div>

      {selectedEncounterId && <PhysicianReviewQueue encounterId={selectedEncounterId} />}
    </div>
  );
};
