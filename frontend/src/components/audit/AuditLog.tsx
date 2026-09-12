import React, { useState } from "react";
import {
  ShieldCheck,
  User,
  ChevronDown,
  ChevronUp,
  FileDiff,
} from "lucide-react";
import { AuditLog as AuditLogType } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";

interface AuditLogProps {
  logs: AuditLogType[];
}

export const AuditLog: React.FC<AuditLogProps> = ({ logs }) => {
  const [expandedId, setExpandedId] = useState<number | null>(null);

  const getActionBadge = (action: string) => {
    switch (action) {
      case "SUMMARY_APPROVE":
        return <Badge variant="safe">Approved</Badge>;
      case "SECTION_EDIT":
      case "UPDATE":
        return <Badge variant="info">Section Edit</Badge>;
      case "DOCUMENT_UPLOAD":
      case "CREATE":
        return <Badge variant="warning">Created / Upload</Badge>;
      case "DELETE":
        return <Badge variant="danger">Deleted</Badge>;
      default:
        return <Badge variant="outline">{action}</Badge>;
    }
  };

  const formatDateTime = (isoStr: string) => {
    try {
      return new Date(isoStr).toLocaleString("en-IN", {
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hour12: true,
      });
    } catch {
      return isoStr;
    }
  };

  if (logs.length === 0) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center text-slate-500">
        <ShieldCheck className="mx-auto h-10 w-10 text-slate-300 mb-2" />
        <p className="text-sm font-semibold text-slate-700">No audit logs recorded</p>
        <p className="text-xs text-slate-400 mt-1">
          Every edit, document upload, OCR run, and clinical approval is immutably tracked here.
        </p>
      </div>
    );
  }

  return (
    <Card className="border-slate-200 shadow-sm overflow-hidden">
      <CardHeader className="py-3 px-5 border-b border-slate-100 flex flex-row items-center justify-between bg-slate-50/70">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-blue-600" />
          <h3 className="font-semibold text-sm text-slate-900">
            Immutable Clinical Audit Trail ({logs.length} entries)
          </h3>
        </div>
      </CardHeader>

      <Table>
        <TableHeader className="bg-slate-100/50 text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
          <TableRow>
            <TableHead>Timestamp (IST)</TableHead>
            <TableHead>Doctor / Actor</TableHead>
            <TableHead>Action</TableHead>
            <TableHead>Entity</TableHead>
            <TableHead>Details</TableHead>
            <TableHead className="text-right">State Snapshot</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody className="text-xs text-slate-700 divide-y divide-slate-100">
          {logs.map((log) => {
            const isExpanded = expandedId === log.id;
            const hasState = log.before_state || log.after_state;

            return (
              <React.Fragment key={log.id}>
                <TableRow className="hover:bg-slate-50/80 transition-colors">
                  <TableCell className="font-mono text-slate-500 whitespace-nowrap">
                    {formatDateTime(log.created_at)}
                  </TableCell>
                  <TableCell>
                    <div className="flex items-center gap-1.5 font-semibold text-slate-800">
                      <User className="h-3.5 w-3.5 text-blue-600" />
                      {log.actor}
                    </div>
                  </TableCell>
                  <TableCell>{getActionBadge(log.action)}</TableCell>
                  <TableCell>
                    <span className="font-mono text-slate-600">
                      {log.entity_type} #{log.entity_id}
                    </span>
                  </TableCell>
                  <TableCell className="max-w-xs truncate text-slate-600">
                    {log.description || "Clinical record modification"}
                  </TableCell>
                  <TableCell className="text-right">
                    {hasState ? (
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => setExpandedId(isExpanded ? null : log.id)}
                        className="h-7 px-2 text-xs gap-1"
                      >
                        <FileDiff className="h-3 w-3" />
                        {isExpanded ? "Hide Diff" : "View Diff"}
                        {isExpanded ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
                      </Button>
                    ) : (
                      <span className="text-slate-300 text-xs">—</span>
                    )}
                  </TableCell>
                </TableRow>

                {/* Diff Viewer Accordion */}
                {isExpanded && (
                  <TableRow className="bg-slate-900 text-slate-100">
                    <TableCell colSpan={6} className="p-4">
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 font-mono text-xs">
                        <div className="space-y-1">
                          <span className="text-[11px] font-bold text-rose-400 uppercase tracking-wider">
                            Before State:
                          </span>
                          <pre className="max-h-48 overflow-y-auto rounded bg-slate-950 p-2.5 text-slate-300 whitespace-pre-wrap">
                            {JSON.stringify(log.before_state, null, 2) || "None"}
                          </pre>
                        </div>
                        <div className="space-y-1">
                          <span className="text-[11px] font-bold text-emerald-400 uppercase tracking-wider">
                            After State:
                          </span>
                          <pre className="max-h-48 overflow-y-auto rounded bg-slate-950 p-2.5 text-slate-300 whitespace-pre-wrap">
                            {JSON.stringify(log.after_state, null, 2) || "None"}
                          </pre>
                        </div>
                      </div>
                    </TableCell>
                  </TableRow>
                )}
              </React.Fragment>
            );
          })}
        </TableBody>
      </Table>
    </Card>
  );
};
