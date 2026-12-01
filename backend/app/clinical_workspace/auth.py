"""
Server-side Physician Authentication & Patient/Encounter Object-Level Authorization.
- Validates Bearer session tokens against `physician_sessions` in DB.
- Never trusts physician_id or organization_id supplied by client payloads.
- Enforces CareTeamAssignment + Organization isolation on all workspace endpoints.
- Preserves dev-mode fallback ONLY when no Authorization header is sent AND AUTH_ENABLED is False,
  so existing legacy test suites continue to pass while authenticated requests are strictly enforced.
"""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Set

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.db import Patient, Encounter
from app.clinical_workspace.models import (
    HealthcareProfessional,
    PhysicianSession,
    CareTeamAssignment,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def create_physician_session(db: Session, professional: HealthcareProfessional, ttl_hours: int = 24) -> str:
    raw_token = f"cardio_sess_{secrets.token_urlsafe(32)}"
    sess = PhysicianSession(
        token_hash=hash_token(raw_token),
        professional_id=professional.id,
        expires_at=_utcnow() + timedelta(hours=ttl_hours),
        is_active=True,
    )
    db.add(sess)
    db.commit()
    return raw_token


def resolve_clinician_from_header(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db),
) -> HealthcareProfessional:
    """
    Resolve authenticated HealthcareProfessional from server-side session token.
    If Authorization header is provided, invalid/expired tokens ALWAYS fail with 401.
    If omitted in local dev (AUTH_ENABLED=False), falls back to primary demo cardiologist
    if seeded; in production (ENVIRONMENT=='production' or AUTH_ENABLED==True), missing token raises 401.
    """
    if authorization:
        parts = authorization.strip().split(" ", 1)
        if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Authorization Bearer header")
        t_hash = hash_token(parts[1].strip())
        sess = (
            db.query(PhysicianSession)
            .filter(
                PhysicianSession.token_hash == t_hash,
                PhysicianSession.is_active == True,
                PhysicianSession.is_deleted == False,
            )
            .first()
        )
        if not sess or sess.expires_at < _utcnow():
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session token invalid or expired")
        prof = (
            db.query(HealthcareProfessional)
            .filter(HealthcareProfessional.id == sess.professional_id, HealthcareProfessional.status == "ACTIVE")
            .first()
        )
        if not prof:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Clinician profile inactive or not found")
        return prof

    if settings.AUTH_ENABLED or settings.ENVIRONMENT.lower() == "production":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")

    # Local dev convenience fallback: return default seeded Cardiologist A if present
    default_prof = (
        db.query(HealthcareProfessional)
        .filter(HealthcareProfessional.status == "ACTIVE", HealthcareProfessional.is_deleted == False)
        .order_by(HealthcareProfessional.id.asc())
        .first()
    )
    if not default_prof:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="No active clinician session or demo account initialized")
    return default_prof


def get_authorized_patient_ids(db: Session, clinician: HealthcareProfessional) -> Set[int]:
    """
    Compute the exact set of patient IDs this clinician is authorized to access
    within their organization.
    - Admin or explicit org-wide researcher sees patients in their organization (researcher restricted to non-identifiable / synthetic).
    - Standard clinicians ONLY see patients where they are primary_physician OR have an active CareTeamAssignment
      OR created/admitted an encounter in their organization.
    """
    org_id = clinician.organization_id

    if clinician.is_admin or clinician.access_all_org_patients:
        q = db.query(Patient.id).filter(Patient.is_deleted == False)
        if org_id:
            q = q.filter((Patient.organization_id == org_id) | (Patient.organization_id == None))
        if clinician.is_researcher and not clinician.is_admin:
            q = q.filter(Patient.data_source.in_(["SYNTHETIC", "PUBLIC_DATASET", "RESTRICTED_RESEARCH_DATASET"]))
        return {row[0] for row in q.all()}

    assigned_pids = {
        r[0]
        for r in db.query(CareTeamAssignment.patient_id)
        .filter(
            CareTeamAssignment.professional_id == clinician.id,
            CareTeamAssignment.status == "ACTIVE",
            CareTeamAssignment.is_deleted == False,
        )
        .all()
    }
    primary_pids = {
        r[0]
        for r in db.query(Patient.id)
        .filter(
            Patient.primary_physician_id == clinician.id,
            Patient.is_deleted == False,
        )
        .all()
    }
    enc_pids = {
        r[0]
        for r in db.query(Encounter.patient_id)
        .filter(
            Encounter.primary_physician_id == clinician.id,
            Encounter.is_deleted == False,
        )
        .all()
    }
    candidate_ids = assigned_pids | primary_pids | enc_pids
    if not candidate_ids:
        return set()

    # Enforce organization boundary
    valid_org_pids = {
        r[0]
        for r in db.query(Patient.id)
        .filter(
            Patient.id.in_(candidate_ids),
            Patient.is_deleted == False,
            (Patient.organization_id == org_id) | (Patient.organization_id == None),
        )
        .all()
    }
    return valid_org_pids


def assert_patient_access(db: Session, clinician: HealthcareProfessional, patient: Patient) -> None:
    """Enforce backend object-level authorization for a Patient."""
    if patient.organization_id and clinician.organization_id and patient.organization_id != clinician.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: patient belongs to a different organization.",
        )
    allowed = get_authorized_patient_ids(db, clinician)
    if patient.id not in allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied: clinician '{clinician.display_name}' is not authorized for patient '{patient.mrn}'.",
        )


def assert_encounter_access(db: Session, clinician: HealthcareProfessional, encounter: Encounter) -> None:
    """Enforce backend object-level authorization for an Encounter and its parent Patient."""
    patient = db.query(Patient).filter(Patient.id == encounter.patient_id, Patient.is_deleted == False).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent patient not found")
    assert_patient_access(db, clinician, patient)
