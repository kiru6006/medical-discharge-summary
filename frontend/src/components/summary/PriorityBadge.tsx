import React from "react";
import { AlertTriangle } from "lucide-react";

interface PriorityBadgeProps {
  priority: string;
  autoPromoted?: boolean;
}

export const PriorityBadge: React.FC<PriorityBadgeProps> = ({ priority, autoPromoted }) => {
  const norm = (priority || "standard").toLowerCase();

  const getBadgeContent = () => {
    switch (norm) {
      case "critical":
        return {
          label: "CRITICAL",
          className: "bg-rose-50 text-rose-700 border-rose-300 font-bold",
          dotColor: "bg-rose-600",
        };
      case "high":
        return {
          label: "HIGH",
          className: "bg-amber-50 text-amber-700 border-amber-300 font-semibold",
          dotColor: "bg-amber-600",
        };
      case "medium":
        return {
          label: "MEDIUM",
          className: "bg-yellow-50 text-yellow-800 border-yellow-300 font-medium",
          dotColor: "bg-yellow-500",
        };
      case "standard":
      default:
        return {
          label: "STANDARD",
          className: "bg-emerald-50 text-emerald-700 border-emerald-300 font-normal",
          dotColor: "bg-emerald-500",
        };
    }
  };

  const info = getBadgeContent();

  return (
    <div className="flex items-center gap-1.5">
      <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] border ${info.className}`}>
        <span className={`h-1.5 w-1.5 rounded-full ${info.dotColor}`} />
        {info.label}
      </span>
      {autoPromoted && (
        <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-md text-[9px] bg-rose-100 text-rose-800 border border-rose-300 font-semibold animate-pulse">
          <AlertTriangle className="h-2.5 w-2.5 text-rose-600" />
          VERIFY PROMOTED
        </span>
      )}
    </div>
  );
};
