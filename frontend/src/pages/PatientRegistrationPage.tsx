import React, { useEffect, useState } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import {
  UserPlus,
  ArrowLeft,
  Stethoscope,
  Building2,
  AlertTriangle,
  AlertCircle,
  CheckCircle2,
  User,
  BedDouble,
  HeartPulse,
  Plus,
  Trash2,
  Search,
} from "lucide-react";
import { api } from "../services/api";
import {
  ClinicianProfile,
  DemoClinicianAccount,
  DuplicateCandidate,
  Patient,
  WorkspaceRegisterPayload,
} from "../types";

const RISK_FACTOR_OPTIONS = [
  "Hypertension",
  "Type 2 Diabetes Mellitus",
  "Dyslipidemia",
  "Smoking / Tobacco",
  "Family History of Premature CAD",
  "Chronic Kidney Disease",
  "Obesity",
];

export const PatientRegistrationPage: React.FC = () => {
  const navigate = useNavigate();
  const { mrn: routeMrn } = useParams<{ mrn?: string }>();
  const [searchParams] = useSearchParams();

  const initialMode = (searchParams.get("mode")?.toUpperCase() === "IPD" ? "IPD" : "OPD") as "OPD" | "IPD";
  const queryExistingMrn = routeMrn || searchParams.get("existingMrn") || "";

  const [clinician, setClinician] = useState<ClinicianProfile | null>(null);
  const [clinicianAccounts, setClinicianAccounts] = useState<DemoClinicianAccount[]>([]);
  const [existingPatient, setExistingPatient] = useState<Patient | null>(null);
  const [lookupMrnInput, setLookupMrnInput] = useState(queryExistingMrn);

  const [duplicates, setDuplicates] = useState<DuplicateCandidate[]>([]);
  const [checkingDuplicates, setCheckingDuplicates] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Patient demographic & clinical background fields
  const [mrn, setMrn] = useState("");
  const [name, setName] = useState("");
  const [age, setAge] = useState<number | "">("");
  const [dateOfBirth, setDateOfBirth] = useState("");
  const [gender, setGender] = useState("Male");
  const [bloodGroup, setBloodGroup] = useState("");
  const [preferredLanguage, setPreferredLanguage] = useState("English");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [address, setAddress] = useState("");
  const [emergencyName, setEmergencyName] = useState("");
  const [emergencyRelation, setEmergencyRelation] = useState("");
  const [emergencyPhone, setEmergencyPhone] = useState("");

  // Administrative fields
  const [registrationSource, setRegistrationSource] = useState("OPD Walk-In");
  const [assignedPhysicianId, setAssignedPhysicianId] = useState<number | undefined>(undefined);
  const [department, setDepartment] = useState("cardiology");

  // Optional Clinical Background (unknown remains blank; zero fabricated diagnoses)
  const [allergiesText, setAllergiesText] = useState("");
  const [pastMedicalHistory, setPastMedicalHistory] = useState("");
  const [pastSurgicalHistory, setPastSurgicalHistory] = useState("");
  const [selectedRiskFactors, setSelectedRiskFactors] = useState<string[]>([]);
  const [existingMedications, setExistingMedications] = useState<
    Array<{ drug_name: string; dose: string; frequency: string; route: string }>
  >([]);

  // Encounter Intake
  const [createInitialEncounter, setCreateInitialEncounter] = useState(true);
  const [encounterMode, setEncounterMode] = useState<"OPD" | "IPD">(initialMode);
  const [reasonForVisit, setReasonForVisit] = useState("");
  const [chiefComplaint, setChiefComplaint] = useState("");

  // OPD specific
  const [visitType, setVisitType] = useState("First Consultation");
  const [referralSource, setReferralSource] = useState("");
  const [followUpDate, setFollowUpDate] = useState("");

  // IPD specific
  const [admissionType, setAdmissionType] = useState("Emergency");
  const [ward, setWard] = useState("CCU");
  const [room, setRoom] = useState("CCU-A");
  const [bed, setBed] = useState("CCU-04");
  const [initialAssessment, setInitialAssessment] = useState("");

  useEffect(() => {
    const init = async () => {
      try {
        const [me, accounts] = await Promise.all([
          api.getCurrentPhysician().catch(() => null),
          api.getDemoAccounts().catch(() => []),
        ]);
        if (me) {
          setClinician(me);
          setAssignedPhysicianId(me.id);
          if (me.department_name) {
            setDepartment(me.department_name.toLowerCase().replace(/\s+/g, "_"));
          }
        }
        setClinicianAccounts(accounts);
      } catch {
        // Ignore non-fatal lookup issue
      }

      if (queryExistingMrn) {
        await loadExistingPatientByMrn(queryExistingMrn);
      }
    };
    init();
    const onAuthChanged = () => {
      api.getCurrentPhysician().then((me) => {
        setClinician(me);
        setAssignedPhysicianId(me.id);
      }).catch(() => {});
    };
    window.addEventListener("cardio-auth-changed", onAuthChanged);
    return () => window.removeEventListener("cardio-auth-changed", onAuthChanged);
  }, [queryExistingMrn]);

  const loadExistingPatientByMrn = async (targetMrn: string) => {
    if (!targetMrn.trim()) return;
    setError(null);
    try {
      const p = await api.getPatient(targetMrn.trim());
      setExistingPatient(p);
      setDuplicates([]);
      setCreateInitialEncounter(true);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Not found or unauthorized";
      setError(`Could not load existing patient (${targetMrn}): ${msg}`);
    }
  };

  const runDuplicateCheck = async () => {
    if (existingPatient) return [];
    if (!name.trim() && !phone.trim() && !mrn.trim()) return [];
    setCheckingDuplicates(true);
    try {
      const found = await api.checkDuplicatePatients({
        name: name.trim() || undefined,
        phone: phone.trim() || undefined,
        mrn: mrn.trim() || undefined,
        date_of_birth: dateOfBirth || undefined,
      });
      setDuplicates(found);
      return found;
    } catch {
      return [];
    } finally {
      setCheckingDuplicates(false);
    }
  };

  const toggleRiskFactor = (rf: string) => {
    setSelectedRiskFactors((prev) =>
      prev.includes(rf) ? prev.filter((item) => item !== rf) : [...prev, rf]
    );
  };

  const addMedRow = () => {
    setExistingMedications((prev) => [
      ...prev,
      { drug_name: "", dose: "", frequency: "OD", route: "Oral" },
    ]);
  };

  const removeMedRow = (idx: number) => {
    setExistingMedications((prev) => prev.filter((_, i) => i !== idx));
  };

  const submitRegistration = async (opts?: { confirmNotDuplicate?: boolean; forceExistingMrn?: string }) => {
    setError(null);
    const targetExistingMrn = opts?.forceExistingMrn || existingPatient?.mrn;

    if (!targetExistingMrn) {
      if (!name.trim()) {
        setError("Patient full name is required.");
        return;
      }
      if ((age === "" || Number(age) <= 0) && !dateOfBirth) {
        setError("Provide either Patient Age or Date of Birth.");
        return;
      }
    }

    if (createInitialEncounter || targetExistingMrn) {
      if (!reasonForVisit.trim() && !chiefComplaint.trim()) {
        setError("Reason for visit / admission or chief complaint is required for the encounter.");
        return;
      }
      if (encounterMode === "IPD" && (!ward.trim() || !bed.trim())) {
        setError("Ward and Bed assignment are required for Inpatient (IPD) admission.");
        return;
      }
    }

    if (!targetExistingMrn && !opts?.confirmNotDuplicate) {
      const found = await runDuplicateCheck();
      if (found.length > 0) {
        setError(
          "Potential duplicate patient record(s) detected. Select an existing patient to create a new encounter, or confirm this is a distinct new patient."
        );
        return;
      }
    }

    const allergies = allergiesText
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);

    const validMeds = existingMedications.filter((m) => m.drug_name.trim().length > 0);

    const payload: WorkspaceRegisterPayload = {
      existing_patient_mrn: targetExistingMrn || undefined,
      confirm_not_duplicate: Boolean(opts?.confirmNotDuplicate),
      mrn: mrn.trim() || undefined,
      name: targetExistingMrn ? existingPatient?.name || name.trim() : name.trim(),
      age: age === "" ? undefined : Number(age),
      date_of_birth: dateOfBirth || null,
      gender,
      blood_group: bloodGroup || null,
      preferred_language: preferredLanguage || null,
      phone: phone.trim() || null,
      email: email.trim() || null,
      address: address.trim() || null,
      emergency_contact_name: emergencyName.trim() || null,
      emergency_contact_relationship: emergencyRelation.trim() || null,
      emergency_contact_phone: emergencyPhone.trim() || null,
      registration_source:
        encounterMode === "IPD" && registrationSource === "OPD Walk-In"
          ? "IPD Direct Admission"
          : registrationSource,
      assigned_physician_id: assignedPhysicianId,
      department,
      data_source: "MANUAL_ENTRY",
      known_allergies: allergies.length > 0 ? allergies : undefined,
      past_medical_history: pastMedicalHistory.trim() || undefined,
      past_surgical_history: pastSurgicalHistory.trim() || undefined,
      existing_medications: validMeds.length > 0 ? validMeds : undefined,
      risk_factors: selectedRiskFactors.length > 0 ? selectedRiskFactors : undefined,
      create_initial_encounter: targetExistingMrn ? true : createInitialEncounter,
      encounter_mode: encounterMode,
      reason_for_visit: reasonForVisit.trim() || chiefComplaint.trim(),
      chief_complaint: chiefComplaint.trim() || reasonForVisit.trim(),
      visit_type: encounterMode === "OPD" ? visitType : undefined,
      referral_source: referralSource.trim() || undefined,
      follow_up_date: followUpDate || null,
      admission_type: encounterMode === "IPD" ? admissionType : undefined,
      ward: encounterMode === "IPD" ? ward.trim() : undefined,
      room: encounterMode === "IPD" ? room.trim() : undefined,
      bed: encounterMode === "IPD" ? bed.trim() : undefined,
      initial_assessment: encounterMode === "IPD" ? initialAssessment.trim() : undefined,
    };

    try {
      setSubmitting(true);
      const res = await api.registerWorkspacePatient(payload);
      const createdEncId = (res.encounter as { id?: number } | null)?.id;
      const targetUrl = createdEncId
        ? `/patients/${res.patient.mrn}/overview?encounterId=${createdEncId}`
        : `/patients/${res.patient.mrn}/overview`;
      navigate(targetUrl);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Registration failed. Please verify required inputs.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6 pb-12">
      {/* Top Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={() => navigate("/dashboard")}
          className="inline-flex items-center gap-2 text-xs font-semibold text-slate-600 hover:text-slate-900 bg-white border border-slate-200 px-3 py-2 rounded-lg shadow-sm"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Physician Dashboard
        </button>

        <div className="flex items-center gap-2">
          {clinician && (
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-blue-50 text-blue-700 border border-blue-200">
              <Stethoscope className="w-3.5 h-3.5" />
              Attending: {clinician.display_name} ({clinician.specialty})
            </span>
          )}
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
            <CheckCircle2 className="w-3.5 h-3.5" />
            Provenance: MANUAL_ENTRY
          </span>
        </div>
      </div>

      {/* Page Banner */}
      <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div className="flex items-start gap-4">
          <div className="w-12 h-12 rounded-xl bg-blue-600 text-white flex items-center justify-center shrink-0 shadow-sm">
            {encounterMode === "IPD" ? <BedDouble className="w-6 h-6" /> : <UserPlus className="w-6 h-6" />}
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-900">
              {existingPatient
                ? `New ${encounterMode} Encounter — ${existingPatient.name} (${existingPatient.mrn})`
                : "HIS Patient Registration & Encounter Intake"}
            </h1>
            <p className="text-xs text-slate-600 mt-1">
              Permanent patient identity is separated from clinical encounters. Unknown clinical history stays blank — zero fabricated defaults.
            </p>
          </div>
        </div>

        {/* Encounter Mode Quick Switch */}
        <div className="inline-flex rounded-xl border border-slate-200 bg-slate-100 p-1 self-start">
          <button
            type="button"
            onClick={() => setEncounterMode("OPD")}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition-colors ${
              encounterMode === "OPD"
                ? "bg-white text-blue-700 shadow-sm"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Outpatient (OPD)
          </button>
          <button
            type="button"
            onClick={() => setEncounterMode("IPD")}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-bold transition-colors ${
              encounterMode === "IPD"
                ? "bg-white text-indigo-700 shadow-sm"
                : "text-slate-600 hover:text-slate-900"
            }`}
          >
            Inpatient Admission (IPD)
          </button>
        </div>
      </div>

      {/* Returning Patient Lookup Bar */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div className="text-xs text-slate-700">
          <span className="font-bold text-slate-900">Returning Patient?</span> Attach a new OPD visit or IPD admission to an existing MRN without duplicating permanent patient demographics.
        </div>
        {existingPatient ? (
          <div className="flex items-center gap-2">
            <span className="px-2.5 py-1 rounded-md bg-blue-50 text-blue-800 border border-blue-200 text-xs font-semibold">
              Selected: {existingPatient.name} ({existingPatient.mrn})
            </span>
            <button
              type="button"
              onClick={() => {
                setExistingPatient(null);
                setLookupMrnInput("");
              }}
              className="text-xs font-semibold text-rose-600 hover:underline"
            >
              Switch to New Patient
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-2">
            <input
              type="text"
              value={lookupMrnInput}
              onChange={(e) => setLookupMrnInput(e.target.value)}
              placeholder="Enter existing MRN (e.g. MRN-SYN-3001)"
              className="border border-slate-300 rounded-lg px-3 py-1.5 text-xs w-56 focus:outline-none focus:border-blue-500"
            />
            <button
              type="button"
              onClick={() => loadExistingPatientByMrn(lookupMrnInput)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 text-white text-xs font-semibold hover:bg-slate-900"
            >
              <Search className="w-3.5 h-3.5" />
              Select Existing
            </button>
          </div>
        )}
      </div>

      {/* Duplicate Warning Card */}
      {duplicates.length > 0 && !existingPatient && (
        <div className="rounded-2xl border-2 border-amber-300 bg-amber-50 p-5 space-y-3 shadow-sm">
          <div className="flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
            <div className="flex-1">
              <h3 className="text-sm font-bold text-amber-950">
                Potential Duplicate Patient Record(s) Found ({duplicates.length})
              </h3>
              <p className="text-xs text-amber-800 mt-0.5">
                Prevent accidental duplicate MRNs: select an existing patient below to open a new {encounterMode} encounter, or confirm this is a distinct person.
              </p>
            </div>
          </div>

          <div className="space-y-2">
            {duplicates.map((dup) => (
              <div
                key={dup.mrn}
                className="flex flex-wrap items-center justify-between gap-3 bg-white border border-amber-200 rounded-xl p-3"
              >
                <div>
                  <div className="text-xs font-bold text-slate-900">
                    {dup.name} <span className="text-blue-700 font-mono">({dup.mrn})</span>
                  </div>
                  <div className="text-[11px] text-slate-600">
                    {dup.age}y / {dup.gender} {dup.phone ? `• Phone: ${dup.phone}` : ""} • Match: {dup.match_reason}
                  </div>
                </div>
                <button
                  type="button"
                  disabled={submitting}
                  onClick={async () => {
                    await loadExistingPatientByMrn(dup.mrn);
                  }}
                  className="px-3 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-semibold hover:bg-blue-700"
                >
                  Select Existing Patient & Create New Encounter
                </button>
              </div>
            ))}
          </div>

          <div className="flex justify-end pt-1">
            <button
              type="button"
              disabled={submitting}
              onClick={() => submitRegistration({ confirmNotDuplicate: true })}
              className="px-3.5 py-1.5 rounded-lg border border-amber-500 bg-white text-amber-900 text-xs font-bold hover:bg-amber-100"
            >
              Confirm Distinct Person & Register New MRN
            </button>
          </div>
        </div>
      )}

      {/* Error Alert */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-900 text-xs flex items-start gap-2.5">
          <AlertCircle className="w-4 h-4 text-rose-600 shrink-0 mt-0.5" />
          <div>
            <p className="font-bold">Validation / Registration Notice</p>
            <p className="mt-0.5">{error}</p>
          </div>
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          submitRegistration();
        }}
        className="space-y-6"
      >
        {/* Sections 1–4 only shown when registering a new permanent patient */}
        {!existingPatient && (
          <>
            {/* 1. Basic Patient Information & Contact */}
            <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <div className="flex items-center gap-2 text-slate-900 font-bold text-sm">
                  <User className="w-4 h-4 text-blue-600" />
                  1. Permanent Patient Demographics & Contact
                </div>
                {checkingDuplicates && (
                  <span className="text-[11px] text-slate-500">Checking duplicate registry...</span>
                )}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="md:col-span-2">
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Full Name <span className="text-rose-600">*</span>
                  </label>
                  <input
                    type="text"
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    onBlur={runDuplicateCheck}
                    placeholder="e.g. Ramesh Kumar"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Hospital ID / MRN (Optional)
                  </label>
                  <input
                    type="text"
                    value={mrn}
                    onChange={(e) => setMrn(e.target.value)}
                    onBlur={runDuplicateCheck}
                    placeholder="Auto-generated if blank"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900 font-mono focus:outline-none focus:border-blue-600"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Age (Years) <span className="text-rose-600">*</span>
                  </label>
                  <input
                    type="number"
                    min={0}
                    max={125}
                    value={age}
                    onChange={(e) => setAge(e.target.value === "" ? "" : Number(e.target.value))}
                    placeholder="e.g. 58"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Date of Birth
                  </label>
                  <input
                    type="date"
                    value={dateOfBirth}
                    onChange={(e) => setDateOfBirth(e.target.value)}
                    onBlur={runDuplicateCheck}
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Biological Sex <span className="text-rose-600">*</span>
                  </label>
                  <select
                    value={gender}
                    onChange={(e) => setGender(e.target.value)}
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600"
                  >
                    <option value="Male">Male</option>
                    <option value="Female">Female</option>
                    <option value="Other">Other</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Blood Group
                  </label>
                  <select
                    value={bloodGroup}
                    onChange={(e) => setBloodGroup(e.target.value)}
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600"
                  >
                    <option value="">Unknown / Not Documented</option>
                    {["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"].map((bg) => (
                      <option key={bg} value={bg}>
                        {bg}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Preferred Language
                  </label>
                  <input
                    type="text"
                    value={preferredLanguage}
                    onChange={(e) => setPreferredLanguage(e.target.value)}
                    placeholder="English / Hindi / Kannada / Tamil"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Mobile Phone
                  </label>
                  <input
                    type="tel"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    onBlur={runDuplicateCheck}
                    placeholder="+91 98450 12345"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Email (Optional)
                  </label>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="patient@example.org"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600"
                  />
                </div>

                <div className="md:col-span-2">
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Residential Address
                  </label>
                  <input
                    type="text"
                    value={address}
                    onChange={(e) => setAddress(e.target.value)}
                    placeholder="Street, City, State, PIN"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Emergency Contact Name
                  </label>
                  <input
                    type="text"
                    value={emergencyName}
                    onChange={(e) => setEmergencyName(e.target.value)}
                    placeholder="e.g. Sunita Kumar"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Emergency Relationship
                  </label>
                  <input
                    type="text"
                    value={emergencyRelation}
                    onChange={(e) => setEmergencyRelation(e.target.value)}
                    placeholder="Spouse / Son / Daughter"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Emergency Contact Phone
                  </label>
                  <input
                    type="tel"
                    value={emergencyPhone}
                    onChange={(e) => setEmergencyPhone(e.target.value)}
                    placeholder="+91 98450 12346"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900 focus:outline-none focus:border-blue-600"
                  />
                </div>
              </div>
            </div>

            {/* 2. Administrative & Care Assignment */}
            <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
              <div className="flex items-center gap-2 border-b border-slate-100 pb-3 text-slate-900 font-bold text-sm">
                <Building2 className="w-4 h-4 text-teal-600" />
                2. Administrative Metadata & Physician Assignment
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Registration Source
                  </label>
                  <select
                    value={registrationSource}
                    onChange={(e) => setRegistrationSource(e.target.value)}
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900"
                  >
                    <option value="OPD Walk-In">OPD Walk-In</option>
                    <option value="IPD Direct Admission">IPD Direct Admission</option>
                    <option value="Emergency Triage">Emergency Triage</option>
                    <option value="Specialist Referral">Specialist Referral</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Assigned Treating Physician
                  </label>
                  <select
                    value={assignedPhysicianId || ""}
                    onChange={(e) =>
                      setAssignedPhysicianId(e.target.value ? Number(e.target.value) : undefined)
                    }
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900"
                  >
                    {clinicianAccounts.map((acc) => (
                      <option key={acc.id} value={acc.id}>
                        {acc.display_name} ({acc.specialty})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Clinical Department
                  </label>
                  <select
                    value={department}
                    onChange={(e) => setDepartment(e.target.value)}
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900"
                  >
                    <option value="cardiology">Cardiology</option>
                    <option value="internal_medicine">Internal Medicine</option>
                    <option value="emergency">Emergency Medicine</option>
                    <option value="icu">Cardiac ICU / CCU</option>
                  </select>
                </div>
              </div>
            </div>

            {/* 3. Optional Clinical Background */}
            <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <div className="flex items-center gap-2 text-slate-900 font-bold text-sm">
                  <HeartPulse className="w-4 h-4 text-rose-600" />
                  3. Optional Clinical Background (Leave Blank If Unknown)
                </div>
                <span className="text-[11px] text-slate-500">
                  Never auto-populates unverified conditions
                </span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Known Allergies (comma-separated)
                  </label>
                  <input
                    type="text"
                    value={allergiesText}
                    onChange={(e) => setAllergiesText(e.target.value)}
                    placeholder="e.g. Penicillin, Contrast Dye (or leave blank)"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Past Medical History
                  </label>
                  <input
                    type="text"
                    value={pastMedicalHistory}
                    onChange={(e) => setPastMedicalHistory(e.target.value)}
                    placeholder="Documented comorbidities if known"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Past Surgical / Cardiac Interventions
                  </label>
                  <input
                    type="text"
                    value={pastSurgicalHistory}
                    onChange={(e) => setPastSurgicalHistory(e.target.value)}
                    placeholder="e.g. PCI to LAD (2022), CABG"
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-2">
                  Documented Cardiovascular Risk Factors
                </label>
                <div className="flex flex-wrap gap-2">
                  {RISK_FACTOR_OPTIONS.map((rf) => {
                    const active = selectedRiskFactors.includes(rf);
                    return (
                      <button
                        key={rf}
                        type="button"
                        onClick={() => toggleRiskFactor(rf)}
                        className={`px-3 py-1 rounded-full text-xs font-medium border transition-colors ${
                          active
                            ? "bg-blue-600 text-white border-blue-600"
                            : "bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100"
                        }`}
                      >
                        {rf}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <label className="text-xs font-semibold text-slate-700">
                    Baseline Home Medications ({existingMedications.length})
                  </label>
                  <button
                    type="button"
                    onClick={addMedRow}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-blue-600 hover:text-blue-800"
                  >
                    <Plus className="w-3.5 h-3.5" /> Add Medication
                  </button>
                </div>
                {existingMedications.map((med, idx) => (
                  <div key={idx} className="grid grid-cols-12 gap-2 items-center">
                    <input
                      type="text"
                      placeholder="Drug name (e.g. Aspirin)"
                      value={med.drug_name}
                      onChange={(e) => {
                        const copy = [...existingMedications];
                        copy[idx].drug_name = e.target.value;
                        setExistingMedications(copy);
                      }}
                      className="col-span-5 border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs"
                    />
                    <input
                      type="text"
                      placeholder="Dose (e.g. 75 mg)"
                      value={med.dose}
                      onChange={(e) => {
                        const copy = [...existingMedications];
                        copy[idx].dose = e.target.value;
                        setExistingMedications(copy);
                      }}
                      className="col-span-3 border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs"
                    />
                    <input
                      type="text"
                      placeholder="Freq (OD/BD)"
                      value={med.frequency}
                      onChange={(e) => {
                        const copy = [...existingMedications];
                        copy[idx].frequency = e.target.value;
                        setExistingMedications(copy);
                      }}
                      className="col-span-2 border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs"
                    />
                    <button
                      type="button"
                      onClick={() => removeMedRow(idx)}
                      className="col-span-2 inline-flex items-center justify-center text-rose-600 hover:text-rose-800"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </>
        )}

        {/* 4. Encounter Details (OPD vs IPD) */}
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
            <div className="flex items-center gap-2 text-slate-900 font-bold text-sm">
              <Stethoscope className="w-4 h-4 text-indigo-600" />
              {existingPatient ? "Encounter Intake Details" : "4. Initial Clinical Encounter"} (
              {encounterMode === "IPD" ? "Inpatient Admission" : "Outpatient Consultation"})
            </div>
            {!existingPatient && (
              <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-600">
                <input
                  type="checkbox"
                  checked={createInitialEncounter}
                  onChange={(e) => setCreateInitialEncounter(e.target.checked)}
                />
                Create encounter now
              </label>
            )}
          </div>

          {(createInitialEncounter || existingPatient) && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="md:col-span-2">
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Reason for {encounterMode === "IPD" ? "Admission" : "Visit"} <span className="text-rose-600">*</span>
                </label>
                <input
                  type="text"
                  required
                  value={reasonForVisit}
                  onChange={(e) => setReasonForVisit(e.target.value)}
                  placeholder={
                    encounterMode === "IPD"
                      ? "e.g. Acute Decompensated Heart Failure / NSTEMI evaluation"
                      : "e.g. Exertional chest heaviness & blood pressure review"
                  }
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900"
                />
              </div>

              {encounterMode === "OPD" ? (
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    OPD Visit Type
                  </label>
                  <select
                    value={visitType}
                    onChange={(e) => setVisitType(e.target.value)}
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900"
                  >
                    <option value="First Consultation">First Consultation</option>
                    <option value="Follow-up">Follow-up</option>
                    <option value="Post-Discharge Follow-up">Post-Discharge Follow-up</option>
                    <option value="Emergency OPD">Emergency OPD</option>
                    <option value="Referral Consultation">Referral Consultation</option>
                  </select>
                </div>
              ) : (
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    IPD Admission Type
                  </label>
                  <select
                    value={admissionType}
                    onChange={(e) => setAdmissionType(e.target.value)}
                    className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900"
                  >
                    <option value="Emergency">Emergency Admission</option>
                    <option value="Elective">Elective Procedure / Cath Lab</option>
                    <option value="Transfer">Inter-Department / Hospital Transfer</option>
                  </select>
                </div>
              )}

              <div className="md:col-span-3">
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Chief Complaint & Presenting Symptoms <span className="text-rose-600">*</span>
                </label>
                <textarea
                  rows={3}
                  required
                  value={chiefComplaint}
                  onChange={(e) => setChiefComplaint(e.target.value)}
                  placeholder="Document patient's exact presenting complaints, duration, and severity..."
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900"
                />
              </div>

              {encounterMode === "OPD" ? (
                <>
                  <div className="md:col-span-2">
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Referral Source (Optional)
                    </label>
                    <input
                      type="text"
                      value={referralSource}
                      onChange={(e) => setReferralSource(e.target.value)}
                      placeholder="Self / Referring Physician / Clinic"
                      className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Next Follow-Up Date (Optional)
                    </label>
                    <input
                      type="date"
                      value={followUpDate}
                      onChange={(e) => setFollowUpDate(e.target.value)}
                      className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900"
                    />
                  </div>
                </>
              ) : (
                <>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Ward / Unit <span className="text-rose-600">*</span>
                    </label>
                    <input
                      type="text"
                      required
                      value={ward}
                      onChange={(e) => setWard(e.target.value)}
                      placeholder="CCU / Cardiology Ward A"
                      className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Room
                    </label>
                    <input
                      type="text"
                      value={room}
                      onChange={(e) => setRoom(e.target.value)}
                      placeholder="CCU-A"
                      className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Bed Number <span className="text-rose-600">*</span>
                    </label>
                    <input
                      type="text"
                      required
                      value={bed}
                      onChange={(e) => setBed(e.target.value)}
                      placeholder="CCU-04"
                      className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900"
                    />
                  </div>
                  <div className="md:col-span-3">
                    <label className="block text-xs font-semibold text-slate-700 mb-1">
                      Initial Admission Assessment (Optional)
                    </label>
                    <textarea
                      rows={2}
                      value={initialAssessment}
                      onChange={(e) => setInitialAssessment(e.target.value)}
                      placeholder="Hemodynamic stability, telemetry requirement, initial care plan..."
                      className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm text-slate-900"
                    />
                  </div>
                </>
              )}
            </div>
          )}
        </div>

        {/* Submit Actions */}
        <div className="flex items-center justify-end gap-3">
          <button
            type="button"
            onClick={() => navigate("/dashboard")}
            className="px-4 py-2.5 rounded-xl border border-slate-300 bg-white text-slate-700 text-xs font-bold hover:bg-slate-50"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-blue-600 text-white text-xs font-bold hover:bg-blue-700 disabled:opacity-50 shadow-sm"
          >
            <UserPlus className="w-4 h-4" />
            {submitting
              ? "Saving Clinical Record..."
              : existingPatient
              ? `Create ${encounterMode} Encounter & Open Patient 360°`
              : `Register Patient & Open Patient 360°`}
          </button>
        </div>
      </form>
    </div>
  );
};
