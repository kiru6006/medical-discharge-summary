import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import {
  Users,
  BedDouble,
  Stethoscope,
  CalendarClock,
  ClipboardCheck,
  AlertTriangle,
  UserPlus,
  Search,
  LayoutList,
  LayoutGrid,
  Database,
  ArrowRight,
  FileText,
} from "lucide-react";
import { api } from "@/services/api";
import {
  PhysicianDashboardData,
  DirectoryPatientItem,
} from "@/types";
import { Button } from "@/components/ui/button";

const SAMPLE_UCI_CSV = `patient_id,age,sex,chest_pain_type,resting_bp_mmhg,cholesterol_mg_dl,fasting_blood_sugar_gt_120,resting_ecg,max_heart_rate,exercise_angina,st_depression,st_slope,major_vessels,thalassemia,heart_disease_target
P001,63,1,3,145,233,1,0,150,0,2.3,0,0,1,1
P002,37,1,2,130,250,0,1,187,0,3.5,0,0,2,1
P003,41,0,1,130,204,0,1,172,0,1.4,2,0,2,1`;

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const [dashboard, setDashboard] = useState<PhysicianDashboardData | null>(null);
  const [patients, setPatients] = useState<DirectoryPatientItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [hasNext, setHasNext] = useState(false);
  const [loading, setLoading] = useState(true);

  // Filters & view toggle
  const [search, setSearch] = useState("");
  const [scope, setScope] = useState<string>("all");
  const [dataSource, setDataSource] = useState<string>("");
  const [viewMode, setViewMode] = useState<"table" | "compact">("table");

  // Dataset Import Modal state
  const [showImportModal, setShowImportModal] = useState(false);
  const [importAdapter, setImportAdapter] = useState("uci_heart_csv");
  const [importPayload, setImportPayload] = useState(SAMPLE_UCI_CSV);
  const [importResult, setImportResult] = useState<string | null>(null);

  const loadWorkspace = async () => {
    setLoading(true);
    try {
      const [dash, dir] = await Promise.all([
        api.getPhysicianDashboard().catch(() => null),
        api.getPhysicianDirectoryPatients({
          search: search || undefined,
          scope,
          data_source: dataSource || undefined,
          page,
          pageSize: 15,
        }),
      ]);
      if (dash) setDashboard(dash);
      setPatients(dir.items);
      setTotal(dir.total);
      setHasNext(dir.has_next);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadWorkspace();
  }, [scope, dataSource, page]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    loadWorkspace();
  };

  const handleRunImport = async (dryRun: boolean) => {
    setImportResult(null);
    try {
      const fn = dryRun ? api.validateDatasetImport : api.executeDatasetImport;
      const res = await fn({
        adapter_type: importAdapter,
        dataset_name: importAdapter === "uci_heart_csv" ? "UCI Heart Disease Dataset" : "Synthea Cardiology Cohort",
        payload_text: importPayload,
      });
      setImportResult(
        `${dryRun ? "Dry-Run Validation" : "Import"} Status: ${res.status} — Total: ${res.records_total}, Imported/Valid: ${res.records_imported}, Skipped Dupes: ${res.records_skipped_duplicate}, Failed: ${res.records_failed}`
      );
      if (!dryRun) await loadWorkspace();
    } catch (err: unknown) {
      setImportResult(err instanceof Error ? err.message : "Dataset import error");
    }
  };

  const provenanceBadge = (src: string) => {
    if (src === "PUBLIC_DATASET") return "bg-purple-50 text-purple-800 border-purple-200";
    if (src === "MANUAL_ENTRY") return "bg-emerald-50 text-emerald-800 border-emerald-200";
    return "bg-amber-50 text-amber-900 border-amber-200";
  };

  const metricTiles = [
    { key: "all", label: "Authorized Patients", value: dashboard?.my_assigned_patients_count ?? total, icon: Users, color: "text-blue-700 bg-blue-50" },
    { key: "active_ipd", label: "Active IPD Admissions", value: dashboard?.active_ipd_admissions_count ?? 0, icon: BedDouble, color: "text-indigo-700 bg-indigo-50" },
    { key: "opd", label: "OPD Consultations", value: dashboard?.todays_opd_consultations_count ?? 0, icon: Stethoscope, color: "text-teal-700 bg-teal-50" },
    { key: "followup", label: "Scheduled Follow-ups", value: dashboard?.scheduled_followups_count ?? 0, icon: CalendarClock, color: "text-sky-700 bg-sky-50" },
    { key: "pending_review", label: "Pending Reviews", value: dashboard?.pending_reviews_count ?? 0, icon: ClipboardCheck, color: "text-amber-700 bg-amber-50" },
    { key: "pending_review", label: "Discrepancies", value: dashboard?.unresolved_discrepancies_count ?? 0, icon: AlertTriangle, color: "text-rose-700 bg-rose-50" },
  ];

  return (
    <div className="space-y-6">
      {/* Physician Header & Prominent Clinical Actions (Section 5) */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-slate-900">
            Physician Workspace — {dashboard?.clinician.display_name || "Authorized Clinician"}
          </h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Role: <strong className="text-slate-700">{dashboard?.clinician.professional_role || "cardiologist"}</strong> · Department:{" "}
            <strong className="text-slate-700">{dashboard?.clinician.department_name || "Cardiology"}</strong> · Enforcing server-side patient authorization & provenance separation.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            size="sm"
            onClick={() => navigate("/patients/register?mode=OPD")}
            className="bg-blue-600 hover:bg-blue-700 text-white text-xs"
          >
            <UserPlus className="h-3.5 w-3.5 mr-1.5" />
            Register / New OPD
          </Button>
          <Button
            size="sm"
            variant="outline"
            onClick={() => navigate("/patients/register?mode=IPD")}
            className="text-xs border-indigo-300 text-indigo-800 hover:bg-indigo-50"
          >
            <BedDouble className="h-3.5 w-3.5 mr-1.5" />
            New IPD Admission
          </Button>
          <Button
            size="sm"
            variant="outline"
            onClick={() => setScope("pending_review")}
            className="text-xs"
          >
            <ClipboardCheck className="h-3.5 w-3.5 mr-1.5 text-amber-600" />
            Pending Reviews
          </Button>
          <Button
            size="sm"
            variant="outline"
            onClick={() => setShowImportModal(!showImportModal)}
            className="text-xs"
          >
            <Database className="h-3.5 w-3.5 mr-1.5 text-purple-600" />
            Import Dataset
          </Button>
        </div>
      </div>

      {/* Clickable Live Dashboard Counters (Section 5) */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {metricTiles.map((tile, idx) => {
          const Icon = tile.icon;
          const active = scope === tile.key && idx !== 5;
          return (
            <button
              key={tile.label}
              type="button"
              onClick={() => {
                setScope(tile.key);
                setPage(1);
              }}
              className={`text-left rounded-xl border p-3.5 bg-white shadow-sm transition-all hover:border-blue-400 ${
                active ? "border-blue-600 ring-1 ring-blue-600" : "border-slate-200"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-semibold text-slate-500">{tile.label}</span>
                <span className={`rounded-md p-1.5 ${tile.color}`}>
                  <Icon className="h-3.5 w-3.5" />
                </span>
              </div>
              <div className="mt-2 text-2xl font-bold text-slate-900">{tile.value}</div>
            </button>
          );
        })}
      </div>

      {/* Dataset Import Panel (UCI Heart Disease / Synthea — Sections 23-26) */}
      {showImportModal && (
        <div className="rounded-xl border border-purple-200 bg-white p-5 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                Controlled Dataset Import (UCI Heart Disease CSV / Synthea CSV / FHIR R4)
              </h3>
              <p className="text-xs text-slate-500">
                Preserves source codes, validates codebooks via dry-run, tags provenance (`PUBLIC_DATASET` / `SYNTHETIC`), and never fabricates unrecorded clinical narratives.
              </p>
            </div>
            <button
              type="button"
              onClick={() => setShowImportModal(false)}
              className="text-xs font-semibold text-slate-500 hover:text-slate-800"
            >
              Close
            </button>
          </div>
          <div className="flex flex-wrap gap-3 items-center">
            <select
              aria-label="Dataset adapter"
              value={importAdapter}
              onChange={(e) => setImportAdapter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium"
            >
              <option value="uci_heart_csv">UCI Heart Disease CSV Adapter</option>
              <option value="synthea_csv">Synthea Patients CSV Adapter</option>
              <option value="fhir_bundle">Synthea FHIR R4 Bundle JSON Adapter</option>
            </select>
            <Button size="sm" variant="outline" className="text-xs" onClick={() => handleRunImport(true)}>
              1. Dry-Run Validate
            </Button>
            <Button size="sm" className="text-xs bg-purple-600 hover:bg-purple-700 text-white" onClick={() => handleRunImport(false)}>
              2. Execute Idempotent Import
            </Button>
          </div>
          <textarea
            rows={4}
            value={importPayload}
            onChange={(e) => setImportPayload(e.target.value)}
            className="w-full rounded-lg border border-slate-300 font-mono text-[11px] p-2.5 text-slate-800"
          />
          {importResult && (
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-800">
              {importResult}
            </div>
          )}
        </div>
      )}

      {/* Patient Directory Controls (Section 6) */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <form onSubmit={handleSearchSubmit} className="flex flex-1 min-w-[260px] items-center gap-2">
            <div className="relative flex-1">
              <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search MRN, patient name, clinical condition, external ID, or phone..."
                className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-1.5 text-xs text-slate-900"
              />
            </div>
            <Button type="submit" size="sm" variant="outline" className="text-xs">
              Search
            </Button>
          </form>

          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Filter patient scope"
              value={scope}
              onChange={(e) => {
                setScope(e.target.value);
                setPage(1);
              }}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
            >
              <option value="all">All Authorized Patients</option>
              <option value="my">My Primary Patients</option>
              <option value="active_ipd">Active IPD Admissions</option>
              <option value="opd">OPD Consultations</option>
              <option value="discharged">Discharged Patients</option>
              <option value="followup">Follow-up Patients</option>
              <option value="pending_review">Pending Physician Review</option>
            </select>

            <select
              aria-label="Filter provenance"
              value={dataSource}
              onChange={(e) => {
                setDataSource(e.target.value);
                setPage(1);
              }}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
            >
              <option value="">All Data Sources</option>
              <option value="SYNTHETIC">SYNTHETIC</option>
              <option value="PUBLIC_DATASET">PUBLIC_DATASET (UCI)</option>
              <option value="MANUAL_ENTRY">MANUAL_ENTRY</option>
            </select>

            <div className="inline-flex rounded-lg border border-slate-200 p-0.5 bg-slate-50">
              <button
                type="button"
                aria-label="Table view"
                onClick={() => setViewMode("table")}
                className={`rounded px-2 py-1 text-xs ${viewMode === "table" ? "bg-white shadow-sm text-blue-600 font-bold" : "text-slate-500"}`}
              >
                <LayoutList className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                aria-label="Compact list view"
                onClick={() => setViewMode("compact")}
                className={`rounded px-2 py-1 text-xs ${viewMode === "compact" ? "bg-white shadow-sm text-blue-600 font-bold" : "text-slate-500"}`}
              >
                <LayoutGrid className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </div>

        {/* Directory Table or Compact View */}
        {loading ? (
          <div className="py-12 text-center text-xs text-slate-500">Loading authorized patient directory...</div>
        ) : patients.length === 0 ? (
          <div className="py-12 text-center text-xs text-slate-500">
            No authorized patient records match the current filter.
          </div>
        ) : viewMode === "table" ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-200 text-[10px] font-bold uppercase text-slate-500 bg-slate-50/70">
                  <th className="py-2.5 px-3">Patient ID / MRN</th>
                  <th className="py-2.5 px-3">Patient Name & Source</th>
                  <th className="py-2.5 px-3">Age / Sex</th>
                  <th className="py-2.5 px-3">Type</th>
                  <th className="py-2.5 px-3">Clinical Reason / Ward</th>
                  <th className="py-2.5 px-3">Assigned Physician</th>
                  <th className="py-2.5 px-3">Status</th>
                  <th className="py-2.5 px-3">Review</th>
                  <th className="py-2.5 px-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {patients.map((p) => (
                  <tr
                    key={p.id}
                    onClick={() => navigate(`/patients/${p.mrn}`)}
                    className="hover:bg-blue-50/40 cursor-pointer transition-colors"
                  >
                    <td className="py-2.5 px-3 font-mono font-semibold text-blue-700">{p.mrn}</td>
                    <td className="py-2.5 px-3">
                      <div className="font-bold text-slate-900">{p.name}</div>
                      <span className={`inline-block mt-0.5 rounded border px-1.5 py-0.2 text-[9px] font-bold ${provenanceBadge(p.data_source)}`}>
                        {p.data_source}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-slate-600">{p.age}y · {p.gender}</td>
                    <td className="py-2.5 px-3">
                      <span className={`rounded px-2 py-0.5 text-[10px] font-bold ${p.encounter_type === "IPD" ? "bg-indigo-100 text-indigo-900" : "bg-teal-100 text-teal-900"}`}>
                        {p.encounter_type || "—"}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 max-w-[230px]">
                      <div className="truncate text-slate-800">{p.clinical_reason || "Not documented"}</div>
                      {p.ward_bed && <div className="text-[10px] text-indigo-700 font-semibold">{p.ward_bed}</div>}
                    </td>
                    <td className="py-2.5 px-3 text-slate-700">
                      <div>{p.assigned_physician || "Unassigned"}</div>
                      <div className="text-[10px] text-slate-400">{p.department}</div>
                    </td>
                    <td className="py-2.5 px-3">
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-700">
                        {p.encounter_status || "REGISTERED"}
                      </span>
                    </td>
                    <td className="py-2.5 px-3">
                      <span className={`rounded px-2 py-0.5 text-[10px] font-bold ${p.review_status === "PENDING_REVIEW" ? "bg-amber-100 text-amber-900" : "bg-emerald-50 text-emerald-800"}`}>
                        {p.review_status}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-right">
                      <span className="inline-flex items-center gap-1 text-blue-600 font-semibold hover:underline">
                        Patient 360° <ArrowRight className="h-3 w-3" />
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {patients.map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => navigate(`/patients/${p.mrn}`)}
                className="text-left rounded-lg border border-slate-200 p-3.5 hover:border-blue-500 hover:bg-blue-50/20 transition-all space-y-1.5"
              >
                <div className="flex items-center justify-between">
                  <span className="font-bold text-slate-900 text-sm">{p.name}</span>
                  <span className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${p.encounter_type === "IPD" ? "bg-indigo-100 text-indigo-900" : "bg-teal-100 text-teal-900"}`}>
                    {p.encounter_type || "OPD"}
                  </span>
                </div>
                <div className="text-[11px] text-slate-500 font-mono">{p.mrn} · {p.age}y {p.gender} · {p.data_source}</div>
                <div className="text-xs text-slate-700 truncate">{p.clinical_reason || "No reason documented"}</div>
                <div className="flex items-center justify-between text-[10px] text-slate-500 pt-1">
                  <span>{p.assigned_physician || "Cardiology"}</span>
                  <span className="inline-flex items-center gap-1 text-blue-600 font-semibold">
                    <FileText className="h-3 w-3" /> {p.document_count} docs
                  </span>
                </div>
              </button>
            ))}
          </div>
        )}

        {/* Pagination Footer */}
        <div className="flex items-center justify-between border-t border-slate-100 pt-3 text-xs text-slate-600">
          <span>
            Showing page <strong>{page}</strong> ({patients.length} of {total} authorized patients)
          </span>
          <div className="flex gap-2">
            <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="h-7 text-xs">
              Previous
            </Button>
            <Button size="sm" variant="outline" disabled={!hasNext} onClick={() => setPage((p) => p + 1)} className="h-7 text-xs">
              Next
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
};
