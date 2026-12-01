"""
Deterministic, Idempotent Synthetic HIS Demo Seed (Sections 27-30).
Creates:
- 1 Synthetic Organization + 6 Clinical Departments
- 7 Demo Clinician Accounts with distinct role & patient-assignment scopes
- 30 Synthetic Patients (`SYNTHETIC` provenance) + 72 Clinical Encounters
  (12 active IPD, 22 OPD, 18 discharged IPD, 20 follow-ups, shared-care, pending review,
   unresolved discrepancy, and incomplete-record cases)
- Synthetic documents explicitly stamped:
  "SYNTHETIC CLINICAL DOCUMENT — NOT A REAL PATIENT RECORD."
"""

import hashlib
import uuid
from datetime import date, datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.models.db import Patient, Encounter, Document, Medication, TimelineEvent
from app.clinical_intelligence.models import ClinicalFact, EvidenceSpan, DocumentPage
from app.clinical_workspace.models import (
    Organization,
    Department,
    HealthcareProfessional,
    CareTeamAssignment,
    InpatientAdmission,
    OutpatientConsultation,
)


SYNTHETIC_STAMP = "SYNTHETIC CLINICAL DOCUMENT — NOT A REAL PATIENT RECORD."

SCENARIO_TEMPLATES = [
    ("Chest pain evaluation", "Chest pain since 3 hours", "Cardiology", "OPD"),
    ("Documented coronary artery disease", "Exertional angina CCS Class II", "Cardiology", "IPD"),
    ("Hypertension follow-up", "Routine BP medication review", "Cardiology", "OPD"),
    ("Heart failure follow-up", "Orthopnea and mild pedal edema", "Cardiology", "IPD"),
    ("Arrhythmia assessment", "Intermittent palpitations", "Cardiology", "OPD"),
    ("Post-angioplasty review", "Post-PCI 4-week stent check", "Cardiology", "OPD"),
    ("Post-CABG follow-up", "Sternal wound & graft med review", "Cardiology", "OPD"),
    ("Dyslipidemia follow-up", "Elevated LDL lipid panel review", "Cardiology", "OPD"),
    ("Diabetes-related cardiac review", "Type 2 DM cardiovascular risk check", "Cardiology", "IPD"),
    ("Cardiology consult in CKD", "Fluid overload with CKD Stage 3b", "Nephrology", "IPD"),
]

SYNTHETIC_NAMES = [
    ("Arjun Nair", 58, "Male", "O+"), ("Kavita Deshmukh", 64, "Female", "B+"),
    ("Vikram Malhotra", 51, "Male", "A+"), ("Meenakshi Iyer", 69, "Female", "AB+"),
    ("Sanjay Kulkarni", 62, "Male", "B+"), ("Lakshmi Subramanian", 55, "Female", "O+"),
    ("Deepak Choudhary", 47, "Male", "A-"), ("Anjali Banerjee", 71, "Female", "B-"),
    ("Prakash Reddy", 66, "Male", "O+"), ("Nandini Joshi", 53, "Female", "A+"),
    ("Harish Menon", 60, "Male", "B+"), ("Shalini Gupta", 59, "Female", "O-"),
    ("Raghavendra Rao", 73, "Male", "A+"), ("Pooja Verma", 44, "Female", "B+"),
    ("Suresh Pillai", 67, "Male", "O+"), ("Geeta Chatterjee", 63, "Female", "AB-"),
    ("Manoj Tiwari", 56, "Male", "A+"), ("Rekha Shetty", 68, "Female", "O+"),
    ("Naveen Agarwal", 52, "Male", "B+"), ("Usha Krishnan", 70, "Female", "A+"),
    ("Kishore Bhat", 61, "Male", "O+"), ("radhika Sen", 49, "Female", "B+"),
    ("Gopalakrishnan V", 74, "Male", "A+"), ("Savita Patil", 57, "Female", "O+"),
    ("Ashok Saxena", 65, "Male", "B+"), ("Bhavana Hegde", 54, "Female", "A+"),
    ("Dinesh Solanki", 50, "Male", "O+"), ("Padma Venkatesh", 72, "Female", "B+"),
    ("farhan Siddiqui", 48, "Male", "A+"), ("Incomplete Demo Subject", 59, "Female", None),
]


def _pin_hash(pin: str) -> str:
    return hashlib.sha256(pin.encode("utf-8")).hexdigest()


def ensure_his_demo_seed(db: Session) -> dict:
    """Idempotently seed organization, 7 demo accounts, 30 synthetic patients & 70+ encounters."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    today = date.today()

    org = db.query(Organization).filter_by(org_code="ORG-APOLLO-DEMO").first()
    if not org:
        org = Organization(
            org_code="ORG-APOLLO-DEMO",
            name="Apollo Heart & Vascular Institute (Synthetic Demo)",
            city="Chennai",
            status="ACTIVE",
        )
        db.add(org)
        db.flush()

    dept_specs = [
        ("CARD", "Cardiology", "cardiology"),
        ("EMER", "Emergency Medicine", "emergency_medicine"),
        ("NURS", "Cardiac Nursing", "nursing"),
        ("NUTR", "Clinical Nutrition", "nutrition"),
        ("NEPH", "Nephrology", "nephrology"),
        ("RES", "Clinical AI Research", "cardiology"),
    ]
    depts: dict[str, Department] = {}
    for code, name, spec in dept_specs:
        d = db.query(Department).filter_by(organization_id=org.id, dept_code=code).first()
        if not d:
            d = Department(organization_id=org.id, dept_code=code, name=name, specialty=spec)
            db.add(d)
            db.flush()
        depts[code] = d

    # 7 Demo Clinician Accounts (Section 29 — dev demo PIN is non-production placeholder)
    prof_specs = [
        ("PROF-CARD-A", "dr.sharma", "Dr. K. S. Sharma", "CARD", "cardiologist", "cardiology", False, False, False, ["I", "K", "L", "M", "V"]),
        ("PROF-CARD-B", "dr.menon", "Dr. Anita Menon", "CARD", "cardiologist", "cardiology", False, False, False, ["I", "K", "M", "P"]),
        ("PROF-DUTY", "dr.verma", "Dr. Rohit Verma", "CARD", "duty_doctor", "internal_medicine", False, False, False, ["B", "C", "G", "S"]),
        ("PROF-NURSE", "rn.priya", "RN Priya Nair", "NURS", "registered_nurse", "nursing", False, False, False, ["G", "N"]),
        ("PROF-DIET", "dt.ananya", "Dt. Ananya Rao", "NUTR", "dietitian", "nutrition", False, False, False, ["O"]),
        ("PROF-RES", "res.kiran", "Dr. Kiran Research", "RES", "other_authorized", "cardiology", True, True, False, []),
        ("PROF-ADMIN", "admin.his", "HIS System Admin", "CARD", "other_authorized", "cardiology", True, False, True, []),
    ]
    profs: dict[str, HealthcareProfessional] = {}
    for uid, uname, dname, dcode, role, spec, all_org, is_res, is_adm, resp in prof_specs:
        p = db.query(HealthcareProfessional).filter_by(username=uname).first()
        if not p:
            p = HealthcareProfessional(
                professional_uid=uid,
                username=uname,
                display_name=dname,
                email=f"{uname}@synthetic-demo.local",
                organization_id=org.id,
                department_id=depts[dcode].id,
                professional_role=role,
                specialty=spec,
                access_all_org_patients=all_org,
                is_researcher=is_res,
                is_admin=is_adm,
                demo_secret_hash=_pin_hash("demo123"),
                review_responsibilities=resp,
                status="ACTIVE",
            )
            db.add(p)
            db.flush()
        profs[uname] = p

    # Link any legacy seeded patients (MRN-2024-*) to org + dr.sharma so they remain accessible
    legacy_pats = db.query(Patient).filter(Patient.organization_id == None, Patient.is_deleted == False).all()
    for lp in legacy_pats:
        lp.organization_id = org.id
        lp.primary_physician_id = profs["dr.sharma"].id
        lp.data_source = "SYNTHETIC"
        for le in lp.encounters:
            le.organization_id = org.id
            le.primary_physician_id = profs["dr.sharma"].id
            le.data_source = "SYNTHETIC"
            has_cta = db.query(CareTeamAssignment).filter_by(encounter_id=le.id, professional_id=profs["dr.sharma"].id).first()
            if not has_cta:
                db.add(CareTeamAssignment(
                    assignment_uid=f"CTA-LEG-{le.id}",
                    patient_id=lp.id,
                    encounter_id=le.id,
                    professional_id=profs["dr.sharma"].id,
                    role_in_encounter="primary_treating",
                    access_scope="FULL_CLINICAL",
                    assigned_at=now,
                    status="ACTIVE",
                ))

    # Check if 30 synthetic cohort already seeded
    if db.query(Patient).filter(Patient.mrn == "MRN-SYN-3001").first():
        db.commit()
        return {"seeded": False, "organization_id": org.id}

    created_patients = 0
    created_encounters = 0

    for i, (raw_name, age, gender, bg) in enumerate(SYNTHETIC_NAMES, start=1):
        mrn = f"MRN-SYN-{3000 + i}"
        name = f"{raw_name[0].upper() + raw_name[1:]}"
        scen_title, chief_comp, dept_label, pref_mode = SCENARIO_TEMPLATES[(i - 1) % len(SCENARIO_TEMPLATES)]
        is_incomplete_case = (i == 30)

        # Split assignments: 1..18 -> Cardiologist A (dr.sharma), 19..30 -> Cardiologist B (dr.menon)
        # Patients 1, 5, 19 are SHARED CARE between dr.sharma & dr.menon!
        primary_doc = profs["dr.sharma"] if i <= 18 else profs["dr.menon"]
        shared_care = i in {1, 5, 19}

        pat = Patient(
            mrn=mrn,
            name=name,
            age=age,
            gender=gender,
            date_of_birth=date(today.year - age, ((i % 12) + 1), ((i % 27) + 1)),
            blood_group=bg,
            phone=f"+91 90000 {10000 + i}",
            preferred_language="English" if i % 2 == 0 else "Tamil",
            organization_id=org.id,
            primary_physician_id=primary_doc.id,
            primary_department_id=depts["CARD"].id,
            registration_source="SYNTHETIC_SEED",
            known_allergies=["Penicillin (Rash)"] if i % 7 == 0 else ([] if not is_incomplete_case else None),
            past_medical_history_summary=None if is_incomplete_case else f"Synthetic scenario: {scen_title}",
            data_source="SYNTHETIC",
        )
        db.add(pat)
        db.flush()
        created_patients += 1

        # Create 2 to 3 encounters per patient -> ~72 encounters total!
        # Encounter A: Historical OPD or Discharged IPD (90 days ago)
        hist_date = today - timedelta(days=90 + i)
        if i <= 18:
            # Historical Discharged IPD
            e_hist = Encounter(
                patient_id=pat.id,
                organization_id=org.id,
                department_id=depts["CARD"].id,
                primary_physician_id=primary_doc.id,
                admission_date=hist_date,
                discharge_date=hist_date + timedelta(days=4),
                status="discharged",
                encounter_type="inpatient",
                primary_diagnosis=None if is_incomplete_case else scen_title,
                admitting_doctor=primary_doc.display_name,
                department=dept_label,
                reason_for_visit=chief_comp,
                chief_complaint=chief_comp,
                clinical_status_code="DISCHARGED",
                started_at=datetime.combine(hist_date, datetime.min.time()),
                ended_at=datetime.combine(hist_date + timedelta(days=4), datetime.min.time()),
                data_source="SYNTHETIC",
            )
            db.add(e_hist)
            db.flush()
            db.add(InpatientAdmission(
                admission_uid=f"ADM-H-{3000 + i}",
                encounter_id=e_hist.id,
                admission_datetime=datetime.combine(hist_date, datetime.min.time()),
                admission_type="PLANNED",
                reason_for_admission=chief_comp,
                admitting_physician_id=primary_doc.id,
                treating_physician_id=primary_doc.id,
                ward="Cardiology Ward A",
                room=f"A-{100 + i}",
                bed=f"B-{i}",
                admission_status="DISCHARGED",
                discharge_condition="Stable",
                discharged_at=datetime.combine(hist_date + timedelta(days=4), datetime.min.time()),
            ))
        else:
            # Historical Completed OPD
            e_hist = Encounter(
                patient_id=pat.id,
                organization_id=org.id,
                department_id=depts["CARD"].id,
                primary_physician_id=primary_doc.id,
                admission_date=hist_date,
                status="discharged",
                encounter_type="outpatient_consultation",
                primary_diagnosis=None if is_incomplete_case else scen_title,
                admitting_doctor=primary_doc.display_name,
                department=dept_label,
                reason_for_visit=chief_comp,
                chief_complaint=chief_comp,
                clinical_status_code="COMPLETED",
                started_at=datetime.combine(hist_date, datetime.min.time()),
                data_source="SYNTHETIC",
            )
            db.add(e_hist)
            db.flush()
            db.add(OutpatientConsultation(
                consultation_uid=f"OPD-H-{3000 + i}",
                encounter_id=e_hist.id,
                consultation_datetime=datetime.combine(hist_date, datetime.min.time()),
                visit_type="FIRST",
                consulting_physician_id=primary_doc.id,
                chief_complaints=chief_comp,
                consultation_reason=scen_title,
                visit_status="COMPLETED",
            ))
        created_encounters += 1
        _assign_team(db, pat.id, e_hist.id, primary_doc, profs, shared_care, i, now)

        # Encounter B: Current Active IPD (for i <= 12 -> 12 Active IPD!) OR Active/Today OPD (for i > 12 -> 18 OPD!)
        curr_date = today if i % 3 == 0 else today - timedelta(days=(i % 5))
        if i <= 12:
            ipd_st = "DISCHARGE_PLANNED" if i % 4 == 0 else ("UNDER_OBSERVATION" if i % 3 == 0 else "ADMITTED")
            e_curr = Encounter(
                patient_id=pat.id,
                organization_id=org.id,
                department_id=depts["CARD"].id,
                primary_physician_id=primary_doc.id,
                admission_date=curr_date,
                status="active",
                encounter_type="inpatient",
                primary_diagnosis=scen_title,
                admitting_doctor=primary_doc.display_name,
                department=dept_label,
                reason_for_visit=chief_comp,
                chief_complaint=chief_comp,
                clinical_status_code=ipd_st,
                started_at=datetime.combine(curr_date, datetime.min.time()),
                data_source="SYNTHETIC",
            )
            db.add(e_curr)
            db.flush()
            db.add(InpatientAdmission(
                admission_uid=f"ADM-C-{3000 + i}",
                encounter_id=e_curr.id,
                admission_datetime=datetime.combine(curr_date, datetime.min.time()),
                admission_type="EMERGENCY" if i % 2 == 1 else "REFERRAL",
                reason_for_admission=chief_comp,
                admitting_physician_id=primary_doc.id,
                treating_physician_id=primary_doc.id,
                ward="CCU-1" if i <= 6 else "Cardiology Ward B",
                room=f"C-{200 + i}",
                bed=f"Bed-{i:02d}",
                initial_assessment=f"{SYNTHETIC_STAMP} Admitted for {scen_title}.",
                admission_status=ipd_st,
            ))
        else:
            opd_st = "IN_CONSULTATION" if curr_date == today else ("REVIEW_PENDING" if i % 4 == 0 else "WAITING")
            v_type = "FOLLOW_UP" if i % 2 == 0 else "SPECIALIST"
            f_up = today + timedelta(days=7 + (i % 10))
            e_curr = Encounter(
                patient_id=pat.id,
                organization_id=org.id,
                department_id=depts["CARD"].id,
                primary_physician_id=primary_doc.id,
                admission_date=curr_date,
                status="active",
                encounter_type="outpatient_consultation",
                primary_diagnosis=None if is_incomplete_case else scen_title,
                admitting_doctor=primary_doc.display_name,
                department=dept_label,
                reason_for_visit=chief_comp,
                chief_complaint=chief_comp,
                clinical_status_code=opd_st,
                started_at=datetime.combine(curr_date, datetime.min.time()),
                data_source="SYNTHETIC",
            )
            db.add(e_curr)
            db.flush()
            db.add(OutpatientConsultation(
                consultation_uid=f"OPD-C-{3000 + i}",
                encounter_id=e_curr.id,
                consultation_datetime=datetime.combine(curr_date, datetime.min.time()),
                visit_type=v_type,
                consulting_physician_id=primary_doc.id,
                chief_complaints=chief_comp,
                consultation_reason=scen_title,
                vitals_json=None if is_incomplete_case else {"bp": f"{118 + (i % 30)}/{74 + (i % 14)}", "hr": 68 + (i % 22), "spo2": 98},
                follow_up_date=f_up,
                visit_status=opd_st,
            ))
        created_encounters += 1
        _assign_team(db, pat.id, e_curr.id, primary_doc, profs, shared_care, i, now)

        # Encounter C for first 12 patients: Scheduled Follow-up OPD (brings total encounters to 72!)
        if i <= 12:
            fu_date = today - timedelta(days=30)
            e_fu = Encounter(
                patient_id=pat.id,
                organization_id=org.id,
                department_id=depts["CARD"].id,
                primary_physician_id=primary_doc.id,
                admission_date=fu_date,
                status="discharged",
                encounter_type="follow_up",
                primary_diagnosis=scen_title,
                admitting_doctor=primary_doc.display_name,
                department="Cardiology",
                reason_for_visit="Interim OPD follow-up visit",
                clinical_status_code="COMPLETED",
                data_source="SYNTHETIC",
            )
            db.add(e_fu)
            db.flush()
            db.add(OutpatientConsultation(
                consultation_uid=f"OPD-FU-{3000 + i}",
                encounter_id=e_fu.id,
                consultation_datetime=datetime.combine(fu_date, datetime.min.time()),
                visit_type="POST_DISCHARGE",
                consulting_physician_id=primary_doc.id,
                consultation_reason="Interim OPD check",
                follow_up_date=today + timedelta(days=14),
                visit_status="COMPLETED",
            ))
            created_encounters += 1
            _assign_team(db, pat.id, e_fu.id, primary_doc, profs, shared_care, i, now)

        # Populate realistic synthetic documents & dated facts (except Patient #30 incomplete-record demo!)
        if not is_incomplete_case:
            _seed_synthetic_facts_and_docs(db, pat, e_hist, e_curr, primary_doc, i)

    db.commit()
    return {
        "seeded": True,
        "organization_id": org.id,
        "patients_created": created_patients,
        "encounters_created": created_encounters,
    }


def _assign_team(db: Session, pat_id: int, enc_id: int, primary_doc, profs: dict, shared: bool, idx: int, now: datetime):
    db.add(CareTeamAssignment(
        assignment_uid=f"CTA-{enc_id}-P",
        patient_id=pat_id,
        encounter_id=enc_id,
        professional_id=primary_doc.id,
        role_in_encounter="primary_treating",
        access_scope="FULL_CLINICAL",
        review_responsibility="cardiology_lead",
        assigned_at=now,
        status="ACTIVE",
    ))
    if shared:
        other_doc = profs["dr.menon"] if primary_doc.username == "dr.sharma" else profs["dr.sharma"]
        db.add(CareTeamAssignment(
            assignment_uid=f"CTA-{enc_id}-S",
            patient_id=pat_id,
            encounter_id=enc_id,
            professional_id=other_doc.id,
            role_in_encounter="consulting",
            access_scope="FULL_CLINICAL",
            assigned_at=now,
            status="ACTIVE",
        ))
    if idx <= 15:
        db.add(CareTeamAssignment(
            assignment_uid=f"CTA-{enc_id}-D",
            patient_id=pat_id,
            encounter_id=enc_id,
            professional_id=profs["dr.verma"].id,
            role_in_encounter="duty_doctor",
            access_scope="READ_WRITE_NOTES",
            assigned_at=now,
            status="ACTIVE",
        ))
        db.add(CareTeamAssignment(
            assignment_uid=f"CTA-{enc_id}-N",
            patient_id=pat_id,
            encounter_id=enc_id,
            professional_id=profs["rn.priya"].id,
            role_in_encounter="nursing",
            access_scope="READ_WRITE_NOTES",
            assigned_at=now,
            status="ACTIVE",
        ))
    if idx % 3 == 0:
        db.add(CareTeamAssignment(
            assignment_uid=f"CTA-{enc_id}-DT",
            patient_id=pat_id,
            encounter_id=enc_id,
            professional_id=profs["dt.ananya"].id,
            role_in_encounter="dietitian",
            access_scope="READ_WRITE_NOTES",
            assigned_at=now,
            status="ACTIVE",
        ))


def _seed_synthetic_facts_and_docs(db: Session, pat: Patient, e_hist: Encounter, e_curr: Encounter, doc_prof, idx: int):
    # Historical Echo/Lab measurement for longitudinal trend charts
    h_dt = datetime.combine(e_hist.admission_date, datetime.min.time())
    c_dt = datetime.combine(e_curr.admission_date, datetime.min.time())

    hist_lvef = str(50 - (idx % 10))
    curr_lvef = str(42 + (idx % 12))
    curr_bp = f"{124 + (idx % 24)}/{76 + (idx % 12)}"
    curr_hr = str(70 + (idx % 20))
    curr_trop = f"{round(0.03 + (idx % 8) * 0.18, 2)}"
    curr_creat = f"{round(0.85 + (idx % 6) * 0.15, 2)}"
    curr_ldl = str(95 + (idx * 4) % 70)

    raw_doc_txt = (
        f"{SYNTHETIC_STAMP}\n"
        f"Patient Name: {pat.name} | MRN: {pat.mrn}\n"
        f"Date: {e_curr.admission_date.isoformat()}\n"
        f"Presenting Complaint: {e_curr.chief_complaint}\n"
        f"Vitals: BP {curr_bp} mmHg, HR {curr_hr} bpm, SpO2 98%\n"
        f"2D Echocardiogram: LVEF {curr_lvef}%\n"
        f"Laboratory: Troponin I {curr_trop} ng/mL, Serum Creatinine {curr_creat} mg/dL, LDL {curr_ldl} mg/dL\n"
        f"Rx: Aspirin 75 mg OD, Atorvastatin 40 mg HS\n"
    )
    doc = Document(
        encounter_id=e_curr.id,
        file_name=f"synthetic_clinical_summary_{pat.mrn}.txt",
        file_path=f"synthetic://{pat.mrn}/summary.txt",
        file_type="txt",
        file_size_bytes=len(raw_doc_txt),
        page_count=1,
        document_type="admission_note",
        clinical_department="cardiology",
        author_name=doc_prof.display_name,
        professional_role=doc_prof.professional_role,
        document_date=e_curr.admission_date,
        clinical_event_date=e_curr.admission_date,
        raw_text=raw_doc_txt,
        checksum_sha256=hashlib.sha256(raw_doc_txt.encode("utf-8")).hexdigest(),
        processing_status="READY_FOR_REVIEW",
        review_status="PENDING_REVIEW" if idx <= 6 else "ACCEPTED",
        extraction_status="completed",
    )
    db.add(doc)
    db.flush()

    db_page = DocumentPage(
        document_id=doc.id,
        page_number=1,
        page_category="admission_note",
        clinical_department="cardiology",
        professional_role=doc_prof.professional_role,
        document_date=e_curr.admission_date,
        native_text=raw_doc_txt,
        has_text=True,
        extraction_status="EXTRACTED",
    )
    db.add(db_page)
    db.flush()

    span = EvidenceSpan(
        evidence_uid=f"EVS-SEED-{doc.id}",
        document_id=doc.id,
        page_id=db_page.id,
        page_number=1,
        original_text=raw_doc_txt,
        evidence_type="native_text",
        clinical_event_date=c_dt,
    )
    db.add(span)
    db.flush()

    rev_state = "PENDING_REVIEW" if idx <= 6 else "ACCEPTED"

    # Historical LVEF fact on e_hist for longitudinal charting
    db.add(ClinicalFact(
        fact_uid=f"FACT-HLVEF-{pat.id}",
        patient_id=pat.id,
        encounter_id=e_hist.id,
        document_id=doc.id,
        evidence_span_id=span.id,
        master_category="I",
        fact_type="cardiac_investigation",
        fact_label="LVEF",
        original_text=f"Prior Echo ({e_hist.admission_date}): LVEF {hist_lvef}%",
        original_value=hist_lvef,
        original_unit="%",
        normalized_value=hist_lvef,
        normalized_unit="%",
        normalized_term="LVEF",
        extraction_status="EXTRACTED",
        clinical_event_status="HISTORICAL",
        verification_status="SUPPORTED",
        human_review_status="ACCEPTED",
        clinical_event_date=h_dt,
        source_author=doc_prof.display_name,
        professional_role="cardiologist",
        department="cardiology",
    ))

    # Current encounter structured facts
    seed_facts = [
        ("B", "symptom", "Presenting Complaint", e_curr.chief_complaint or "Cardiac evaluation", None, "CURRENT"),
        ("G", "vital", "Blood Pressure", curr_bp, "mmHg", "CONFIRMED"),
        ("G", "vital", "Heart Rate", curr_hr, "bpm", "CONFIRMED"),
        ("I", "cardiac_investigation", "LVEF", curr_lvef, "%", "CONFIRMED"),
        ("H", "lab_result", "Troponin I", curr_trop, "ng/mL", "CONFIRMED"),
        ("H", "lab_result", "Serum Creatinine", curr_creat, "mg/dL", "CONFIRMED"),
        ("H", "lab_result", "LDL Cholesterol", curr_ldl, "mg/dL", "CONFIRMED"),
        ("L", "medication", "Aspirin", "75 mg OD", "mg", "ORDERED"),
        ("L", "medication", "Atorvastatin", "40 mg HS", "mg", "ORDERED"),
    ]
    for cat_c, f_type, lbl, val, unit, ev_st in seed_facts:
        db.add(ClinicalFact(
            fact_uid=f"FACT-S-{e_curr.id}-{uuid.uuid4().hex[:6]}",
            patient_id=pat.id,
            encounter_id=e_curr.id,
            document_id=doc.id,
            evidence_span_id=span.id,
            master_category=cat_c,
            fact_type=f_type,
            fact_label=lbl,
            original_text=f"{lbl}: {val} {unit or ''}".strip(),
            original_value=str(val),
            original_unit=unit,
            normalized_value=str(val),
            normalized_unit=unit,
            normalized_term=lbl,
            extraction_status="EXTRACTED",
            clinical_event_status=ev_st,
            verification_status="SUPPORTED",
            human_review_status=rev_state,
            clinical_event_date=c_dt,
            source_author=doc_prof.display_name,
            professional_role=doc_prof.professional_role,
            department="cardiology",
        ))

    # Patient #1: Deliberate unresolved discrepancy on same-date Echo vs Progress note!
    if idx == 1:
        db.add(ClinicalFact(
            fact_uid=f"FACT-CONF-{e_curr.id}",
            patient_id=pat.id,
            encounter_id=e_curr.id,
            document_id=doc.id,
            evidence_span_id=span.id,
            master_category="I",
            fact_type="cardiac_investigation",
            fact_label="LVEF",
            original_text="Ward round progress note: LVEF noted as 55%",
            original_value="55",
            original_unit="%",
            normalized_value="55",
            normalized_unit="%",
            normalized_term="LVEF",
            extraction_status="EXTRACTED",
            clinical_event_status="CONFIRMED",
            verification_status="CONTRADICTED",
            human_review_status="PENDING_REVIEW",
            clinical_event_date=c_dt,
            is_conflicting=True,
            conflict_group_id="CONF-SEED-001",
            conflict_details={"message": f"Conflicting same-day LVEF: {curr_lvef}% on Echo vs 55% in Progress Note."},
            source_author="Dr. Rohit Verma",
            professional_role="duty_doctor",
            department="cardiology",
        ))

    db.add_all([
        Medication(encounter_id=e_curr.id, drug_name="Ecosprin", generic_name="Aspirin", dose="75mg", frequency="OD", route="Oral", status="continued", source_document_id=doc.id),
        Medication(encounter_id=e_curr.id, drug_name="Atorva", generic_name="Atorvastatin", dose="40mg", frequency="HS", route="Oral", status="continued", source_document_id=doc.id),
        TimelineEvent(encounter_id=e_hist.id, event_datetime=h_dt, event_type="admission", title=f"Prior Encounter: {e_hist.encounter_type}", description=e_hist.reason_for_visit),
        TimelineEvent(encounter_id=e_curr.id, event_datetime=c_dt, event_type="admission", title=f"Current Encounter ({e_curr.encounter_type})", description=e_curr.reason_for_visit, source_document_id=doc.id),
    ])
