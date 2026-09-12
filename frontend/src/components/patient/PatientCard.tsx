import React from "react";
import { useNavigate } from "react-router-dom";
import { Calendar, FileText, ChevronRight, Activity, HeartPulse } from "lucide-react";
import { Patient, Encounter } from "@/types";
import { Card, CardHeader, CardContent, CardFooter } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface PatientCardProps {
  patient: Patient;
  activeEncounter?: Encounter;
}

export const PatientCard: React.FC<PatientCardProps> = ({ patient, activeEncounter }) => {
  const navigate = useNavigate();

  const getStatusVariant = (status?: string) => {
    switch (status) {
      case "summary_approved":
        return "safe";
      case "summary_draft":
        return "warning";
      case "active":
        return "info";
      case "discharged":
        return "outline";
      default:
        return "secondary";
    }
  };

  const formatStatus = (status?: string) => {
    switch (status) {
      case "summary_approved":
        return "Summary Approved";
      case "summary_draft":
        return "Summary Draft Ready";
      case "active":
        return "Inpatient (Active)";
      case "discharged":
        return "Discharged";
      default:
        return status || "Pending";
    }
  };

  return (
    <Card className="hover:shadow-md transition-all duration-200 border-slate-200/80 group">
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-50 text-blue-700 font-bold text-sm border border-blue-100 group-hover:bg-blue-600 group-hover:text-white transition-colors">
              {patient.name.charAt(0)}
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="font-semibold text-slate-900 group-hover:text-blue-700 transition-colors">
                  {patient.name}
                </h3>
                <span className="font-mono text-xs font-semibold px-2 py-0.5 rounded bg-slate-100 text-slate-600 border border-slate-200">
                  {patient.mrn}
                </span>
              </div>
              <p className="text-xs text-slate-500 mt-0.5">
                {patient.age} yrs • {patient.gender} • Blood: {patient.blood_group || "Unknown"}
              </p>
            </div>
          </div>

          <Badge variant={getStatusVariant(activeEncounter?.status)}>
            {formatStatus(activeEncounter?.status)}
          </Badge>
        </div>
      </CardHeader>

      <CardContent className="pb-3 text-xs">
        <div className="space-y-2 bg-slate-50/70 p-3 rounded-lg border border-slate-100">
          <div className="flex items-center justify-between text-slate-600">
            <span className="flex items-center gap-1.5 font-medium text-slate-500">
              <HeartPulse className="h-3.5 w-3.5 text-rose-500" />
              Primary Diagnosis:
            </span>
            <span className="font-semibold text-slate-800 text-right truncate max-w-[200px]" title={activeEncounter?.primary_diagnosis || "Under Evaluation"}>
              {activeEncounter?.primary_diagnosis || "Under Evaluation"}
            </span>
          </div>

          <div className="flex items-center justify-between text-slate-600">
            <span className="flex items-center gap-1.5 font-medium text-slate-500">
              <Calendar className="h-3.5 w-3.5 text-slate-400" />
              Admitted:
            </span>
            <span className="font-medium text-slate-700">
              {activeEncounter?.admission_date ? new Date(activeEncounter.admission_date).toLocaleDateString("en-IN") : "—"}
            </span>
          </div>

          <div className="flex items-center justify-between text-slate-600">
            <span className="flex items-center gap-1.5 font-medium text-slate-500">
              <Activity className="h-3.5 w-3.5 text-slate-400" />
              Department:
            </span>
            <span className="font-medium text-slate-700">
              {activeEncounter?.department || "Cardiology"}
            </span>
          </div>
        </div>
      </CardContent>

      <CardFooter className="pt-1 flex items-center justify-between border-t border-slate-100">
        <div className="flex items-center gap-2 text-[11px] text-slate-400 font-medium">
          <FileText className="h-3.5 w-3.5" />
          <span>{activeEncounter?.document_count || 0} Documents</span>
        </div>

        <Button
          size="sm"
          variant="ghost"
          className="text-blue-600 hover:text-blue-700 hover:bg-blue-50 font-semibold gap-1 text-xs"
          onClick={() => navigate(`/patients/${patient.mrn}`)}
        >
          View Record
          <ChevronRight className="h-4 w-4" />
        </Button>
      </CardFooter>
    </Card>
  );
};
