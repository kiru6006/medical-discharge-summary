import React from "react";
import { useNavigate } from "react-router-dom";
import {
  ArrowLeft,
  User,
  Calendar,
  Phone,
  Droplet,
  Heart,
  GitCompare,
} from "lucide-react";
import { Patient, Encounter } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface PatientHeaderProps {
  patient: Patient;
  encounters: Encounter[];
  selectedEncounterId: number;
  onSelectEncounter: (encounterId: number) => void;
}

export const PatientHeader: React.FC<PatientHeaderProps> = ({
  patient,
  encounters,
  selectedEncounterId,
  onSelectEncounter,
}) => {
  const navigate = useNavigate();
  const currentEncounter = encounters.find((e) => e.id === selectedEncounterId) || encounters[0];

  const getStatusBadge = (status?: string) => {
    switch (status) {
      case "summary_approved":
        return <Badge variant="safe">Summary Approved & Signed</Badge>;
      case "summary_draft":
        return <Badge variant="warning">Summary Draft (Needs Review)</Badge>;
      case "active":
        return <Badge variant="info">Active Inpatient</Badge>;
      case "discharged":
        return <Badge variant="outline">Discharged</Badge>;
      default:
        return <Badge variant="secondary">{status || "Unknown"}</Badge>;
    }
  };

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm mb-6">
      {/* Top action row */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 pb-4">
        <div className="flex items-center gap-3">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate("/")}
            className="h-8 gap-1 text-xs text-slate-500 hover:text-slate-900"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Patients
          </Button>
          <span className="text-slate-300">|</span>
          <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
            Patient Clinical Dossier
          </span>
        </div>

        <div className="flex items-center gap-3">
          {encounters.length > 1 && (
            <Button
              variant="outline"
              size="sm"
              onClick={() => navigate(`/patients/${patient.mrn}/compare`)}
              className="h-8 gap-1.5 text-xs text-blue-700 border-blue-200 bg-blue-50/50 hover:bg-blue-100/60"
            >
              <GitCompare className="h-3.5 w-3.5" />
              Compare Previous Visits ({encounters.length})
            </Button>
          )}

          {/* Encounter switcher dropdown */}
          {encounters.length > 1 && (
            <select
              value={selectedEncounterId}
              onChange={(e) => onSelectEncounter(Number(e.target.value))}
              className="h-8 rounded-lg border border-slate-200 bg-slate-50 px-2.5 text-xs font-medium text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
            >
              {encounters.map((enc) => (
                <option key={enc.id} value={enc.id}>
                  Visit #{enc.id} — {new Date(enc.admission_date).toLocaleDateString("en-IN")} ({enc.status})
                </option>
              ))}
            </select>
          )}
        </div>
      </div>

      {/* Main Patient Info Banner */}
      <div className="pt-4 flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div className="flex items-start gap-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-600 to-indigo-700 text-white font-bold text-xl shadow-md shadow-blue-500/10">
            {patient.name.charAt(0)}
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="text-xl font-bold text-slate-900">{patient.name}</h1>
              <span className="font-mono text-xs font-bold px-2.5 py-0.5 rounded-md bg-slate-100 text-slate-700 border border-slate-300">
                {patient.mrn}
              </span>
              {getStatusBadge(currentEncounter?.status)}
            </div>

            <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-600 mt-1.5">
              <span className="flex items-center gap-1 font-medium">
                <User className="h-3.5 w-3.5 text-slate-400" />
                {patient.age} yrs • {patient.gender}
              </span>
              {patient.blood_group && (
                <span className="flex items-center gap-1 font-medium text-rose-600">
                  <Droplet className="h-3.5 w-3.5" />
                  Blood: {patient.blood_group}
                </span>
              )}
              {patient.phone && (
                <span className="flex items-center gap-1 font-medium text-slate-500">
                  <Phone className="h-3.5 w-3.5 text-slate-400" />
                  {patient.phone}
                </span>
              )}
              {currentEncounter?.admission_date && (
                <span className="flex items-center gap-1 font-medium text-slate-500">
                  <Calendar className="h-3.5 w-3.5 text-slate-400" />
                  {currentEncounter.encounter_type === "outpatient_consultation" || currentEncounter.encounter_type === "outpatient" ? "Visit" : "Adm"}: {new Date(currentEncounter.admission_date).toLocaleDateString("en-IN")}
                </span>
              )}
            </div>

            {/* Referral & Insurance Tags (v2.1) */}
            {(patient.referring_hospital || patient.insurance_provider) && (
              <div className="flex flex-wrap items-center gap-2 mt-2">
                {patient.referring_hospital && (
                  <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-purple-50 text-purple-700 border border-purple-200">
                    Ref: {patient.referring_doctor ? `${patient.referring_doctor}, ` : ""}{patient.referring_hospital}
                  </span>
                )}
                {patient.insurance_provider && (
                  <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200">
                    Insurance: {patient.insurance_provider} {patient.insurance_policy_number ? `(${patient.insurance_policy_number})` : ""}
                  </span>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Diagnosis & Attending info */}
        <div className="rounded-xl border border-slate-200 bg-slate-50/80 p-3.5 flex flex-col justify-center min-w-[280px]">
          <div className="flex items-center gap-1.5 text-xs text-slate-500 font-medium mb-1">
            <Heart className="h-3.5 w-3.5 text-rose-500" />
            <span>Primary Admitting Diagnosis:</span>
          </div>
          <p className="text-sm font-semibold text-slate-900 leading-snug">
            {currentEncounter?.primary_diagnosis || "Acute Coronary Syndrome"}
          </p>
          <p className="text-[11px] text-slate-500 mt-1">
            Doctor: <span className="font-medium text-slate-700">{currentEncounter?.admitting_doctor || "Dr. K. S. Sharma"}</span> ({currentEncounter?.department || "Cardiology"})
          </p>
        </div>
      </div>
    </div>
  );
};
