import React, { useState } from "react";
import {
  Activity,
  HeartPulse,
  Pill,
  FlaskConical,
  Stethoscope,
  Clock,
  Calendar,
  Filter,
  FileText,
} from "lucide-react";
import { TimelineEvent } from "@/types";
import { Badge } from "@/components/ui/badge";

interface TimelineViewProps {
  events: TimelineEvent[];
}

export const TimelineView: React.FC<TimelineViewProps> = ({ events }) => {
  const [filterType, setFilterType] = useState<string>("all");

  const getEventIcon = (type: string) => {
    switch (type.toLowerCase()) {
      case "procedure":
        return <Activity className="h-4 w-4 text-purple-600" />;
      case "medication":
        return <Pill className="h-4 w-4 text-emerald-600" />;
      case "lab":
      case "diagnostic":
        return <FlaskConical className="h-4 w-4 text-amber-600" />;
      case "vital":
        return <HeartPulse className="h-4 w-4 text-rose-600" />;
      default:
        return <Stethoscope className="h-4 w-4 text-blue-600" />;
    }
  };

  const getEventBadgeVariant = (severity?: string | null) => {
    switch (severity?.toLowerCase()) {
      case "critical":
      case "high":
        return "danger";
      case "moderate":
      case "warning":
        return "warning";
      case "normal":
      case "stable":
        return "safe";
      default:
        return "outline";
    }
  };

  const formatDateTime = (isoStr: string) => {
    try {
      const d = new Date(isoStr);
      return d.toLocaleString("en-IN", {
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
        hour12: true,
      });
    } catch {
      return isoStr;
    }
  };

  // Filter events
  const filteredEvents = events.filter((ev) => {
    if (filterType === "all") return true;
    return ev.event_type.toLowerCase() === filterType.toLowerCase();
  });

  // Sort chronological descending
  const sortedEvents = [...filteredEvents].sort(
    (a, b) => new Date(b.event_datetime).getTime() - new Date(a.event_datetime).getTime()
  );

  const categories = [
    { id: "all", label: "All Events" },
    { id: "procedure", label: "Procedures & Interventions" },
    { id: "diagnostic", label: "Diagnostics & Echo/Labs" },
    { id: "medication", label: "Medication Titrations" },
    { id: "clinical", label: "Clinical Progress" },
  ];

  if (events.length === 0) {
    return (
      <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center text-slate-500">
        <Clock className="mx-auto h-10 w-10 text-slate-300 mb-2" />
        <p className="text-sm font-semibold text-slate-700">No timeline events recorded</p>
        <p className="text-xs text-slate-400 mt-1">
          Upload clinical documents or generate a summary to automatically populate the chronological hospitalization timeline.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Category Filter Pills */}
      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-200 bg-white p-3 shadow-sm">
        <span className="flex items-center gap-1 text-xs font-semibold text-slate-400 mr-2">
          <Filter className="h-3.5 w-3.5" /> Filter:
        </span>
        {categories.map((cat) => (
          <button
            key={cat.id}
            onClick={() => setFilterType(cat.id)}
            className={`rounded-lg px-3 py-1 text-xs font-medium transition-colors ${
              filterType === cat.id
                ? "bg-blue-600 text-white shadow-sm"
                : "bg-slate-100 text-slate-600 hover:bg-slate-200"
            }`}
          >
            {cat.label}
          </button>
        ))}
      </div>

      {/* Vertical Timeline Tree */}
      <div className="relative pl-6 sm:pl-8 before:absolute before:left-3 sm:before:left-4 before:top-3 before:bottom-3 before:w-0.5 before:bg-slate-200 space-y-6">
        {sortedEvents.map((event, idx) => (
          <div key={event.id || idx} className="relative group">
            {/* Timeline Dot */}
            <div className="absolute -left-6 sm:-left-8 top-1.5 flex h-7 w-7 items-center justify-center rounded-full border-2 border-white bg-slate-100 shadow-sm ring-1 ring-slate-200 group-hover:scale-110 transition-transform">
              {getEventIcon(event.event_type)}
            </div>

            {/* Event Card */}
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition-all hover:border-slate-300 hover:shadow-md">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-sm text-slate-900">{event.title}</span>
                    <span className="text-[11px] font-medium px-2 py-0.5 rounded bg-slate-100 text-slate-600 capitalize">
                      {event.event_type}
                    </span>
                    {event.severity && (
                      <Badge variant={getEventBadgeVariant(event.severity)} className="text-[10px] py-0 h-4 capitalize">
                        {event.severity}
                      </Badge>
                    )}
                  </div>

                  {event.description && (
                    <p className="text-xs text-slate-600 mt-1.5 leading-relaxed">
                      {event.description}
                    </p>
                  )}
                </div>

                <div className="flex items-center gap-1.5 text-xs text-slate-400 font-mono">
                  <Calendar className="h-3.5 w-3.5 text-slate-400" />
                  <span>{formatDateTime(event.event_datetime)}</span>
                </div>
              </div>

              {event.source_document_id && (
                <div className="mt-2.5 flex items-center gap-1.5 text-[11px] text-slate-400 border-t border-slate-100 pt-2">
                  <FileText className="h-3 w-3" />
                  <span>Referenced in Document #{event.source_document_id}</span>
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
