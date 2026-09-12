from datetime import date, datetime, timedelta
from app.database import SessionLocal, Base, engine
from app.models.db import Patient, Encounter, Medication, TimelineEvent, Document
from app.services.audit_service import AuditService


def seed_demo_data():
    """Seed comprehensive cardiology demo records."""
    db = SessionLocal()
    audit = AuditService(db)

    # Ensure tables exist
    Base.metadata.create_all(bind=engine)

    try:
        # Check if already seeded
        existing = db.query(Patient).filter(Patient.mrn == "MRN-2024-001").first()
        if existing:
            print("Demo data already seeded. Skipping.")
            return

        print("Seeding cardiology patient records...")

        # 1. Patient: Ramesh Kumar (Post-PCI CAD)
        p1 = Patient(
            mrn="MRN-2024-001",
            name="Ramesh Kumar",
            age=62,
            gender="Male",
            date_of_birth=date(1964, 5, 12),
            blood_group="B+",
            phone="+91 98450 12345",
            email="ramesh.k@example.com",
            address="42, 3rd Cross, Indiranagar, Bengaluru - 560038",
            emergency_contact_name="Sunita Kumar (Wife)",
            emergency_contact_phone="+91 98450 12346"
        )
        db.add(p1)
        db.commit()
        db.refresh(p1)

        # Encounter 1 for Ramesh (May 2026 - Unstable Angina)
        enc1 = Encounter(
            patient_id=p1.id,
            admission_date=date(2026, 5, 10),
            discharge_date=date(2026, 5, 13),
            status="discharged",
            primary_diagnosis="Unstable Angina, Coronary Artery Disease (CAD)",
            secondary_diagnoses=["Essential Hypertension", "Dyslipidemia"],
            admitting_doctor="Dr. K. S. Sharma",
            department="Cardiology",
            notes="Conservative management. Advised elective CAG."
        )
        db.add(enc1)
        db.commit()
        db.refresh(enc1)

        # Meds for Enc 1
        db.add_all([
            Medication(encounter_id=enc1.id, drug_name="Ecosprin", generic_name="Aspirin", dose="75mg", frequency="OD", route="Oral", status="continued"),
            Medication(encounter_id=enc1.id, drug_name="Atorva", generic_name="Atorvastatin", dose="40mg", frequency="HS", route="Oral", status="continued"),
            Medication(encounter_id=enc1.id, drug_name="Metolar XR", generic_name="Metoprolol Succinate", dose="25mg", frequency="OD", route="Oral", status="continued"),
            Medication(encounter_id=enc1.id, drug_name="Telma", generic_name="Telmisartan", dose="40mg", frequency="OD", route="Oral", status="continued"),
        ])

        # Encounter 2 for Ramesh (Sep 2026 - Acute STEMI + Primary PCI to LAD)
        enc2 = Encounter(
            patient_id=p1.id,
            admission_date=date(2026, 9, 1),
            discharge_date=date(2026, 9, 5),
            status="summary_draft",
            primary_diagnosis="Acute Anterior Wall Myocardial Infarction (STEMI), CAD - Triple Vessel Disease",
            secondary_diagnoses=["Primary PCI to LAD with DES", "Type 2 Diabetes Mellitus", "Hypertension"],
            admitting_doctor="Dr. K. S. Sharma",
            department="Cardiology",
            notes="Successful primary PCI to proximal-mid LAD with 3.0 x 38mm Promus Premier DES. TIMI 3 flow restored."
        )
        db.add(enc2)
        db.commit()
        db.refresh(enc2)

        # Meds for Enc 2 (Discharge)
        db.add_all([
            Medication(encounter_id=enc2.id, drug_name="Ecosprin", generic_name="Aspirin", dose="150mg", frequency="OD", route="Oral", status="modified", previous_dose="75mg", reason_for_change="Post-PCI DAPT loading & maintenance"),
            Medication(encounter_id=enc2.id, drug_name="Brilinta", generic_name="Ticagrelor", dose="90mg", frequency="BD", route="Oral", status="new", reason_for_change="Potent P2Y12 inhibitor for STEMI PCI"),
            Medication(encounter_id=enc2.id, drug_name="Atorva", generic_name="Atorvastatin", dose="80mg", frequency="HS", route="Oral", status="modified", previous_dose="40mg", reason_for_change="High-intensity statin post-ACS"),
            Medication(encounter_id=enc2.id, drug_name="Metolar XR", generic_name="Metoprolol Succinate", dose="50mg", frequency="OD", route="Oral", status="modified", previous_dose="25mg", reason_for_change="Cardioprotection & HR control"),
            Medication(encounter_id=enc2.id, drug_name="Ramistar", generic_name="Ramipril", dose="2.5mg", frequency="OD", route="Oral", status="new", reason_for_change="LV dysfunction post-STEMI"),
            Medication(encounter_id=enc2.id, drug_name="Pantocid", generic_name="Pantoprazole", dose="40mg", frequency="OD BBF", route="Oral", status="new", reason_for_change="GI prophylaxis on DAPT"),
        ])

        # Timeline Events for Enc 2
        t0 = datetime(2026, 9, 1, 8, 30)
        db.add_all([
            TimelineEvent(encounter_id=enc2.id, event_datetime=t0, event_type="admission", title="Emergency Admission", description="Presented with acute crushing retrosternal chest pain and diaphoresis (duration 2 hrs).", severity="critical"),
            TimelineEvent(encounter_id=enc2.id, event_datetime=t0 + timedelta(minutes=25), event_type="lab", title="Cardiac Biomarkers", description="Troponin I: 3.4 ng/mL (High), CK-MB: 48 U/L.", severity="critical"),
            TimelineEvent(encounter_id=enc2.id, event_datetime=t0 + timedelta(hours=1, minutes=15), event_type="procedure", title="Primary PCI to LAD", description="Emergency coronary angiography: 95% thrombotic occlusion proximal LAD. Pre-dilatation followed by DES (3.0 x 38mm) deployment at 14 atm. Post TIMI 3 flow.", severity="info"),
            TimelineEvent(encounter_id=enc2.id, event_datetime=t0 + timedelta(hours=24), event_type="imaging", title="2D Echocardiogram", description="LVEF 45%, Hypokinesia of anterior and apical walls. Grade I diastolic dysfunction. No VSD/MR.", severity="warning"),
            TimelineEvent(encounter_id=enc2.id, event_datetime=datetime(2026, 9, 5, 11, 0), event_type="discharge", title="Discharge Approval", description="Hemodynamically stable, ambulating well, pain free. Discharge summary drafted.", severity="info"),
        ])

        # 2. Patient: Priya Sharma (RHD, Mitral Valve Disease)
        p2 = Patient(
            mrn="MRN-2024-015",
            name="Priya Sharma",
            age=55,
            gender="Female",
            date_of_birth=date(1971, 8, 20),
            blood_group="O+",
            phone="+91 98450 67890",
            email="priya.s@example.com",
            address="15, Ring Road, Jayanagar, Bengaluru - 560011"
        )
        db.add(p2)
        db.commit()
        db.refresh(p2)

        enc3 = Encounter(
            patient_id=p2.id,
            admission_date=date(2026, 8, 28),
            discharge_date=date(2026, 9, 2),
            status="summary_draft",
            primary_diagnosis="Rheumatic Heart Disease, Severe Mitral Stenosis, Atrial Fibrillation",
            secondary_diagnoses=["Congestive Cardiac Failure", "Pulmonary Arterial Hypertension"],
            admitting_doctor="Dr. K. S. Sharma",
            department="Cardiology"
        )
        db.add(enc3)
        db.commit()
        db.refresh(enc3)

        db.add_all([
            Medication(encounter_id=enc3.id, drug_name="Acitrom", generic_name="Nicoumalone", dose="2mg", frequency="OD", route="Oral", status="continued"),
            Medication(encounter_id=enc3.id, drug_name="Lanoxin", generic_name="Digoxin", dose="0.25mg", frequency="OD (5 days/wk)", route="Oral", status="continued"),
            Medication(encounter_id=enc3.id, drug_name="Dytor", generic_name="Torsemide", dose="20mg", frequency="OD", route="Oral", status="modified", previous_dose="10mg"),
            Medication(encounter_id=enc3.id, drug_name="Aldactone", generic_name="Spironolactone", dose="25mg", frequency="OD", route="Oral", status="continued"),
        ])

        # 3. Patient: Ahmed Khan (CHF, ICM)
        p3 = Patient(
            mrn="MRN-2024-023",
            name="Ahmed Khan",
            age=71,
            gender="Male",
            date_of_birth=date(1955, 3, 14),
            blood_group="A+",
            phone="+91 98450 54321",
            address="78, Mosque Road, Frazer Town, Bengaluru - 560005"
        )
        db.add(p3)
        db.commit()
        db.refresh(p3)

        enc4 = Encounter(
            patient_id=p3.id,
            admission_date=date(2026, 8, 30),
            discharge_date=date(2026, 9, 1),
            status="discharged",
            primary_diagnosis="Ischemic Cardiomyopathy, Acute Decompensated Heart Failure (NYHA Class III)",
            secondary_diagnoses=["Type 2 Diabetes Mellitus", "Chronic Kidney Disease Stage 3"],
            admitting_doctor="Dr. K. S. Sharma",
            department="Cardiology"
        )
        db.add(enc4)
        db.commit()
        db.refresh(enc4)

        # 4. Patient: Sunil Verma (Outpatient Walk-in Consultation / CAD Evaluation)
        p4 = Patient(
            mrn="MRN-2024-030",
            name="Sunil Verma",
            age=58,
            gender="Male",
            date_of_birth=date(1968, 2, 18),
            blood_group="O+",
            phone="+91 98450 99887",
            email="sunil.verma@example.com",
            address="102, Palm Meadows, Whitefield, Bengaluru - 560066",
            emergency_contact_name="Anjali Verma (Daughter)",
            emergency_contact_phone="+91 98450 99888",
            referring_doctor="Dr. V. Rao",
            referring_hospital="Apollo Hospitals, Chennai",
            insurance_provider="Star Health Insurance",
            insurance_policy_number="SH-CRD-2026-88992"
        )
        db.add(p4)
        db.commit()
        db.refresh(p4)

        enc5 = Encounter(
            patient_id=p4.id,
            encounter_type="outpatient",
            admission_date=date(2026, 9, 10),
            status="summary_draft",
            primary_diagnosis="Exertional Angina (CCS Class II), Suspected Ischemic Heart Disease",
            secondary_diagnoses=["Essential Hypertension", "Dyslipidemia"],
            admitting_doctor="Dr. K. S. Sharma",
            department="Cardiology",
            notes="Referred from Apollo Chennai with 3-month history of retrosternal discomfort on brisk walking."
        )
        db.add(enc5)
        db.commit()
        db.refresh(enc5)

        # Examination findings for Sunil Verma
        from app.models.db import ExaminationFindings
        exam4 = ExaminationFindings(
            encounter_id=enc5.id,
            heart_rate=76,
            bp_systolic=138,
            bp_diastolic=86,
            temperature=98.4,
            spo2=98.0,
            respiratory_rate=16,
            weight_kg=78.5,
            height_cm=172.0,
            bmi=26.5,
            heart_sounds="S1 S2 heard normally, regular rhythm",
            murmurs="No murmurs, clicks or rubs",
            jvp="Normal (< 3 cm above sternal angle)",
            pedal_edema="None",
            breath_sounds="Bilateral vesicular breath sounds",
            added_sounds="None",
            pallor=False,
            cyanosis=False,
            clubbing=False,
            lymphadenopathy=False,
            additional_findings="Conscious, oriented, moderately built, no acute distress. Bilateral peripheral pulses well felt."
        )
        db.add(exam4)

        # Medications for Sunil Verma
        db.add_all([
            Medication(encounter_id=enc5.id, drug_name="Ecosprin", generic_name="Aspirin", dose="75mg", frequency="OD", route="Oral", status="continued"),
            Medication(encounter_id=enc5.id, drug_name="Atorva", generic_name="Atorvastatin", dose="40mg", frequency="HS", route="Oral", status="continued"),
            Medication(encounter_id=enc5.id, drug_name="Telma", generic_name="Telmisartan", dose="40mg", frequency="OD", route="Oral", status="continued"),
            Medication(encounter_id=enc5.id, drug_name="Monotrate", generic_name="Isosorbide Mononitrate", dose="30mg", frequency="OD", route="Oral", status="new", reason_for_change="Anti-anginal symptom control"),
        ])

        # External Document for Sunil Verma
        doc_ext = Document(
            encounter_id=enc5.id,
            file_name="Apollo_Chennai_Echo_Report_Jul2026.pdf",
            file_path="data/documents/MRN-2024-030/5/Apollo_Chennai_Echo_Report_Jul2026.pdf",
            file_type="pdf",
            file_size_bytes=145200,
            page_count=2,
            document_type="2D Echocardiogram",
            source_hospital="Apollo Hospitals, Chennai",
            document_date=date(2026, 7, 15),
            is_external=True,
            ocr_confidence=0.98,
            extraction_status="completed",
            raw_text="APOLLO HOSPITALS CHENNAI\nDepartment of Cardiology\n2D ECHOCARDIOGRAM REPORT\nDate: 15-Jul-2026\nPatient: Sunil Verma, 58/M\n\nFINDINGS:\n- Left Ventricle: Normal cavity dimensions. LVEDD: 48 mm, LVESD: 32 mm.\n- Regional Wall Motion: Hypokinesia of basal inferior wall.\n- LVEF: 52%.\n- Valves: Mild mitral regurgitation. Aortic, tricuspid, pulmonary valves normal.\n- Pericardium: Normal. No effusion.\n- Conclusion: Mild LV systolic dysfunction (EF 52%), basal inferior hypokinesia."
        )
        db.add(doc_ext)

        # Timeline Event
        t_ext = datetime(2026, 9, 10, 10, 0)
        db.add_all([
            TimelineEvent(encounter_id=enc5.id, event_datetime=t_ext, event_type="admission", title="Outpatient Consultation", description="Walk-in consultation for chest discomfort evaluation. External Apollo Echo reviewed.", severity="info"),
            TimelineEvent(encounter_id=enc5.id, event_datetime=t_ext + timedelta(minutes=20), event_type="procedure", title="Physical Examination", description="BP 138/86, HR 76, BMI 26.5. Normal S1/S2, clear chest.", severity="info"),
        ])

        db.commit()
        print("Demo cardiology data seeded successfully!")

        # Log audit entry for seeding
        audit.log(
            actor="SYSTEM",
            action="create",
            entity_type="system",
            entity_id=1,
            description="Seeded realistic clinical demo data for 3 cardiology patients"
        )

    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_data()
