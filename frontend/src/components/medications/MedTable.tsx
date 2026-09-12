import React, { useState } from "react";
import {
  Pill,
  ShieldCheck,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Check,
} from "lucide-react";
import { Medication } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Card, CardHeader, CardContent } from "@/components/ui/card";
import { api } from "@/services/api";

interface MedTableProps {
  medications: Medication[];
  onUpdated?: () => void;
}

export const MedTable: React.FC<MedTableProps> = ({ medications, onUpdated }) => {
  const [updatingId, setUpdatingId] = useState<number | null>(null);

  // Check 4-Pillar Post-ACS Guideline Compliance
  const medNames = medications.map((m) => `${m.drug_name} ${m.generic_name || ""}`.toLowerCase());

  const hasAspirin = medNames.some((n) => n.includes("aspirin") || n.includes("ecosprin") || n.includes("asa"));
  const hasSecondAntiplatelet = medNames.some(
    (n) =>
      n.includes("clopidogrel") ||
      n.includes("clopilet") ||
      n.includes("ticagrelor") ||
      n.includes("brilinta") ||
      n.includes("prasugrel")
  );
  const hasDapt = hasAspirin && hasSecondAntiplatelet;

  const hasHighStatin = medNames.some(
    (n) =>
      (n.includes("atorvastatin") || n.includes("atorva") || n.includes("lipitor")) ||
      (n.includes("rosuvastatin") || n.includes("rosuvas") || n.includes("crestor"))
  );

  const hasBetaBlocker = medNames.some(
    (n) =>
      n.includes("metoprolol") ||
      n.includes("betaloc") ||
      n.includes("met-xl") ||
      n.includes("bisoprolol") ||
      n.includes("carvedilol") ||
      n.includes("nebivolol")
  );

  const hasAceiArb = medNames.some(
    (n) =>
      n.includes("ramipril") ||
      n.includes("cardace") ||
      n.includes("telmisartan") ||
      n.includes("telma") ||
      n.includes("enalapril") ||
      n.includes("sacubitril")
  );

  const getStatusBadge = (status: string) => {
    switch (status.toLowerCase()) {
      case "new":
        return <Badge variant="safe" className="text-[11px]">New In Hospital</Badge>;
      case "modified":
        return <Badge variant="warning" className="text-[11px]">Dose Modified</Badge>;
      case "continued":
        return <Badge variant="info" className="text-[11px]">Continued</Badge>;
      case "stopped":
        return <Badge variant="danger" className="text-[11px]">Discontinued</Badge>;
      default:
        return <Badge variant="secondary" className="text-[11px] capitalize">{status}</Badge>;
    }
  };

  const handleToggleVerify = async (med: Medication) => {
    setUpdatingId(med.id);
    try {
      await api.updateMedication(med.id, {
        verified_by_doctor: !med.verified_by_doctor,
      });
      if (onUpdated) onUpdated();
    } catch (err) {
      alert("Failed to update medication verification");
    } finally {
      setUpdatingId(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* 4-Pillars Clinical Guideline Card */}
      <Card className="border-blue-200 bg-gradient-to-r from-blue-50/60 to-indigo-50/60 shadow-sm">
        <CardHeader className="py-3.5 px-5 border-b border-blue-100">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-blue-600" />
              <h3 className="font-bold text-sm text-blue-950">
                Post-ACS 4-Pillars Guideline Compliance Check
              </h3>
            </div>
            <span className="text-xs text-blue-700 font-medium">Cardiology Standard of Care</span>
          </div>
        </CardHeader>
        <CardContent className="p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {/* Pillar 1 */}
          <div className={`p-3 rounded-xl border flex items-center justify-between ${hasDapt ? "bg-emerald-50/80 border-emerald-200 text-emerald-900" : "bg-rose-50/80 border-rose-200 text-rose-900"}`}>
            <div>
              <p className="text-xs font-bold">1. DAPT Protocol</p>
              <p className="text-[11px] opacity-80">Aspirin + P2Y12 Inhibitor</p>
            </div>
            {hasDapt ? <CheckCircle2 className="h-5 w-5 text-emerald-600" /> : <XCircle className="h-5 w-5 text-rose-500" />}
          </div>

          {/* Pillar 2 */}
          <div className={`p-3 rounded-xl border flex items-center justify-between ${hasHighStatin ? "bg-emerald-50/80 border-emerald-200 text-emerald-900" : "bg-rose-50/80 border-rose-200 text-rose-900"}`}>
            <div>
              <p className="text-xs font-bold">2. High-Intensity Statin</p>
              <p className="text-[11px] opacity-80">Atorva 40-80mg / Rosuvas</p>
            </div>
            {hasHighStatin ? <CheckCircle2 className="h-5 w-5 text-emerald-600" /> : <XCircle className="h-5 w-5 text-rose-500" />}
          </div>

          {/* Pillar 3 */}
          <div className={`p-3 rounded-xl border flex items-center justify-between ${hasBetaBlocker ? "bg-emerald-50/80 border-emerald-200 text-emerald-900" : "bg-amber-50/80 border-amber-200 text-amber-900"}`}>
            <div>
              <p className="text-xs font-bold">3. Beta-Blocker</p>
              <p className="text-[11px] opacity-80">Metoprolol / Bisoprolol</p>
            </div>
            {hasBetaBlocker ? <CheckCircle2 className="h-5 w-5 text-emerald-600" /> : <AlertTriangle className="h-5 w-5 text-amber-600" />}
          </div>

          {/* Pillar 4 */}
          <div className={`p-3 rounded-xl border flex items-center justify-between ${hasAceiArb ? "bg-emerald-50/80 border-emerald-200 text-emerald-900" : "bg-amber-50/80 border-amber-200 text-amber-900"}`}>
            <div>
              <p className="text-xs font-bold">4. ACEi / ARB / ARNI</p>
              <p className="text-[11px] opacity-80">Ramipril / Telma / Sacubitril</p>
            </div>
            {hasAceiArb ? <CheckCircle2 className="h-5 w-5 text-emerald-600" /> : <AlertTriangle className="h-5 w-5 text-amber-600" />}
          </div>
        </CardContent>
      </Card>

      {/* Medications Table */}
      <Card className="border-slate-200 shadow-sm overflow-hidden">
        <CardHeader className="py-3 px-5 border-b border-slate-100 flex flex-row items-center justify-between bg-slate-50/70">
          <div className="flex items-center gap-2">
            <Pill className="h-4 w-4 text-blue-600" />
            <h3 className="font-semibold text-sm text-slate-900">
              Discharge Medication Reconciliation ({medications.length})
            </h3>
          </div>
        </CardHeader>

        <Table>
          <TableHeader className="bg-slate-100/50 text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
            <TableRow>
              <TableHead className="w-12 text-center">Status</TableHead>
              <TableHead>Medication & Generic Formula</TableHead>
              <TableHead>Dose & Regimen</TableHead>
              <TableHead>Route</TableHead>
              <TableHead>Reason for Change / Clinical Indication</TableHead>
              <TableHead className="text-right">Doctor Verification</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody className="text-xs text-slate-700 divide-y divide-slate-100">
            {medications.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="text-center py-8 text-slate-400">
                  No medications recorded for this hospitalization.
                </TableCell>
              </TableRow>
            ) : (
              medications.map((med) => (
                <TableRow key={med.id} className="hover:bg-slate-50/80 transition-colors">
                  <TableCell className="text-center">{getStatusBadge(med.status)}</TableCell>
                  <TableCell>
                    <div className="font-semibold text-slate-900">{med.drug_name}</div>
                    {med.generic_name && (
                      <div className="text-[11px] text-blue-600 font-mono">
                        Generic: {med.generic_name}
                      </div>
                    )}
                  </TableCell>
                  <TableCell>
                    <div className="font-medium text-slate-800">{med.dose}</div>
                    <div className="text-[11px] text-slate-400 font-mono">{med.frequency}</div>
                  </TableCell>
                  <TableCell className="capitalize font-medium">{med.route}</TableCell>
                  <TableCell className="text-slate-600 max-w-xs">
                    {med.reason_for_change || (med.status === "new" ? "Initiated post-PCI" : "Pre-admission maintenance")}
                    {med.previous_dose && (
                      <div className="text-[10px] text-slate-400 mt-0.5">
                        Previous: {med.previous_dose}
                      </div>
                    )}
                  </TableCell>
                  <TableCell className="text-right">
                    <Button
                      size="sm"
                      variant={med.verified_by_doctor ? "safe" : "outline"}
                      disabled={updatingId === med.id}
                      onClick={() => handleToggleVerify(med)}
                      className={`h-7 px-2.5 text-xs gap-1 font-medium ${
                        med.verified_by_doctor
                          ? "bg-emerald-600 hover:bg-emerald-700 text-white"
                          : "text-slate-600 hover:text-emerald-700"
                      }`}
                    >
                      {med.verified_by_doctor ? (
                        <>
                          <Check className="h-3 w-3" />
                          Verified
                        </>
                      ) : (
                        "Verify"
                      )}
                    </Button>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </Card>
    </div>
  );
};
