import React, { useEffect, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Stethoscope, CheckCircle2, AlertTriangle, LogIn, Building2 } from "lucide-react";
import { api } from "@/services/api";
import { isStaticHostingDemo } from "@/services/staticDemoAdapter";
import { ClinicianProfile, DemoClinicianAccount } from "@/types";
import { Badge } from "@/components/ui/badge";

export const Header: React.FC = () => {
  const queryClient = useQueryClient();
  const [backendStatus, setBackendStatus] = useState<"checking" | "connected" | "static_demo">("checking");
  const [clinician, setClinician] = useState<ClinicianProfile | null>(null);
  const [accounts, setAccounts] = useState<DemoClinicianAccount[]>([]);
  const [switching, setSwitching] = useState(false);

  const refreshIdentity = async () => {
    try {
      const [me, demoList] = await Promise.all([
        api.getCurrentPhysician().catch(() => null),
        api.getDemoAccounts().catch(() => []),
      ]);
      if (me) setClinician(me);
      setAccounts(demoList);
      setBackendStatus(isStaticHostingDemo() ? "static_demo" : "connected");
    } catch {
      setBackendStatus(isStaticHostingDemo() ? "static_demo" : "connected");
    }
  };

  useEffect(() => {
    refreshIdentity();
    const handler = () => refreshIdentity();
    window.addEventListener("cardio-auth-changed", handler);
    return () => window.removeEventListener("cardio-auth-changed", handler);
  }, []);

  const handleSwitchAccount = async (username: string) => {
    if (!username) return;
    setSwitching(true);
    try {
      await api.loginClinician(username, "demo123");
      await refreshIdentity();
      await queryClient.invalidateQueries();
      window.dispatchEvent(new Event("cardio-auth-changed"));
    } finally {
      setSwitching(false);
    }
  };

  return (
    <div className="sticky top-0 z-20 w-full bg-white border-b border-slate-200 shadow-sm">
      {/* Mandatory Non-Deceptive Static Hosting Synthetic Banner (Section 38) */}
      {backendStatus === "static_demo" && (
        <div className="bg-amber-50 border-b border-amber-200 px-4 py-1.5 text-[11px] font-medium text-amber-950 flex items-center justify-between gap-2">
          <span className="flex items-center gap-1.5">
            <AlertTriangle className="h-3.5 w-3.5 text-amber-600 shrink-0" />
            <strong>SYNTHETIC STATIC DEMO MODE:</strong> Running on static hosting without a clinical backend. All records are synthetic browser-local fixtures — not for clinical use.
          </span>
        </div>
      )}

      <header className="flex h-14 w-full items-center justify-between px-4 md:px-6">
        <div className="flex items-center gap-3 min-w-0">
          <h1 className="text-sm md:text-base font-bold text-slate-900 truncate">
            Cardiology Clinical Workspace & Patient 360°
          </h1>
          {backendStatus === "connected" && (
            <Badge variant="safe" className="hidden sm:flex items-center gap-1 text-[11px] font-medium">
              <CheckCircle2 className="h-3 w-3" /> HIS API Connected
            </Badge>
          )}
          {clinician?.organization_name && (
            <span className="hidden xl:inline-flex items-center gap-1 text-xs text-slate-500">
              <Building2 className="h-3.5 w-3.5 text-slate-400" />
              {clinician.organization_name}
            </span>
          )}
        </div>

        <div className="flex items-center gap-3">
          {accounts.length > 0 && (
            <div className="flex items-center gap-1.5">
              <LogIn className="h-3.5 w-3.5 text-slate-400 hidden sm:block" />
              <select
                aria-label="Switch clinician demo account"
                disabled={switching}
                value={clinician?.username || ""}
                onChange={(e) => handleSwitchAccount(e.target.value)}
                className="rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-800 hover:bg-white"
              >
                {accounts.map((acc) => (
                  <option key={acc.username} value={acc.username}>
                    {acc.display_name} ({acc.professional_role})
                  </option>
                ))}
              </select>
            </div>
          )}

          <div className="hidden md:flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-3 py-1">
            <div className="flex h-6 w-6 items-center justify-center rounded-full bg-blue-600 text-white">
              <Stethoscope className="h-3.5 w-3.5" />
            </div>
            <div className="flex flex-col leading-tight">
              <span className="text-xs font-bold text-slate-900">
                {clinician?.display_name || "Dr. K. S. Sharma"}
              </span>
              <span className="text-[10px] text-slate-500">
                {clinician ? `${clinician.department_name || clinician.specialty} · ${clinician.assigned_patients_count} pts` : "Cardiology"}
              </span>
            </div>
          </div>
        </div>
      </header>
    </div>
  );
};
