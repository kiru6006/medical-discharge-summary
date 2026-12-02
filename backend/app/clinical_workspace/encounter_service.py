"""OPD/IPD encounter lifecycle, guarded transitions, OPD->IPD conversion & care team."""

import hashlib
import re
import uuid
from collections import defaultdict
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.config import settings
from app.models.db import (
    Patient,
    Encounter,
    Document,
    Medication,
    TimelineEvent,
    DischargeSummary,
    AuditLog,
)
from app.clinical_intelligence.models import ClinicalFact, ClinicalReportSummary
from app.clinical_workspace.constants import (
    OPD_TRANSITIONS,
    IPD_TRANSITIONS,
    CLINICAL_NOTE_TEMPLATES,
    PATIENT_360_CATEGORIES,
)
from app.clinical_workspace.models import (
    Organization,
    Department,
    HealthcareProfessional,
    CareTeamAssignment,
    InpatientAdmission,
    OutpatientConsultation,
    ClinicalNoteEntry,
)
from app.clinical_workspace.auth import (
    create_physician_session,
    get_authorized_patient_ids,
    assert_patient_access,
    assert_encounter_access,
)
from app.clinical_workspace.schemas import (
    ClinicianProfileResponse,
    PhysicianDashboardResponse,
    DirectoryPatientItem,
    DirectoryPatientsResponse,
    DuplicateCandidate,
    WorkspaceRegisterPatientRequest,
    CreateWorkspaceEncounterRequest,
    ConvertOPDToIPDRequest,
    DischargeEncounterRequest,
    CompleteOPDRequest,
    CareTeamAssignRequest,
    ClinicalNoteCreateRequest,
    ClinicalNoteAmendRequest,
)

from app.clinical_workspace.serializers import _utcnow


class EncounterServiceMixin:
    db: Session

    def create_encounter_for_patient(
        self,
        clinician: HealthcareProfessional,
        patient_ref: str,
        req: CreateWorkspaceEncounterRequest,
        allow_new_assignment: bool = False,
        commit: bool = True,
    ) -> Dict[str, Any]:
        patient = self._get_patient_by_ref(patient_ref)
        if not allow_new_assignment:
            assert_patient_access(self.db, clinician, patient)

        now = _utcnow()
        start_dt = req.start_date or date.today()
        assigned_id = req.assigned_physician_id or clinician.id
        assigned_prof = self.db.query(HealthcareProfessional).filter_by(id=assigned_id).first() or clinician
        is_ipd = req.encounter_mode.upper() == "IPD"

        enc = Encounter(
            patient_id=patient.id,
            organization_id=clinician.organization_id,
            department_id=clinician.department_id,
            primary_physician_id=assigned_prof.id,
            admission_date=start_dt,
            status="active",
            encounter_type="inpatient" if is_ipd else ("follow_up" if req.visit_type == "FOLLOW_UP" else "outpatient_consultation"),
            primary_diagnosis=req.documented_diagnosis,
            admitting_doctor=assigned_prof.display_name,
            department=req.department,
            reason_for_visit=req.reason_for_visit,
            chief_complaint=req.chief_complaint,
            clinical_status_code="ADMITTED" if is_ipd else "REGISTERED",
            started_at=now,
            data_source=patient.data_source or "MANUAL_ENTRY",
        )
        self.db.add(enc)
        self.db.flush()

        # Assign both target physician and creating clinician if distinct
        for p_id, role_lbl in {(assigned_prof.id, "primary_treating"), (clinician.id, "admitting" if is_ipd else "consulting")}:
            self.db.add(CareTeamAssignment(
                assignment_uid=f"CTA-{uuid.uuid4().hex[:10]}",
                patient_id=patient.id,
                encounter_id=enc.id,
                professional_id=p_id,
                role_in_encounter=role_lbl,
                access_scope="FULL_CLINICAL",
                assigned_at=now,
                status="ACTIVE",
            ))

        if is_ipd:
            self.db.add(InpatientAdmission(
                admission_uid=f"ADM-{uuid.uuid4().hex[:8].upper()}",
                encounter_id=enc.id,
                admission_datetime=now,
                admission_type=req.admission_type,
                reason_for_admission=req.reason_for_visit or req.chief_complaint,
                referring_physician=req.referring_physician,
                admitting_physician_id=clinician.id,
                treating_physician_id=assigned_prof.id,
                ward=req.ward or "Cardiology Ward A",
                room=req.room,
                bed=req.bed or "Bed-01",
                initial_assessment=req.initial_assessment,
                admission_status="ADMITTED",
            ))
        else:
            self.db.add(OutpatientConsultation(
                consultation_uid=f"OPD-{uuid.uuid4().hex[:8].upper()}",
                encounter_id=enc.id,
                consultation_datetime=now,
                visit_type=req.visit_type,
                consulting_physician_id=assigned_prof.id,
                referral_source=req.referral_source,
                chief_complaints=req.chief_complaint,
                consultation_reason=req.reason_for_visit,
                vitals_json=req.vitals_json,
                clinical_assessment=req.clinical_assessment,
                documented_diagnosis=req.documented_diagnosis,
                treatment_advice=req.treatment_advice,
                follow_up_date=req.follow_up_date,
                visit_status="REGISTERED",
            ))

        self.db.add(TimelineEvent(
            encounter_id=enc.id,
            event_datetime=now,
            event_type="admission",
            title=f"{'IPD Admission' if is_ipd else 'OPD Consultation'} Created",
            description=req.reason_for_visit or req.chief_complaint or req.department,
        ))
        if commit:
            self.db.commit()
        else:
            self.db.flush()
        self.db.refresh(enc)
        return self._serialize_encounter(enc)

    def convert_opd_to_ipd(
        self,
        clinician: HealthcareProfessional,
        opd_encounter_id: int,
        req: ConvertOPDToIPDRequest,
    ) -> Dict[str, Any]:
        """
        Section 11 & Scenario 4: OPD-to-IPD Conversion.
        1. Preserves original OPD encounter intact (never overwrites encounter_type!).
        2. Creates a NEW separate IPD encounter linked via `referring_encounter_id`.
        3. Retains permanent patient ID & copies CareTeam access without duplicating OPD clinical events.
        """
        opd_enc = self._get_encounter_or_404(opd_encounter_id)
        assert_encounter_access(self.db, clinician, opd_enc)
        if opd_enc.encounter_type == "inpatient":
            raise HTTPException(status_code=400, detail="Encounter is already an inpatient admission.")
        if (opd_enc.clinical_status_code or "") in {"CONVERTED_TO_IPD", "COMPLETED", "CANCELLED"}:
            raise HTTPException(
                status_code=409,
                detail=f"OPD encounter in terminal status '{opd_enc.clinical_status_code}' cannot be converted to IPD.",
            )

        now = _utcnow()
        opd_rec = self.db.query(OutpatientConsultation).filter_by(encounter_id=opd_enc.id).first()
        if opd_rec:
            opd_rec.visit_status = "CONVERTED_TO_IPD"
        opd_enc.clinical_status_code = "CONVERTED_TO_IPD"
        opd_enc.status = "discharged"
        opd_enc.ended_at = now

        treating_id = req.treating_physician_id or opd_enc.primary_physician_id or clinician.id
        treating_prof = self.db.query(HealthcareProfessional).filter_by(id=treating_id).first() or clinician

        ipd_enc = Encounter(
            patient_id=opd_enc.patient_id,
            organization_id=opd_enc.organization_id or clinician.organization_id,
            department_id=opd_enc.department_id or clinician.department_id,
            primary_physician_id=treating_prof.id,
            referring_encounter_id=opd_enc.id,  # Explicit OPD -> IPD linkage!
            admission_date=date.today(),
            status="active",
            encounter_type="inpatient",
            primary_diagnosis=opd_enc.primary_diagnosis,
            admitting_doctor=treating_prof.display_name,
            department=opd_enc.department,
            reason_for_visit=req.reason_for_admission,
            chief_complaint=opd_enc.chief_complaint,
            clinical_status_code="ADMITTED",
            started_at=now,
            data_source=opd_enc.data_source,
        )
        self.db.add(ipd_enc)
        self.db.flush()

        self.db.add(InpatientAdmission(
            admission_uid=f"ADM-{uuid.uuid4().hex[:8].upper()}",
            encounter_id=ipd_enc.id,
            admission_datetime=now,
            admission_type=req.admission_type,
            reason_for_admission=req.reason_for_admission,
            referring_physician=opd_enc.admitting_doctor,
            admitting_physician_id=clinician.id,
            treating_physician_id=treating_prof.id,
            ward=req.ward,
            room=req.room,
            bed=req.bed,
            initial_assessment=req.initial_assessment,
            admission_status="ADMITTED",
        ))

        # Copy active care team members to new IPD encounter
        existing_team = self.db.query(CareTeamAssignment).filter_by(encounter_id=opd_enc.id, status="ACTIVE").all()
        seen_profs = set()
        for ct in existing_team:
            seen_profs.add(ct.professional_id)
            self.db.add(CareTeamAssignment(
                assignment_uid=f"CTA-{uuid.uuid4().hex[:10]}",
                patient_id=ipd_enc.patient_id,
                encounter_id=ipd_enc.id,
                professional_id=ct.professional_id,
                role_in_encounter=ct.role_in_encounter,
                access_scope=ct.access_scope,
                assigned_at=now,
                status="ACTIVE",
            ))
        if clinician.id not in seen_profs:
            self.db.add(CareTeamAssignment(
                assignment_uid=f"CTA-{uuid.uuid4().hex[:10]}",
                patient_id=ipd_enc.patient_id,
                encounter_id=ipd_enc.id,
                professional_id=clinician.id,
                role_in_encounter="admitting",
                access_scope="FULL_CLINICAL",
                assigned_at=now,
                status="ACTIVE",
            ))

        self.db.add(TimelineEvent(
            encounter_id=ipd_enc.id,
            event_datetime=now,
            event_type="admission",
            title=f"Admitted from OPD Encounter #{opd_enc.id}",
            description=f"{req.reason_for_admission} ({req.ward} / {req.bed})",
        ))
        self.db.commit()
        self.db.refresh(opd_enc)
        self.db.refresh(ipd_enc)
        self.audit.log(
            actor=clinician.display_name,
            action="convert_opd_to_ipd",
            entity_type="encounter",
            entity_id=ipd_enc.id,
            description=f"Converted OPD #{opd_enc.id} to linked IPD #{ipd_enc.id}",
        )
        return {
            "preserved_opd_encounter": self._serialize_encounter(opd_enc),
            "new_ipd_encounter": self._serialize_encounter(ipd_enc),
        }

    def discharge_inpatient(
        self,
        clinician: HealthcareProfessional,
        encounter_id: int,
        req: DischargeEncounterRequest,
    ) -> Dict[str, Any]:
        enc = self._get_encounter_or_404(encounter_id)
        assert_encounter_access(self.db, clinician, enc)
        now = _utcnow()
        d_date = req.discharge_date or date.today()

        curr_code = enc.clinical_status_code or "ADMITTED"
        if enc.encounter_type != "inpatient":
            raise HTTPException(status_code=400, detail="Only inpatient encounters can be discharged.")
        if "DISCHARGED" not in IPD_TRANSITIONS.get(curr_code, set()):
            raise HTTPException(status_code=409, detail=f"Invalid IPD transition from {curr_code} to DISCHARGED")

        enc.discharge_date = d_date
        enc.status = "discharged"
        enc.clinical_status_code = "DISCHARGED"
        enc.ended_at = now

        adm = self.db.query(InpatientAdmission).filter_by(encounter_id=enc.id).first()
        if adm:
            adm.admission_status = "DISCHARGED"
            adm.discharge_condition = req.discharge_condition
            adm.discharge_advice = req.discharge_advice
            adm.follow_up_date = req.follow_up_date
            adm.discharged_at = now

        self.db.add(TimelineEvent(
            encounter_id=enc.id,
            event_datetime=now,
            event_type="discharge",
            title="Inpatient Discharged",
            description=f"Condition: {req.discharge_condition}. {req.discharge_advice or ''}".strip(),
        ))
        self.db.commit()
        self.db.refresh(enc)
        return self._serialize_encounter(enc)

    def complete_opd_consultation(
        self,
        clinician: HealthcareProfessional,
        encounter_id: int,
        req: CompleteOPDRequest,
    ) -> Dict[str, Any]:
        enc = self._get_encounter_or_404(encounter_id)
        assert_encounter_access(self.db, clinician, enc)
        now = _utcnow()

        opd = self.db.query(OutpatientConsultation).filter_by(encounter_id=enc.id).first()
        if opd:
            curr = opd.visit_status or "REGISTERED"
            target = req.visit_status
            if curr == "CONVERTED_TO_IPD":
                raise HTTPException(status_code=409, detail="OPD encounter already converted to IPD; it is read-only.")
            if curr != target and target not in OPD_TRANSITIONS.get(curr, set()):
                # Allow direct REGISTERED -> COMPLETED for single-step outpatient consult sign-off
                if not (curr == "REGISTERED" and target == "COMPLETED"):
                    raise HTTPException(status_code=400, detail=f"Invalid OPD status transition {curr} -> {target}")
            opd.visit_status = target
            if req.clinical_assessment is not None:
                opd.clinical_assessment = req.clinical_assessment
            if req.documented_diagnosis is not None:
                opd.documented_diagnosis = req.documented_diagnosis
                enc.primary_diagnosis = req.documented_diagnosis
            if req.treatment_advice is not None:
                opd.treatment_advice = req.treatment_advice
            if req.follow_up_date is not None:
                opd.follow_up_date = req.follow_up_date

        enc.clinical_status_code = req.visit_status
        if req.visit_status == "COMPLETED":
            enc.status = "discharged"
            enc.ended_at = now

        self.db.commit()
        self.db.refresh(enc)
        return self._serialize_encounter(enc)

    def assign_care_team_member(
        self,
        clinician: HealthcareProfessional,
        encounter_id: int,
        req: CareTeamAssignRequest,
    ) -> Dict[str, Any]:
        enc = self._get_encounter_or_404(encounter_id)
        assert_encounter_access(self.db, clinician, enc)

        target_prof = self.db.query(HealthcareProfessional).filter_by(id=req.professional_id, status="ACTIVE").first()
        if not target_prof:
            raise HTTPException(status_code=404, detail=f"HealthcareProfessional {req.professional_id} not found")
        if target_prof.organization_id != clinician.organization_id:
            raise HTTPException(status_code=403, detail="Cannot assign clinician from a different organization")

        existing = (
            self.db.query(CareTeamAssignment)
            .filter_by(encounter_id=enc.id, professional_id=target_prof.id, status="ACTIVE")
            .first()
        )
        if existing:
            existing.role_in_encounter = req.role_in_encounter
            existing.access_scope = req.access_scope
            existing.review_responsibility = req.review_responsibility
            self.db.commit()
            return self._serialize_assignment(existing)

        cta = CareTeamAssignment(
            assignment_uid=f"CTA-{uuid.uuid4().hex[:10]}",
            patient_id=enc.patient_id,
            encounter_id=enc.id,
            professional_id=target_prof.id,
            role_in_encounter=req.role_in_encounter,
            access_scope=req.access_scope,
            review_responsibility=req.review_responsibility,
            assigned_at=_utcnow(),
            status="ACTIVE",
        )
        self.db.add(cta)
        self.db.commit()
        self.db.refresh(cta)
        return self._serialize_assignment(cta)

    def list_care_team(self, clinician: HealthcareProfessional, encounter_id: int) -> List[Dict[str, Any]]:
        enc = self._get_encounter_or_404(encounter_id)
        assert_encounter_access(self.db, clinician, enc)
        rows = self.db.query(CareTeamAssignment).filter_by(encounter_id=enc.id, status="ACTIVE").all()
        return [self._serialize_assignment(r) for r in rows]

