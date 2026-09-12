import React, { useState } from "react";
import { DocumentItem } from "../../types";
import { api } from "../../services/api";

interface HospitalSourceTagProps {
  document: DocumentItem;
  onUpdated?: (updatedDoc: DocumentItem) => void;
  interactive?: boolean;
}

const COMMON_HOSPITALS = [
  { name: "Apollo Hospitals", city: "Chennai", type: "corporate_chain", external: false },
  { name: "Fortis Healthcare", city: "Delhi", type: "corporate_chain", external: true },
  { name: "Max Healthcare", city: "Delhi", type: "corporate_chain", external: true },
  { name: "Manipal Hospitals", city: "Bengaluru", type: "corporate_chain", external: true },
  { name: "Narayana Health", city: "Bengaluru", type: "corporate_chain", external: true },
  { name: "Medanta - The Medicity", city: "Gurugram", type: "corporate_chain", external: true },
  { name: "SIMS Hospital", city: "Chennai", type: "corporate_chain", external: true },
  { name: "MIOT International", city: "Chennai", type: "corporate_chain", external: true },
  { name: "Christian Medical College (CMC)", city: "Vellore", type: "medical_college", external: true },
  { name: "AIIMS", city: "New Delhi", type: "government", external: true },
  { name: "Kauvery Hospital", city: "Chennai", type: "corporate_chain", external: true },
  { name: "MGM Healthcare", city: "Chennai", type: "corporate_chain", external: true },
  { name: "Thyrocare Technologies", city: "Mumbai", type: "diagnostic_center", external: true },
  { name: "Dr. Lal PathLabs", city: "Delhi", type: "diagnostic_center", external: true },
  { name: "Metropolis Healthcare", city: "Mumbai", type: "diagnostic_center", external: true },
  { name: "Agilus Diagnostics", city: "Mumbai", type: "diagnostic_center", external: true },
];

export const HospitalSourceTag: React.FC<HospitalSourceTagProps> = ({
  document,
  onUpdated,
  interactive = true,
}) => {
  const [isEditing, setIsEditing] = useState(false);
  const [hospitalName, setHospitalName] = useState(
    document.source_hospital_name || document.source_hospital || "Apollo Hospitals"
  );
  const [hospitalCity, setHospitalCity] = useState(document.source_hospital_city || "Chennai");
  const [hospitalType, setHospitalType] = useState(document.source_hospital_type || "corporate_chain");
  const [isExternal, setIsExternal] = useState(document.is_external);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const displayName = document.source_hospital_name || document.source_hospital || "Home Hospital";
  const city = document.source_hospital_city;
  const isExt = document.is_external;
  const method = document.hospital_detection_method;
  const conf = document.hospital_detection_confidence;

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSaving(true);
    setError(null);
    try {
      const updated = await api.setDocumentHospital(document.id, {
        hospital_name: hospitalName,
        hospital_city: hospitalCity,
        hospital_type: hospitalType,
        is_external: isExternal,
      });
      if (onUpdated) {
        onUpdated(updated);
      }
      setIsEditing(false);
    } catch (err: any) {
      setError(err?.message || "Failed to update hospital source");
    } finally {
      setIsSaving(false);
    }
  };

  const handleSelectPreset = (h: typeof COMMON_HOSPITALS[0]) => {
    setHospitalName(h.name);
    setHospitalCity(h.city);
    setHospitalType(h.type);
    setIsExternal(h.external);
  };

  return (
    <div className="relative inline-block">
      {/* Badge Display */}
      <div
        onClick={() => interactive && setIsEditing(true)}
        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border transition-all ${
          isExt
            ? "bg-purple-50 text-purple-700 border-purple-200 hover:bg-purple-100 hover:border-purple-300"
            : "bg-emerald-50 text-emerald-700 border-emerald-200 hover:bg-emerald-100 hover:border-emerald-300"
        } ${interactive ? "cursor-pointer group shadow-sm" : ""}`}
        title={`Source: ${displayName}${city ? ` (${city})` : ""} - ${
          method === "doctor_override"
            ? "Doctor Confirmed"
            : `Detected via ${method || "regex"} (${conf ? Math.round(conf * 100) : 95}%)`
        }`}
      >
        <span
          className={`w-2 h-2 rounded-full ${
            isExt ? "bg-purple-500 animate-pulse" : "bg-emerald-500"
          }`}
        />
        <span className="font-semibold">{displayName}</span>
        {city && <span className="opacity-75 text-[10px]">· {city}</span>}
        <span
          className={`px-1.5 py-0.2 text-[9px] uppercase tracking-wider rounded font-bold ${
            isExt ? "bg-purple-200 text-purple-800" : "bg-emerald-200 text-emerald-800"
          }`}
        >
          {isExt ? "External" : "Home"}
        </span>
        {interactive && (
          <span className="opacity-0 group-hover:opacity-100 text-gray-400 text-[10px] ml-0.5">
            ✎
          </span>
        )}
      </div>

      {/* Edit Popover Modal */}
      {isEditing && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-xs p-4">
          <div className="bg-white rounded-xl shadow-2xl border border-gray-200 w-full max-w-md p-5 text-left animate-in fade-in zoom-in-95 duration-150">
            <div className="flex items-center justify-between pb-3 border-b border-gray-100">
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 rounded-lg bg-indigo-50 flex items-center justify-center text-indigo-600 font-bold">
                  🏥
                </div>
                <div>
                  <h3 className="font-bold text-gray-900 text-sm">Hospital Source & Provenance</h3>
                  <p className="text-xs text-gray-500 truncate max-w-xs">{document.file_name}</p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setIsEditing(false)}
                className="text-gray-400 hover:text-gray-600 text-lg leading-none p-1"
              >
                ✕
              </button>
            </div>

            {error && (
              <div className="mt-3 p-2.5 bg-red-50 text-red-700 text-xs rounded-lg border border-red-200">
                {error}
              </div>
            )}

            <form onSubmit={handleSave} className="mt-4 space-y-3.5">
              {/* Quick Preset Selector */}
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Quick Select Indian Healthcare Provider:
                </label>
                <div className="flex flex-wrap gap-1.5 max-h-24 overflow-y-auto p-1.5 bg-gray-50 rounded-lg border border-gray-200 text-xs">
                  {COMMON_HOSPITALS.map((h) => (
                    <button
                      key={h.name}
                      type="button"
                      onClick={() => handleSelectPreset(h)}
                      className={`px-2 py-0.5 rounded text-[11px] transition-colors ${
                        hospitalName === h.name
                          ? "bg-indigo-600 text-white font-medium shadow-xs"
                          : "bg-white text-gray-700 border border-gray-200 hover:bg-gray-100"
                      }`}
                    >
                      {h.name} ({h.city})
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">
                  Hospital / Diagnostic Centre Name
                </label>
                <input
                  type="text"
                  value={hospitalName}
                  onChange={(e) => setHospitalName(e.target.value)}
                  placeholder="e.g. Apollo Hospitals, SIMS Hospital"
                  className="w-full px-3 py-1.5 text-xs border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">City / Location</label>
                  <input
                    type="text"
                    value={hospitalCity}
                    onChange={(e) => setHospitalCity(e.target.value)}
                    placeholder="e.g. Chennai, Bengaluru"
                    className="w-full px-3 py-1.5 text-xs border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-gray-700 mb-1">Institution Type</label>
                  <select
                    value={hospitalType}
                    onChange={(e) => setHospitalType(e.target.value)}
                    className="w-full px-3 py-1.5 text-xs border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 bg-white"
                  >
                    <option value="corporate_chain">Corporate Chain</option>
                    <option value="medical_college">Medical College</option>
                    <option value="government">Government / Public</option>
                    <option value="diagnostic_center">Diagnostic Lab Network</option>
                    <option value="private_clinic">Private Clinic / Nursing Home</option>
                  </select>
                </div>
              </div>

              {/* Home vs External Switch */}
              <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg border border-gray-200">
                <div>
                  <span className="text-xs font-semibold text-gray-900 block">External Hospital Record?</span>
                  <span className="text-[11px] text-gray-500 block">
                    {isExternal
                      ? "Records from an outside hospital or diagnostics lab"
                      : "Document originated inside Home Hospital"}
                  </span>
                </div>
                <label className="relative inline-flex items-center cursor-pointer">
                  <input
                    type="checkbox"
                    checked={isExternal}
                    onChange={(e) => setIsExternal(e.target.checked)}
                    className="sr-only peer"
                  />
                  <div className="w-9 h-5 bg-gray-300 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-purple-600"></div>
                </label>
              </div>

              <div className="flex items-center justify-end gap-2 pt-3 border-t border-gray-100">
                <button
                  type="button"
                  onClick={() => setIsEditing(false)}
                  className="px-3 py-1.5 text-xs font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSaving}
                  className="px-4 py-1.5 text-xs font-medium text-white bg-indigo-600 rounded-lg hover:bg-indigo-700 disabled:opacity-50 shadow-sm"
                >
                  {isSaving ? "Saving..." : "Save Hospital Provenance"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
