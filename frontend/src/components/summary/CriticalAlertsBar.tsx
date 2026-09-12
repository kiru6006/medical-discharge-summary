import React from "react";
import { AlertCircle, AlertTriangle, ArrowDown, ArrowUp, Flame, ShieldAlert, TrendingUp } from "lucide-react";
import { CriticalAlert } from "@/types";

interface CriticalAlertsBarProps {
  alerts?: CriticalAlert[];
  onAlertClick?: (sectionKey?: string | null) => void;
}

export const CriticalAlertsBar: React.FC<CriticalAlertsBarProps> = ({ alerts = [], onAlertClick }) => {
  if (!alerts || alerts.length === 0) {
    return null;
  }

  const getSeverityStyles = (severity: string) => {
    switch (severity) {
      case "critical":
        return "bg-rose-50/90 border-rose-200/90 text-rose-800 hover:bg-rose-100 hover:border-rose-300 shadow-sm shadow-rose-100";
      case "warning":
        return "bg-amber-50/90 border-amber-200/90 text-amber-800 hover:bg-amber-100 hover:border-amber-300 shadow-sm shadow-amber-100";
      case "info":
      default:
        return "bg-sky-50/90 border-sky-200/90 text-sky-800 hover:bg-sky-100 hover:border-sky-300 shadow-sm shadow-sky-100";
    }
  };

  const getCategoryIcon = (category: string) => {
    if (category === "verify_flag") {
      return <ShieldAlert className="h-3.5 w-3.5 text-rose-600 animate-pulse shrink-0" />;
    }
    if (category === "guideline_gap") {
      return <AlertCircle className="h-3.5 w-3.5 text-amber-600 shrink-0" />;
    }
    if (category === "lab_critical") {
      return <Flame className="h-3.5 w-3.5 text-rose-600 shrink-0" />;
    }
    return <TrendingUp className="h-3.5 w-3.5 text-sky-600 shrink-0" />;
  };

  const getTrendIcon = (trend?: string | null) => {
    if (!trend) return null;
    if (trend === "up") return <ArrowUp className="h-3 w-3 text-rose-600 ml-0.5 shrink-0" />;
    if (trend === "down") return <ArrowDown className="h-3 w-3 text-emerald-600 ml-0.5 shrink-0" />;
    if (trend === "warning") return <AlertTriangle className="h-3 w-3 text-amber-600 ml-0.5 shrink-0" />;
    return null;
  };

  return (
    <div className="sticky top-2 z-20 w-full mb-4 animate-in fade-in-50 slide-in-from-top-2 duration-200">
      <div className="rounded-xl border border-slate-200/80 bg-white/95 backdrop-blur-md px-3.5 py-2.5 shadow-sm transition-all">
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1.5 pr-2 border-r border-slate-200 shrink-0">
            <span className="flex h-2 w-2 rounded-full bg-rose-500 animate-ping" />
            <span className="text-[11px] font-bold tracking-wider uppercase text-slate-700">
              Critical Alerts
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2 overflow-x-auto py-0.5">
            {alerts.map((alert) => {
              const styles = getSeverityStyles(alert.severity);
              return (
                <button
                  key={alert.id}
                  onClick={() => onAlertClick && onAlertClick(alert.section_key)}
                  title={alert.section_key ? `Click to jump to ${alert.section_key}` : undefined}
                  className={`group flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium transition-all duration-150 cursor-pointer text-left ${styles}`}
                >
                  {getCategoryIcon(alert.category)}
                  <span className="font-semibold text-slate-900">{alert.label}:</span>
                  <span className="text-slate-700">{alert.value}</span>
                  {getTrendIcon(alert.trend)}
                </button>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
};
