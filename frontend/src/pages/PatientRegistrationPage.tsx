import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  UserPlus,
  ArrowLeft,
  Stethoscope,
  Building2,
  AlertCircle,
  CheckCircle2,
  User,
} from "lucide-react";
import { api } from "../services/api";
import { PatientRegisterRequest } from "../types";

export const PatientRegistrationPage: React.FC = () => {
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [formData, setFormData] = useState<PatientRegisterRequest>({
    name: "",
    age: 0,
    gender: "Male",
    date_of_birth: "",
    blood_group: "O+",
    phone: "",
    email: "",
    address: "",
    emergency_contact_name: "",
    emergency_contact_phone: "",
    referring_doctor: "",
    referring_hospital: "",
    insurance_provider: "",
    insurance_policy_number: "",
    chief_complaint: "",
    encounter_type: "outpatient_consultation",
    admitting_doctor: "Dr. K. S. Sharma",
  });

  const handleChange = (
    e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>
  ) => {
    const { name, value, type } = e.target;
    setFormData((prev) => ({
      ...prev,
      [name]: type === "number" ? (value === "" ? 0 : Number(value)) : value,
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    // Validation
    if (!formData.name.trim()) {
      setError("Patient full name is required.");
      return;
    }
    if (!formData.age || formData.age <= 0) {
      setError("Please enter a valid age.");
      return;
    }
    if (!formData.chief_complaint.trim()) {
      setError("Chief complaint / presenting symptoms is required for the initial encounter.");
      return;
    }

    try {
      setSubmitting(true);
      const res = await api.registerPatient(formData);
      // Auto-redirect to patient details with documents tab active
      navigate(`/patients/${res.patient.mrn}?tab=documents&registered=true`);
    } catch (err: any) {
      setError(err.message || "Failed to register patient. Please check the inputs.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 py-8 px-4 sm:px-6 lg:px-8">
      <div className="max-w-4xl mx-auto">
        {/* Header Bar */}
        <div className="flex items-center justify-between mb-6">
          <button
            type="button"
            onClick={() => navigate("/dashboard")}
            className="flex items-center gap-2 text-sm text-slate-400 hover:text-white transition-colors bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-lg"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to Patients
          </button>
          <div className="flex items-center gap-2">
            <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-950/80 text-emerald-400 border border-emerald-800/60">
              <CheckCircle2 className="w-3.5 h-3.5 mr-1" />
              Auto MRN Generator Active
            </span>
          </div>
        </div>

        {/* Title Header */}
        <div className="bg-gradient-to-r from-slate-900 via-slate-900 to-indigo-950/60 border border-slate-800 rounded-2xl p-6 mb-8 shadow-xl">
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 rounded-xl bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center text-indigo-400 shadow-inner">
              <UserPlus className="w-7 h-7" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white tracking-tight">
                First-Time Patient Registration
              </h1>
              <p className="text-slate-400 text-sm mt-0.5">
                Register walk-in cardiology consultation & automatically create initial clinical encounter.
              </p>
            </div>
          </div>
        </div>

        {/* Error Alert */}
        {error && (
          <div className="mb-6 p-4 rounded-xl bg-rose-950/70 border border-rose-800 text-rose-200 text-sm flex items-start gap-3 shadow-lg">
            <AlertCircle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
            <div>
              <p className="font-semibold">Registration Error</p>
              <p className="text-rose-300/90 text-xs mt-0.5">{error}</p>
            </div>
          </div>
        )}

        {/* Main Form */}
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Section 1: Demographics */}
          <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-6 shadow-md">
            <div className="flex items-center gap-2 mb-4 pb-3 border-b border-slate-800 text-indigo-400 font-semibold text-sm uppercase tracking-wider">
              <User className="w-4 h-4" />
              1. Patient Demographics & Contact
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="md:col-span-2">
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Full Name <span className="text-rose-400">*</span>
                </label>
                <input
                  type="text"
                  name="name"
                  required
                  placeholder="e.g. Ramesh Kumar"
                  value={formData.name}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-indigo-500 transition-colors"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Age (Years) <span className="text-rose-400">*</span>
                </label>
                <input
                  type="number"
                  name="age"
                  required
                  min={1}
                  max={120}
                  placeholder="e.g. 58"
                  value={formData.age || ""}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-indigo-500 transition-colors"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Gender</label>
                <select
                  name="gender"
                  value={formData.gender}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-indigo-500 transition-colors"
                >
                  <option value="Male">Male</option>
                  <option value="Female">Female</option>
                  <option value="Other">Other</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Date of Birth</label>
                <input
                  type="date"
                  name="date_of_birth"
                  value={formData.date_of_birth || ""}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-indigo-500 transition-colors"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Blood Group</label>
                <select
                  name="blood_group"
                  value={formData.blood_group || "O+"}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-indigo-500 transition-colors"
                >
                  {["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"].map((bg) => (
                    <option key={bg} value={bg}>
                      {bg}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Phone Number
                </label>
                <input
                  type="tel"
                  name="phone"
                  placeholder="+91 98450 12345"
                  value={formData.phone || ""}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-indigo-500 transition-colors"
                />
              </div>

              <div className="md:col-span-2">
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Email Address
                </label>
                <input
                  type="email"
                  name="email"
                  placeholder="patient@example.com"
                  value={formData.email || ""}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-indigo-500 transition-colors"
                />
              </div>

              <div className="md:col-span-3">
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Residential Address
                </label>
                <input
                  type="text"
                  name="address"
                  placeholder="e.g. 102, Palm Meadows, Whitefield, Bengaluru - 560066"
                  value={formData.address || ""}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-indigo-500 transition-colors"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Emergency Contact Name & Relation
                </label>
                <input
                  type="text"
                  name="emergency_contact_name"
                  placeholder="e.g. Sunita Kumar (Wife)"
                  value={formData.emergency_contact_name || ""}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-indigo-500 transition-colors"
                />
              </div>

              <div className="md:col-span-2">
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Emergency Contact Phone
                </label>
                <input
                  type="tel"
                  name="emergency_contact_phone"
                  placeholder="+91 98450 12346"
                  value={formData.emergency_contact_phone || ""}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-indigo-500 transition-colors"
                />
              </div>
            </div>
          </div>

          {/* Section 2: Referral & Insurance Details */}
          <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-6 shadow-md">
            <div className="flex items-center gap-2 mb-4 pb-3 border-b border-slate-800 text-teal-400 font-semibold text-sm uppercase tracking-wider">
              <Building2 className="w-4 h-4" />
              2. Referring Doctor & Insurance Details
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Referring Doctor Name
                </label>
                <input
                  type="text"
                  name="referring_doctor"
                  placeholder="e.g. Dr. V. Rao"
                  value={formData.referring_doctor || ""}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-teal-500 transition-colors"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Referring Hospital / Clinic
                </label>
                <input
                  type="text"
                  name="referring_hospital"
                  placeholder="e.g. Apollo Hospitals Chennai"
                  value={formData.referring_hospital || ""}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-teal-500 transition-colors"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Insurance Provider
                </label>
                <input
                  type="text"
                  name="insurance_provider"
                  placeholder="e.g. Star Health Insurance, HDFC ERGO"
                  value={formData.insurance_provider || ""}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-teal-500 transition-colors"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Insurance Policy Number
                </label>
                <input
                  type="text"
                  name="insurance_policy_number"
                  placeholder="e.g. SH-CRD-2026-88992"
                  value={formData.insurance_policy_number || ""}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-teal-500 transition-colors"
                />
              </div>
            </div>
          </div>

          {/* Section 3: Consultation & Presenting Complaint */}
          <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-6 shadow-md">
            <div className="flex items-center gap-2 mb-4 pb-3 border-b border-slate-800 text-amber-400 font-semibold text-sm uppercase tracking-wider">
              <Stethoscope className="w-4 h-4" />
              3. Initial Encounter & Chief Complaint
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Encounter Type
                </label>
                <select
                  name="encounter_type"
                  value={formData.encounter_type}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-amber-500 transition-colors"
                >
                  <option value="outpatient_consultation">Outpatient Consultation</option>
                  <option value="inpatient">Inpatient Admission</option>
                  <option value="follow_up">Follow-Up Review</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Consulting Cardiologist
                </label>
                <input
                  type="text"
                  name="admitting_doctor"
                  value={formData.admitting_doctor || "Dr. K. S. Sharma"}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-amber-500 transition-colors"
                />
              </div>

              <div className="md:col-span-2">
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Chief Complaint & Presenting Symptoms <span className="text-rose-400">*</span>
                </label>
                <textarea
                  name="chief_complaint"
                  required
                  rows={3}
                  placeholder="e.g. 3-month history of retrosternal heaviness on brisk walking, relieved by rest. Referred for secondary opinion."
                  value={formData.chief_complaint}
                  onChange={handleChange}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-amber-500 transition-colors resize-none"
                />
              </div>
            </div>
          </div>

          {/* Submit Action */}
          <div className="flex items-center justify-end gap-4 pt-4">
            <button
              type="button"
              onClick={() => navigate("/dashboard")}
              className="px-5 py-2.5 rounded-xl border border-slate-700 text-slate-300 hover:text-white hover:bg-slate-800 text-sm font-medium transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-sm shadow-lg shadow-indigo-600/30 flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed transition-all"
            >
              {submitting ? (
                <>
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Registering & Creating Encounter...
                </>
              ) : (
                <>
                  <UserPlus className="w-4 h-4" />
                  Complete Registration & Proceed to Documents
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
