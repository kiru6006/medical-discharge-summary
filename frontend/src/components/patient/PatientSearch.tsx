import React, { useState, useEffect, useRef } from "react";
import { Search, ArrowRight, X } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { api } from "@/services/api";
import { Patient } from "@/types";
import { Badge } from "@/components/ui/badge";

interface PatientSearchProps {
  onSelect?: (patient: Patient) => void;
  autoFocus?: boolean;
  className?: string;
  placeholder?: string;
}

export const PatientSearch: React.FC<PatientSearchProps> = ({
  onSelect,
  autoFocus = false,
  className = "",
  placeholder = "Search patient by name, MRN, phone (e.g. MRN-2024-001 or Rajesh)...",
}) => {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Patient[]>([]);
  const [loading, setLoading] = useState(false);
  const [isOpen, setIsOpen] = useState(false);
  const navigate = useNavigate();
  const searchContainerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!query.trim()) {
      setResults([]);
      setLoading(false);
      return;
    }

    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const data = await api.getPatients(query.trim(), 1, 8);
        setResults(data.items);
        setIsOpen(true);
      } catch (err) {
        console.error("Failed to search patients:", err);
      } finally {
        setLoading(false);
      }
    }, 250);

    return () => clearTimeout(timer);
  }, [query]);

  // Click outside listener
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (
        searchContainerRef.current &&
        !searchContainerRef.current.contains(e.target as Node)
      ) {
        setIsOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleSelect = (patient: Patient) => {
    setIsOpen(false);
    setQuery("");
    if (onSelect) {
      onSelect(patient);
    } else {
      navigate(`/patients/${patient.mrn}`);
    }
  };

  return (
    <div ref={searchContainerRef} className={`relative w-full ${className}`}>
      <div className="relative flex items-center">
        <Search className="absolute left-3.5 h-4 w-4 text-slate-400 pointer-events-none" />
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onFocus={() => {
            if (results.length > 0) setIsOpen(true);
          }}
          autoFocus={autoFocus}
          placeholder={placeholder}
          className="h-11 w-full rounded-xl border border-slate-200 bg-white pl-10 pr-10 text-sm text-slate-900 shadow-sm placeholder:text-slate-400 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20 transition-all"
        />
        {query && (
          <button
            type="button"
            onClick={() => {
              setQuery("");
              setResults([]);
              setIsOpen(false);
            }}
            className="absolute right-3 text-slate-400 hover:text-slate-600"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      {/* Dropdown Results */}
      {isOpen && (
        <div className="absolute top-full left-0 z-50 mt-1.5 w-full rounded-xl border border-slate-200 bg-white p-2 shadow-xl animate-in fade-in-0 zoom-in-95">
          {loading && (
            <div className="flex items-center justify-center p-4 text-xs text-slate-500">
              <div className="h-4 w-4 animate-spin rounded-full border-2 border-blue-600 border-t-transparent mr-2" />
              Searching clinical records...
            </div>
          )}

          {!loading && results.length === 0 && (
            <div className="p-4 text-center text-xs text-slate-500">
              No patients found matching "{query}"
            </div>
          )}

          {!loading && results.length > 0 && (
            <div className="space-y-1">
              <div className="px-2 py-1 text-[11px] font-semibold text-slate-400 uppercase tracking-wider">
                Matching Patients ({results.length})
              </div>
              {results.map((patient) => (
                <div
                  key={patient.id}
                  onClick={() => handleSelect(patient)}
                  className="flex cursor-pointer items-center justify-between rounded-lg p-2.5 hover:bg-blue-50/70 transition-colors group"
                >
                  <div className="flex items-center gap-3">
                    <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-100/80 text-blue-700 font-semibold text-xs group-hover:bg-blue-600 group-hover:text-white transition-colors">
                      {patient.gender === "Female" ? "F" : "M"}
                    </div>
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-sm text-slate-900 group-hover:text-blue-700">
                          {patient.name}
                        </span>
                        <Badge variant="outline" className="text-[10px] font-mono py-0 h-4">
                          {patient.mrn}
                        </Badge>
                      </div>
                      <div className="flex items-center gap-3 text-xs text-slate-500 mt-0.5">
                        <span>
                          {patient.age} yrs • {patient.gender}
                        </span>
                        {patient.blood_group && <span>• Blood: {patient.blood_group}</span>}
                        {patient.phone && <span>• {patient.phone}</span>}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-1.5 text-xs text-blue-600 opacity-0 group-hover:opacity-100 transition-opacity font-medium">
                    <span>Open</span>
                    <ArrowRight className="h-3.5 w-3.5" />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
