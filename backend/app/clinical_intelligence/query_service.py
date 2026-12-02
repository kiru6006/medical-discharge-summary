"""Clinical fact queries, A-W category tiles, and daily multidisciplinary records."""

import os
import re
import uuid
from collections import defaultdict
from datetime import datetime, date, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import settings
from app.models.db import Document, Encounter, Patient, SystemSetting
from app.services.hospital_detector import detect_hospital_source
from app.clinical_intelligence.constants import (
    MASTER_CATEGORIES,
    ProcessingStage,
    ProcessingStatus,
    HumanReviewStatus,
    ReviewDecision,
    EvidenceVerificationStatus,
)
from app.clinical_intelligence.models import (
    DocumentPage,
    EvidenceSpan,
    ClinicalFact,
    PhysicianReview,
    ProcessingJob,
    ClinicalReportSummary,
)
from app.clinical_intelligence.schemas import (
    ClinicalDocumentResponse,
    ClinicalFactResponse,
    DocumentPageResponse,
    EvidenceSpanResponse,
    ProcessingJobResponse,
    CategorySummaryTile,
    DailyRecordGroup,
    PhysicianReviewCreate,
    PhysicianReviewResponse,
    BulkReviewRequest,
    BulkReviewResponse,
    GenerateClinicalSummaryRequest,
    ClinicalReportSummaryResponse,
    ResolveQuarantineRequest,
    ExportReportResponse,
)
from app.clinical_intelligence.file_security import (
    validate_uploaded_file,
    detect_and_sanitize_prompt_injection,
    check_patient_identity_conflict,
)
from app.clinical_intelligence.parsers import parse_document
from app.clinical_intelligence.extractor import (
    classify_page,
    extract_facts_from_page,
    detect_duplicates_and_conflicts,
)


class ClinicalQueryServiceMixin:
    db: Session

    def list_clinical_facts(
        self,
        encounter_id: int,
        category: Optional[str] = None,
        role: Optional[str] = None,
        department: Optional[str] = None,
        review_status: Optional[str] = None,
        event_status: Optional[str] = None,
        only_conflicts: bool = False,
        only_uncertain: bool = False,
        document_id: Optional[int] = None,
    ) -> List[ClinicalFactResponse]:
        self._get_encounter_or_404(encounter_id)
        q = self.db.query(ClinicalFact).filter(ClinicalFact.encounter_id == encounter_id, ClinicalFact.is_deleted == False)
        if category:
            q = q.filter(ClinicalFact.master_category == category.upper())
        if role:
            q = q.filter(ClinicalFact.professional_role == role)
        if department:
            q = q.filter(ClinicalFact.department == department)
        if review_status:
            q = q.filter(ClinicalFact.human_review_status == review_status)
        if event_status:
            q = q.filter(ClinicalFact.clinical_event_status == event_status)
        if only_conflicts:
            q = q.filter(ClinicalFact.is_conflicting == True)
        if only_uncertain:
            q = q.filter(
                (ClinicalFact.extraction_status == "UNCERTAIN") | (ClinicalFact.uncertainty_status.in_(["UNCERTAIN", "AMBIGUOUS", "ESTIMATED_FROM_CHART"]))
            )
        if document_id:
            q = q.filter(ClinicalFact.document_id == document_id)

        facts = q.order_by(ClinicalFact.clinical_event_date.asc().nullslast(), ClinicalFact.id.asc()).all()
        return [self._to_fact_response(f) for f in facts]

    def get_category_overview(self, encounter_id: int) -> List[CategorySummaryTile]:
        self._get_encounter_or_404(encounter_id)
        facts = (
            self.db.query(ClinicalFact)
            .filter(ClinicalFact.encounter_id == encounter_id, ClinicalFact.is_deleted == False)
            .all()
        )
        summaries = (
            self.db.query(ClinicalReportSummary)
            .filter(
                ClinicalReportSummary.encounter_id == encounter_id,
                ClinicalReportSummary.summary_scope == "category",
                ClinicalReportSummary.is_deleted == False,
            )
            .order_by(ClinicalReportSummary.summary_version.desc())
            .all()
        )
        latest_by_cat: Dict[str, str] = {}
        for s in summaries:
            if s.scope_key not in latest_by_cat:
                latest_by_cat[s.scope_key] = s.summary_text

        by_cat: Dict[str, List[ClinicalFact]] = defaultdict(list)
        for f in facts:
            by_cat[f.master_category].append(f)

        tiles: List[CategorySummaryTile] = []
        for code, meta in MASTER_CATEGORIES.items():
            c_facts = by_cat.get(code, [])
            doc_ids = {f.document_id for f in c_facts}
            uncertain = sum(1 for f in c_facts if f.extraction_status == "UNCERTAIN" or f.uncertainty_status in {"UNCERTAIN", "AMBIGUOUS", "ESTIMATED_FROM_CHART"})
            conflicts = sum(1 for f in c_facts if f.is_conflicting)
            pending = sum(1 for f in c_facts if f.human_review_status in {"NOT_REVIEWED", "PENDING_REVIEW", "CLARIFICATION_REQUIRED"})
            reviewed = sum(1 for f in c_facts if f.human_review_status in {"ACCEPTED", "CORRECTED"})
            re_rev = sum(1 for f in c_facts if f.human_review_status == "RE_REVIEW_REQUIRED")
            tiles.append(CategorySummaryTile(
                code=code,
                key=meta["key"],
                title=meta["title"],
                primary_reviewer=meta["primary_reviewer"],
                additional_reviewer=meta["additional_reviewer"],
                critical=meta["critical"],
                document_count=len(doc_ids),
                fact_count=len(c_facts),
                uncertain_count=uncertain,
                conflicting_count=conflicts,
                pending_review_count=pending,
                reviewed_count=reviewed,
                re_review_required_count=re_rev,
                missing_information=len(c_facts) == 0,
                latest_summary=latest_by_cat.get(code),
            ))
        return tiles

    def get_daily_records(
        self,
        encounter_id: int,
        role: Optional[str] = None,
        department: Optional[str] = None,
        category: Optional[str] = None,
        review_status: Optional[str] = None,
    ) -> List[DailyRecordGroup]:
        encounter = self._get_encounter_or_404(encounter_id)
        facts = self.list_clinical_facts(
            encounter_id=encounter_id,
            category=category,
            role=role,
            department=department,
            review_status=review_status,
        )
        grouped: Dict[str, List[ClinicalFactResponse]] = defaultdict(list)
        for f in facts:
            if f.clinical_event_date:
                day_str = f.clinical_event_date.strftime("%Y-%m-%d")
            elif encounter.admission_date:
                day_str = encounter.admission_date.strftime("%Y-%m-%d")
            else:
                day_str = "Undated"
            grouped[day_str].append(f)

        sorted_days = sorted(grouped.keys())
        result: List[DailyRecordGroup] = []
        for idx, day_str in enumerate(sorted_days, start=1):
            entries = grouped[day_str]
            roles = sorted({e.professional_role for e in entries if e.professional_role})
            depts = sorted({e.department for e in entries if e.department})
            result.append(DailyRecordGroup(
                day_date=day_str,
                day_number=idx,
                entries=entries,
                roles_represented=roles,
                departments_represented=depts,
                conflicts_count=sum(1 for e in entries if e.is_conflicting),
                uncertain_count=sum(1 for e in entries if e.extraction_status == "UNCERTAIN" or e.uncertainty_status in {"UNCERTAIN", "AMBIGUOUS"}),
            ))
        return result

