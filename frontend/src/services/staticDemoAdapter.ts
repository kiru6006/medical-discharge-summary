/**
 * Clearly Labeled Static Synthetic Demo Mode Adapter (Sections 33 & 38).
 * Used ONLY when deployed on static hosting (e.g., GitHub Pages `*.github.io`) where
 * no FastAPI backend is reachable (preventing `POST .../api/v1/patients/register 405 Method Not Allowed`).
 * Strictly uses synthetic fixtures stored in browser localStorage; never claims clinical security.
 */

import {
  StaticStoreLike,
  extractDemoFactsFromText,
  handleExtraStaticDemoRequest,
  readUploadedFileText,
} from "./staticDemoExtraHandlers";

const STORAGE_KEY = "cardio_static_synthetic_demo_v3_2";

type StaticStore = StaticStoreLike;

const DEMO_NAMES = [
  ["Arjun Nair", 58, "Male", "O+"], ["Kavita Deshmukh", 64, "Female", "B+"],
  ["Vikram Malhotra", 51, "Male", "A+"], ["Meenakshi Iyer", 69, "Female", "AB+"],
  ["Sanjay Kulkarni", 62, "Male", "B+"], ["Lakshmi Subramanian", 55, "Female", "O+"],
  ["Deepak Choudhary", 47, "Male", "A-"], ["Anjali Banerjee", 71, "Female", "B-"],
  ["Prakash Reddy", 66, "Male", "O+"], ["Nandini Joshi", 53, "Female", "A+"],
  ["Harish Menon", 60, "Male", "B+"], ["Shalini Gupta", 59, "Female", "O-"],
  ["Raghavendra Rao", 73, "Male", "A+"], ["Pooja Verma", 44, "Female", "B+"],
  ["Suresh Pillai", 67, "Male", "O+"], ["Geeta Chatterjee", 63, "Female", "AB-"],
  ["Manoj Tiwari", 56, "Male", "A+"], ["Rekha Shetty", 68, "Female", "O+"],
  ["Naveen Agarwal", 52, "Male", "B+"], ["Usha Krishnan", 70, "Female", "A+"],
  ["Kishore Bhat", 61, "Male", "O+"], ["Radhika Sen", 49, "Female", "B+"],
  ["Gopalakrishnan V", 74, "Male", "A+"], ["Savita Patil", 57, "Female", "O+"],
  ["Ashok Saxena", 65, "Male", "B+"], ["Bhavana Hegde", 54, "Female", "A+"],
  ["Dinesh Solanki", 50, "Male", "O+"], ["Padma Venkatesh", 72, "Female", "B+"],
  ["Farhan Siddiqui", 48, "Male", "A+"], ["Incomplete Demo Subject", 59, "Female", "O+"],
] as const;

const SCENARIOS = [
  "Chest pain evaluation",
  "Documented coronary artery disease",
  "Hypertension follow-up",
  "Heart failure follow-up",
  "Arrhythmia assessment",
  "Post-angioplasty review",
  "Post-CABG follow-up",
  "Dyslipidemia follow-up",
  "Diabetes-related cardiac review",
  "Cardiology consult in CKD",
];

const CATEGORIES_360 = [
  { id: "overview", order: 1, group: "Summary & Identity", label: "Overview", master_codes: [] },
  { id: "demographics", order: 2, group: "Summary & Identity", label: "Demographics", master_codes: ["A"] },
  { id: "encounter_history", order: 3, group: "Summary & Identity", label: "Encounter History", master_codes: [] },
  { id: "emergency_presentation", order: 4, group: "Presentation & History", label: "Emergency Presentation", master_codes: ["B"] },
  { id: "presenting_history", order: 5, group: "Presentation & History", label: "Presenting History", master_codes: ["C"] },
  { id: "past_medical_history", order: 6, group: "Presentation & History", label: "Past Medical History", master_codes: ["D"] },
  { id: "surgical_history", order: 7, group: "Presentation & History", label: "Surgical History", master_codes: ["D"] },
  { id: "risk_factors", order: 8, group: "Presentation & History", label: "Risk Factors", master_codes: ["E"] },
  { id: "allergies", order: 9, group: "Presentation & History", label: "Allergies", master_codes: ["F"] },
  { id: "vitals", order: 10, group: "Observations & Labs", label: "Vitals", master_codes: ["G"] },
  { id: "laboratory_investigations", order: 11, group: "Observations & Labs", label: "Laboratory Investigations", master_codes: ["H"] },
  { id: "ecg", order: 12, group: "Cardiac & Imaging", label: "ECG", master_codes: ["I"] },
  { id: "echocardiography", order: 13, group: "Cardiac & Imaging", label: "Echocardiography", master_codes: ["I"] },
  { id: "other_cardiac_investigations", order: 14, group: "Cardiac & Imaging", label: "Other Cardiac Investigations", master_codes: ["I"] },
  { id: "radiology", order: 15, group: "Cardiac & Imaging", label: "Radiology", master_codes: ["J"] },
  { id: "diagnosis_assessment", order: 16, group: "Assessment & Therapy", label: "Diagnosis & Assessment", master_codes: ["K"] },
  { id: "medications", order: 17, group: "Assessment & Therapy", label: "Medications", master_codes: ["L"] },
  { id: "procedures", order: 18, group: "Assessment & Therapy", label: "Procedures", master_codes: ["M"] },
  { id: "clinical_course", order: 19, group: "Assessment & Therapy", label: "Clinical Course & Management", master_codes: ["R"] },
  { id: "nursing_assessment", order: 20, group: "Multidisciplinary Care", label: "Nursing Assessment", master_codes: ["N"] },
  { id: "nutrition_dietitian", order: 21, group: "Multidisciplinary Care", label: "Nutrition & Dietitian", master_codes: ["O"] },
  { id: "specialist_consultations", order: 22, group: "Multidisciplinary Care", label: "Specialist Consultations", master_codes: ["P"] },
  { id: "physiotherapy_rehab", order: 23, group: "Multidisciplinary Care", label: "Physiotherapy & Rehab", master_codes: ["Q"] },
  { id: "daily_clinical_assessment", order: 24, group: "Multidisciplinary Care", label: "Daily Clinical Assessment", master_codes: ["S"] },
  { id: "treatment_advice", order: 25, group: "Plans & Discharge", label: "Treatment & Advice", master_codes: ["U"] },
  { id: "compliance_adherence", order: 26, group: "Plans & Discharge", label: "Compliance & Adherence", master_codes: ["T"] },
  { id: "discharge_followup", order: 27, group: "Plans & Discharge", label: "Discharge & Follow-up", master_codes: ["V"] },
  { id: "clinical_documents", order: 28, group: "Records & Verification", label: "Clinical Documents", master_codes: [] },
  { id: "longitudinal_timeline", order: 29, group: "Records & Verification", label: "Longitudinal Timeline", master_codes: [] },
  { id: "ai_verification", order: 30, group: "Records & Verification", label: "AI Verification", master_codes: [] },
  { id: "physician_review", order: 31, group: "Records & Verification", label: "Physician Review", master_codes: ["W"] },
];

function buildInitialStore(): StaticStore {
  const nowIso = new Date().toISOString();
  const todayStr = nowIso.slice(0, 10);
  const clinicians = [
    { id: 1, professional_uid: "PROF-CARD-A", username: "dr.sharma", display_name: "Dr. K. S. Sharma", organization_id: 1, organization_name: "Apollo Heart Institute (Static Synthetic Demo)", department_name: "Cardiology", professional_role: "cardiologist", specialty: "cardiology", access_all_org_patients: false, is_researcher: false, is_admin: false, review_responsibilities: ["I", "K", "L", "M", "V"] },
    { id: 2, professional_uid: "PROF-CARD-B", username: "dr.menon", display_name: "Dr. Anita Menon", organization_id: 1, organization_name: "Apollo Heart Institute (Static Synthetic Demo)", department_name: "Cardiology", professional_role: "cardiologist", specialty: "cardiology", access_all_org_patients: false, is_researcher: false, is_admin: false, review_responsibilities: ["I", "K", "M"] },
    { id: 3, professional_uid: "PROF-DUTY", username: "dr.verma", display_name: "Dr. Rohit Verma", organization_id: 1, organization_name: "Apollo Heart Institute (Static Synthetic Demo)", department_name: "Cardiology", professional_role: "duty_doctor", specialty: "internal_medicine", access_all_org_patients: false, is_researcher: false, is_admin: false, review_responsibilities: ["B", "G", "S"] },
    { id: 4, professional_uid: "PROF-NURSE", username: "rn.priya", display_name: "RN Priya Nair", organization_id: 1, organization_name: "Apollo Heart Institute (Static Synthetic Demo)", department_name: "Cardiac Nursing", professional_role: "registered_nurse", specialty: "nursing", access_all_org_patients: false, is_researcher: false, is_admin: false, review_responsibilities: ["G", "N"] },
    { id: 5, professional_uid: "PROF-DIET", username: "dt.ananya", display_name: "Dt. Ananya Rao", organization_id: 1, organization_name: "Apollo Heart Institute (Static Synthetic Demo)", department_name: "Clinical Nutrition", professional_role: "dietitian", specialty: "nutrition", access_all_org_patients: false, is_researcher: false, is_admin: false, review_responsibilities: ["O"] },
    { id: 6, professional_uid: "PROF-RES", username: "res.kiran", display_name: "Dr. Kiran Research", organization_id: 1, organization_name: "Apollo Heart Institute (Static Synthetic Demo)", department_name: "Clinical AI Research", professional_role: "other_authorized", specialty: "cardiology", access_all_org_patients: true, is_researcher: true, is_admin: false, review_responsibilities: [] },
    { id: 7, professional_uid: "PROF-ADMIN", username: "admin.his", display_name: "HIS System Admin", organization_id: 1, organization_name: "Apollo Heart Institute (Static Synthetic Demo)", department_name: "Cardiology", professional_role: "other_authorized", specialty: "cardiology", access_all_org_patients: true, is_researcher: false, is_admin: true, review_responsibilities: [] },
  ];

  const patients: Array<Record<string, any>> = [];
  const encounters: Array<Record<string, any>> = [];
  const facts: Array<Record<string, any>> = [];
  let encSeq = 100;
  let factSeq = 1000;

  DEMO_NAMES.forEach(([name, age, gender, bg], idx) => {
    const i = idx + 1;
    const mrn = `MRN-SYN-${3000 + i}`;
    const primaryId = i <= 18 ? 1 : 2;
    const shared = i === 1 || i === 5 || i === 19;
    const scen = SCENARIOS[idx % SCENARIOS.length];
    const isIncomplete = i === 30;

    patients.push({
      id: i,
      mrn,
      name,
      age,
      gender,
      blood_group: bg,
      phone: `+91 90000 ${10000 + i}`,
      data_source: "SYNTHETIC",
      primary_physician_id: primaryId,
      assigned_clinician_ids: shared ? [1, 2, 3, 4] : [primaryId, 3],
      known_allergies: i % 7 === 0 ? ["Penicillin (Rash)"] : [],
      past_medical_history_summary: isIncomplete ? null : `Synthetic demo scenario: ${scen}`,
      created_at: nowIso,
      updated_at: nowIso,
    });

    const isIpd = i <= 12;
    const currEncId = ++encSeq;
    const histEncId = ++encSeq;

    encounters.push({
      id: histEncId,
      patient_id: i,
      admission_date: "2026-05-12",
      discharge_date: "2026-05-16",
      status: "discharged",
      clinical_status_code: "DISCHARGED",
      encounter_type: "inpatient",
      encounter_mode: "IPD",
      primary_diagnosis: isIncomplete ? null : scen,
      reason_for_visit: scen,
      chief_complaint: scen,
      admitting_doctor: primaryId === 1 ? "Dr. K. S. Sharma" : "Dr. Anita Menon",
      department: "Cardiology",
      data_source: "SYNTHETIC",
      inpatient_details: { admission_uid: `ADM-H-${i}`, admission_type: "PLANNED", ward: "Ward A", bed: `B-${i}`, admission_status: "DISCHARGED" },
      outpatient_details: null,
      created_at: nowIso,
      updated_at: nowIso,
    });

    encounters.push({
      id: currEncId,
      patient_id: i,
      admission_date: todayStr,
      discharge_date: null,
      status: "active",
      clinical_status_code: isIpd ? "ADMITTED" : "IN_CONSULTATION",
      encounter_type: isIpd ? "inpatient" : "outpatient_consultation",
      encounter_mode: isIpd ? "IPD" : "OPD",
      primary_diagnosis: isIncomplete ? null : scen,
      reason_for_visit: scen,
      chief_complaint: scen,
      admitting_doctor: primaryId === 1 ? "Dr. K. S. Sharma" : "Dr. Anita Menon",
      department: "Cardiology",
      data_source: "SYNTHETIC",
      inpatient_details: isIpd ? { admission_uid: `ADM-C-${i}`, admission_type: "EMERGENCY", ward: "CCU-1", bed: `Bed-${i}`, admission_status: "ADMITTED" } : null,
      outpatient_details: !isIpd ? { consultation_uid: `OPD-C-${i}`, visit_type: "FOLLOW_UP", visit_status: "IN_CONSULTATION", follow_up_date: "2026-12-15" } : null,
      created_at: nowIso,
      updated_at: nowIso,
    });

    if (!isIncomplete) {
      facts.push(
        { id: ++factSeq, fact_uid: `F-${factSeq}`, patient_id: i, encounter_id: histEncId, document_id: 1, master_category: "I", fact_type: "cardiac_investigation", fact_label: "LVEF", original_text: "Prior Echo LVEF 50%", original_value: "50", original_unit: "%", normalized_term: "LVEF", extraction_status: "EXTRACTED", clinical_event_status: "HISTORICAL", negation_status: "AFFIRMED", uncertainty_status: "CERTAIN", verification_status: "SUPPORTED", human_review_status: "ACCEPTED", clinical_event_date: "2026-05-12T09:00:00", extraction_confidence: 0.95, extraction_version: "static-demo", parser_version: "static", is_duplicate_mention: false, is_conflicting: false, created_at: nowIso },
        { id: ++factSeq, fact_uid: `F-${factSeq}`, patient_id: i, encounter_id: currEncId, document_id: 1, master_category: "I", fact_type: "cardiac_investigation", fact_label: "LVEF", original_text: `2D Echo LVEF ${42 + (i % 10)}%`, original_value: String(42 + (i % 10)), original_unit: "%", normalized_term: "LVEF", extraction_status: "EXTRACTED", clinical_event_status: "CONFIRMED", negation_status: "AFFIRMED", uncertainty_status: "CERTAIN", verification_status: "SUPPORTED", human_review_status: i <= 6 ? "PENDING_REVIEW" : "ACCEPTED", clinical_event_date: `${todayStr}T10:00:00`, extraction_confidence: 0.95, extraction_version: "static-demo", parser_version: "static", is_duplicate_mention: false, is_conflicting: i === 1, created_at: nowIso },
        { id: ++factSeq, fact_uid: `F-${factSeq}`, patient_id: i, encounter_id: currEncId, document_id: 1, master_category: "G", fact_type: "vital", fact_label: "Blood Pressure", original_text: "BP 132/82 mmHg", original_value: "132/82", original_unit: "mmHg", normalized_term: "Blood Pressure", extraction_status: "EXTRACTED", clinical_event_status: "CONFIRMED", negation_status: "AFFIRMED", uncertainty_status: "CERTAIN", verification_status: "SUPPORTED", human_review_status: "ACCEPTED", clinical_event_date: `${todayStr}T10:00:00`, extraction_confidence: 0.95, extraction_version: "static-demo", parser_version: "static", is_duplicate_mention: false, is_conflicting: false, created_at: nowIso },
        { id: ++factSeq, fact_uid: `F-${factSeq}`, patient_id: i, encounter_id: currEncId, document_id: 1, master_category: "H", fact_type: "lab_result", fact_label: "Troponin I", original_text: "Troponin I 0.14 ng/mL", original_value: "0.14", original_unit: "ng/mL", normalized_term: "Troponin I", extraction_status: "EXTRACTED", clinical_event_status: "CONFIRMED", negation_status: "AFFIRMED", uncertainty_status: "CERTAIN", verification_status: "SUPPORTED", human_review_status: "PENDING_REVIEW", clinical_event_date: `${todayStr}T10:00:00`, extraction_confidence: 0.95, extraction_version: "static-demo", parser_version: "static", is_duplicate_mention: false, is_conflicting: false, created_at: nowIso }
      );
    }
  });

  return {
    activeUsername: "dr.sharma",
    clinicians,
    patients,
    encounters,
    facts,
    notes: [],
    imports: [],
    documents: [],
    reviews: [],
    summaries: [],
    clinicalSummaries: [],
    examinations: {},
    assignments: [],
    auditLogs: [],
    experiments: [],
  };
}

function loadStore(): StaticStore {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as Partial<StaticStore>;
      return {
        ...buildInitialStore(),
        ...parsed,
        documents: parsed.documents || [],
        reviews: parsed.reviews || [],
        summaries: parsed.summaries || [],
        clinicalSummaries: parsed.clinicalSummaries || [],
        examinations: parsed.examinations || {},
        assignments: parsed.assignments || [],
        auditLogs: parsed.auditLogs || [],
        experiments: parsed.experiments || [],
      };
    }
  } catch {
    // ignore storage errors
  }
  const initial = buildInitialStore();
  saveStore(initial);
  return initial;
}

function saveStore(store: StaticStore) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(store));
  } catch {
    // ignore quota errors
  }
}

export function isStaticHostingDemo(): boolean {
  if (typeof window === "undefined") return false;
  if (import.meta.env.VITE_API_BASE_URL) return false;
  return (
    window.location.hostname.endsWith(".github.io") ||
    localStorage.getItem("cardio_force_static_demo") === "true"
  );
}

export async function handleStaticDemoRequest<T>(url: string, options?: RequestInit): Promise<T> {
  const store = loadStore();
  const method = (options?.method || "GET").toUpperCase();
  const [pathOnly, queryStr] = url.split("?");
  const params = new URLSearchParams(queryStr || "");
  const body = options?.body && typeof options.body === "string" ? JSON.parse(options.body) : {};

  const currentClinician =
    store.clinicians.find((c) => c.username === store.activeUsername) || store.clinicians[0];

  const allowedPatients = store.patients.filter(
    (p) =>
      currentClinician.access_all_org_patients ||
      p.primary_physician_id === currentClinician.id ||
      (p.assigned_clinician_ids || []).includes(currentClinician.id)
  );

  if (pathOnly === "/health") {
    return { status: "ok", mode: "static_synthetic_demo" } as T;
  }

  if (pathOnly === "/auth/demo-accounts") {
    return store.clinicians.map((c) => ({
      id: c.id,
      username: c.username,
      display_name: c.display_name,
      professional_role: c.professional_role,
      specialty: c.specialty,
      department: c.department_name,
      is_researcher: c.is_researcher,
      is_admin: c.is_admin,
    })) as T;
  }

  if (pathOnly === "/auth/login" && method === "POST") {
    const found = store.clinicians.find((c) => c.username === body.username) || store.clinicians[0];
    store.activeUsername = found.username;
    saveStore(store);
    return {
      access_token: `static_demo_tok_${found.username}`,
      token_type: "bearer",
      clinician: { ...found, assigned_patients_count: allowedPatients.length, assigned_encounters_count: allowedPatients.length * 2 },
    } as T;
  }

  if (pathOnly === "/physicians/me") {
    return {
      ...currentClinician,
      assigned_patients_count: allowedPatients.length,
      assigned_encounters_count: allowedPatients.length * 2,
    } as T;
  }

  if (pathOnly === "/physicians/me/dashboard") {
    const allowedIds = new Set(allowedPatients.map((p) => p.id));
    const myEncs = store.encounters.filter((e) => allowedIds.has(e.patient_id));
    return {
      clinician: { ...currentClinician, assigned_patients_count: allowedPatients.length, assigned_encounters_count: myEncs.length },
      my_assigned_patients_count: allowedPatients.length,
      active_ipd_admissions_count: myEncs.filter((e) => e.encounter_mode === "IPD" && e.status === "active").length,
      todays_opd_consultations_count: myEncs.filter((e) => e.encounter_mode === "OPD" && e.status === "active").length,
      scheduled_followups_count: myEncs.filter((e) => e.outpatient_details?.follow_up_date).length,
      pending_reviews_count: store.facts.filter((f) => allowedIds.has(f.patient_id) && f.human_review_status === "PENDING_REVIEW").length,
      unresolved_discrepancies_count: store.facts.filter((f) => allowedIds.has(f.patient_id) && f.is_conflicting).length,
      recent_documents: [],
      recent_activity: [],
    } as T;
  }

  if (pathOnly === "/physicians/me/patients" || (pathOnly === "/patients" && method === "GET")) {
    const q = (params.get("search") || "").toLowerCase();
    const scope = params.get("scope") || "all";
    let list = allowedPatients.map((p: any) => {
      const pEncs = store.encounters.filter((e) => e.patient_id === p.id).sort((a, b) => b.id - a.id);
      const latest = pEncs[0];
      return {
        ...p,
        latest_encounter_id: latest?.id,
        encounter_type: latest?.encounter_mode || "OPD",
        clinical_reason: latest?.reason_for_visit,
        assigned_physician: latest?.admitting_doctor,
        department: latest?.department || "Cardiology",
        last_updated: p.updated_at,
        encounter_status: latest?.clinical_status_code || "ACTIVE",
        review_status: "PENDING_REVIEW",
        document_count: 1,
        ward_bed: latest?.inpatient_details ? `${latest.inpatient_details.ward} / ${latest.inpatient_details.bed}` : null,
        follow_up_date: latest?.outpatient_details?.follow_up_date || null,
      };
    });
    if (q) {
      list = list.filter((x) => x.name.toLowerCase().includes(q) || x.mrn.toLowerCase().includes(q) || (x.clinical_reason || "").toLowerCase().includes(q));
    }
    if (scope === "active_ipd") list = list.filter((x) => x.encounter_type === "IPD" && x.encounter_status !== "DISCHARGED");
    if (scope === "opd") list = list.filter((x) => x.encounter_type === "OPD");
    if (scope === "discharged") list = list.filter((x) => x.encounter_status === "DISCHARGED");
    const page = Number(params.get("page") || 1);
    const pageSize = Number(params.get("page_size") || 20);
    const paged = list.slice((page - 1) * pageSize, page * pageSize);
    return { items: paged, total: list.length, page, page_size: pageSize, has_next: page * pageSize < list.length } as T;
  }

  if (pathOnly === "/workspace/patients/check-duplicates") {
    const nameQ = (params.get("name") || "").trim().toLowerCase();
    const phoneQ = (params.get("phone") || "").replace(/\D/g, "");
    const hits = store.patients
      .filter((p) => (nameQ.length >= 3 && p.name.toLowerCase() === nameQ) || (phoneQ.length >= 7 && (p.phone || "").replace(/\D/g, "").endsWith(phoneQ.slice(-7))))
      .map((p) => ({ id: p.id, mrn: p.mrn, name: p.name, age: p.age, gender: p.gender, phone: p.phone, match_reason: "Synthetic Demo Registry Match" }));
    return hits as T;
  }

  // Fixes POST https://kiru6006.github.io/api/v1/patients/register 405 Method Not Allowed!
  if ((pathOnly === "/patients/register" || pathOnly === "/workspace/patients/register") && method === "POST") {
    const nowIso = new Date().toISOString();
    let pat = body.existing_patient_mrn
      ? store.patients.find((p) => p.mrn === body.existing_patient_mrn)
      : null;

    if (!pat) {
      const nextId = store.patients.length + 1;
      const mrn = body.mrn || `MRN-${new Date().getFullYear()}-${String(4000 + nextId)}`;
      pat = {
        id: nextId,
        mrn,
        name: body.name,
        age: Number(body.age || 50),
        gender: body.gender || "Male",
        blood_group: body.blood_group || null,
        phone: body.phone || null,
        email: body.email || null,
        address: body.address || null,
        known_allergies: body.known_allergies || [],
        past_medical_history_summary: body.past_medical_history || null,
        data_source: "SYNTHETIC",
        primary_physician_id: currentClinician.id,
        assigned_clinician_ids: [currentClinician.id],
        created_at: nowIso,
        updated_at: nowIso,
      };
      store.patients.unshift(pat);
    }

    const isIpd = (body.encounter_mode || "").toUpperCase() === "IPD" || body.encounter_type === "inpatient";
    const newEnc = {
      id: Date.now() % 1000000,
      patient_id: pat.id,
      admission_date: nowIso.slice(0, 10),
      discharge_date: null,
      status: "active",
      clinical_status_code: isIpd ? "ADMITTED" : "REGISTERED",
      encounter_type: isIpd ? "inpatient" : "outpatient_consultation",
      encounter_mode: isIpd ? "IPD" : "OPD",
      primary_diagnosis: null,
      reason_for_visit: body.reason_for_visit || body.chief_complaint || "Evaluation",
      chief_complaint: body.chief_complaint || body.reason_for_visit || "Evaluation",
      admitting_doctor: currentClinician.display_name,
      department: body.department || "Cardiology",
      data_source: "SYNTHETIC",
      inpatient_details: isIpd ? { admission_uid: `ADM-${Date.now()}`, admission_type: body.admission_type || "EMERGENCY", ward: body.ward || "CCU-1", bed: body.bed || "Bed-01", admission_status: "ADMITTED" } : null,
      outpatient_details: !isIpd ? { consultation_uid: `OPD-${Date.now()}`, visit_type: body.visit_type || "FIRST", visit_status: "REGISTERED", follow_up_date: body.follow_up_date || null } : null,
      created_at: nowIso,
      updated_at: nowIso,
    };
    store.encounters.unshift(newEnc);
    saveStore(store);
    return { patient: pat, encounter: newEnc } as T;
  }

  // Patient 360 Overview & Legacy Patient endpoints
  const ovMatch = pathOnly.match(/^\/workspace\/patients\/([^/]+)\/overview$/);
  if (ovMatch) {
    const ref = decodeURIComponent(ovMatch[1]);
    const pat = store.patients.find((p) => p.mrn === ref || String(p.id) === ref);
    if (!pat) throw new Error(`Patient ${ref} not found`);
    const pEncs = store.encounters.filter((e) => e.patient_id === pat.id).sort((a, b) => b.id - a.id);
    const reqEncId = params.get("encounter_id") ? Number(params.get("encounter_id")) : null;
    const curr = pEncs.find((e) => e.id === reqEncId) || pEncs[0] || null;
    const pFacts = store.facts.filter((f) => f.patient_id === pat.id);
    return {
      patient: pat,
      current_encounter: curr,
      encounters: pEncs,
      latest_measurements: pFacts.slice(0, 5).map((f) => ({
        metric: f.fact_label,
        value: f.original_value,
        unit: f.original_unit,
        date: (f.clinical_event_date || "").slice(0, 10),
        encounter_id: f.encounter_id,
        is_current_encounter: curr ? f.encounter_id === curr.id : false,
        document_id: 1,
        review_status: f.human_review_status,
      })),
      populated_master_categories: Array.from(new Set(pFacts.map((f) => f.master_category))),
      pending_reviews_count: pFacts.filter((f) => f.human_review_status === "PENDING_REVIEW").length,
      clinical_notes_count: store.notes.filter((n) => n.patient_id === pat.id).length,
      care_team: [{ id: 1, assignment_uid: "CTA-1", encounter_id: curr?.id || 1, patient_id: pat.id, professional_id: currentClinician.id, clinician_name: currentClinician.display_name, professional_role: currentClinician.professional_role, specialty: currentClinician.specialty, role_in_encounter: "primary_treating", access_scope: "FULL_CLINICAL", assigned_at: pat.created_at, status: "ACTIVE" }],
    } as T;
  }

  const catMatch = pathOnly.match(/^\/workspace\/patients\/([^/]+)\/categories$/);
  if (catMatch) {
    const ref = decodeURIComponent(catMatch[1]);
    const pat = store.patients.find((p) => p.mrn === ref || String(p.id) === ref);
    const pEncs = pat ? store.encounters.filter((e) => e.patient_id === pat.id).sort((a, b) => b.id - a.id) : [];
    const reqEncId = params.get("encounter_id") ? Number(params.get("encounter_id")) : pEncs[0]?.id;
    const eFacts = store.facts.filter((f) => f.encounter_id === reqEncId);
    return CATEGORIES_360.map((c) => {
      const matched = eFacts.filter((f) => (c.master_codes as string[]).includes(f.master_category));
      const hasData = matched.length > 0;
      return {
        ...c,
        has_data: hasData,
        document_count: hasData ? 1 : 0,
        fact_count: matched.length,
        pending_review_count: matched.filter((m) => m.human_review_status === "PENDING_REVIEW").length,
        conflicting_count: matched.filter((m) => m.is_conflicting).length,
        summary_text: hasData
          ? matched.map((m) => `• ${m.fact_label}: ${m.original_value} ${m.original_unit || ""}`).join("\n")
          : "No information documented for the selected encounter.",
        detailed_records: matched.map((m) => ({
          id: m.id,
          label: m.fact_label,
          original_text: m.original_text,
          value: m.original_value,
          unit: m.original_unit,
          date: (m.clinical_event_date || "").slice(0, 10),
          clinical_status: m.clinical_event_status,
          verification_status: m.verification_status,
          review_status: m.human_review_status,
        })),
      };
    }) as T;
  }

  const longMatch = pathOnly.match(/^\/workspace\/patients\/([^/]+)\/longitudinal$/);
  if (longMatch) {
    const ref = decodeURIComponent(longMatch[1]);
    const pat = store.patients.find((p) => p.mrn === ref || String(p.id) === ref);
    const pEncs = pat ? store.encounters.filter((e) => e.patient_id === pat.id) : [];
    const pFacts = pat ? store.facts.filter((f) => f.patient_id === pat.id) : [];
    const lvefPts = pFacts
      .filter((f) => f.fact_label === "LVEF")
      .map((f) => ({ date: (f.clinical_event_date || "").slice(0, 10), value: Number(f.original_value), unit: "%", encounter_id: f.encounter_id }));
    return {
      patient_mrn: pat?.mrn || ref,
      mode: params.get("mode") || "complete",
      events: pEncs.map((e) => ({ date: e.admission_date, type: "encounter", encounter_id: e.id, title: `${e.encounter_mode} (${e.clinical_status_code})`, detail: e.reason_for_visit })),
      trends: lvefPts.length > 0 ? { LVEF: { metric: "LVEF", unit: "%", comparable: true, points: lvefPts } } : {},
    } as T;
  }

  const searchMatch = pathOnly.match(/^\/workspace\/patients\/([^/]+)\/search$/);
  if (searchMatch) {
    const ref = decodeURIComponent(searchMatch[1]);
    const q = (params.get("q") || "").toLowerCase();
    const pat = store.patients.find((p) => p.mrn === ref || String(p.id) === ref);
    const hits = (pat ? store.facts.filter((f) => f.patient_id === pat.id) : [])
      .filter((f) => f.fact_label.toLowerCase().includes(q) || f.original_text.toLowerCase().includes(q))
      .map((f) => ({ kind: "STRUCTURED_FACT", is_ai_summary: false, category: f.master_category, snippet: f.original_text, date: (f.clinical_event_date || "").slice(0, 10), encounter_id: f.encounter_id, document_id: 1, review_status: f.human_review_status }));
    return hits as T;
  }

  const patEncMatch = pathOnly.match(/^\/patients\/([^/]+)\/encounters$/);
  if (patEncMatch) {
    const mrn = decodeURIComponent(patEncMatch[1]);
    const pat = store.patients.find((p) => p.mrn === mrn);
    const pEncs = pat ? store.encounters.filter((e) => e.patient_id === pat.id).sort((a, b) => b.id - a.id) : [];
    return { items: pEncs, total: pEncs.length, page: 1, page_size: 20, has_next: false } as T;
  }

  const patGetMatch = pathOnly.match(/^\/patients\/([^/]+)$/);
  if (patGetMatch && method === "GET") {
    const mrn = decodeURIComponent(patGetMatch[1]);
    const pat = store.patients.find((p) => p.mrn === mrn);
    if (!pat) throw new Error(`Patient ${mrn} not found`);
    return pat as T;
  }

  if (pathOnly === "/workspace/note-templates") {
    return {
      templates: [
        { code: "opd_consultation", label: "OPD Consultation Note", default_category: "C" },
        { code: "admission_note", label: "Inpatient Admission Note", default_category: "B" },
        { code: "daily_progress_note", label: "Daily Progress Note (SOAP)", default_category: "S" },
        { code: "discharge_note", label: "Discharge Planning Note", default_category: "V" },
      ],
      categories_360: CATEGORIES_360,
    } as T;
  }

  const encNotesMatch = pathOnly.match(/^\/encounters\/(\d+)\/notes$/);
  if (encNotesMatch) {
    const encId = Number(encNotesMatch[1]);
    if (method === "POST") {
      const enc = store.encounters.find((e) => e.id === encId);
      const note = {
        id: Date.now() % 1000000,
        note_uid: `NOTE-${Date.now()}`,
        patient_id: enc?.patient_id || 1,
        encounter_id: encId,
        author_name: currentClinician.display_name,
        professional_role: currentClinician.professional_role,
        department: currentClinician.department_name,
        template_type: body.template_type || "daily_progress_note",
        master_category: body.master_category || "S",
        title: body.title,
        content: body.content,
        event_datetime: new Date().toISOString(),
        note_status: body.finalize ? "FINALIZED" : "DRAFT",
        version: 1,
        created_at: new Date().toISOString(),
      };
      store.notes.unshift(note);
      saveStore(store);
      return note as T;
    }
    return store.notes.filter((n) => n.encounter_id === encId) as T;
  }

  const admitMatch = pathOnly.match(/^\/encounters\/(\d+)\/admit$/);
  if (admitMatch && method === "POST") {
    const opdId = Number(admitMatch[1]);
    const opd = store.encounters.find((e) => e.id === opdId);
    if (opd) {
      if (["CONVERTED_TO_IPD", "COMPLETED", "CANCELLED"].includes(opd.clinical_status_code)) {
        throw new Error(`OPD encounter in terminal status '${opd.clinical_status_code}' cannot be converted to IPD.`);
      }
      opd.clinical_status_code = "CONVERTED_TO_IPD";
      opd.status = "discharged";
      const ipd = {
        ...opd,
        id: Date.now() % 1000000,
        referring_encounter_id: opd.id,
        encounter_type: "inpatient",
        encounter_mode: "IPD",
        status: "active",
        clinical_status_code: "ADMITTED",
        reason_for_visit: body.reason_for_admission,
        inpatient_details: { admission_uid: `ADM-${Date.now()}`, admission_type: body.admission_type || "EMERGENCY", ward: body.ward || "CCU-1", bed: body.bed || "Bed-04", admission_status: "ADMITTED" },
      };
      store.encounters.unshift(ipd);
      saveStore(store);
      return { preserved_opd_encounter: opd, new_ipd_encounter: ipd } as T;
    }
  }

  const dischMatch = pathOnly.match(/^\/encounters\/(\d+)\/discharge$/);
  if (dischMatch && method === "POST") {
    const eId = Number(dischMatch[1]);
    const enc = store.encounters.find((e) => e.id === eId);
    if (enc) {
      if (enc.clinical_status_code === "DISCHARGED") {
        throw new Error("Invalid IPD transition from DISCHARGED to DISCHARGED");
      }
      enc.status = "discharged";
      enc.clinical_status_code = "DISCHARGED";
      enc.discharge_date = new Date().toISOString().slice(0, 10);
      saveStore(store);
      return enc as T;
    }
  }

  // Extended handlers covering documents, clinical intel, reviews, summaries, labs, exam, imports & audit
  const extra = handleExtraStaticDemoRequest<T>(
    store,
    saveStore,
    currentClinician,
    pathOnly,
    method,
    params,
    body
  );
  if (extra.handled) {
    return extra.result as T;
  }

  // Safe empty fallbacks for auxiliary lists in static mode
  if (
    pathOnly.endsWith("/medications") ||
    pathOnly.endsWith("/timeline") ||
    pathOnly === "/imports"
  ) {
    return [] as unknown as T;
  }

  if (pathOnly.endsWith("/clinical-facts")) {
    const m = pathOnly.match(/\/encounters\/(\d+)\/clinical-facts/);
    return (m ? store.facts.filter((f) => f.encounter_id === Number(m[1])) : []) as unknown as T;
  }

  return {} as T;
}

export async function handleStaticDemoUpload(
  encounterId: number,
  file: File,
  opts?: {
    document_type?: string;
    clinical_department?: string;
    author_name?: string;
    professional_role?: string;
    document_date?: string;
    clinical_event_date?: string;
    source_hospital?: string;
    is_external?: boolean;
  }
): Promise<Record<string, any>> {
  const store = loadStore();
  const currentClinician =
    store.clinicians.find((c) => c.username === store.activeUsername) || store.clinicians[0];
  const enc = store.encounters.find((e) => e.id === encounterId);
  const patientId = enc?.patient_id || 1;
  const nowIso = new Date().toISOString();
  const docId = Date.now() % 1000000;
  const rawText = await readUploadedFileText(file);
  const ext = (file.name.split(".").pop() || "txt").toLowerCase();

  const extractedFacts = extractDemoFactsFromText(
    rawText,
    patientId,
    encounterId,
    docId,
    file.name,
    opts?.author_name || currentClinician.display_name,
    opts?.professional_role || currentClinician.professional_role,
    opts?.clinical_department || currentClinician.department_name
  );

  const doc = {
    id: docId,
    encounter_id: encounterId,
    file_name: file.name,
    file_path: `static-demo://${file.name}`,
    file_type: ext,
    file_size_bytes: file.size,
    page_count: 1,
    document_type: opts?.document_type || "clinical_note",
    clinical_department: opts?.clinical_department || "cardiology",
    author_name: opts?.author_name || currentClinician.display_name,
    professional_role: opts?.professional_role || currentClinician.professional_role,
    document_date: opts?.document_date || nowIso.slice(0, 10),
    clinical_event_date: opts?.clinical_event_date || nowIso.slice(0, 10),
    uploading_user: currentClinician.display_name,
    processing_status: "READY_FOR_REVIEW",
    review_status: "PENDING_REVIEW",
    extraction_status: "completed",
    extraction_method: "static_demo_parser",
    extracted_char_count: rawText.length,
    raw_text: rawText,
    has_handwriting: false,
    has_tables: false,
    has_charts: false,
    source_hospital: opts?.source_hospital || null,
    source_hospital_name: opts?.source_hospital || "Apollo Heart Institute (Static Demo)",
    is_external: Boolean(opts?.is_external),
    is_duplicate_upload: false,
    facts_count: extractedFacts.length,
    created_at: nowIso,
    jobs: [{ id: docId + 1, job_uid: `JOB-${docId}`, document_id: docId, stage: "EXTRACTED", status: "COMPLETED", retry_count: 0, started_at: nowIso, completed_at: nowIso }],
  };

  store.documents.unshift(doc);
  store.facts.unshift(...extractedFacts);
  store.auditLogs.unshift({
    id: Date.now() % 1000000,
    created_at: nowIso,
    actor: currentClinician.display_name,
    action: "upload",
    entity_type: "document",
    entity_id: docId,
    description: `Uploaded ${file.name} (${extractedFacts.length} fact(s) extracted in static demo mode)`,
  });
  saveStore(store);
  return doc;
}
