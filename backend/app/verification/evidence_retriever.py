"""
Independent Evidence Retrieval & Alignment Engine (Research Phase 3).
Strictly bypasses generated summaries and intermediate ExtractedData to retrieve
authoritative passages directly from original source documents (DocumentPage native_text,
tables_json, ocr_text, Document.raw_text) following the Evidence Hierarchy (Section 12).
"""

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.db import Document
from app.clinical_intelligence.models import DocumentPage
from app.clinical_intelligence.extractor import extract_first_date
from app.verification.schemas import MatchType


# Evidence Hierarchy priority weights (Section 12): lower rank = higher authority
EVIDENCE_HIERARCHY_RANK = {
    "native_text": 1,
    "table_cell": 2,
    "ocr_text": 3,
    "raw_document_text": 4,
}


@dataclass
class EvidenceCandidate:
    document_id: int
    document_name: str
    page_number: int
    source_text: str
    match_type: MatchType
    retrieval_score: float
    hierarchy_level: int
    evidence_date: Optional[date] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


STOPWORDS = {
    "the", "and", "was", "were", "with", "from", "that", "this", "for", "has", "had",
    "have", "patient", "currently", "latest", "previous", "on", "in", "of", "to", "is",
    "are", "be", "at", "by", "as", "an", "or", "a",
}


def _tokenize(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9.%/-]+", (text or "").lower()) if len(t) >= 2 and t not in STOPWORDS}


def _extract_numbers(text: str) -> List[float]:
    nums: List[float] = []
    for m in re.findall(r"(?<![A-Za-z])-?\d+(?:\.\d+)?", text or ""):
        try:
            nums.append(float(m))
        except ValueError:
            pass
    return nums


def retrieve_evidence_for_claim(
    db: Session,
    encounter_id: int,
    claim_text: str,
    patient_id: Optional[int] = None,
    top_k: int = 5,
    include_longitudinal: bool = True,
) -> List[EvidenceCandidate]:
    """
    Independently retrieve supporting or contradicting passages directly from source documents.
    Never queries DischargeSummary or SummarySection (prevents circular validation).
    """
    if include_longitudinal and patient_id is not None:
        from app.models.db import Encounter
        enc_ids = [
            e.id for e in db.query(Encounter.id).filter(Encounter.patient_id == patient_id, Encounter.is_deleted == False).all()
        ]
        docs = (
            db.query(Document)
            .filter(Document.encounter_id.in_(enc_ids), Document.is_deleted == False, Document.processing_status != "QUARANTINED")
            .all()
        )
    else:
        docs = (
            db.query(Document)
            .filter(Document.encounter_id == encounter_id, Document.is_deleted == False, Document.processing_status != "QUARANTINED")
            .all()
        )

    claim_tokens = _tokenize(claim_text)
    claim_nums = _extract_numbers(claim_text)
    candidates: List[EvidenceCandidate] = []

    for doc in docs:
        pages = (
            db.query(DocumentPage)
            .filter(DocumentPage.document_id == doc.id, DocumentPage.is_deleted == False)
            .order_by(DocumentPage.page_number.asc())
            .all()
        )

        # Build authoritative source segments from DocumentPages or fallback Document.raw_text
        segments: List[tuple[int, str, str, Optional[date]]] = []
        if pages:
            for p in pages:
                p_date = p.document_date or doc.clinical_event_date or doc.document_date
                if p.native_text:
                    for line in p.native_text.splitlines():
                        if line.strip():
                            segments.append((p.page_number, line.strip(), "native_text", extract_first_date(line) or p_date))
                if p.tables_json:
                    for tbl in p.tables_json:
                        for row in tbl.get("rows", []):
                            row_str = " | ".join(str(c) for c in row if str(c).strip())
                            if row_str:
                                segments.append((p.page_number, row_str, "table_cell", p_date))
                if p.ocr_text and not p.native_text:
                    for line in p.ocr_text.splitlines():
                        if line.strip():
                            segments.append((p.page_number, line.strip(), "ocr_text", extract_first_date(line) or p_date))
        elif doc.raw_text:
            d_date = doc.clinical_event_date or doc.document_date
            for line in doc.raw_text.splitlines():
                if line.strip():
                    segments.append((1, line.strip(), "raw_document_text", extract_first_date(line) or d_date))

        for page_num, seg_text, src_kind, seg_date in segments:
            seg_tokens = _tokenize(seg_text)
            if not seg_tokens or not claim_tokens:
                continue
            overlap = claim_tokens & seg_tokens
            if not overlap:
                continue

            # Weighted lexical + numerical match score (deterministic priority for clinical metrics)
            lexical_recall = len(overlap) / max(1, len(claim_tokens))
            jaccard = len(overlap) / max(1, len(claim_tokens | seg_tokens))
            seg_nums = _extract_numbers(seg_text)

            num_bonus = 0.0
            match_type = MatchType.TABLE_CELL if src_kind == "table_cell" else MatchType.NORMALIZED_TEXT
            if claim_nums and seg_nums:
                exact_num_hit = any(any(abs(cn - sn) < 1e-4 for sn in seg_nums) for cn in claim_nums)
                if exact_num_hit:
                    num_bonus = 0.25
                    match_type = MatchType.EXACT_NUMERICAL
                else:
                    # Same clinical entity with DIFFERENT number is STILL critical evidence (potential contradiction!)
                    num_bonus = 0.15

            hierarchy_level = EVIDENCE_HIERARCHY_RANK.get(src_kind, 4)
            hierarchy_bonus = (5 - hierarchy_level) * 0.02
            score = min(1.0, round(0.65 * lexical_recall + 0.35 * jaccard + num_bonus + hierarchy_bonus, 4))

            if score >= 0.18:
                candidates.append(EvidenceCandidate(
                    document_id=doc.id,
                    document_name=doc.file_name,
                    page_number=page_num,
                    source_text=seg_text,
                    match_type=match_type,
                    retrieval_score=score,
                    hierarchy_level=hierarchy_level,
                    evidence_date=seg_date,
                    metadata={"source_kind": src_kind, "overlap_terms": sorted(overlap)},
                ))

    # Sort by score desc, then higher evidence hierarchy authority (lower level)
    candidates.sort(key=lambda c: (-c.retrieval_score, c.hierarchy_level))
    return candidates[:top_k]
