"""
REST API Routes for HIS Physician Authentication, Physician Dashboard, Authorized Patient Directory,
Duplicate-Guarded Registration, IPD/OPD Management, OPD-to-IPD Conversion, CareTeam Assignments,
Patient 360° Workspace, Manual Clinical Notes & Amendments, and Dataset Imports.
"""

from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.clinical_workspace.constants import CLINICAL_NOTE_TEMPLATES, PATIENT_360_CATEGORIES
from app.clinical_workspace.models import HealthcareProfessional, DatasetImportRecord
from app.clinical_workspace.auth import resolve_clinician_from_header
from app.clinical_workspace.schemas import (
    LoginRequest,
    LoginResponse,
    ClinicianProfileResponse,
    PhysicianDashboardResponse,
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
    DatasetImportRequest,
)
from app.clinical_workspace.service import ClinicalWorkspaceService
from app.imports import (
    DATASET_CATALOG,
    import_uci_heart_csv,
    import_synthea_patients_csv,
    import_fhir_bundle_json,
)

router = APIRouter(tags=["HIS Clinical Workspace & Patient 360"])


# ---------------------------------------------------------------------------
# Authentication & Clinician Identity
# ---------------------------------------------------------------------------
@router.get("/auth/demo-accounts")
def get_demo_accounts(db: Session = Depends(get_db)):
    return ClinicalWorkspaceService(db).list_demo_accounts()


@router.post("/auth/login", response_model=LoginResponse)
def login_clinician(req: LoginRequest, db: Session = Depends(get_db)):
    return ClinicalWorkspaceService(db).login(req.username, req.demo_pin)


@router.get("/physicians/me", response_model=ClinicianProfileResponse)
def get_current_physician_profile(
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).build_clinician_profile(clinician)


@router.get("/physicians/me/dashboard", response_model=PhysicianDashboardResponse)
def get_physician_dashboard(
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).get_dashboard(clinician)


@router.get("/physicians/me/patients", response_model=DirectoryPatientsResponse)
def get_physician_patients_directory(
    search: Optional[str] = Query(None),
    scope: str = Query("all"),
    department: Optional[str] = Query(None),
    data_source: Optional[str] = Query(None),
    has_documents: Optional[bool] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).list_directory_patients(
        clinician=clinician,
        search=search,
        scope=scope,
        department=department,
        data_source=data_source,
        has_documents=has_documents,
        page=page,
        page_size=page_size,
    )


# ---------------------------------------------------------------------------
# Duplicate Check & Patient Registration
# ---------------------------------------------------------------------------
@router.get("/workspace/patients/check-duplicates", response_model=list[DuplicateCandidate])
def check_patient_duplicates(
    name: Optional[str] = Query(None),
    phone: Optional[str] = Query(None),
    mrn: Optional[str] = Query(None),
    date_of_birth: Optional[date] = Query(None),
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).check_duplicate_patients(
        clinician=clinician,
        name=name,
        phone=phone,
        mrn=mrn,
        date_of_birth=date_of_birth,
    )


@router.post("/workspace/patients/register", status_code=status.HTTP_201_CREATED)
def register_workspace_patient(
    req: WorkspaceRegisterPatientRequest,
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).register_patient_or_encounter(clinician, req)


# ---------------------------------------------------------------------------
# Encounter Management: New OPD/IPD, Convert OPD->IPD, Discharge, Complete, CareTeam
# ---------------------------------------------------------------------------
@router.post("/workspace/patients/{patient_ref}/encounters", status_code=status.HTTP_201_CREATED)
def create_patient_encounter(
    patient_ref: str,
    req: CreateWorkspaceEncounterRequest,
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).create_encounter_for_patient(clinician, patient_ref, req)


@router.post("/encounters/{encounter_id}/admit", status_code=status.HTTP_201_CREATED)
def convert_or_admit_encounter(
    encounter_id: int,
    req: ConvertOPDToIPDRequest,
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    """Convert an OPD encounter to a linked IPD encounter (preserving original OPD record)."""
    return ClinicalWorkspaceService(db).convert_opd_to_ipd(clinician, encounter_id, req)


@router.post("/encounters/{encounter_id}/discharge")
def discharge_inpatient_encounter(
    encounter_id: int,
    req: DischargeEncounterRequest,
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).discharge_inpatient(clinician, encounter_id, req)


@router.post("/encounters/{encounter_id}/complete")
def complete_opd_encounter(
    encounter_id: int,
    req: CompleteOPDRequest,
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).complete_opd_consultation(clinician, encounter_id, req)


@router.post("/encounters/{encounter_id}/assignments", status_code=status.HTTP_201_CREATED)
def assign_encounter_clinician(
    encounter_id: int,
    req: CareTeamAssignRequest,
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).assign_care_team_member(clinician, encounter_id, req)


@router.get("/encounters/{encounter_id}/assignments")
def list_encounter_assignments(
    encounter_id: int,
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).list_care_team(clinician, encounter_id)


# ---------------------------------------------------------------------------
# Manual Clinical Notes & Amendments
# ---------------------------------------------------------------------------
@router.get("/workspace/note-templates")
def get_note_templates():
    return {"templates": CLINICAL_NOTE_TEMPLATES, "categories_360": PATIENT_360_CATEGORIES}


@router.post("/encounters/{encounter_id}/notes", status_code=status.HTTP_201_CREATED)
def create_encounter_note(
    encounter_id: int,
    req: ClinicalNoteCreateRequest,
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).create_clinical_note(clinician, encounter_id, req)


@router.get("/encounters/{encounter_id}/notes")
def list_encounter_notes(
    encounter_id: int,
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).list_encounter_notes(clinician, encounter_id)


@router.post("/notes/{note_id}/amend", status_code=status.HTTP_201_CREATED)
def amend_encounter_note(
    note_id: int,
    req: ClinicalNoteAmendRequest,
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).amend_clinical_note(clinician, note_id, req)


# ---------------------------------------------------------------------------
# Patient 360° Workspace Endpoints (Enforcing Object-Level Auth)
# ---------------------------------------------------------------------------
@router.get("/workspace/patients/{patient_ref}/overview")
def get_patient_360_overview(
    patient_ref: str,
    encounter_id: Optional[int] = Query(None),
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).get_patient_360_overview(clinician, patient_ref, encounter_id=encounter_id)


@router.get("/workspace/patients/{patient_ref}/categories")
def get_patient_360_categories(
    patient_ref: str,
    encounter_id: Optional[int] = Query(None),
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).get_patient_360_categories(clinician, patient_ref, encounter_id=encounter_id)


@router.get("/workspace/patients/{patient_ref}/search")
def search_patient_360_records(
    patient_ref: str,
    q: str = Query(..., min_length=1),
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).search_within_patient(clinician, patient_ref, q)


@router.get("/workspace/patients/{patient_ref}/longitudinal")
def get_patient_longitudinal_record(
    patient_ref: str,
    mode: str = Query("complete"),
    encounter_id: Optional[int] = Query(None),
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return ClinicalWorkspaceService(db).get_longitudinal_record(clinician, patient_ref, mode=mode, encounter_id=encounter_id)


# ---------------------------------------------------------------------------
# Dataset Discovery Catalog & Provenance Imports (Synthea, UCI Heart, FHIR)
# ---------------------------------------------------------------------------
@router.get("/imports/catalog")
def get_dataset_catalog():
    return DATASET_CATALOG


@router.get("/imports")
def list_dataset_imports(
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(DatasetImportRecord)
        .filter(DatasetImportRecord.is_deleted == False)
        .order_by(DatasetImportRecord.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": r.id,
            "import_uid": r.import_uid,
            "dataset_name": r.dataset_name,
            "adapter_type": r.adapter_type,
            "data_category": r.data_category,
            "source_checksum": r.source_checksum,
            "is_dry_run": r.is_dry_run,
            "records_total": r.records_total,
            "records_imported": r.records_imported,
            "records_skipped_duplicate": r.records_skipped_duplicate,
            "records_failed": r.records_failed,
            "validation_errors": r.validation_errors or [],
            "id_mappings": r.id_mappings or [],
            "status": r.status,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/imports/validate")
def validate_dataset_import(
    req: DatasetImportRequest,
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    req.dry_run = True
    return _dispatch_dataset_import(db, clinician, req)


@router.post("/imports", status_code=status.HTTP_201_CREATED)
def execute_dataset_import(
    req: DatasetImportRequest,
    clinician: HealthcareProfessional = Depends(resolve_clinician_from_header),
    db: Session = Depends(get_db),
):
    return _dispatch_dataset_import(db, clinician, req)


def _dispatch_dataset_import(db: Session, clinician: HealthcareProfessional, req: DatasetImportRequest):
    c_id = clinician.id if req.assign_to_current_physician else None
    if req.adapter_type == "uci_heart_csv":
        res = import_uci_heart_csv(
            db=db,
            csv_text=req.payload_text,
            organization_id=clinician.organization_id,
            clinician_id=c_id,
            dataset_name=req.dataset_name,
            source_url=req.source_url or "https://archive.ics.uci.edu/dataset/45/heart+disease",
            dataset_version=req.dataset_version,
            license_str=req.license,
            dry_run=req.dry_run,
        )
    elif req.adapter_type == "fhir_bundle":
        res = import_fhir_bundle_json(
            db=db,
            json_text=req.payload_text,
            organization_id=clinician.organization_id,
            clinician_id=c_id,
            dataset_name=req.dataset_name,
            dry_run=req.dry_run,
        )
    else:
        res = import_synthea_patients_csv(
            db=db,
            csv_text=req.payload_text,
            organization_id=clinician.organization_id,
            clinician_id=c_id,
            dataset_name=req.dataset_name,
            dry_run=req.dry_run,
        )
    return res.__dict__
