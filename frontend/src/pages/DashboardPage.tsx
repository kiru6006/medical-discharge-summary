import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import {
  Users,
  Activity,
  FileCheck2,
  Sparkles,
  RefreshCw,
  UserPlus,
} from "lucide-react";
import { api } from "@/services/api";
import { Patient, Encounter } from "@/types";
import { PatientSearch } from "@/components/patient/PatientSearch";
import { PatientCard } from "@/components/patient/PatientCard";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const [patients, setPatients] = useState<Patient[]>([]);
  const [encountersMap, setEncountersMap] = useState<Record<string, Encounter>>({});
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<"all" | "active" | "draft" | "approved" | "outpatient">("all");

  const loadDashboardData = async () => {
    setLoading(true);
    try {
      const data = await api.getPatients("", 1, 50);
      setPatients(data.items);

      // Load active encounter for each patient
      const map: Record<string, Encounter> = {};
      await Promise.all(
        data.items.map(async (p) => {
          try {
            const encs = await api.getPatientEncounters(p.mrn);
            if (encs.items.length > 0) {
              map[p.mrn] = encs.items[0];
            }
          } catch (e) {
            // ignore
          }
        })
      );
      setEncountersMap(map);
    } catch (err) {
      console.error("Failed to load dashboard data:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboardData();
  }, []);

  // Filter patients based on tab
  const filteredPatients = patients.filter((p) => {
    const enc = encountersMap[p.mrn];
    if (filter === "all") return true;
    if (filter === "active") return enc?.status === "active";
    if (filter === "draft") return enc?.status === "summary_draft";
    if (filter === "approved") return enc?.status === "summary_approved";
    if (filter === "outpatient") return enc?.encounter_type === "outpatient" || enc?.encounter_type === "outpatient_consultation";
    return true;
  });

  // Calculate metrics
  const totalCount = patients.length;
  const activeInpatients = Object.values(encountersMap).filter((e) => e.status === "active").length;
  const draftSummaries = Object.values(encountersMap).filter((e) => e.status === "summary_draft").length;
  const approvedSummaries = Object.values(encountersMap).filter((e) => e.status === "summary_approved").length;

  return (
    <div className="space-y-8 animate-in fade-in-50">
      {/* Hero Search Section */}
      <div className="rounded-3xl bg-gradient-to-r from-blue-900 via-indigo-900 to-slate-900 p-8 text-white shadow-xl relative overflow-hidden">
        <div className="absolute -right-10 -bottom-10 h-64 w-64 rounded-full bg-blue-500/10 blur-3xl" />
        <div className="relative z-10 max-w-2xl space-y-3">
          <Badge className="bg-blue-500/20 text-blue-300 border-blue-400/30 text-xs font-semibold py-1 px-3">
            AI-Powered Clinical Workflow
          </Badge>
          <h1 className="text-3xl font-extrabold tracking-tight sm:text-4xl text-white">
            Cardiology Discharge Summary Agent
          </h1>
          <p className="text-sm text-slate-300 leading-relaxed">
            Generate 100% grounded 11-section discharge & 10-section consultation summaries with Indian generic drug reconciliation, external records intake, and interactive evidence citations.
          </p>

          <div className="pt-3">
            <PatientSearch placeholder="Search patient by MRN, Name, or Phone (e.g. MRN-2024-001)..." />
          </div>
        </div>
      </div>

      {/* Metrics Row */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500">Total Patients</span>
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-50 text-blue-600">
              <Users className="h-4 w-4" />
            </div>
          </div>
          <p className="mt-2 text-2xl font-extrabold text-slate-900">{totalCount}</p>
          <p className="text-[11px] text-slate-400 mt-0.5">Tracked in Cardiology EHR</p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500">Active Inpatients</span>
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-50 text-amber-600">
              <Activity className="h-4 w-4" />
            </div>
          </div>
          <p className="mt-2 text-2xl font-extrabold text-amber-600">{activeInpatients}</p>
          <p className="text-[11px] text-slate-400 mt-0.5">Currently admitted to CCU/Ward</p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500">Draft Summaries</span>
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
              <Sparkles className="h-4 w-4" />
            </div>
          </div>
          <p className="mt-2 text-2xl font-extrabold text-indigo-600">{draftSummaries}</p>
          <p className="text-[11px] text-slate-400 mt-0.5">Awaiting doctor review & sign</p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500">Approved Summaries</span>
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600">
              <FileCheck2 className="h-4 w-4" />
            </div>
          </div>
          <p className="mt-2 text-2xl font-extrabold text-emerald-600">{approvedSummaries}</p>
          <p className="text-[11px] text-slate-400 mt-0.5">Ready for patient PDF export</p>
        </div>
      </div>

      {/* Patient List Header & Filters */}
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h2 className="text-lg font-bold text-slate-900">Cardiology Patients & Consultations</h2>
            <p className="text-xs text-slate-500">Select a patient to generate, review, or edit clinical summary</p>
          </div>

          <div className="flex items-center gap-2">
            <Button
              onClick={() => navigate("/patients/register")}
              className="bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-xs h-9 px-3.5 rounded-xl shadow-md flex items-center gap-1.5"
            >
              <UserPlus className="h-4 w-4" />
              Register Walk-in Patient
            </Button>

            <div className="flex items-center rounded-xl bg-slate-100 p-1 border border-slate-200 text-xs font-medium">
              <button
                onClick={() => setFilter("all")}
                className={`px-3 py-1 rounded-lg transition-colors ${
                  filter === "all" ? "bg-white text-slate-900 shadow-sm font-semibold" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                All ({patients.length})
              </button>
              <button
                onClick={() => setFilter("active")}
                className={`px-3 py-1 rounded-lg transition-colors ${
                  filter === "active" ? "bg-white text-slate-900 shadow-sm font-semibold" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Inpatients ({activeInpatients})
              </button>
              <button
                onClick={() => setFilter("outpatient")}
                className={`px-3 py-1 rounded-lg transition-colors ${
                  filter === "outpatient" ? "bg-white text-slate-900 shadow-sm font-semibold" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Outpatient
              </button>
              <button
                onClick={() => setFilter("draft")}
                className={`px-3 py-1 rounded-lg transition-colors ${
                  filter === "draft" ? "bg-white text-slate-900 shadow-sm font-semibold" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Drafts ({draftSummaries})
              </button>
              <button
                onClick={() => setFilter("approved")}
                className={`px-3 py-1 rounded-lg transition-colors ${
                  filter === "approved" ? "bg-white text-slate-900 shadow-sm font-semibold" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                Approved ({approvedSummaries})
              </button>
            </div>

            <Button
              size="sm"
              variant="outline"
              onClick={loadDashboardData}
              loading={loading}
              className="h-8 w-8 p-0"
              title="Refresh List"
            >
              <RefreshCw className="h-3.5 w-3.5" />
            </Button>
          </div>
        </div>

        {/* Patient Cards Grid */}
        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-56 rounded-2xl bg-slate-100 animate-pulse border border-slate-200" />
            ))}
          </div>
        ) : filteredPatients.length === 0 ? (
          <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center text-slate-500">
            <Users className="mx-auto h-10 w-10 text-slate-300 mb-2" />
            <p className="text-sm font-semibold text-slate-700">No patients matching current filter</p>
            <p className="text-xs text-slate-400 mt-1">Try switching tabs or searching by MRN.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {filteredPatients.map((patient) => (
              <PatientCard
                key={patient.id}
                patient={patient}
                activeEncounter={encountersMap[patient.mrn]}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
