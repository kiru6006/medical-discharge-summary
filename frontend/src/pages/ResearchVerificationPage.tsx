import React from "react";
import { FlaskConical } from "lucide-react";
import { FactualityVerificationView } from "@/components/clinical-intelligence/FactualityVerificationView";

export const ResearchVerificationPage: React.FC = () => {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between border-b border-slate-200 pb-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 flex items-center gap-2">
            <FlaskConical className="h-5 w-5 text-indigo-600" />
            Research Verification & Hallucination Benchmark
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Hallucination Detection and Factuality Verification of AI-Generated Longitudinal Cardiology Patient Summaries
          </p>
        </div>
      </div>

      <FactualityVerificationView summaryId={null} />
    </div>
  );
};
