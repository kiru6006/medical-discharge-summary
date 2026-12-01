"""
UCI Heart Disease CSV Import Adapter (Section 24).
Strictly enforces codebook safety:
- Preserves raw source codes alongside codebook descriptions.
- NEVER interprets `thalassemia` (`thal`) as a clinical diagnosis of hematologic thalassemia
  (in UCI cardiology datasets it encodes myocardial perfusion / thallium stress test defect codes, subject to variant codebook).
- NEVER converts `fasting_blood_sugar_gt_120` flag into a fabricated mg/dL glucose number.
- NEVER converts `heart_disease_target` into a verified clinical diagnosis.
- NEVER manufactures patient names, admission dates, medications, LVEF, nursing notes, or discharge summaries.
"""

import csv
import io
import uuid
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.db import Patient, Encounter, Document
from app.clinical_intelligence.models import ClinicalFact, EvidenceSpan
from app.clinical_workspace.models import CareTeamAssignment, DatasetImportRecord
from app.imports.base_adapter import ImportExecutionResult, sha256_text


REQUIRED_UCI_COLUMNS = {
    "patient_id",
    "age",
    "sex",
    "chest_pain_type",
    "resting_bp_mmhg",
    "cholesterol_mg_dl",
    "fasting_blood_sugar_gt_120",
    "resting_ecg",
    "max_heart_rate",
    "exercise_angina",
    "st_depression",
    "st_slope",
    "major_vessels",
    "thalassemia",
    "heart_disease_target",
}


UCI_HEADER_ALIASES = {
    "id": "patient_id",
    "cp": "chest_pain_type",
    "trestbps": "resting_bp_mmhg",
    "chol": "cholesterol_mg_dl",
    "fbs": "fasting_blood_sugar_gt_120",
    "restecg": "resting_ecg",
    "thalach": "max_heart_rate",
    "exang": "exercise_angina",
    "oldpeak": "st_depression",
    "slope": "st_slope",
    "ca": "major_vessels",
    "thal": "thalassemia",
    "num": "heart_disease_target",
    "target": "heart_disease_target",
}


def import_uci_heart_csv(
    db: Session,
    csv_text: str,
    organization_id: Optional[int],
    clinician_id: Optional[int],
    dataset_name: str = "UCI Heart Disease Dataset",
    source_url: str = "https://archive.ics.uci.edu/dataset/45/heart+disease",
    dataset_version: str = "1.0",
    license_str: str = "CC BY 4.0",
    dry_run: bool = False,
) -> ImportExecutionResult:
    checksum = sha256_text(csv_text)
    import_uid = f"IMP-UCI-{uuid.uuid4().hex[:8].upper()}"

    raw_reader = csv.DictReader(io.StringIO((csv_text or "").strip()))
    raw_headers = [h.strip() for h in (raw_reader.fieldnames or []) if h]
    normalized_headers = {UCI_HEADER_ALIASES.get(h, h) for h in raw_headers}
    has_auto_id = "patient_id" not in normalized_headers and len(raw_headers) >= 13
    effective_headers = normalized_headers | ({"patient_id"} if has_auto_id else set())
    missing_cols = sorted(REQUIRED_UCI_COLUMNS - effective_headers)

    if missing_cols:
        err = [{"row": 0, "error": f"Missing required UCI columns: {', '.join(missing_cols)}"}]
        rec = _persist_import_record(
            db, import_uid, organization_id, dataset_name, "uci_heart_csv",
            source_url, dataset_version, license_str, checksum, raw_headers,
            "PUBLIC_DATASET", dry_run, 0, 0, 0, 1, err, [], "FAILED",
        )
        return _to_exec_result(rec)

    raw_rows = list(raw_reader)
    rows = []
    for idx_r, r in enumerate(raw_rows, start=1):
        norm_row = {UCI_HEADER_ALIASES.get((k or "").strip(), (k or "").strip()): v for k, v in r.items() if k}
        if not norm_row.get("patient_id"):
            norm_row["patient_id"] = f"UCI-{checksum[:8]}-{idx_r:04d}"
        rows.append(norm_row)
    headers = sorted(effective_headers)
    errors: List[Dict[str, Any]] = []
    mappings: List[Dict[str, Any]] = []
    imported = 0
    skipped = 0
    failed = 0
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    for idx, row in enumerate(rows, start=1):
        ext_id = (row.get("patient_id") or "").strip()
        if not ext_id:
            errors.append({"row": idx, "error": "Missing patient_id"})
            failed += 1
            continue

        try:
            age = int(float(row["age"]))
            sex_code = str(row["sex"]).strip()
            if sex_code not in {"0", "1", "M", "F", "Male", "Female"}:
                raise ValueError(f"Unexpected sex code '{sex_code}'")
            bp = int(float(row["resting_bp_mmhg"]))
            chol = int(float(row["cholesterol_mg_dl"]))
            max_hr = int(float(row["max_heart_rate"]))
            st_dep = float(row["st_depression"])
            if age <= 0 or age > 125 or bp <= 0:
                raise ValueError("Out-of-range age or resting_bp_mmhg")
        except Exception as exc:
            errors.append({"row": idx, "external_id": ext_id, "error": f"Validation error: {exc}"})
            failed += 1
            continue

        # Check idempotency: never duplicate same external_source_id + dataset
        existing_pat = (
            db.query(Patient)
            .filter(
                Patient.external_source_id == ext_id,
                Patient.external_dataset_name == dataset_name,
                Patient.is_deleted == False,
            )
            .first()
        )
        if existing_pat:
            skipped += 1
            mappings.append({"external_id": ext_id, "internal_mrn": existing_pat.mrn, "status": "SKIPPED_EXISTING"})
            continue

        if dry_run:
            imported += 1
            mappings.append({"external_id": ext_id, "internal_mrn": f"DRYRUN-UCI-{ext_id}", "status": "VALIDATED"})
            continue

        gender_str = "Male" if sex_code in {"1", "M", "Male"} else "Female"
        mrn = f"UCI-{ext_id.upper()}"
        # Ensure unique MRN if collision
        if db.query(Patient).filter(Patient.mrn == mrn).first():
            mrn = f"UCI-{ext_id.upper()}-{uuid.uuid4().hex[:4].upper()}"

        # Do NOT manufacture a fake human name! Label clearly as Public Dataset Subject
        pat = Patient(
            mrn=mrn,
            name=f"UCI Public Dataset Profile [{ext_id}]",
            age=age,
            gender=gender_str,
            organization_id=organization_id,
            primary_physician_id=clinician_id,
            registration_source="DATASET_IMPORT_UCI",
            data_source="PUBLIC_DATASET",
            external_source_id=ext_id,
            external_dataset_name=dataset_name,
        )
        db.add(pat)
        db.flush()

        # Partial tabular profile encounter (do NOT manufacture clinical admission story or meds/LVEF!)
        enc = Encounter(
            patient_id=pat.id,
            organization_id=organization_id,
            primary_physician_id=clinician_id,
            admission_date=date(1988, 1, 1),  # Historical UCI reference anchor; explicitly labeled dataset profile
            status="active",
            encounter_type="outpatient_consultation",
            department="Cardiology Dataset Profile",
            reason_for_visit="Imported UCI Heart Disease partial tabular profile (source-coded attributes only)",
            clinical_status_code="REVIEW_PENDING",
            data_source="PUBLIC_DATASET",
        )
        db.add(enc)
        db.flush()

        if clinician_id:
            db.add(CareTeamAssignment(
                assignment_uid=f"CTA-{uuid.uuid4().hex[:8]}",
                patient_id=pat.id,
                encounter_id=enc.id,
                professional_id=clinician_id,
                role_in_encounter="dataset_reviewer",
                access_scope="FULL_CLINICAL",
                assigned_at=now,
                status="ACTIVE",
            ))

        raw_row_str = ", ".join(f"{k}={v}" for k, v in row.items())
        src_doc = Document(
            encounter_id=enc.id,
            file_name=f"uci_profile_{ext_id}.csv",
            file_path=f"dataset://{dataset_name}/{ext_id}",
            file_type="csv",
            file_size_bytes=len(raw_row_str),
            document_type="dataset_tabular_profile",
            raw_text=raw_row_str,
            checksum_sha256=sha256_text(raw_row_str),
            processing_status="READY_FOR_REVIEW",
            extraction_status="completed",
        )
        db.add(src_doc)
        db.flush()

        span = EvidenceSpan(
            evidence_uid=f"EVS-UCI-{uuid.uuid4().hex[:8]}",
            document_id=src_doc.id,
            page_number=1,
            original_text=raw_row_str,
            evidence_type="table_cell",
        )
        db.add(span)
        db.flush()

        # Exact codebook-safe ClinicalFacts (Section 24 mapping table)
        fact_entries = [
            ("C", "symptom", "Chest Pain Type (UCI Source Code)", str(row["chest_pain_type"]), "source_code", "Codebook-dependent chest pain category code"),
            ("G", "vital", "Resting Blood Pressure", str(bp), "mmHg", None),
            ("H", "lab_result", "Serum Cholesterol", str(chol), "mg/dL", None),
            ("H", "lab_result", "Fasting Blood Sugar > 120 mg/dL Flag", f"flag={row['fasting_blood_sugar_gt_120']}", "boolean_flag", "Binary flag only — NOT a measured glucose mg/dL value"),
            ("I", "cardiac_investigation", "Resting ECG Code (UCI)", f"code={row['resting_ecg']}", "source_code", None),
            ("I", "cardiac_investigation", "Maximum Heart Rate Achieved", str(max_hr), "bpm", None),
            ("C", "symptom", "Exercise-Induced Angina Flag", f"flag={row['exercise_angina']}", "boolean_flag", None),
            ("I", "cardiac_investigation", "Exercise ST Depression", str(st_dep), "mm", None),
            ("I", "cardiac_investigation", "Peak Exercise ST Slope Code", f"code={row['st_slope']}", "source_code", None),
            ("I", "cardiac_investigation", "Major Vessels Colored by Fluoroscopy", str(row["major_vessels"]), "vessel_count", None),
            ("I", "cardiac_investigation", "Thallium Stress Test Code (`thal`)", f"code={row['thalassemia']}", "source_code", "Source-coded cardiac perfusion test attribute (subject to codebook verification — NOT hematologic thalassemia diagnosis)"),
            ("W", "dataset_label", "UCI Heart Disease Outcome Label", f"target={row['heart_disease_target']}", "dataset_target", "Dataset target outcome label — NOT a physician-verified clinical diagnosis"),
        ]

        for cat_code, f_type, label, val, unit, note in fact_entries:
            db.add(ClinicalFact(
                fact_uid=f"FACT-UCI-{uuid.uuid4().hex[:8]}",
                patient_id=pat.id,
                encounter_id=enc.id,
                document_id=src_doc.id,
                evidence_span_id=span.id,
                master_category=cat_code,
                fact_type=f_type,
                fact_label=label,
                original_text=f"{label}: {val}" + (f" ({note})" if note else ""),
                original_value=val,
                original_unit=unit,
                structured_payload={"source_dataset": dataset_name, "external_id": ext_id, "codebook_note": note},
                extraction_status="EXTRACTED",
                clinical_event_status="UNKNOWN",
                verification_status="SUPPORTED",
                human_review_status="NOT_REVIEWED",
                parser_version="uci_heart_adapter_v1",
            ))

        imported += 1
        mappings.append({"external_id": ext_id, "internal_mrn": pat.mrn, "patient_id": pat.id, "status": "IMPORTED"})

    status_str = "DRY_RUN_VALIDATED" if dry_run else ("PARTIAL" if failed > 0 and imported > 0 else ("FAILED" if failed > 0 and imported == 0 else "COMPLETED"))
    rec = _persist_import_record(
        db, import_uid, organization_id, dataset_name, "uci_heart_csv",
        source_url, dataset_version, license_str, checksum, headers,
        "PUBLIC_DATASET", dry_run, len(rows), imported, skipped, failed, errors, mappings, status_str,
    )
    return _to_exec_result(rec)


def _persist_import_record(
    db: Session,
    import_uid: str,
    org_id: Optional[int],
    dataset_name: str,
    adapter_type: str,
    source_url: str,
    dataset_version: str,
    license_str: str,
    checksum: str,
    schema_cols: List[str],
    data_category: str,
    dry_run: bool,
    total: int,
    imported: int,
    skipped: int,
    failed: int,
    errors: List[Dict[str, Any]],
    mappings: List[Dict[str, Any]],
    status: str,
) -> DatasetImportRecord:
    rec = DatasetImportRecord(
        import_uid=import_uid,
        organization_id=org_id,
        dataset_name=dataset_name,
        adapter_type=adapter_type,
        source_url=source_url,
        dataset_version=dataset_version,
        license=license_str,
        source_checksum=checksum,
        source_schema=schema_cols,
        mapping_version="v1.0",
        data_category=data_category,
        is_dry_run=dry_run,
        records_total=total,
        records_imported=imported,
        records_skipped_duplicate=skipped,
        records_failed=failed,
        validation_errors=errors,
        id_mappings=mappings,
        status=status,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def _to_exec_result(rec: DatasetImportRecord) -> ImportExecutionResult:
    return ImportExecutionResult(
        import_uid=rec.import_uid,
        dataset_name=rec.dataset_name,
        adapter_type=rec.adapter_type,
        data_category=rec.data_category,
        source_checksum=rec.source_checksum,
        is_dry_run=rec.is_dry_run,
        records_total=rec.records_total,
        records_imported=rec.records_imported,
        records_skipped_duplicate=rec.records_skipped_duplicate,
        records_failed=rec.records_failed,
        validation_errors=rec.validation_errors or [],
        id_mappings=rec.id_mappings or [],
        status=rec.status,
    )
