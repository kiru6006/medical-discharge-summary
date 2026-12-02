"""
HIS Clinical Workspace Service Facade.
Composes focused domain mixins: dashboard/auth, registration, encounters, notes,
Patient 360, longitudinal trends, and shared serializers.
"""

from sqlalchemy.orm import Session

from app.services.audit_service import AuditService
from app.clinical_workspace.serializers import WorkspaceSerializersMixin, _utcnow
from app.clinical_workspace.dashboard_service import DashboardServiceMixin
from app.clinical_workspace.registration_service import RegistrationServiceMixin
from app.clinical_workspace.encounter_service import EncounterServiceMixin
from app.clinical_workspace.notes_service import NotesServiceMixin
from app.clinical_workspace.patient360_service import Patient360ServiceMixin
from app.clinical_workspace.longitudinal_service import LongitudinalServiceMixin

__all__ = ["ClinicalWorkspaceService", "_utcnow"]


class ClinicalWorkspaceService(
    DashboardServiceMixin,
    RegistrationServiceMixin,
    EncounterServiceMixin,
    NotesServiceMixin,
    Patient360ServiceMixin,
    LongitudinalServiceMixin,
    WorkspaceSerializersMixin,
):
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditService(db)
