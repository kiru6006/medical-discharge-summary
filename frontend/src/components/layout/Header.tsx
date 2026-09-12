import React, { useEffect, useState } from "react";
import { Stethoscope, CheckCircle2, AlertCircle } from "lucide-react";
import { Badge } from "@/components/ui/badge";

export const Header: React.FC = () => {
  const [backendStatus, setBackendStatus] = useState<"checking" | "connected" | "error">("checking");

  useEffect(() => {
    fetch("/api/v1/health")
      .then((res) => res.json())
      .then((data) => {
        if (data.status === "ok") setBackendStatus("connected");
        else setBackendStatus("error");
      })
      .catch(() => setBackendStatus("error"));
  }, []);

  return (
    <header className="sticky top-0 z-10 flex h-16 w-full items-center justify-between border-b bg-white px-6 shadow-sm">
      <div className="flex items-center gap-3">
        <h1 className="text-base font-semibold text-slate-900">Cardiology Discharge Summary System</h1>
        {backendStatus === "connected" && (
          <Badge variant="safe" className="flex items-center gap-1 text-[11px] font-normal">
            <CheckCircle2 className="h-3 w-3" /> API Ready
          </Badge>
        )}
        {backendStatus === "error" && (
          <Badge variant="danger" className="flex items-center gap-1 text-[11px] font-normal">
            <AlertCircle className="h-3 w-3" /> API Offline
          </Badge>
        )}
      </div>

      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2.5 rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 shadow-sm">
          <div className="flex h-7 w-7 items-center justify-center rounded-full bg-blue-600 text-white text-xs font-semibold">
            <Stethoscope className="h-4 w-4" />
          </div>
          <div className="flex flex-col">
            <span className="text-xs font-semibold text-slate-800">Dr. K. S. Sharma</span>
            <span className="text-[10px] text-slate-500 font-medium">Interventional Cardiology</span>
          </div>
        </div>
      </div>
    </header>
  );
};
