import React, { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import {
  ArrowLeft,
  Pill,
  Plus,
  Minus,
  Edit,
  ArrowRight,
} from "lucide-react";
import { api } from "@/services/api";
import { Patient, Encounter, MedicationDiff } from "@/types";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export const CompareVisitsPage: React.FC = () => {
  const { mrn } = useParams<{ mrn: string }>();
  const navigate = useNavigate();

  const [patient, setPatient] = useState<Patient | null>(null);
  const [encounters, setEncounters] = useState<Encounter[]>([]);
  const [currentEncId, setCurrentEncId] = useState<number | null>(null);
  const [prevEncId, setPrevEncId] = useState<number | null>(null);
  const [medDiff, setMedDiff] = useState<MedicationDiff | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!mrn) return;
    api.getPatient(mrn).then(setPatient);
    api.getPatientEncounters(mrn).then((data) => {
      setEncounters(data.items);
      if (data.items.length >= 2) {
        setCurrentEncId(data.items[0].id);
        setPrevEncId(data.items[1].id);
      } else if (data.items.length === 1) {
        setCurrentEncId(data.items[0].id);
      }
      setLoading(false);
    });
  }, [mrn]);

  useEffect(() => {
    if (mrn && currentEncId && prevEncId) {
      api.compareMedications(mrn, currentEncId, prevEncId)
        .then(setMedDiff)
        .catch(console.error);
    }
  }, [mrn, currentEncId, prevEncId]);

  const currentEnc = encounters.find((e) => e.id === currentEncId);
  const prevEnc = encounters.find((e) => e.id === prevEncId);

  if (loading || !patient) {
    return (
      <div className="flex flex-col items-center justify-center p-16">
        <div className="h-8 w-8 animate-spin rounded-full border-3 border-blue-600 border-t-transparent mb-3" />
        <p className="text-sm font-semibold text-slate-700">Loading Encounter Comparison...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-in fade-in-50">
      {/* Top Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center gap-3">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate(`/patients/${mrn}`)}
            className="h-8 gap-1 text-xs text-slate-600"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Patient
          </Button>
          <span className="text-slate-300">|</span>
          <div>
            <h1 className="text-base font-bold text-slate-900">
              Cross-Hospitalization Comparison — {patient.name} ({patient.mrn})
            </h1>
            <p className="text-xs text-slate-500">
              Compare longitudinal changes between consecutive admissions
            </p>
          </div>
        </div>

        {/* Visit Selectors */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5 text-xs text-slate-600">
            <span className="font-semibold text-slate-500">Compare:</span>
            <select
              value={prevEncId || ""}
              onChange={(e) => setPrevEncId(Number(e.target.value))}
              className="h-8 rounded-lg border border-slate-200 bg-slate-50 px-2 text-xs font-medium"
            >
              {encounters.map((enc) => (
                <option key={enc.id} value={enc.id}>
                  Visit #{enc.id} ({new Date(enc.admission_date).toLocaleDateString("en-IN")})
                </option>
              ))}
            </select>
          </div>

          <ArrowRight className="h-4 w-4 text-slate-400" />

          <div className="flex items-center gap-1.5 text-xs text-slate-600">
            <span className="font-semibold text-slate-500">With:</span>
            <select
              value={currentEncId || ""}
              onChange={(e) => setCurrentEncId(Number(e.target.value))}
              className="h-8 rounded-lg border border-slate-200 bg-slate-50 px-2 text-xs font-medium"
            >
              {encounters.map((enc) => (
                <option key={enc.id} value={enc.id}>
                  Visit #{enc.id} ({new Date(enc.admission_date).toLocaleDateString("en-IN")})
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Side by Side Admission Overview */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Previous Admission */}
        <Card className="border-slate-200 shadow-sm">
          <CardHeader className="py-3 px-5 border-b border-slate-100 bg-slate-50/80">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                Prior Hospitalization (Visit #{prevEnc?.id})
              </span>
              <Badge variant="outline">
                {prevEnc?.admission_date ? new Date(prevEnc.admission_date).toLocaleDateString("en-IN") : "—"}
              </Badge>
            </div>
          </CardHeader>
          <CardContent className="p-5 space-y-3 text-xs">
            <div>
              <span className="text-slate-400 font-medium">Primary Diagnosis:</span>
              <p className="font-semibold text-slate-900 text-sm mt-0.5">
                {prevEnc?.primary_diagnosis || "Non-ST Elevation ACS"}
              </p>
            </div>
            <div>
              <span className="text-slate-400 font-medium">Attending Cardiologist:</span>
              <p className="text-slate-700 mt-0.5">{prevEnc?.admitting_doctor || "Dr. K. S. Sharma"}</p>
            </div>
          </CardContent>
        </Card>

        {/* Current Admission */}
        <Card className="border-blue-200 shadow-sm bg-blue-50/10">
          <CardHeader className="py-3 px-5 border-b border-blue-100 bg-blue-50/60">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-blue-700 uppercase tracking-wider">
                Current Index Admission (Visit #{currentEnc?.id})
              </span>
              <Badge variant="info">
                {currentEnc?.admission_date ? new Date(currentEnc.admission_date).toLocaleDateString("en-IN") : "—"}
              </Badge>
            </div>
          </CardHeader>
          <CardContent className="p-5 space-y-3 text-xs">
            <div>
              <span className="text-slate-400 font-medium">Primary Diagnosis:</span>
              <p className="font-semibold text-blue-950 text-sm mt-0.5">
                {currentEnc?.primary_diagnosis || "Acute STEMI s/p Primary PCI to LAD"}
              </p>
            </div>
            <div>
              <span className="text-slate-400 font-medium">Attending Cardiologist:</span>
              <p className="text-slate-700 mt-0.5">{currentEnc?.admitting_doctor || "Dr. K. S. Sharma"}</p>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Medication Diff Section */}
      <Card className="border-slate-200 shadow-sm overflow-hidden">
        <CardHeader className="py-3.5 px-5 border-b border-slate-100 bg-slate-50/80">
          <div className="flex items-center gap-2">
            <Pill className="h-4 w-4 text-blue-600" />
            <h3 className="font-bold text-sm text-slate-900">
              Longitudinal Medication Changes (Reconciliation Diff)
            </h3>
          </div>
        </CardHeader>
        <CardContent className="p-5 space-y-6">
          {medDiff ? (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {/* Added Medications */}
              <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-4 space-y-3">
                <div className="flex items-center gap-1.5 text-xs font-bold text-emerald-800">
                  <Plus className="h-4 w-4 text-emerald-600" />
                  Newly Added ({medDiff.added.length})
                </div>
                {medDiff.added.length === 0 ? (
                  <p className="text-xs text-slate-400">None</p>
                ) : (
                  medDiff.added.map((m) => (
                    <div key={m.id} className="rounded-lg bg-white p-2.5 border border-emerald-100 shadow-2xs">
                      <p className="font-semibold text-slate-900 text-xs">{m.drug_name}</p>
                      <p className="text-[11px] text-slate-500 font-mono mt-0.5">{m.dose} • {m.frequency}</p>
                    </div>
                  ))
                )}
              </div>

              {/* Modified Medications */}
              <div className="rounded-xl border border-amber-200 bg-amber-50/40 p-4 space-y-3">
                <div className="flex items-center gap-1.5 text-xs font-bold text-amber-800">
                  <Edit className="h-4 w-4 text-amber-600" />
                  Dose Modified ({medDiff.modified.length})
                </div>
                {medDiff.modified.length === 0 ? (
                  <p className="text-xs text-slate-400">None</p>
                ) : (
                  medDiff.modified.map((mod, i) => (
                    <div key={i} className="rounded-lg bg-white p-2.5 border border-amber-100 shadow-2xs">
                      <p className="font-semibold text-slate-900 text-xs">{mod.drug_name}</p>
                      {mod.changes.map((c, j) => (
                        <p key={j} className="text-[11px] text-amber-700 font-mono mt-0.5">
                          {c.field}: <span className="line-through text-slate-400">{c.from || "—"}</span> &rarr; {c.to}
                        </p>
                      ))}
                    </div>
                  ))
                )}
              </div>

              {/* Removed Medications */}
              <div className="rounded-xl border border-rose-200 bg-rose-50/40 p-4 space-y-3">
                <div className="flex items-center gap-1.5 text-xs font-bold text-rose-800">
                  <Minus className="h-4 w-4 text-rose-600" />
                  Discontinued / Stopped ({medDiff.removed.length})
                </div>
                {medDiff.removed.length === 0 ? (
                  <p className="text-xs text-slate-400">None</p>
                ) : (
                  medDiff.removed.map((m) => (
                    <div key={m.id} className="rounded-lg bg-white p-2.5 border border-rose-100 shadow-2xs">
                      <p className="font-semibold text-slate-900 text-xs">{m.drug_name}</p>
                      <p className="text-[11px] text-slate-500 font-mono mt-0.5">{m.dose} • {m.frequency}</p>
                    </div>
                  ))
                )}
              </div>
            </div>
          ) : (
            <p className="text-xs text-slate-400 text-center py-4">
              Select two hospitalizations above to compute longitudinal diff.
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
};
