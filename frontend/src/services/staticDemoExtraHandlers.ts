/**
 * Extended Static Synthetic Demo Mode handlers for document uploads, clinical intelligence,
 * reviews, summaries, verification, labs/exam, imports, and audit logs on static hosting.
 */

export interface StaticStoreLike {
  activeUsername: string;
  clinicians: Array<{
    id: number;
    professional_uid: string;
    username: string;
    display_name: string;
    organization_id: number;
    organization_name: string;
    department_name: string;
    professional_role: string;
    specialty: string;
    access_all_org_patients: boolean;
    is_researcher: boolean;
    is_admin: boolean;
    review_responsibilities: string[];
  }>;
  patients: Array<Record<string, any>>;
  encounters: Array<Record<string, any>>;
  facts: Array<Record<string, any>>;
  notes: Array<Record<string, any>>;
  imports: Array<Record<string, any>>;
  documents: Array<Record<string, any>>;
  reviews: Array<Record<string, any>>;
  summaries: Array<Record<string, any>>;
  clinicalSummaries: Array<Record<string, any>>;
  examinations: Record<number, Record<string, any>>;
  assignments: Array<Record<string, any>>;
  auditLogs: Array<Record<string, any>>;
  experiments: Array<Record<string, any>>;
}

const MASTER_CATEGORIES_META = [
  { code: "A", key: "patient_identity", title: "Patient Identity & Demographics", primary_reviewer: "duty_doctor", additional_reviewer: "other_authorized", critical: false },
  { code: "B", key: "emergency_presentation", title: "Emergency / Admission Presentation", primary_reviewer: "duty_doctor", additional_reviewer: "cardiologist", critical: true },
  { code: "C", key: "presenting_history", title: "Presenting Complaints & HPI", primary_reviewer: "cardiologist", additional_reviewer: "duty_doctor", critical: false },
  { code: "D", key: "past_history", title: "Past Medical & Surgical History", primary_reviewer: "cardiologist", additional_reviewer: "duty_doctor", critical: false },
  { code: "E", key: "risk_factors", title: "Cardiovascular Risk Factors", primary_reviewer: "cardiologist", additional_reviewer: "duty_doctor", critical: false },
  { code: "F", key: "allergies", title: "Allergies & Adverse Reactions", primary_reviewer: "cardiologist", additional_reviewer: "registered_nurse", critical: true },
  { code: "G", key: "vitals", title: "Vital Signs & Anthropometrics", primary_reviewer: "registered_nurse", additional_reviewer: "duty_doctor", critical: false },
  { code: "H", key: "laboratory", title: "Laboratory Investigations", primary_reviewer: "cardiologist", additional_reviewer: "duty_doctor", critical: true },
  { code: "I", key: "cardiac_investigations", title: "ECG, Echo & Cardiac Investigations", primary_reviewer: "cardiologist", additional_reviewer: "duty_doctor", critical: true },
  { code: "J", key: "radiology", title: "Radiology & Imaging", primary_reviewer: "cardiologist", additional_reviewer: "duty_doctor", critical: false },
  { code: "K", key: "diagnoses", title: "Diagnoses & Clinical Impressions", primary_reviewer: "cardiologist", additional_reviewer: "duty_doctor", critical: true },
  { code: "L", key: "medications", title: "Medications & Reconciliation", primary_reviewer: "cardiologist", additional_reviewer: "registered_nurse", critical: true },
  { code: "M", key: "procedures", title: "Procedures & Interventions", primary_reviewer: "cardiologist", additional_reviewer: "duty_doctor", critical: true },
  { code: "N", key: "nursing", title: "Nursing Observations", primary_reviewer: "registered_nurse", additional_reviewer: "duty_doctor", critical: false },
  { code: "O", key: "nutrition", title: "Diet & Nutrition", primary_reviewer: "dietitian", additional_reviewer: "cardiologist", critical: false },
  { code: "P", key: "consultations", title: "Specialist Consultations", primary_reviewer: "cardiologist", additional_reviewer: "duty_doctor", critical: false },
  { code: "Q", key: "physiotherapy", title: "Physiotherapy & Rehab", primary_reviewer: "duty_doctor", additional_reviewer: "cardiologist", critical: false },
  { code: "R", key: "clinical_course", title: "Clinical Course & Progress", primary_reviewer: "cardiologist", additional_reviewer: "duty_doctor", critical: false },
  { code: "S", key: "daily_assessment", title: "Daily Multidisciplinary Assessment", primary_reviewer: "duty_doctor", additional_reviewer: "cardiologist", critical: false },
  { code: "T", key: "compliance", title: "Adherence & Compliance", primary_reviewer: "cardiologist", additional_reviewer: "registered_nurse", critical: false },
  { code: "U", key: "treatment_advice", title: "Treatment & Lifestyle Advice", primary_reviewer: "cardiologist", additional_reviewer: "dietitian", critical: false },
  { code: "V", key: "discharge_followup", title: "Discharge & Follow-Up Plan", primary_reviewer: "cardiologist", additional_reviewer: "duty_doctor", critical: true },
  { code: "W", key: "unclassified", title: "Unclassified / Review Fallback", primary_reviewer: "cardiologist", additional_reviewer: "duty_doctor", critical: false },
];

export async function readUploadedFileText(file: File): Promise<string> {
  const ext = (file.name.split(".").pop() || "").toLowerCase();
  if (["txt", "csv", "json", "md", "html", "htm", "rtf", "xml"].includes(ext)) {
    try {
      const txt = await file.text();
      return txt.slice(0, 12000);
    } catch {
      // fall through
    }
  }
  return `SYNTHETIC STATIC DEMO UPLOAD — File: ${file.name} (${file.size} bytes). Binary PDF/DOCX/image OCR runs on live FastAPI backend; static demo stores document metadata and extracts text-based records.`;
}

export function extractDemoFactsFromText(
  text: string,
  patientId: number,
  encounterId: number,
  docId: number,
  fileName: string,
  author: string,
  role: string,
  dept: string
): Array<Record<string, any>> {
  const nowIso = new Date().toISOString();
  const baseSeq = Date.now() % 900000;
  const facts: Array<Record<string, any>> = [];

  const patterns: Array<{ re: RegExp; cat: string; label: string; unit: string; type: string }> = [
    { re: /lvef[:\s]+(\d{2})\s*%/i, cat: "I", label: "LVEF", unit: "%", type: "cardiac_investigation" },
    { re: /troponin\s*i?[:\s]+(\d+(?:\.\d+)?)\s*(ng\/mL|ng\/L)?/i, cat: "H", label: "Troponin I", unit: "ng/mL", type: "lab_result" },
    { re: /creatinine[:\s]+(\d+(?:\.\d+)?)\s*(mg\/dL)?/i, cat: "H", label: "Serum Creatinine", unit: "mg/dL", type: "lab_result" },
    { re: /(?:bp|blood pressure)[:\s]+(\d{2,3}\/\d{2,3})/i, cat: "G", label: "Blood Pressure", unit: "mmHg", type: "vital" },
  ];

  patterns.forEach((p, idx) => {
    const m = text.match(p.re);
    if (m) {
      facts.push({
        id: baseSeq + idx + 1,
        fact_uid: `F-UPL-${baseSeq + idx + 1}`,
        patient_id: patientId,
        encounter_id: encounterId,
        document_id: docId,
        document_name: fileName,
        master_category: p.cat,
        fact_type: p.type,
        fact_label: p.label,
        original_text: m[0],
        original_value: m[1],
        original_unit: m[2] || p.unit,
        normalized_value: m[1],
        normalized_unit: m[2] || p.unit,
        normalized_term: p.label,
        extraction_status: "EXTRACTED",
        clinical_event_status: "CONFIRMED",
        negation_status: "AFFIRMED",
        uncertainty_status: "CERTAIN",
        verification_status: "SUPPORTED",
        human_review_status: "PENDING_REVIEW",
        clinical_event_date: nowIso,
        source_author: author,
        professional_role: role,
        department: dept,
        extraction_confidence: 0.92,
        extraction_version: "static-demo-v3.2",
        parser_version: "static-demo",
        is_duplicate_mention: false,
        is_conflicting: false,
        created_at: nowIso,
      });
    }
  });

  if (facts.length === 0) {
    facts.push({
      id: baseSeq + 1,
      fact_uid: `F-UPL-${baseSeq + 1}`,
      patient_id: patientId,
      encounter_id: encounterId,
      document_id: docId,
      document_name: fileName,
      master_category: "R",
      fact_type: "clinical_document_entry",
      fact_label: `Uploaded Document: ${fileName}`,
      original_text: text.slice(0, 240),
      original_value: fileName,
      original_unit: null,
      normalized_term: "Uploaded Document",
      extraction_status: "EXTRACTED",
      clinical_event_status: "CONFIRMED",
      negation_status: "AFFIRMED",
      uncertainty_status: "CERTAIN",
      verification_status: "SUPPORTED",
      human_review_status: "PENDING_REVIEW",
      clinical_event_date: nowIso,
      source_author: author,
      professional_role: role,
      department: dept,
      extraction_confidence: 0.9,
      extraction_version: "static-demo-v3.2",
      parser_version: "static-demo",
      is_duplicate_mention: false,
      is_conflicting: false,
      created_at: nowIso,
    });
  }

  return facts;
}

export function handleExtraStaticDemoRequest<T>(
  store: StaticStoreLike,
  saveStore: (s: StaticStoreLike) => void,
  currentClinician: StaticStoreLike["clinicians"][number],
  pathOnly: string,
  method: string,
  params: URLSearchParams,
  body: Record<string, any>
): { handled: boolean; result?: T } {
  const nowIso = new Date().toISOString();

  // 1. Clinical Config Metadata
  if (pathOnly === "/clinical-config/metadata") {
    return {
      handled: true,
      result: {
        professional_roles: [
          { code: "cardiologist", label: "Cardiologist" },
          { code: "duty_doctor", label: "Duty Physician" },
          { code: "registered_nurse", label: "Registered Nurse" },
          { code: "dietitian", label: "Clinical Dietitian" },
          { code: "lab_technician", label: "Laboratory Professional" },
          { code: "radiologist", label: "Radiologist" },
          { code: "other_authorized", label: "Other Authorized Clinician" },
        ],
        medical_specialties: [
          { code: "cardiology", label: "Cardiology" },
          { code: "internal_medicine", label: "Internal Medicine" },
          { code: "emergency_medicine", label: "Emergency Medicine" },
          { code: "nursing", label: "Cardiac Nursing" },
          { code: "nutrition", label: "Clinical Nutrition" },
          { code: "nephrology", label: "Nephrology" },
        ],
        master_categories: MASTER_CATEGORIES_META,
        processing_statuses: ["UPLOADED", "PARSED", "EXTRACTED", "READY_FOR_REVIEW", "QUARANTINED"],
        error_origins: ["OCR_ERROR", "EXTRACTION_ERROR", "SUMMARY_GENERATION_ERROR", "SOURCE_CONFLICT"],
      } as T,
    };
  }

  // 2. Encounter Documents & Clinical Documents Listing
  const encDocsMatch = pathOnly.match(/^\/encounters\/(\d+)\/(documents|clinical-documents)$/);
  if (encDocsMatch && method === "GET") {
    const encId = Number(encDocsMatch[1]);
    return { handled: true, result: store.documents.filter((d) => d.encounter_id === encId) as T };
  }

  // 3. Document Item Operations
  const docDeleteMatch = pathOnly.match(/^\/documents\/(\d+)$/);
  if (docDeleteMatch && method === "DELETE") {
    const id = Number(docDeleteMatch[1]);
    store.documents = store.documents.filter((d) => d.id !== id);
    store.facts = store.facts.filter((f) => f.document_id !== id);
    saveStore(store);
    return { handled: true, result: undefined as T };
  }

  const docTextMatch = pathOnly.match(/^\/documents\/(\d+)\/text$/);
  if (docTextMatch) {
    const doc = store.documents.find((d) => d.id === Number(docTextMatch[1]));
    const raw = doc?.raw_text || "No extracted text stored.";
    return {
      handled: true,
      result: { document_id: Number(docTextMatch[1]), file_name: doc?.file_name || "document", text: raw, raw_text: raw, extracted_char_count: raw.length } as T,
    };
  }

  const docDiagMatch = pathOnly.match(/^\/documents\/(\d+)\/diagnostic$/);
  if (docDiagMatch) {
    const doc = store.documents.find((d) => d.id === Number(docDiagMatch[1]));
    const raw = doc?.raw_text || "";
    return {
      handled: true,
      result: {
        document_id: Number(docDiagMatch[1]),
        file_name: doc?.file_name || "document",
        file_type: doc?.file_type || "txt",
        file_size_bytes: doc?.file_size_bytes || 0,
        extraction_method: "static_demo_parser",
        extraction_attempts: [{ method: "static_demo_parser", status: "success" }],
        raw_text_length: raw.length,
        raw_text_preview: raw.slice(0, 300),
        structured_tables_count: 0,
        pii_stripped_length: raw.length,
        pii_strip_ratio: 0,
        pii_items_stripped: [],
        document_type_classified: doc?.document_type || "clinical_note",
        classification_confidence: 0.9,
        extraction_prompt_used: "static-demo",
        extracted_data_count: store.facts.filter((f) => f.document_id === Number(docDiagMatch[1])).length,
        extracted_data_types: ["clinical_fact"],
        extraction_warnings: [],
        llm_input_text_length: raw.length,
        llm_input_preview: raw.slice(0, 200),
        llm_response_length: 0,
        llm_model_used: "static-synthetic-demo",
        processing_time_seconds: 0.05,
      } as T,
    };
  }

  const docExtractedMatch = pathOnly.match(/^\/documents\/(\d+)\/extracted-data$/);
  if (docExtractedMatch) {
    const id = Number(docExtractedMatch[1]);
    const items = store.facts
      .filter((f) => f.document_id === id)
      .map((f) => ({
        id: f.id,
        document_id: id,
        data_type: f.fact_type,
        data_json: { label: f.fact_label, value: f.original_value, unit: f.original_unit, text: f.original_text },
        confidence: f.extraction_confidence || 0.9,
        verified_by_doctor: f.human_review_status === "ACCEPTED",
        acceptance_status: f.human_review_status === "ACCEPTED" ? "accepted" : "pending",
        target_category: f.master_category,
      }));
    return { handled: true, result: items as T };
  }

  const docReextractMatch = pathOnly.match(/^\/documents\/(\d+)\/re-extract$/);
  if (docReextractMatch && method === "POST") {
    const doc = store.documents.find((d) => d.id === Number(docReextractMatch[1]));
    return { handled: true, result: (doc || { id: Number(docReextractMatch[1]), extraction_status: "completed" }) as T };
  }

  const docAcceptMatch = pathOnly.match(/^\/documents\/(\d+)\/accept-extraction$/);
  if (docAcceptMatch && method === "POST") {
    const accepted = (body.accepted_items || []).length;
    const rejected = (body.rejected_items || []).length;
    const modified = (body.modified_items || []).length;
    return {
      handled: true,
      result: { document_id: Number(docAcceptMatch[1]), accepted_count: accepted, rejected_count: rejected, modified_count: modified, pending_count: 0 } as T,
    };
  }

  const docSetHospMatch = pathOnly.match(/^\/documents\/(\d+)\/set-hospital$/);
  if (docSetHospMatch && method === "POST") {
    const doc = store.documents.find((d) => d.id === Number(docSetHospMatch[1]));
    if (doc) {
      doc.source_hospital_name = body.hospital_name;
      doc.is_external = Boolean(body.is_external);
      saveStore(store);
    }
    return { handled: true, result: (doc || {}) as T };
  }

  const clinPagesMatch = pathOnly.match(/^\/clinical-documents\/(\d+)\/pages$/);
  if (clinPagesMatch) {
    const doc = store.documents.find((d) => d.id === Number(clinPagesMatch[1]));
    return {
      handled: true,
      result: (doc
        ? [{ id: doc.id * 10 + 1, document_id: doc.id, page_number: 1, page_category: doc.document_type || "clinical_note", clinical_department: doc.clinical_department, professional_role: doc.professional_role, native_text: doc.raw_text || "", ocr_text: doc.raw_text || "", ocr_confidence: 0.96, has_text: true, has_tables: false, has_handwriting: false, has_images: false, has_charts: false, extraction_status: "completed" }]
        : []) as unknown as T,
    };
  }

  const clinRetryMatch = pathOnly.match(/^\/clinical-documents\/(\d+)\/(retry-stage|resolve-quarantine)$/);
  if (clinRetryMatch && method === "POST") {
    const doc = store.documents.find((d) => d.id === Number(clinRetryMatch[1]));
    if (doc) {
      doc.processing_status = "READY_FOR_REVIEW";
      doc.quarantine_reason = null;
      saveStore(store);
    }
    return { handled: true, result: (doc || {}) as T };
  }

  // 4. Clinical Categories & Daily Records
  const clinCatMatch = pathOnly.match(/^\/encounters\/(\d+)\/clinical-categories$/);
  if (clinCatMatch) {
    const encId = Number(clinCatMatch[1]);
    const eFacts = store.facts.filter((f) => f.encounter_id === encId);
    const tiles = MASTER_CATEGORIES_META.map((cat) => {
      const matched = eFacts.filter((f) => f.master_category === cat.code);
      return {
        ...cat,
        document_count: new Set(matched.map((m) => m.document_id)).size,
        fact_count: matched.length,
        uncertain_count: matched.filter((m) => m.uncertainty_status !== "CERTAIN").length,
        conflicting_count: matched.filter((m) => m.is_conflicting).length,
        pending_review_count: matched.filter((m) => m.human_review_status === "PENDING_REVIEW").length,
        reviewed_count: matched.filter((m) => m.human_review_status === "ACCEPTED").length,
        re_review_required_count: 0,
        missing_information: matched.length === 0,
        latest_summary: matched.length > 0 ? matched.map((m) => `${m.fact_label}: ${m.original_value}`).join("; ") : null,
      };
    });
    return { handled: true, result: tiles as T };
  }

  const dailyMatch = pathOnly.match(/^\/encounters\/(\d+)\/daily-records$/);
  if (dailyMatch) {
    const encId = Number(dailyMatch[1]);
    const eFacts = store.facts.filter((f) => f.encounter_id === encId);
    const byDay = new Map<string, Array<Record<string, any>>>();
    for (const f of eFacts) {
      const d = (f.clinical_event_date || nowIso).slice(0, 10);
      const list = byDay.get(d) || [];
      list.push(f);
      byDay.set(d, list);
    }
    const groups = Array.from(byDay.entries())
      .sort(([a], [b]) => b.localeCompare(a))
      .map(([dayDate, entries], idx) => ({
        day_date: dayDate,
        day_number: idx + 1,
        entries,
        roles_represented: Array.from(new Set(entries.map((e) => e.professional_role || "cardiologist"))),
        departments_represented: Array.from(new Set(entries.map((e) => e.department || "cardiology"))),
        conflicts_count: entries.filter((e) => e.is_conflicting).length,
        uncertain_count: entries.filter((e) => e.uncertainty_status !== "CERTAIN").length,
      }));
    return { handled: true, result: groups as T };
  }

  // 5. Encounter Complete, Create Encounter, Care Team, Amend Note
  const completeMatch = pathOnly.match(/^\/encounters\/(\d+)\/complete$/);
  if (completeMatch && method === "POST") {
    const enc = store.encounters.find((e) => e.id === Number(completeMatch[1]));
    if (enc) {
      if (enc.clinical_status_code === "CONVERTED_TO_IPD") {
        throw new Error("OPD encounter already converted to IPD; it is read-only.");
      }
      enc.clinical_status_code = body.visit_status || "COMPLETED";
      enc.status = "discharged";
      if (body.documented_diagnosis) enc.primary_diagnosis = body.documented_diagnosis;
      if (enc.outpatient_details) {
        enc.outpatient_details.visit_status = enc.clinical_status_code;
        if (body.follow_up_date) enc.outpatient_details.follow_up_date = body.follow_up_date;
      }
      saveStore(store);
    }
    return { handled: true, result: (enc || {}) as T };
  }

  const createEncMatch = pathOnly.match(/^\/workspace\/patients\/([^/]+)\/encounters$/);
  if (createEncMatch && method === "POST") {
    const ref = decodeURIComponent(createEncMatch[1]);
    const pat = store.patients.find((p) => p.mrn === ref || String(p.id) === ref);
    if (!pat) throw new Error(`Patient ${ref} not found`);
    const isIpd = (body.encounter_mode || "").toUpperCase() === "IPD";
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
      reason_for_visit: body.reason_for_visit || body.chief_complaint || "Follow-up",
      chief_complaint: body.chief_complaint || body.reason_for_visit || "Follow-up",
      admitting_doctor: currentClinician.display_name,
      department: body.department || "Cardiology",
      data_source: pat.data_source || "SYNTHETIC",
      inpatient_details: isIpd ? { admission_uid: `ADM-${Date.now()}`, admission_type: body.admission_type || "EMERGENCY", ward: body.ward || "CCU", bed: body.bed || "Bed-01", admission_status: "ADMITTED" } : null,
      outpatient_details: !isIpd ? { consultation_uid: `OPD-${Date.now()}`, visit_type: body.visit_type || "FOLLOW_UP", visit_status: "REGISTERED", follow_up_date: body.follow_up_date || null } : null,
      created_at: nowIso,
      updated_at: nowIso,
    };
    store.encounters.unshift(newEnc);
    saveStore(store);
    return { handled: true, result: newEnc as T };
  }

  const assignMatch = pathOnly.match(/^\/encounters\/(\d+)\/assignments$/);
  if (assignMatch) {
    const encId = Number(assignMatch[1]);
    if (method === "POST") {
      const prof = store.clinicians.find((c) => c.id === Number(body.professional_id)) || currentClinician;
      const enc = store.encounters.find((e) => e.id === encId);
      const item = {
        id: Date.now() % 1000000,
        assignment_uid: `CTA-${Date.now()}`,
        encounter_id: encId,
        patient_id: enc?.patient_id || 1,
        professional_id: prof.id,
        clinician_name: prof.display_name,
        professional_role: prof.professional_role,
        specialty: prof.specialty,
        role_in_encounter: body.role_in_encounter || "consulting_physician",
        access_scope: body.access_scope || "FULL_CLINICAL",
        assigned_at: nowIso,
        status: "ACTIVE",
      };
      store.assignments.push(item);
      const pat = store.patients.find((p) => p.id === item.patient_id);
      if (pat && Array.isArray(pat.assigned_clinician_ids) && !pat.assigned_clinician_ids.includes(prof.id)) {
        pat.assigned_clinician_ids.push(prof.id);
      }
      saveStore(store);
      return { handled: true, result: item as T };
    }
    return { handled: true, result: store.assignments.filter((a) => a.encounter_id === encId) as T };
  }

  const amendNoteMatch = pathOnly.match(/^\/notes\/(\d+)\/amend$/);
  if (amendNoteMatch && method === "POST") {
    const orig = store.notes.find((n) => n.id === Number(amendNoteMatch[1]));
    if (!orig) throw new Error("Note not found");
    orig.note_status = "AMENDED";
    const amended = {
      ...orig,
      id: Date.now() % 1000000,
      note_uid: `NOTE-${Date.now()}`,
      version: (orig.version || 1) + 1,
      parent_note_id: orig.id,
      title: `${orig.title} (Amendment v${(orig.version || 1) + 1})`,
      content: body.content,
      amendment_reason: body.amendment_reason,
      note_status: "FINALIZED",
      created_at: nowIso,
    };
    store.notes.unshift(amended);
    saveStore(store);
    return { handled: true, result: amended as T };
  }

  // 6. Reviews, Clinical Summaries & Report Export
  if (pathOnly === "/reviews" && method === "POST") {
    const fact = store.facts.find((f) => f.id === Number(body.target_id));
    if (fact) {
      fact.human_review_status = body.decision === "REJECT" ? "REJECTED" : body.decision === "MARK_UNCERTAIN" ? "CLARIFICATION_REQUIRED" : "ACCEPTED";
      if (body.reviewed_value?.value) fact.reviewed_value = String(body.reviewed_value.value);
    }
    const rev = {
      id: Date.now() % 1000000,
      review_uid: `REV-${Date.now()}`,
      patient_id: fact?.patient_id || 1,
      encounter_id: body.encounter_id,
      target_type: body.target_type,
      target_id: body.target_id,
      reviewer_id: currentClinician.professional_uid,
      reviewer_name: body.reviewer_name || currentClinician.display_name,
      reviewer_role: body.reviewer_role || currentClinician.professional_role,
      decision: body.decision,
      correction_reason: body.correction_reason || null,
      review_version: 1,
      created_at: nowIso,
    };
    store.reviews.unshift(rev);
    saveStore(store);
    return { handled: true, result: rev as T };
  }

  if (pathOnly === "/reviews/bulk" && method === "POST") {
    const ids: number[] = body.fact_ids || [];
    const accepted: number[] = [];
    const blocked: number[] = [];
    for (const fid of ids) {
      const f = store.facts.find((x) => x.id === fid);
      if (!f) continue;
      if (f.is_conflicting) blocked.push(fid);
      else {
        f.human_review_status = "ACCEPTED";
        accepted.push(fid);
      }
    }
    saveStore(store);
    return {
      handled: true,
      result: { accepted_ids: accepted, blocked_high_risk_ids: blocked, message: `Accepted ${accepted.length} fact(s); blocked ${blocked.length} conflicting.` } as T,
    };
  }

  const encReviewsMatch = pathOnly.match(/^\/encounters\/(\d+)\/reviews$/);
  if (encReviewsMatch) {
    return { handled: true, result: store.reviews.filter((r) => r.encounter_id === Number(encReviewsMatch[1])) as T };
  }

  const clinSumGenMatch = pathOnly.match(/^\/encounters\/(\d+)\/clinical-summaries\/generate$/);
  if (clinSumGenMatch && method === "POST") {
    const encId = Number(clinSumGenMatch[1]);
    const eFacts = store.facts.filter((f) => f.encounter_id === encId);
    const sum = {
      id: Date.now() % 1000000,
      patient_id: eFacts[0]?.patient_id || 1,
      encounter_id: encId,
      summary_scope: body.summary_scope || "encounter",
      scope_key: body.scope_key || "all",
      summary_text: eFacts.length > 0
        ? `[SYNTHETIC DEMO SUMMARY] ${eFacts.map((f) => `${f.fact_label}: ${f.original_value} ${f.original_unit || ""}`).join(" | ")}`
        : "No information documented for the selected encounter.",
      source_fact_ids: eFacts.map((f) => f.id),
      evidence_refs: eFacts.map((f) => ({ fact_id: f.id, document_id: f.document_id || 1, page_number: 1, quote: f.original_text })),
      includes_unreviewed: eFacts.some((f) => f.human_review_status === "PENDING_REVIEW"),
      unresolved_contradictions_count: eFacts.filter((f) => f.is_conflicting).length,
      model_version: "static-demo-v3.2",
      prompt_version: "v3.2",
      summary_version: 1,
      verification_status: "SUPPORTED",
      review_status: "DRAFT",
      created_at: nowIso,
    };
    store.clinicalSummaries.unshift(sum);
    saveStore(store);
    return { handled: true, result: sum as T };
  }

  const clinSumListMatch = pathOnly.match(/^\/encounters\/(\d+)\/clinical-summaries$/);
  if (clinSumListMatch) {
    return { handled: true, result: store.clinicalSummaries.filter((s) => s.encounter_id === Number(clinSumListMatch[1])) as T };
  }

  const exportMatch = pathOnly.match(/^\/encounters\/(\d+)\/reports\/export$/);
  if (exportMatch) {
    const encId = Number(exportMatch[1]);
    const enc = store.encounters.find((e) => e.id === encId);
    const pat = store.patients.find((p) => p.id === enc?.patient_id);
    const eFacts = store.facts.filter((f) => f.encounter_id === encId);
    return {
      handled: true,
      result: {
        report_type: params.get("report_type") || "complete_encounter",
        report_version: 1,
        generated_at: nowIso,
        patient_mrn: pat?.mrn || "MRN-SYN",
        patient_name: pat?.name || "Synthetic Patient",
        encounter_id: encId,
        review_status: "DRAFT",
        is_draft: true,
        draft_warning: "SYNTHETIC STATIC DEMO DRAFT — NOT FOR CLINICAL USE.",
        unresolved_issues: eFacts.filter((f) => f.is_conflicting).map((f) => `Conflict: ${f.fact_label}`),
        source_documents: store.documents.filter((d) => d.encounter_id === encId).map((d) => ({ id: d.id, file_name: d.file_name, role: d.professional_role })),
        reviewer_details: [],
        content_markdown: `# Clinical Report (${pat?.name || "Patient"})\n\n${eFacts.map((f) => `- **${f.fact_label}:** ${f.original_value} ${f.original_unit || ""}`).join("\n") || "No facts documented."}`,
      } as T,
    };
  }

  // 7. Summaries (Discharge / Consultation) & Factuality Verification
  const genSumMatch = pathOnly.match(/^\/encounters\/(\d+)\/(summary|consultation-summary)\/generate$/);
  if (genSumMatch && method === "POST") {
    const encId = Number(genSumMatch[1]);
    const isConsult = genSumMatch[2] === "consultation-summary";
    const eFacts = store.facts.filter((f) => f.encounter_id === encId);
    const sumId = Date.now() % 1000000;
    const sections = [
      { id: sumId + 1, summary_id: sumId, section_key: "primary_diagnosis", section_title: "Primary Diagnosis", content: eFacts.length ? "Grounded synthetic cardiology presentation (static demo)." : "No information documented.", sort_order: 1, priority: "critical", section_format: "text", is_edited: false, flags: [], evidence_links: [] },
      { id: sumId + 2, summary_id: sumId, section_key: "hospital_course", section_title: isConsult ? "Clinical Assessment" : "Hospital Course", content: eFacts.map((f) => `${f.fact_label}: ${f.original_value} ${f.original_unit || ""}`).join("\n") || "No events documented.", sort_order: 2, priority: "medium", section_format: "text", is_edited: false, flags: [], evidence_links: [] },
    ];
    const sum = { id: sumId, encounter_id: encId, version: 1, status: "draft", summary_type: isConsult ? "consultation" : "discharge", flags_count: 0, llm_model: "static-demo", llm_provider: "local", created_at: nowIso, updated_at: nowIso, sections, critical_alerts: [] };
    store.summaries.unshift(sum);
    const enc = store.encounters.find((e) => e.id === encId);
    if (enc) enc.discharge_summary_id = sumId;
    saveStore(store);
    return { handled: true, result: { summary_id: sumId, version: 1, status: "draft", summary_type: sum.summary_type, sections } as T };
  }

  const getSumMatch = pathOnly.match(/^\/summaries\/(\d+)$/);
  if (getSumMatch) {
    const sum = store.summaries.find((s) => s.id === Number(getSumMatch[1]));
    return { handled: true, result: (sum || null) as T };
  }

  const sumVerifyMatch = pathOnly.match(/^\/summaries\/(\d+)\/(verify|verification)$/);
  if (sumVerifyMatch) {
    const sumId = Number(sumVerifyMatch[1]);
    return {
      handled: true,
      result: {
        summary_id: sumId,
        total_claims: 1,
        supported_claims: 1,
        partially_supported_claims: 0,
        unsupported_claims: 0,
        contradicted_claims: 0,
        temporally_inconsistent_claims: 0,
        unverifiable_claims: 0,
        critical_errors_count: 0,
        overall_factuality_score: 100,
        evidence_coverage_rate: 100,
        verifier_version: "static-demo-v3.2",
        verified_at: nowIso,
        claims_by_section: {},
        claims_by_error_type: {},
        omissions: [],
      } as T,
    };
  }

  if (pathOnly.match(/^\/summaries\/\d+\/claims$/)) {
    return { handled: true, result: [] as T };
  }

  // 8. Encounter Detail, Labs, Exam, Category Completeness, Medical History
  const encGetMatch = pathOnly.match(/^\/encounters\/(\d+)$/);
  if (encGetMatch && method === "GET") {
    return { handled: true, result: (store.encounters.find((e) => e.id === Number(encGetMatch[1])) || null) as T };
  }

  const examMatch = pathOnly.match(/^\/encounters\/(\d+)\/examination$/);
  if (examMatch) {
    const encId = Number(examMatch[1]);
    if (method === "POST") {
      store.examinations[encId] = { id: encId, encounter_id: encId, ...body, updated_at: nowIso };
      saveStore(store);
      return { handled: true, result: store.examinations[encId] as T };
    }
    return { handled: true, result: (store.examinations[encId] || null) as T };
  }

  const labSumMatch = pathOnly.match(/^\/encounters\/(\d+)\/lab-summary$/);
  if (labSumMatch) {
    const encId = Number(labSumMatch[1]);
    const labFacts = store.facts.filter((f) => f.encounter_id === encId && f.master_category === "H");
    return {
      handled: true,
      result: {
        encounter_id: encId,
        total_tests: labFacts.length,
        abnormal_count: 0,
        critical_count: 0,
        missing_expected_tests: [],
        categories: labFacts.length
          ? { Cardiac: labFacts.map((f) => ({ test_name: f.fact_label, standardized_name: f.fact_label, category: "Cardiac", value: f.original_value, unit: f.original_unit || "", standardized_unit: f.original_unit || "", is_abnormal: false, clinical_significance: "normal", confidence: 0.95 })) }
          : {},
      } as T,
    };
  }

  if (pathOnly.match(/^\/encounters\/\d+\/category-completeness$/)) {
    return { handled: true, result: { encounter_id: 1, categories: [], ready_to_generate: true } as T };
  }

  const histMatch = pathOnly.match(/^\/patients\/([^/]+)\/medical-history$/);
  if (histMatch) {
    const mrn = decodeURIComponent(histMatch[1]);
    const pat = store.patients.find((p) => p.mrn === mrn);
    return {
      handled: true,
      result: {
        patient_mrn: mrn,
        comorbidities: pat?.past_medical_history_summary ? [pat.past_medical_history_summary] : [],
        past_procedures: [],
        baseline_medications: [],
        external_documents_count: 0,
      } as T,
    };
  }

  if (
    pathOnly.match(/^\/patients\/[^/]+\/(external-records|hospitals|timeline|medications\/current)$/)
  ) {
    return { handled: true, result: [] as T };
  }

  // 9. Dataset Catalog, Validate, Execute Import, Experiments & Audit Logs
  if (pathOnly === "/imports/catalog") {
    return {
      handled: true,
      result: [
        { id: "uci-heart-disease", name: "UCI Heart Disease Dataset", adapter_type: "uci_heart_csv", license: "CC BY 4.0", data_category: "PUBLIC_DATASET" },
        { id: "synthea-cardio-csv", name: "Synthea Synthetic Cardiology CSV", adapter_type: "synthea_csv", license: "Apache 2.0", data_category: "SYNTHETIC" },
        { id: "hl7-fhir-r4-bundle", name: "HL7 FHIR R4 Bundle JSON", adapter_type: "fhir_bundle", license: "CC0", data_category: "SYNTHETIC" },
      ] as T,
    };
  }

  if ((pathOnly === "/imports/validate" || pathOnly === "/imports") && method === "POST") {
    const isDryRun = pathOnly === "/imports/validate" || Boolean(body.dry_run);
    const lines = String(body.payload_text || "").trim().split(/\r?\n/).filter(Boolean);
    const count = Math.max(0, lines.length - 1);
    const rec = {
      id: Date.now() % 1000000,
      import_uid: `IMP-DEMO-${Date.now()}`,
      dataset_name: body.dataset_name || "Static Demo Dataset",
      adapter_type: body.adapter_type || "uci_heart_csv",
      data_category: body.adapter_type === "uci_heart_csv" ? "PUBLIC_DATASET" : "SYNTHETIC",
      is_dry_run: isDryRun,
      records_total: count,
      records_imported: count,
      records_skipped_duplicate: 0,
      records_failed: 0,
      validation_errors: [],
      id_mappings: [],
      status: "COMPLETED",
      created_at: nowIso,
    };
    if (!isDryRun) {
      store.imports.unshift(rec);
      saveStore(store);
    }
    return { handled: true, result: rec as T };
  }

  if (pathOnly === "/experiments" && method === "POST") {
    const exp = { id: Date.now() % 1000000, experiment_id: `EXP-${Date.now()}`, ...body, status: "completed", total_claims_evaluated: 0, summary_metrics_json: {}, created_at: nowIso };
    store.experiments.unshift(exp);
    saveStore(store);
    return { handled: true, result: exp as T };
  }

  if (pathOnly === "/experiments" && method === "GET") {
    return { handled: true, result: store.experiments as T };
  }

  if (pathOnly === "/audit-logs") {
    return {
      handled: true,
      result: { items: store.auditLogs, total: store.auditLogs.length, page: 1, page_size: 50, has_next: false } as T,
    };
  }

  if (pathOnly === "/audit-logs/summary") {
    return { handled: true, result: { total_actions: store.auditLogs.length, mode: "static_synthetic_demo" } as T };
  }

  if (pathOnly === "/system/config") {
    return { handled: true, result: { home_hospital_name: "Apollo Heart Institute (Static Demo)", home_hospital_city: "Chennai" } as T };
  }

  return { handled: false };
}
