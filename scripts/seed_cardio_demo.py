import sys
import os
from datetime import datetime, date, timedelta

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))

from app.database import engine, SessionLocal, Base
from app.models.db import (
    Patient, Encounter, Document, ExtractedData, ExaminationFindings,
    Medication, TimelineEvent, DischargeSummary, SummarySection, EvidenceLink, AuditLog
)

def seed_demo():
    print("Dropping and recreating all tables in cardio.db...")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:

        print("Seeding patient demographics...")
        patient1 = Patient(
            mrn="MRN-2026-0891",
            name="Ramesh Patel",
            age=58,
            gender="Male",
            date_of_birth=date(1968, 4, 12),
            blood_group="B+",
            phone="+91 98765 43210",
            email="ramesh.patel@email.in",
            address="42, Satellite Road, Ahmedabad, Gujarat",
            emergency_contact_name="Sunita Patel (Wife)",
            emergency_contact_phone="+91 98765 43211",
            referring_doctor="Dr. A. K. Joshi (Consultant Physician)",
            referring_hospital="Apollo Hospitals, Ahmedabad",
            insurance_provider="Star Health & Allied Insurance",
            insurance_policy_number="SH-CARDIO-889104"
        )
        db.add(patient1)
        
        patient2 = Patient(
            mrn="MRN-2026-1042",
            name="Ananya Sharma",
            age=64,
            gender="Female",
            date_of_birth=date(1962, 9, 25),
            blood_group="O+",
            phone="+91 98234 56789",
            email="ananya.sharma@email.in",
            address="15, MG Road, Bengaluru, Karnataka",
            emergency_contact_name="Vikram Sharma (Son)",
            emergency_contact_phone="+91 98234 56780",
            referring_doctor="Dr. Meera Swaminathan",
            referring_hospital="Manipal Hospital, HAL Road",
            insurance_provider="HDFC ERGO General Insurance",
            insurance_policy_number="HE-MED-99210"
        )
        db.add(patient2)
        db.commit()
        db.refresh(patient1)
        db.refresh(patient2)

        print("Seeding encounters...")
        # Inpatient Encounter
        enc1 = Encounter(
            patient_id=patient1.id,
            admission_date=date(2026, 9, 10),
            discharge_date=date(2026, 9, 18),
            status="active",
            encounter_type="inpatient",
            primary_diagnosis="Acute Coronary Syndrome - NSTEMI, Triple Vessel Disease (CAD-3VD)",
            secondary_diagnoses=["Type 2 Diabetes Mellitus", "Primary Hypertension", "Moderate LV Dysfunction (LVEF 35%)"],
            admitting_doctor="Dr. Rajesh Varma, MD, DM (Cardiology)",
            department="Cardiology & Cardiothoracic Surgery",
            notes="Presented with severe retrosternal chest pain and diaphoresis on 10/09/2026. Successful on-pump CABG x 3 performed on 13/09/2026."
        )
        db.add(enc1)

        # Previous Encounter for Visit Comparison (UC-04)
        enc_prev = Encounter(
            patient_id=patient1.id,
            admission_date=date(2025, 11, 4),
            discharge_date=date(2025, 11, 7),
            status="discharged",
            encounter_type="inpatient",
            primary_diagnosis="Unstable Angina, Double Vessel Disease (DVD)",
            secondary_diagnoses=["Type 2 Diabetes Mellitus", "Hypertension"],
            admitting_doctor="Dr. Rajesh Varma",
            department="Cardiology",
            notes="Medical stabilization and elective coronary angiography. LVEF at that time was 48%."
        )
        db.add(enc_prev)
        db.commit()
        db.refresh(enc1)
        db.refresh(enc_prev)

        # Physical Exam Findings (UC-12)
        exam = ExaminationFindings(
            encounter_id=enc1.id,
            bp_systolic=128,
            bp_diastolic=78,
            heart_rate=74,
            spo2=99.0,
            respiratory_rate=16,
            temperature=98.4,
            weight_kg=72.5,
            height_cm=172.0,
            bmi=24.5,
            heart_sounds="S1, S2 audible, no S3/S4 gallop",
            murmurs="No murmurs or pericardial rub",
            jvp="Normal (< 2 cm above sternal angle)",
            pedal_edema="Nil bilateral lower limb edema",
            breath_sounds="Vesicular breath sounds bilaterally",
            added_sounds="Clear lung fields, no crepitations or rhonchi",
            pallor=False,
            cyanosis=False,
            clubbing=False,
            lymphadenopathy=False,
            additional_findings="Median sternotomy incision clean, dry, healing well with no erythema or discharge."
        )
        db.add(exam)

        print("Seeding documents...")
        doc1 = Document(
            encounter_id=enc1.id,
            file_name="Coronary_Angiography_Report_Apollo.pdf",
            file_path="data/documents/Coronary_Angiography_Report_Apollo.pdf",
            file_type="pdf",
            file_size_bytes=1024 * 420,
            page_count=2,
            document_type="cath_report",
            source_hospital="Apollo Hospitals Ahmedabad",
            source_hospital_name="Apollo Hospitals",
            source_hospital_city="Ahmedabad",
            source_hospital_type="Super Specialty",
            hospital_detection_method="header_regex",
            hospital_detection_confidence=0.98,
            document_date=date(2026, 9, 11),
            is_external=True,
            raw_text="CORONARY ANGIOGRAPHY REPORT: Left main shows 30% distal plaque. LAD: 90% proximal stenosis. LCx: 80% mid-segment stenosis. RCA: 85% proximal occlusion. Impression: Triple Vessel Disease (CAD-3VD). Recommended CABG.",
            ocr_confidence=0.96,
            extraction_status="completed",
            extraction_method="pymupdf_direct",
            extracted_char_count=1840
        )
        db.add(doc1)

        doc2 = Document(
            encounter_id=enc1.id,
            file_name="2D_Echocardiography_Report.pdf",
            file_path="data/documents/2D_Echocardiography_Report.pdf",
            file_type="pdf",
            file_size_bytes=1024 * 310,
            page_count=1,
            document_type="echo_report",
            source_hospital="Cardio Central Hospital",
            source_hospital_name="Cardio Central Hospital",
            source_hospital_city="Ahmedabad",
            source_hospital_type="In-house",
            hospital_detection_method="system_default",
            hospital_detection_confidence=1.0,
            document_date=date(2026, 9, 12),
            is_external=False,
            raw_text="2D TRANSTHORACIC ECHOCARDIOGRAPHY: Left Ventricular Ejection Fraction (LVEF): 35% by biplane Simpson method. Regional wall motion abnormality: Hypokinesia in anterior, anteroseptal, and apical segments. Grade I LV diastolic dysfunction. No pericardial effusion.",
            ocr_confidence=0.98,
            extraction_status="completed",
            extraction_method="pymupdf_direct",
            extracted_char_count=1420
        )
        db.add(doc2)

        doc3 = Document(
            encounter_id=enc1.id,
            file_name="Inpatient_Lab_Panel_Biochemistry.pdf",
            file_path="data/documents/Inpatient_Lab_Panel_Biochemistry.pdf",
            file_type="pdf",
            file_size_bytes=1024 * 512,
            page_count=3,
            document_type="lab_report",
            source_hospital="Quest Central Diagnostics",
            source_hospital_name="Quest Diagnostics",
            source_hospital_city="Ahmedabad",
            source_hospital_type="Diagnostic Lab",
            hospital_detection_method="layout_header",
            hospital_detection_confidence=0.94,
            document_date=date(2026, 9, 10),
            is_external=True,
            raw_text="CARDIAC BIOCHEMISTRY PANEL: Troponin-I: 4.8 ng/mL (Ref: < 0.04). CK-MB: 48 U/L (Ref: < 24). HbA1c: 7.8% (Ref: < 5.7). Serum Creatinine: 1.1 mg/dL (Ref: 0.7-1.3). Potassium: 4.4 mEq/L (Ref: 3.5-5.1). Hemoglobin: 13.6 g/dL.",
            ocr_confidence=0.95,
            extraction_status="completed",
            extraction_method="pdfplumber_table_extractor",
            extracted_char_count=2650
        )
        db.add(doc3)
        db.commit()
        db.refresh(doc1)
        db.refresh(doc2)
        db.refresh(doc3)

        print("Seeding extracted clinical data...")
        ext1 = ExtractedData(
            document_id=doc1.id,
            data_type="diagnosis",
            data={"entity": "Coronary Artery Disease - Triple Vessel Disease", "icd10": "I25.10", "severity": "severe"},
            confidence=0.96,
            verified_by_doctor=True,
            target_category="primary_diagnosis",
            acceptance_status="accepted",
            accepted_by="Dr. Rajesh Varma",
            original_text_snippet="Impression: Triple Vessel Disease (CAD-3VD). Recommended CABG."
        )
        ext2 = ExtractedData(
            document_id=doc2.id,
            data_type="echo_finding",
            data={"lvef_percent": 35, "method": "biplane Simpson", "rwma": "Anterior, anteroseptal hypokinesia", "diastolic_function": "Grade 1"},
            confidence=0.98,
            verified_by_doctor=True,
            target_category="diagnostic_findings",
            acceptance_status="accepted",
            accepted_by="Dr. Rajesh Varma",
            original_text_snippet="Left Ventricular Ejection Fraction (LVEF): 35% by biplane Simpson method."
        )
        ext3 = ExtractedData(
            document_id=doc3.id,
            data_type="lab_result",
            data={"test_name": "Troponin-I", "value": 4.8, "unit": "ng/mL", "flag": "HIGH", "reference": "< 0.04"},
            confidence=0.97,
            verified_by_doctor=True,
            target_category="lab_results",
            acceptance_status="accepted",
            accepted_by="Dr. Rajesh Varma",
            original_text_snippet="Troponin-I: 4.8 ng/mL (Ref: < 0.04)"
        )
        db.add_all([ext1, ext2, ext3])

        print("Seeding medications and reconciliation...")
        meds = [
            Medication(
                encounter_id=enc1.id,
                drug_name="Ecosprin 75mg",
                generic_name="Aspirin",
                dose="75 mg",
                frequency="OD (Once daily)",
                route="Oral",
                status="continued",
                reason_for_change="Post-CABG antiplatelet baseline therapy",
                source_document_id=doc1.id,
                verified_by_doctor=True
            ),
            Medication(
                encounter_id=enc1.id,
                drug_name="Brilinta 90mg",
                generic_name="Ticagrelor",
                dose="90 mg",
                frequency="BD (Twice daily)",
                route="Oral",
                status="new",
                reason_for_change="Dual antiplatelet therapy (DAPT) initiated post-revascularization",
                source_document_id=doc1.id,
                verified_by_doctor=True
            ),
            Medication(
                encounter_id=enc1.id,
                drug_name="Atorva 80mg",
                generic_name="Atorvastatin",
                dose="80 mg",
                frequency="HS (Nightly)",
                route="Oral",
                status="modified",
                previous_dose="40 mg HS",
                reason_for_change="High-intensity statin therapy escalated post-ACS",
                source_document_id=doc1.id,
                verified_by_doctor=True
            ),
            Medication(
                encounter_id=enc1.id,
                drug_name="Betaloc 50mg",
                generic_name="Metoprolol Succinate",
                dose="50 mg",
                frequency="BD (Twice daily)",
                route="Oral",
                status="continued",
                reason_for_change="Target heart rate 60-70 bpm, cardioprotection in reduced LVEF",
                source_document_id=doc1.id,
                verified_by_doctor=True
            ),
            Medication(
                encounter_id=enc1.id,
                drug_name="Cardace 5mg",
                generic_name="Ramipril",
                dose="5 mg",
                frequency="OD (Morning)",
                route="Oral",
                status="new",
                reason_for_change="ACE inhibitor started for LV remodeling (LVEF 35%) and hypertension",
                source_document_id=doc2.id,
                verified_by_doctor=True
            ),
        ]
        db.add_all(meds)

        print("Seeding longitudinal timeline events...")
        events = [
            TimelineEvent(
                encounter_id=enc1.id,
                event_datetime=datetime(2026, 9, 10, 10, 30),
                event_type="admission",
                title="Emergency Admission for NSTEMI",
                description="Admitted with acute retrosternal chest pain. ECG showed ST depressions in V3-V6. Troponin-I elevated at 4.8 ng/mL.",
                severity="critical"
            ),
            TimelineEvent(
                encounter_id=enc1.id,
                event_datetime=datetime(2026, 9, 11, 14, 0),
                event_type="procedure",
                title="Coronary Angiography (CAG)",
                description="Showed severe 3-vessel coronary artery disease with distal LM involvement. Heart team consensus for surgical revascularization.",
                severity="warning"
            ),
            TimelineEvent(
                encounter_id=enc1.id,
                event_datetime=datetime(2026, 9, 13, 8, 30),
                event_type="procedure",
                title="Coronary Artery Bypass Graft (CABG x 3)",
                description="Successful on-pump CABG: LIMA to LAD, SVG to OM1, SVG to PDA. Uneventful intra-operative course.",
                severity="info"
            ),
            TimelineEvent(
                encounter_id=enc1.id,
                event_datetime=datetime(2026, 9, 16, 11, 0),
                event_type="imaging",
                title="Post-op 2D Echocardiogram",
                description="LVEF 35-38%, well preserved right ventricular function. No pericardial effusion or mechanical complications.",
                severity="info"
            ),
            TimelineEvent(
                encounter_id=enc1.id,
                event_datetime=datetime(2026, 9, 18, 12, 0),
                event_type="discharge",
                title="Hemodynamically Stable Discharge",
                description="Patient mobilized, chest incision healthy, discharge medications reconciled with comprehensive DAPT instructions.",
                severity="info"
            )
        ]
        db.add_all(events)

        summary = DischargeSummary(
            encounter_id=enc1.id,
            version=1,
            status="draft",
            summary_type="discharge",
            llm_model="Claude-3.5-Sonnet / Med-Gemma-27B",
            llm_provider="Local Hybrid Inference",
            generation_time_seconds=3.4,
            flags_count=1
        )
        db.add(summary)
        db.commit()
        db.refresh(summary)

        enc1.discharge_summary_id = summary.id
        db.commit()

        # 11 Structured Sections
        sections_data = [
            (
                "primary_diagnosis",
                "Primary Diagnosis",
                "**Acute Coronary Syndrome — Non-ST Elevation Myocardial Infarction (NSTEMI)**\n- Severe Triple Vessel Coronary Artery Disease (CAD-3VD)\n- Status Post On-Pump Coronary Artery Bypass Graft Surgery (CABG x 3) on 13/09/2026",
                1,
                "critical",
                "text"
            ),
            (
                "secondary_diagnoses",
                "Secondary & Comorbid Diagnoses",
                "- Type 2 Diabetes Mellitus (HbA1c: 7.8%)\n- Essential Hypertension (Stage II)\n- Moderate Left Ventricular Systolic Dysfunction (LVEF 35% by Simpson's method)\n- Dyslipidemia",
                2,
                "high",
                "text"
            ),
            (
                "chief_complaints",
                "Chief Complaints & Admission Presentation",
                "58-year-old male with known history of DM and HTN presented with acute onset crushing retrosternal chest pain radiating to left arm and jaw, accompanied by profuse sweating and dyspnea (NYHA Class III) for 4 hours prior to admission.",
                3,
                "standard",
                "text"
            ),
            (
                "hospital_course",
                "Hospital Course & Clinical Summary",
                "Patient was admitted to ICCU and stabilized on dual antiplatelets, high-dose statins, and IV heparin. Emergency coronary angiography on 11/09/2026 revealed diffuse 3-vessel disease. Heart Team evaluated and proceeded with elective on-pump CABG on 13/09/2026 with triple grafting (LIMA-LAD, SVG-OM1, SVG-PDA). Post-operative recovery was smooth; extubated on Day 1, chest drains removed on Day 3, and mobilized comfortably.",
                4,
                "high",
                "text"
            ),
            (
                "surgical_procedures",
                "Procedures & Interventions",
                "- **Coronary Angiography (11/09/2026):** Radial access, severe 3-vessel disease.\n- **CABG x 3 (13/09/2026):** Median sternotomy, LIMA to LAD, SVG to OM1, SVG to PDA. Bypass time: 78 min, Cross-clamp time: 46 min.",
                5,
                "critical",
                "text"
            ),
            (
                "diagnostic_findings",
                "Cardiovascular Diagnostic Findings",
                "- **2D Echo (16/09/2026):** LVEF 35%, hypokinesia of anterior and anteroseptal walls, Grade 1 diastolic dysfunction, no mitral regurgitation, no pericardial effusion.\n- **ECG at Discharge:** Sinus rhythm, HR 72 bpm, Q waves in V1-V3, resolving ST changes.",
                6,
                "high",
                "text"
            ),
            (
                "lab_investigations",
                "Key Laboratory Investigations",
                "| Test Parameter | Admission Value | Discharge Value | Reference Range | Status |\n| :--- | :--- | :--- | :--- | :--- |\n| Troponin-I | 4.8 ng/mL | 0.12 ng/mL | < 0.04 ng/mL | Resolving |\n| CK-MB | 48 U/L | 16 U/L | < 24 U/L | Normal |\n| HbA1c | 7.8 % | — | < 5.7 % | Elevated |\n| Serum Creatinine | 1.1 mg/dL | 1.0 mg/dL | 0.7 - 1.3 mg/dL | Normal |\n| Serum Potassium | 4.4 mEq/L | 4.2 mEq/L | 3.5 - 5.1 mEq/L | Normal |\n| Hemoglobin | 13.6 g/dL | 11.8 g/dL | 13.0 - 17.0 g/dL | Mild Post-op |",
                7,
                "standard",
                "table"
            ),
            (
                "discharge_medications",
                "Discharge Medications & Instructions",
                "| Drug & Strength | Route | Frequency | Timing | Purpose / Notes |\n| :--- | :--- | :--- | :--- | :--- |\n| Tab. Ecosprin 75 mg | Oral | Once Daily (OD) | After Lunch | Antiplatelet (Lifelong) |\n| Tab. Brilinta 90 mg | Oral | Twice Daily (BD) | After Meals | Dual Antiplatelet (12 Months) |\n| Tab. Atorva 80 mg | Oral | Once Daily (HS) | Bedtime | Lipid Lowering / Statin |\n| Tab. Betaloc 50 mg | Oral | Twice Daily (BD) | Morning/Night | Heart Rate Control & LV Support |\n| Tab. Cardace 5 mg | Oral | Once Daily (OD) | Morning | ACE Inhibitor for LVEF 35% |\n| Tab. Glycomet GP 1 | Oral | Once Daily (OD) | Before Breakfast | Glycemic Control |",
                8,
                "critical",
                "table"
            ),
            (
                "discharge_vitals_exam",
                "Discharge Vitals & Physical Status",
                "Afebrile. BP: 128/78 mmHg, PR: 74/min regular, SpO2: 99% on room air. Sternal wound intact and healthy with absorbable sutures. No active bleeding, hematoma, or leg wound swelling.",
                9,
                "standard",
                "text"
            ),
            (
                "follow_up_instructions",
                "Follow-up & Emergency Warning Signs",
                "- **Cardiology OPD Review:** In 7 days (25/09/2026) with fasting blood sugar and ECG.\n- **Suture Check:** At local clinic in 10 days if required.\n- **Emergency Red Flags [VERIFY]:** Seek immediate emergency care if experiencing recurrent chest pain, severe breathlessness, fever > 100.5°F, wound discharge, or dizziness.",
                10,
                "critical",
                "text"
            ),
            (
                "lifestyle_rehab",
                "Dietary Advice & Cardiac Rehabilitation",
                "- Strict low-salt (< 3g/day), low-cholesterol diabetic cardiac diet.\n- Daily gentle walking for 15-20 minutes on flat surface; avoid lifting heavy weights (> 5 kg) for 6 weeks.\n- Strict smoking cessation and glycemic monitoring.",
                11,
                "standard",
                "text"
            )
        ]

        for key, title, content, sort_idx, priority, fmt in sections_data:
            flags = ["VERIFY_EMERGENCY_SIGNS"] if "VERIFY" in content else []
            sec = SummarySection(
                summary_id=summary.id,
                section_key=key,
                section_title=title,
                content=content,
                sort_order=sort_idx,
                priority=priority,
                section_format=fmt,
                flags=flags
            )
            db.add(sec)
            db.commit()
            db.refresh(sec)

            # Grounding link (UC-07)
            if key in ["primary_diagnosis", "surgical_procedures", "diagnostic_findings"]:
                link = EvidenceLink(
                    section_id=sec.id,
                    sentence_index=0,
                    source_document_id=doc1.id if key != "diagnostic_findings" else doc2.id,
                    page_number=1,
                    source_text="Direct clinical extraction from verified angiography and echocardiography reports.",
                    confidence=0.98
                )
                db.add(link)

        print("Seeding immutable audit logs...")
        audits = [
            AuditLog(
                actor="SYSTEM_PIPELINE",
                action="extract",
                entity_type="document",
                entity_id=doc1.id,
                description="Extracted 8 entities from Coronary_Angiography_Report_Apollo.pdf with 96% OCR confidence"
            ),
            AuditLog(
                actor="Dr. Rajesh Varma",
                action="verify",
                entity_type="extracted_data",
                entity_id=ext1.id,
                description="Doctor verified and accepted primary diagnosis entity"
            ),
            AuditLog(
                actor="Dr. Rajesh Varma",
                action="generate",
                entity_type="discharge_summary",
                entity_id=summary.id,
                description="Triggered AI discharge summary generation using Claude-3.5-Sonnet engine"
            ),
        ]
        db.add_all(audits)
        db.commit()

        print("Cardio demo database seeded successfully with full patient, encounters, extractions, summary, and audit records!")

    finally:
        db.close()

if __name__ == "__main__":
    seed_demo()
