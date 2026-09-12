import React, { useState, useEffect } from "react";
import { ShieldCheck, RefreshCw } from "lucide-react";
import { api } from "@/services/api";
import { AuditLog as AuditLogType } from "@/types";
import { AuditLog } from "@/components/audit/AuditLog";
import { Button } from "@/components/ui/button";

export const AuditPage: React.FC = () => {
  const [logs, setLogs] = useState<AuditLogType[]>([]);
  const [page] = useState(1);
  const [loading, setLoading] = useState(true);

  const fetchLogs = async () => {
    setLoading(true);
    try {
      const res = await api.getAuditLogs(page, 50);
      setLogs(res.items);
    } catch (err) {
      console.error("Failed to load audit logs:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
  }, [page]);

  return (
    <div className="space-y-6 animate-in fade-in-50">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-blue-600">
            <ShieldCheck className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-base font-bold text-slate-900">Hospital System Audit Trail</h1>
            <p className="text-xs text-slate-500">
              Immutable log of every document upload, AI summary draft, doctor edit, and signature
            </p>
          </div>
        </div>

        <Button
          size="sm"
          variant="outline"
          onClick={fetchLogs}
          loading={loading}
          className="h-8 gap-1.5 text-xs text-slate-600"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh Log
        </Button>
      </div>

      <AuditLog logs={logs} />
    </div>
  );
};
