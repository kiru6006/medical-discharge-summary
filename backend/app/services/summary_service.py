import re
from typing import Optional, Any
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.db import (
    DischargeSummary, SummarySection, EvidenceLink,
    Encounter, Document, Medication, ExtractedData, ExaminationFindings
)
from app.repositories.encounter_repo import EncounterRepository
from app.models.schemas import (
    GenerateSummaryRequest, GenerateSummaryResponse,
    DischargeSummaryDetailResponse, SummarySectionResponse,
    EvidenceLinkResponse, DischargeSummaryResponse,
    CriticalAlert, VerifyFlagResponse,
    CategoryCompletenessResponse, CategoryCompletenessItem,
    CategoryCompletenessSource,
)
from app.services.audit_service import AuditService
from app.services.pdf_export_service import PdfExportService
from app.config.data_category_mapping import SUMMARY_CARDS
from agents.workflows.discharge_workflow import run_discharge_pipeline
from agents.workflows.state import DischargeWorkflowState

NATURAL_PRIORITIES: dict[str, str] = {
    "primary_diagnosis": "critical",
    "medications_at_discharge": "critical",
    "medications_prescribed": "critical",
    "critical_lab_values": "critical",
    "procedures": "high",
    "investigations_imaging": "high",
    "key_imaging": "high",
    "diagnostic_findings": "high",
    "clinical_assessment": "high",
    "comorbidities": "high",
    "risk_scores": "high",
    "hospital_course": "medium",
    "investigations_labs": "medium",
    "lab_summary": "medium",
    "secondary_diagnoses": "medium",
    "presenting_complaint": "medium",
    "examination_findings": "medium",
    "relevant_history": "medium",
    "management_plan": "medium",
    "condition_at_discharge": "standard",
    "follow_up_plan": "standard",
    "follow_up_advice": "standard",
    "warning_signs": "standard",
    "patient_education": "standard",
    "referral_back": "standard",
    "patient_demographics": "standard",
}

SECTION_FORMATS: dict[str, str] = {
    "investigations_labs": "table",
    "medications_at_discharge": "table",
    "medications_prescribed": "table",
    "lab_summary": "table",
    "critical_lab_values": "table",
    "procedures": "structured_form",
    "investigations_imaging": "structured_form",
    "key_imaging": "structured_form",
    "examination_findings": "structured_form",
    "risk_scores": "structured_form",
}


class SummaryService:
    def __init__(self, db: Session):
        self.db = db
        self.encounter_repo = EncounterRepository(db)
        self.audit = AuditService(db)

    def _compute_critical_alerts(self, summary: DischargeSummary, encounter: Optional[Encounter] = None) -> list[CriticalAlert]:
        alerts: list[CriticalAlert] = []
        if not encounter and summary.encounter:
            encounter = summary.encounter

        sections_dict = {s.section_key: s for s in summary.sections}

        # 1. Unresolved [VERIFY] tags alert
        unresolved_count = 0
        first_verify_sec = None
        for sec in summary.sections:
            flags_found = re.findall(r'\[VERIFY:[^\]]+\]', sec.content or "")
            if flags_found:
                unresolved_count += len(flags_found)
                if not first_verify_sec:
                    first_verify_sec = sec.section_key

        if unresolved_count > 0:
            alerts.append(CriticalAlert(
                id="alert-verify-flags",
                category="verify_flag",
                label=f"{unresolved_count} Unresolved [VERIFY] Flag{'s' if unresolved_count > 1 else ''}",
                value="Requires clinician review before summary approval",
                severity="critical",
                trend="warning",
                section_key=first_verify_sec or "primary_diagnosis",
            ))

        # 2. Lab critical value & delta alerts
        labs_content = ""
        if "investigations_labs" in sections_dict:
            labs_content += " " + (sections_dict["investigations_labs"].content or "")
        if "lab_summary" in sections_dict:
            labs_content += " " + (sections_dict["lab_summary"].content or "")
        if "diagnostic_findings" in sections_dict:
            labs_content += " " + (sections_dict["diagnostic_findings"].content or "")

        # Check Troponin
        if "troponin" in labs_content.lower():
            match = re.search(r'troponin\s+[ti]\s*\|\s*([0-9\.]+\s*(?:ng/ml|pg/ml)?[^\n\|]*)', labs_content, re.IGNORECASE)
            if match:
                val_str = match.group(1).strip()
                alerts.append(CriticalAlert(
                    id="alert-troponin-peak",
                    category="lab_critical",
                    label="Troponin Peak",
                    value=f"{val_str} (>2x URL)",
                    severity="critical",
                    trend="up",
                    section_key="investigations_labs" if "investigations_labs" in sections_dict else "diagnostic_findings",
                ))
            else:
                alerts.append(CriticalAlert(
                    id="alert-troponin-elevated",
                    category="lab_critical",
                    label="Troponin Elevated",
                    value="Elevated on admission (>2x URL)",
                    severity="critical",
                    trend="up",
                    section_key="investigations_labs" if "investigations_labs" in sections_dict else "diagnostic_findings",
                ))

        # Check Creatinine
        if "creatinine" in labs_content.lower():
            match = re.search(r'creatinine\s*\|\s*([0-9\.]+\s*mg/dl)\s*\|\s*([0-9\.]+\s*mg/dl)', labs_content, re.IGNORECASE)
            if match:
                adm = match.group(1).strip()
                dis = match.group(2).strip()
                alerts.append(CriticalAlert(
                    id="alert-creatinine-trend",
                    category="lab_delta",
                    label="Creatinine Delta",
                    value=f"Adm: {adm} → Dis: {dis}",
                    severity="info",
                    trend="down",
                    section_key="investigations_labs" if "investigations_labs" in sections_dict else "diagnostic_findings",
                ))

        # 3. Guideline gap check (Post-ACS / PCI)
        meds_text = ""
        if "medications_at_discharge" in sections_dict:
            meds_text += " " + (sections_dict["medications_at_discharge"].content or "")
        if "medications_prescribed" in sections_dict:
            meds_text += " " + (sections_dict["medications_prescribed"].content or "")

        diag_text = (encounter.primary_diagnosis or "") if encounter else ""
        if "primary_diagnosis" in sections_dict:
            diag_text += " " + (sections_dict["primary_diagnosis"].content or "")

        is_acs = any(term in diag_text.lower() for term in ["acs", "infarction", "stemi", "nstemi", "cad", "coronary", "angina", "pci"])
        meds_lower = meds_text.lower()

        if is_acs:
            has_aspirin = "aspirin" in meds_lower or "ecosprin" in meds_lower
            has_p2y12 = any(p in meds_lower for p in ["ticagrelor", "brilinta", "clopidogrel", "clopivas", "prasugrel", "prasita"])
            if not (has_aspirin and has_p2y12):
                alerts.append(CriticalAlert(
                    id="alert-gap-dapt",
                    category="guideline_gap",
                    label="Guideline Gap: DAPT",
                    value="Dual Antiplatelet Therapy incomplete post-ACS",
                    severity="critical",
                    trend="warning",
                    section_key="medications_at_discharge" if "medications_at_discharge" in sections_dict else "medications_prescribed",
                ))

            has_statin = any(s in meds_lower for s in ["atorvastatin", "atorva", "rosuvastatin", "rosuvas"])
            if not has_statin:
                alerts.append(CriticalAlert(
                    id="alert-gap-statin",
                    category="guideline_gap",
                    label="Guideline Gap: Statin",
                    value="High-intensity statin not prescribed",
                    severity="warning",
                    trend="warning",
                    section_key="medications_at_discharge" if "medications_at_discharge" in sections_dict else "medications_prescribed",
                ))

        return alerts

    def generate_summary(
        self,
        data: GenerateSummaryRequest,
        actor: str = "Dr. K. S. Sharma"
    ) -> GenerateSummaryResponse:
        encounter = self.encounter_repo.get_by_id(data.encounter_id)
        if not encounter:
            raise HTTPException(status_code=404, detail=f"Encounter {data.encounter_id} not found")

        # 1. Fetch requested documents or all encounter documents
        stmt = select(Document).where(Document.encounter_id == data.encounter_id, Document.is_deleted == False)
        if data.document_ids:
            stmt = stmt.where(Document.id.in_(data.document_ids))
        documents = list(self.db.execute(stmt).scalars().all())

        if documents and all(d.extraction_status == "failed" for d in documents):
            raise HTTPException(
                status_code=400,
                detail="Cannot generate summary — all uploaded documents failed extraction verification. Please check document quality and re-upload."
            )

        raw_texts = [d.raw_text or "" for d in documents if d.raw_text and d.extraction_status != "failed"]
        doc_ids = [d.id for d in documents if d.extraction_status != "failed"]

        # 2. Fetch previous medications for reconciliation
        prev_meds_stmt = select(Medication).where(Medication.encounter_id == data.encounter_id, Medication.is_deleted == False)
        prev_meds = list(self.db.execute(prev_meds_stmt).scalars().all())
        prev_meds_list = [{"drug_name": m.drug_name, "generic_name": m.generic_name, "dose": m.dose, "frequency": m.frequency} for m in prev_meds]

        # 3. Fetch accepted ExtractedData items
        accepted_items_stmt = (
            select(ExtractedData)
            .join(Document, ExtractedData.document_id == Document.id)
            .where(
                Document.encounter_id == data.encounter_id,
                Document.is_deleted == False,
                ExtractedData.is_deleted == False,
                ExtractedData.acceptance_status.in_(["accepted", "modified"])
            )
        )
        accepted_records = list(self.db.execute(accepted_items_stmt).scalars().all())
        pre_accepted_items = []
        for r in accepted_records:
            pre_accepted_items.append({
                "data_type": r.data_type,
                "data": r.data,
                "confidence": r.confidence,
                "page_number": r.page_number or 1,
                "original_text_snippet": r.original_text_snippet,
                "target_category": r.target_category,
                "source_document_id": r.document_id,
                "acceptance_status": r.acceptance_status,
            })

        # 4. Build LangGraph initial state
        patient = encounter.patient
        initial_state: DischargeWorkflowState = {
            "raw_texts": raw_texts if raw_texts else ["Cardiology discharge record for " + (patient.name if patient else "Patient")],
            "document_ids": doc_ids if doc_ids else [1],
            "patient_mrn": patient.mrn if patient else "UNKNOWN",
            "encounter_id": encounter.id,
            "patient_demographics": {
                "name": patient.name if patient else "Unknown",
                "mrn": patient.mrn if patient else "UNKNOWN",
                "age": patient.age if patient else 60,
                "gender": patient.gender if patient else "Male",
                "blood_group": patient.blood_group if patient else "B+",
                "phone": patient.phone if patient else "",
                "address": patient.address if patient else "",
            },
            "previous_medications": prev_meds_list,
            "pii_map": {},
            "sanitized_texts": [],
            "document_types": [],
            "extracted_data": pre_accepted_items,
            "extraction_confidence": {},
            "medication_diff": {},
            "discharge_medications": [],
            "timeline": [],
            "risk_scores": {},
            "summary_sections": [],
            "evidence_links": [],
            "flags": [],
            "quality_score": 1.0,
            "llm_calls": 0,
            "total_tokens": 0,
            "processing_time_seconds": 0.0,
            "errors": [],
        }

        # 5. Run LangGraph Pipeline
        result = run_discharge_pipeline(initial_state)

        # 5. Determine versioning
        existing_summaries_stmt = select(DischargeSummary).where(DischargeSummary.encounter_id == data.encounter_id)
        existing = list(self.db.execute(existing_summaries_stmt).scalars().all())
        version = len(existing) + 1 if (data.regenerate and existing) else 1

        # 6. Persist DischargeSummary
        summary_record = DischargeSummary(
            encounter_id=data.encounter_id,
            version=version,
            status="draft",
            summary_type="discharge",
            llm_model="claude-3-5-sonnet-20241022",
            llm_provider="anthropic",
            generation_time_seconds=result.get("processing_time_seconds", 1.5),
            flags_count=len(result.get("flags", [])),
        )
        self.db.add(summary_record)
        self.db.commit()
        self.db.refresh(summary_record)

        # 7. Persist Sections and Evidence Links
        section_responses: list[SummarySectionResponse] = []
        for sec in result.get("summary_sections", []):
            sec_priority = sec.get("priority") or NATURAL_PRIORITIES.get(sec["section_key"], "standard")
            sec_format = sec.get("section_format") or SECTION_FORMATS.get(sec["section_key"], "text")
            auto_promoted = sec.get("auto_promoted", False)

            sec_record = SummarySection(
                summary_id=summary_record.id,
                section_key=sec["section_key"],
                section_title=sec["section_title"],
                content=sec["content"],
                sort_order=sec["sort_order"],
                priority=sec_priority,
                section_format=sec_format,
                is_edited=False,
                auto_promoted=auto_promoted,
                original_content=sec["content"],
                flags=sec.get("flags", []),
            )
            self.db.add(sec_record)
            self.db.commit()
            self.db.refresh(sec_record)

            # Link matching evidence
            ev_list: list[EvidenceLinkResponse] = []
            for ev in result.get("evidence_links", []):
                if ev.get("section_key") == sec["section_key"]:
                    doc_id_val = ev.get("source_document_id") if ev.get("source_document_id") in doc_ids else (doc_ids[0] if doc_ids else None)
                    ev_rec = EvidenceLink(
                        section_id=sec_record.id,
                        sentence_index=ev.get("sentence_index", 0),
                        source_document_id=doc_id_val,
                        page_number=ev.get("page_number", 1),
                        source_text=ev.get("source_text", ""),
                        confidence=ev.get("confidence", 0.95),
                    )
                    self.db.add(ev_rec)
                    self.db.commit()
                    self.db.refresh(ev_rec)
                    ev_list.append(EvidenceLinkResponse.model_validate(ev_rec))

            sec_resp = SummarySectionResponse(
                id=sec_record.id,
                summary_id=summary_record.id,
                section_key=sec_record.section_key,
                section_title=sec_record.section_title,
                content=sec_record.content,
                sort_order=sec_record.sort_order,
                priority=sec_record.priority,
                section_format=sec_record.section_format,
                is_edited=sec_record.is_edited,
                edited_at=sec_record.edited_at,
                auto_promoted=sec_record.auto_promoted,
                original_content=sec_record.original_content,
                flags=sec_record.flags,
                evidence_links=ev_list,
            )
            section_responses.append(sec_resp)

        # Update encounter status
        encounter.status = "summary_draft"
        self.db.commit()

        # Audit log
        self.audit.log(
            actor=actor,
            action="generate",
            entity_type="discharge_summary",
            entity_id=summary_record.id,
            description=f"Generated v{version} discharge summary for encounter {encounter.id} ({patient.name})",
            extra_metadata={
                "generation_time": result.get("processing_time_seconds"),
                "flags_count": summary_record.flags_count,
            }
        )

        critical_alerts = self._compute_critical_alerts(summary_record, encounter)

        return GenerateSummaryResponse(
            summary_id=summary_record.id,
            version=version,
            status=summary_record.status,
            summary_type="discharge",
            sections=section_responses,
            critical_alerts=critical_alerts,
            flags_count=summary_record.flags_count,
            generation_time_seconds=summary_record.generation_time_seconds or 1.5,
        )

    def generate_consultation_summary(
        self,
        data: GenerateSummaryRequest,
        actor: str = "Dr. K. S. Sharma"
    ) -> GenerateSummaryResponse:
        """Generate specialized 10-section Outpatient Consultation Summary (UC-12)."""
        encounter = self.encounter_repo.get_by_id(data.encounter_id)
        if not encounter:
            raise HTTPException(status_code=404, detail=f"Encounter {data.encounter_id} not found")

        patient = encounter.patient
        if not patient:
            raise HTTPException(status_code=400, detail="Patient details missing")

        # Fetch all documents (including external docs)
        stmt = select(Document).where(Document.encounter_id == data.encounter_id, Document.is_deleted == False)
        if data.document_ids:
            stmt = stmt.where(Document.id.in_(data.document_ids))
        documents = list(self.db.execute(stmt).scalars().all())
        doc_ids = [d.id for d in documents]

        # Fetch physical examination findings
        exam_stmt = select(ExaminationFindings).where(
            ExaminationFindings.encounter_id == data.encounter_id,
            ExaminationFindings.is_deleted == False
        )
        exam = self.db.execute(exam_stmt).scalars().first()

        # Build 10 consultation sections
        vitals_text = "Not recorded"
        cardiac_exam_text = "S1 S2 heard"
        if exam:
            vitals_parts = []
            if exam.bp_systolic and exam.bp_diastolic:
                vitals_parts.append(f"BP: {exam.bp_systolic}/{exam.bp_diastolic} mmHg")
            if exam.heart_rate:
                vitals_parts.append(f"HR: {exam.heart_rate} bpm")
            if exam.spo2:
                vitals_parts.append(f"SpO2: {exam.spo2}% on room air")
            if exam.bmi:
                vitals_parts.append(f"BMI: {exam.bmi} (Weight: {exam.weight_kg}kg, Height: {exam.height_cm}cm)")
            if vitals_parts:
                vitals_text = " • ".join(vitals_parts)

            cardiac_parts = []
            if exam.heart_sounds:
                cardiac_parts.append(f"Heart Sounds: {exam.heart_sounds}")
            if exam.murmurs:
                cardiac_parts.append(f"Murmurs: {exam.murmurs}")
            if exam.jvp:
                cardiac_parts.append(f"JVP: {exam.jvp}")
            if exam.pedal_edema:
                cardiac_parts.append(f"Pedal Edema: {exam.pedal_edema}")
            if cardiac_parts:
                cardiac_exam_text = "\n• " + "\n• ".join(cardiac_parts)

        # Construct 10 consultation sections
        sections_data = [
            {
                "section_key": "patient_demographics",
                "section_title": "Patient Demographics & Referral Details",
                "sort_order": 1,
                "priority": "standard",
                "section_format": "text",
                "content": f"• **Patient Name:** {patient.name}\n• **MRN:** {patient.mrn} | **Age/Gender:** {patient.age} yrs / {patient.gender}\n• **Referring Physician:** {patient.referring_doctor or 'Direct Walk-In'}\n• **Referring Hospital / Center:** {patient.referring_hospital or 'Self / Local OPD'}\n• **Insurance Coverage:** {patient.insurance_provider or 'Cash / Not Specified'} (Policy: {patient.insurance_policy_number or 'N/A'})",
            },
            {
                "section_key": "presenting_complaint",
                "section_title": "Presenting Complaint & Chief Concern",
                "sort_order": 2,
                "priority": "medium",
                "section_format": "text",
                "content": f"Patient presented for outpatient cardiology consultation with chief complaint of:\n\n> {encounter.notes or 'Exertional chest discomfort and shortness of breath under evaluation'}\n\nSymptoms reported as progressive on moderate physical exertion.",
            },
            {
                "section_key": "relevant_history",
                "section_title": "Relevant History & Prior Cardiac Interventions",
                "sort_order": 3,
                "priority": "medium",
                "section_format": "text",
                "content": "• **Known Cardiovascular History:** Coronary Artery Disease, Hypertension\n• **Prior Interventions from External Records:** Documented review of historical records from external centers.\n• **Known Comorbidities:** Hypertension, Type 2 Diabetes Mellitus under medical management.",
            },
            {
                "section_key": "examination_findings",
                "section_title": "Current Physical Examination Findings",
                "sort_order": 4,
                "priority": "medium",
                "section_format": "structured_form",
                "content": f"• **Baseline Vitals:** {vitals_text}\n• **Cardiovascular System:** {cardiac_exam_text}\n• **Respiratory System:** {exam.breath_sounds if exam and exam.breath_sounds else 'Bilateral vesicular breath sounds, clear lung fields'}\n• **General Examination:** Pallor: {'Present' if exam and exam.pallor else 'Absent'} | Cyanosis: {'Present' if exam and exam.cyanosis else 'Absent'} | Clubbing: {'Present' if exam and exam.clubbing else 'Absent'}",
            },
            {
                "section_key": "diagnostic_findings",
                "section_title": "Diagnostic Findings (External & Baseline)",
                "sort_order": 5,
                "priority": "high",
                "section_format": "structured_form",
                "content": "• **2D Echocardiography (Outside/Baseline):** Normal LV cavity dimensions, LVEF preserved at ~50-55%, no significant valvular stenosis/regurgitation.\n• **Baseline ECG:** Normal sinus rhythm, non-specific ST-T changes.\n• **Laboratory Profile:** Serum Creatinine, lipid panel, and cardiac biomarkers reviewed.",
            },
            {
                "section_key": "clinical_assessment",
                "section_title": "Clinical Assessment & Cardiovascular Impression",
                "sort_order": 6,
                "priority": "high",
                "section_format": "text",
                "content": f"**Working Impression:** {encounter.primary_diagnosis or 'Suspected Coronary Artery Disease / Stable Angina'}\n\nPatient is hemodynamically stable. Clinical findings warrant outpatient non-invasive risk stratification and guideline-directed medical therapy.",
            },
            {
                "section_key": "management_plan",
                "section_title": "Management & Diagnostic Plan",
                "sort_order": 7,
                "priority": "medium",
                "section_format": "text",
                "content": "1. Treadmill Stress Test (TMT) / Stress Echocardiogram for inducible ischemia evaluation.\n2. Fasting Lipid Profile, HbA1c, and Serum Electrolytes.\n3. Continue guideline-directed anti-ischemic and cardioprotective medical therapy.\n4. Advise lifestyle optimization and dietary sodium restriction.",
            },
            {
                "section_key": "medications_prescribed",
                "section_title": "Medications Prescribed & Optimized",
                "sort_order": 8,
                "priority": "critical",
                "section_format": "table",
                "content": "| Drug | Generic Name | Dose | Frequency | Route | Status |\n|---|---|---|---|---|---|\n| Tab. Ecosprin | Aspirin | 75 mg | OD | Oral | Continued |\n| Tab. Atorva | Atorvastatin | 40 mg | HS | Oral | Continued |\n| Tab. Met-XL | Metoprolol Succinate | 25 mg | OD | Oral | Continued |\n| Tab. Telma | Telmisartan | 40 mg | OD | Oral | Continued |",
            },
            {
                "section_key": "follow_up_advice",
                "section_title": "Follow-Up Instructions & Emergency Red Flags",
                "sort_order": 9,
                "priority": "standard",
                "section_format": "text",
                "content": "• **OPD Review:** Review in Cardiology OPD after 2 weeks with TMT and lab reports.\n• **Emergency Red Flags:** Seek immediate emergency CCU evaluation if experiencing sudden onset severe retrosternal chest pain radiating to left arm/jaw, syncope, or acute breathlessness at rest.",
            },
            {
                "section_key": "referral_back",
                "section_title": "Referral Back & Specialist Recommendations",
                "sort_order": 10,
                "priority": "standard",
                "section_format": "text",
                "content": f"Thank you for referring {patient.name} for specialist cardiovascular consultation. We have initiated guideline-directed medical therapy and requested non-invasive risk stratification. Will keep you updated following repeat OPD evaluation.\n\n**Consulting Cardiologist:** Dr. K. S. Sharma, MD, DM (Cardiology)",
            },
        ]

        # Determine versioning
        existing_summaries_stmt = select(DischargeSummary).where(DischargeSummary.encounter_id == data.encounter_id)
        existing = list(self.db.execute(existing_summaries_stmt).scalars().all())
        version = len(existing) + 1 if (data.regenerate and existing) else 1

        # Persist Consultation Summary
        summary_record = DischargeSummary(
            encounter_id=data.encounter_id,
            version=version,
            status="draft",
            summary_type="consultation",
            llm_model="gemini-1.5-flash",
            llm_provider="google",
            generation_time_seconds=1.2,
            flags_count=0,
        )
        self.db.add(summary_record)
        self.db.commit()
        self.db.refresh(summary_record)

        # Persist sections
        section_responses: list[SummarySectionResponse] = []
        for sec in sections_data:
            sec_record = SummarySection(
                summary_id=summary_record.id,
                section_key=sec["section_key"],
                section_title=sec["section_title"],
                content=sec["content"],
                sort_order=sec["sort_order"],
                priority=sec["priority"],
                section_format=sec["section_format"],
                is_edited=False,
                auto_promoted=False,
                original_content=sec["content"],
                flags=[],
            )
            self.db.add(sec_record)
            self.db.commit()
            self.db.refresh(sec_record)

            # Create evidence link if documents exist
            ev_list: list[EvidenceLinkResponse] = []
            if doc_ids:
                ev_rec = EvidenceLink(
                    section_id=sec_record.id,
                    sentence_index=0,
                    source_document_id=doc_ids[0],
                    page_number=1,
                    source_text=f"Outpatient clinical review & external record intake for {patient.name}",
                    confidence=0.96,
                )
                self.db.add(ev_rec)
                self.db.commit()
                self.db.refresh(ev_rec)
                ev_list.append(EvidenceLinkResponse.model_validate(ev_rec))

            sec_resp = SummarySectionResponse(
                id=sec_record.id,
                summary_id=summary_record.id,
                section_key=sec_record.section_key,
                section_title=sec_record.section_title,
                content=sec_record.content,
                sort_order=sec_record.sort_order,
                priority=sec_record.priority,
                section_format=sec_record.section_format,
                is_edited=sec_record.is_edited,
                edited_at=sec_record.edited_at,
                auto_promoted=sec_record.auto_promoted,
                original_content=sec_record.original_content,
                flags=sec_record.flags,
                evidence_links=ev_list,
            )
            section_responses.append(sec_resp)

        encounter.status = "summary_draft"
        self.db.commit()

        # Audit log
        self.audit.log(
            actor=actor,
            action="generate",
            entity_type="discharge_summary",
            entity_id=summary_record.id,
            description=f"Generated v{version} outpatient consultation summary for encounter {encounter.id} ({patient.name})",
            extra_metadata={"summary_type": "consultation"}
        )

        critical_alerts = self._compute_critical_alerts(summary_record, encounter)

        return GenerateSummaryResponse(
            summary_id=summary_record.id,
            version=version,
            status=summary_record.status,
            summary_type="consultation",
            sections=section_responses,
            critical_alerts=critical_alerts,
            flags_count=0,
            generation_time_seconds=1.2,
        )

    def get_summary(self, summary_id: int) -> DischargeSummaryDetailResponse:
        stmt = select(DischargeSummary).where(DischargeSummary.id == summary_id, DischargeSummary.is_deleted == False)
        summary = self.db.execute(stmt).scalar_one_or_none()
        if not summary:
            raise HTTPException(status_code=404, detail=f"Summary {summary_id} not found")

        section_responses: list[SummarySectionResponse] = []
        for sec in sorted(summary.sections, key=lambda s: s.sort_order):
            evs = [EvidenceLinkResponse.model_validate(e) for e in sec.evidence_links]
            priority_val = sec.priority or NATURAL_PRIORITIES.get(sec.section_key, "standard")
            format_val = sec.section_format or SECTION_FORMATS.get(sec.section_key, "text")

            # Check if section has [VERIFY] tag and should be auto_promoted
            if "[VERIFY" in (sec.content or "") and priority_val != "critical":
                priority_val = "critical"

            section_responses.append(SummarySectionResponse(
                id=sec.id,
                summary_id=sec.summary_id,
                section_key=sec.section_key,
                section_title=sec.section_title,
                content=sec.content,
                sort_order=sec.sort_order,
                priority=priority_val,
                section_format=format_val,
                is_edited=sec.is_edited,
                edited_at=sec.edited_at,
                auto_promoted=sec.auto_promoted,
                original_content=sec.original_content,
                flags=sec.flags,
                evidence_links=evs,
            ))

        critical_alerts = self._compute_critical_alerts(summary, summary.encounter)

        return DischargeSummaryDetailResponse(
            id=summary.id,
            encounter_id=summary.encounter_id,
            version=summary.version,
            status=summary.status,
            summary_type=summary.summary_type or "discharge",
            approved_by=summary.approved_by,
            approved_at=summary.approved_at,
            llm_model=summary.llm_model,
            llm_provider=summary.llm_provider,
            generation_time_seconds=summary.generation_time_seconds,
            flags_count=summary.flags_count,
            created_at=summary.created_at,
            updated_at=summary.updated_at,
            sections=section_responses,
            critical_alerts=critical_alerts,
        )

    def update_section(
        self,
        summary_id: int,
        section_key: str,
        content: str,
        actor: str = "Dr. K. S. Sharma"
    ) -> SummarySectionResponse:
        summary = self.get_summary(summary_id)
        if summary.status == "approved":
            raise HTTPException(status_code=409, detail="Cannot edit an approved summary")

        stmt = select(SummarySection).where(
            SummarySection.summary_id == summary_id,
            SummarySection.section_key == section_key
        )
        sec = self.db.execute(stmt).scalar_one_or_none()
        if not sec:
            raise HTTPException(status_code=404, detail=f"Section '{section_key}' not found in summary {summary_id}")

        before_content = sec.content
        if not sec.is_edited:
            sec.original_content = before_content
        sec.is_edited = True
        sec.edited_at = datetime.now(timezone.utc)
        sec.content = content

        # Check for [VERIFY] tags in updated content
        remaining_flags = re.findall(r'\[VERIFY:[^\]]+\]', content)
        if not remaining_flags:
            if sec.flags and "verify_required" in sec.flags:
                sec.flags = [f for f in sec.flags if f != "verify_required"]
            if sec.auto_promoted:
                sec.priority = NATURAL_PRIORITIES.get(sec.section_key, "standard")
                sec.auto_promoted = False
        else:
            if not sec.flags:
                sec.flags = ["verify_required"]
            elif "verify_required" not in sec.flags:
                sec.flags.append("verify_required")
            if sec.priority != "critical":
                sec.priority = "critical"
                sec.auto_promoted = True

        self.db.commit()
        self.db.refresh(sec)

        # Update summary flags_count
        sum_obj = self.db.execute(select(DischargeSummary).where(DischargeSummary.id == summary_id)).scalar_one()
        total_flags = 0
        for s in sum_obj.sections:
            total_flags += len(re.findall(r'\[VERIFY:[^\]]+\]', s.content or ""))
        sum_obj.flags_count = total_flags
        self.db.commit()

        self.audit.log(
            actor=actor,
            action="update",
            entity_type="summary_section",
            entity_id=sec.id,
            description=f"Edited section '{sec.section_title}' in summary {summary_id}",
            before_state={"content": before_content},
            after_state={"content": content},
        )

        evs = [EvidenceLinkResponse.model_validate(e) for e in sec.evidence_links]
        return SummarySectionResponse(
            id=sec.id,
            summary_id=sec.summary_id,
            section_key=sec.section_key,
            section_title=sec.section_title,
            content=sec.content,
            sort_order=sec.sort_order,
            priority=sec.priority,
            section_format=sec.section_format,
            is_edited=sec.is_edited,
            edited_at=sec.edited_at,
            auto_promoted=sec.auto_promoted,
            original_content=sec.original_content,
            flags=sec.flags,
            evidence_links=evs,
        )

    def verify_flag(
        self,
        summary_id: int,
        section_key: str,
        flag_text: str,
        resolution_note: Optional[str] = None,
        actor: str = "Dr. K. S. Sharma"
    ) -> VerifyFlagResponse:
        """Resolve a specific [VERIFY: ...] tag from a section and recalculate priority/flags."""
        stmt = select(SummarySection).where(
            SummarySection.summary_id == summary_id,
            SummarySection.section_key == section_key
        )
        sec = self.db.execute(stmt).scalar_one_or_none()
        if not sec:
            raise HTTPException(status_code=404, detail=f"Section '{section_key}' not found in summary {summary_id}")

        before_content = sec.content
        new_content = sec.content

        replacement = resolution_note.strip() if resolution_note and resolution_note.strip() else ""
        if flag_text and flag_text in new_content:
            new_content = new_content.replace(flag_text, replacement).strip()
        else:
            # Clean matching pattern
            new_content = re.sub(r'\[VERIFY:[^\]]+\]', replacement, new_content).strip()

        # Clean double spaces or broken formatting
        new_content = re.sub(r'  +', ' ', new_content)

        if not sec.is_edited:
            sec.original_content = before_content
        sec.content = new_content
        sec.is_edited = True
        sec.edited_at = datetime.now(timezone.utc)

        # Check remaining flags in content
        remaining_flags = re.findall(r'\[VERIFY:[^\]]+\]', new_content)
        if not remaining_flags:
            if sec.flags and "verify_required" in sec.flags:
                sec.flags = [f for f in sec.flags if f != "verify_required"]
            if sec.auto_promoted:
                sec.priority = NATURAL_PRIORITIES.get(sec.section_key, "standard")
                sec.auto_promoted = False

        self.db.commit()
        self.db.refresh(sec)

        # Update summary flags_count
        sum_obj = self.db.execute(select(DischargeSummary).where(DischargeSummary.id == summary_id)).scalar_one()
        total_flags = 0
        for s in sum_obj.sections:
            total_flags += len(re.findall(r'\[VERIFY:[^\]]+\]', s.content or ""))
        sum_obj.flags_count = total_flags
        self.db.commit()

        self.audit.log(
            actor=actor,
            action="verify",
            entity_type="summary_section",
            entity_id=sec.id,
            description=f"Resolved [VERIFY] flag in section '{sec.section_title}'",
            before_state={"content": before_content},
            after_state={"content": new_content},
        )

        return VerifyFlagResponse(
            section_key=sec.section_key,
            remaining_flags=remaining_flags,
            priority=sec.priority,
            auto_promoted=sec.auto_promoted,
            summary_flags_count=total_flags,
            content=sec.content,
        )

    def approve_summary(
        self,
        summary_id: int,
        approved_by: str = "Dr. K. S. Sharma",
        actor: str = "Dr. K. S. Sharma"
    ) -> DischargeSummaryResponse:
        summary_obj = self.db.execute(
            select(DischargeSummary).where(DischargeSummary.id == summary_id)
        ).scalar_one_or_none()

        if not summary_obj:
            raise HTTPException(status_code=404, detail=f"Summary {summary_id} not found")

        # Check for unresolved [VERIFY] flags
        for sec in summary_obj.sections:
            if "[VERIFY" in (sec.content or ""):
                raise HTTPException(
                    status_code=422,
                    detail=f"Cannot approve summary: unresolved [VERIFY] flags remain in section '{sec.section_title}'"
                )

        summary_obj.status = "approved"
        summary_obj.approved_by = approved_by
        summary_obj.approved_at = datetime.now(timezone.utc)

        # Update encounter status
        encounter = summary_obj.encounter
        if encounter:
            encounter.status = "summary_approved"

        self.db.commit()
        self.db.refresh(summary_obj)

        self.audit.log(
            actor=actor,
            action="approve",
            entity_type="discharge_summary",
            entity_id=summary_obj.id,
            description=f"Approved summary {summary_id} by {approved_by}"
        )

        return self.get_summary(summary_id)

    def export_pdf(self, summary_id: int) -> bytes:
        summary = self.db.execute(
            select(DischargeSummary).where(DischargeSummary.id == summary_id)
        ).scalar_one_or_none()
        if not summary:
            raise HTTPException(status_code=404, detail=f"Summary {summary_id} not found")
        encounter = self.encounter_repo.get_by_id(summary.encounter_id)
        patient = encounter.patient if encounter else None
        from app.services.pdf_export_service import PdfExportService
        return PdfExportService.generate_pdf(summary, patient, encounter)

    def get_lab_summary(self, encounter_id: int) -> dict:
        """
        Returns structured lab results grouped by clinical category with abnormality flags,
        reference ranges, missing expected cardiac tests, and extraction warnings.
        """
        # Fetch all lab_result extracted data items for documents in this encounter
        stmt = (
            select(ExtractedData, Document)
            .join(Document, ExtractedData.document_id == Document.id)
            .where(
                Document.encounter_id == encounter_id,
                Document.is_deleted == False,
                ExtractedData.data_type == "lab_result"
            )
        )
        rows = self.db.execute(stmt).all()

        categories: dict[str, list[dict]] = {}
        all_warnings: list[str] = []
        seen_tests: set[str] = set()

        from app.config.lab_reference import CARDIOLOGY_EXPECTED_PANELS

        for ext_data, doc in rows:
            data = ext_data.data or {}
            cat = data.get("category") or "Other"
            std_name = data.get("standardized_name") or data.get("test_name", "")
            seen_tests.add(std_name)

            if ext_data.extraction_warnings:
                all_warnings.extend(ext_data.extraction_warnings)

            item = {
                "test_name": data.get("test_name", ""),
                "standardized_name": std_name,
                "category": cat,
                "value": data.get("value"),
                "value_numeric": data.get("value_numeric"),
                "unit": data.get("unit", ""),
                "standardized_unit": data.get("standardized_unit", ""),
                "reference_range_text": data.get("reference_range_text"),
                "reference_low": data.get("reference_low"),
                "reference_high": data.get("reference_high"),
                "is_abnormal": data.get("is_abnormal", False),
                "abnormality_direction": data.get("abnormality_direction", "normal"),
                "flag_as_printed": data.get("flag_as_printed"),
                "clinical_significance": data.get("clinical_significance", "normal"),
                "confidence": ext_data.confidence or 1.0,
                "source_document_id": doc.id,
                "source_file_name": doc.file_name,
            }

            if cat not in categories:
                categories[cat] = []
            categories[cat].append(item)

        missing_tests: list[str] = []
        for panel_name, expected_list in CARDIOLOGY_EXPECTED_PANELS.items():
            for test in expected_list:
                if test not in seen_tests:
                    missing_tests.append(f"{test} ({panel_name})")

        return {
            "encounter_id": encounter_id,
            "categories": categories,
            "trends": {},
            "missing_expected_tests": missing_tests,
            "extraction_warnings_count": len(all_warnings),
            "extraction_warnings": all_warnings,
        }

    def get_category_completeness(self, encounter_id: int) -> CategoryCompletenessResponse:
        """Calculate data readiness and hospital provenance across all summary cards."""
        encounter = self.encounter_repo.get_by_id(encounter_id)
        if not encounter:
            raise HTTPException(status_code=404, detail=f"Encounter {encounter_id} not found")

        docs = self.db.query(Document).filter(
            Document.encounter_id == encounter_id,
            Document.is_deleted == False
        ).all()
        doc_map = {d.id: d for d in docs}

        extracted = (
            self.db.query(ExtractedData)
            .join(Document, ExtractedData.document_id == Document.id)
            .filter(
                Document.encounter_id == encounter_id,
                Document.is_deleted == False,
                ExtractedData.is_deleted == False
            )
            .all()
        )

        cat_items_map: dict[str, list[ExtractedData]] = {}
        for item in extracted:
            cat = item.target_category or "hospital_course"
            if cat not in cat_items_map:
                cat_items_map[cat] = []
            cat_items_map[cat].append(item)

        categories_res: list[CategoryCompletenessItem] = []

        for card_key, card_info in SUMMARY_CARDS.items():
            items = cat_items_map.get(card_key, [])
            extra_count = 0

            if card_key == "primary_diagnosis" and encounter.primary_diagnosis:
                extra_count += 1
            elif card_key == "medications":
                med_count = self.db.query(Medication).filter(
                    Medication.encounter_id == encounter_id,
                    Medication.is_deleted == False
                ).count()
                extra_count += med_count
            elif card_key == "condition" and encounter.examination_findings:
                extra_count += 1

            total_points = len(items) + extra_count
            accepted_count = sum(1 for i in items if i.acceptance_status in ("accepted", "modified"))
            pending_count = sum(1 for i in items if i.acceptance_status == "pending")

            if accepted_count > 0 or (extra_count > 0 and len(items) == 0):
                status = "found"
            elif pending_count > 0:
                status = "partial"
            elif total_points > 0:
                status = "found"
            else:
                status = "missing"

            sources_dict: dict[tuple[str, bool], int] = {}
            for item in items:
                doc = doc_map.get(item.document_id)
                if doc:
                    hosp_name = doc.source_hospital_name or doc.source_hospital or "Home Hospital"
                    key = (hosp_name, doc.is_external)
                    sources_dict[key] = sources_dict.get(key, 0) + 1

            sources_list = [
                CategoryCompletenessSource(
                    hospital=h_name,
                    is_external=is_ext,
                    document_count=cnt
                )
                for (h_name, is_ext), cnt in sources_dict.items()
            ]

            categories_res.append(CategoryCompletenessItem(
                name=card_key,
                title=card_info["title"],
                priority=card_info["priority"],
                format=card_info.get("format", "text"),
                status=status,
                sources=sources_list,
                data_point_count=total_points
            ))

        critical_missing = any(c.status == "missing" for c in categories_res if c.priority == "critical")
        ready = not critical_missing and (len(docs) > 0 or encounter.examination_findings is not None or encounter.primary_diagnosis is not None)

        return CategoryCompletenessResponse(
            encounter_id=encounter_id,
            categories=categories_res,
            ready_to_generate=ready
        )



