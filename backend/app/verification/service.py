"""
Verification & Experiment Orchestration Service (Research Phases 2-11).
- Extracts atomic claims from DischargeSummary sections
- Runs independent raw-document Evidence Retrieval + Hybrid 3-Tier Verification
- Computes Critical Omissions separately from hallucinations
- Executes Baseline vs Proposed Verifier comparative experiments & persists reproducible metrics
"""

import uuid
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.db import DischargeSummary, Document, Encounter
from app.services.audit_service import AuditService
from app.verification.models import (
    SummaryClaim,
    ClaimEvidence,
    VerificationResult,
    Experiment,
    ExperimentResult,
    GoldStandardAnnotation,
)
from app.verification.schemas import (
    ClaimType,
    CriticalityLevel,
    HallucinationErrorType,
    VerificationStatus,
    VerifierType,
    SummaryClaimResponse,
    ClaimEvidenceResponse,
    SummaryClaimReviewRequest,
    SummaryVerificationOverview,
    ExperimentCreate,
    ExperimentResponse,
)
from app.verification.claim_extractor import extract_claims_from_text
from app.verification.evidence_retriever import retrieve_evidence_for_claim
from app.verification.factuality_verifier import (
    verify_claim_hybrid,
    detect_critical_omissions,
    VERIFIER_VERSION,
    PROMPT_VERSION,
)
from app.verification.metrics import compute_verification_metrics, HALLUCINATION_STATUSES


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _baseline_simple_verify(claim_text: str, raw_corpus: str) -> tuple[VerificationStatus, HallucinationErrorType, float, str]:
    """
    Deliberately simpler Baseline verifier (Section 20):
    Naive keyword overlap without deterministic number checks, temporal calculus,
    or claim-level evidence retrieval. Used strictly as experimental comparison baseline.
    """
    words = [w for w in claim_text.lower().split() if len(w) >= 4]
    corpus_low = (raw_corpus or "").lower()
    if not words:
        return VerificationStatus.UNVERIFIABLE, HallucinationErrorType.NONE, 0.5, "Baseline: no significant terms."
    hits = sum(1 for w in words if w in corpus_low)
    ratio = hits / len(words)
    if ratio >= 0.45:
        return VerificationStatus.SUPPORTED, HallucinationErrorType.NONE, round(ratio, 3), "Baseline lexical overlap threshold passed."
    return VerificationStatus.UNSUPPORTED, HallucinationErrorType.H1_UNSUPPORTED, round(1.0 - ratio, 3), "Baseline lexical overlap below threshold."


class VerificationService:
    def __init__(self, db: Session):
        self.db = db
        self.audit = AuditService(db)

    def _get_summary_or_404(self, summary_id: int) -> DischargeSummary:
        s = self.db.query(DischargeSummary).filter(DischargeSummary.id == summary_id, DischargeSummary.is_deleted == False).first()
        if not s:
            raise HTTPException(status_code=404, detail=f"DischargeSummary {summary_id} not found")
        return s

    def verify_summary(self, summary_id: int, actor: str = "VERIFICATION_ENGINE") -> Dict[str, Any]:
        """Run complete claim extraction -> independent evidence retrieval -> hybrid verification -> omission check."""
        summary = self._get_summary_or_404(summary_id)
        encounter = self.db.query(Encounter).filter(Encounter.id == summary.encounter_id).first()
        patient_id = encounter.patient_id if encounter else 0

        # Clear prior unreviewed claims for clean re-verification
        self.db.query(SummaryClaim).filter(
            SummaryClaim.summary_id == summary.id,
            SummaryClaim.doctor_reviewed == False,
        ).delete(synchronize_session=False)
        self.db.flush()

        all_summary_text: List[str] = []
        created_claims: List[SummaryClaim] = []

        for sec in summary.sections:
            all_summary_text.append(sec.content or "")
            drafts = extract_claims_from_text(sec.content or "", section_name=sec.section_key)
            for draft in drafts:
                claim = SummaryClaim(
                    claim_id=f"CLM-{uuid.uuid4().hex[:10]}",
                    summary_id=summary.id,
                    encounter_id=summary.encounter_id,
                    patient_id=patient_id,
                    section_name=draft.section_name,
                    claim_text=draft.claim_text,
                    claim_type=draft.claim_type.value,
                    source_status="GENERATED",
                    verification_status=VerificationStatus.PENDING.value,
                    criticality=draft.criticality.value,
                )
                self.db.add(claim)
                self.db.flush()

                # Independent raw source document evidence retrieval
                candidates = retrieve_evidence_for_claim(
                    self.db,
                    encounter_id=summary.encounter_id,
                    claim_text=claim.claim_text,
                    patient_id=patient_id,
                    top_k=5,
                )

                outcome = verify_claim_hybrid(
                    claim_text=claim.claim_text,
                    claim_type=draft.claim_type,
                    evidences=candidates,
                )

                # Persist retrieved evidence records
                for idx, cand in enumerate(candidates):
                    ev = ClaimEvidence(
                        evidence_id=f"EV-{uuid.uuid4().hex[:10]}",
                        claim_id=claim.id,
                        document_id=cand.document_id,
                        page_number=cand.page_number,
                        source_text=cand.source_text,
                        match_type=cand.match_type.value,
                        retrieval_score=cand.retrieval_score,
                        evidence_rank=idx + 1,
                        is_contradictory=idx in outcome.contradicting_indices,
                        metadata_json=cand.metadata,
                    )
                    self.db.add(ev)

                # Persist detailed multi-tier audit VerificationResult
                vres = VerificationResult(
                    claim_id=claim.id,
                    verifier_type=VerifierType.PROPOSED_HYBRID.value,
                    verifier_version=VERIFIER_VERSION,
                    status=outcome.status.value,
                    error_type=outcome.error_type.value,
                    confidence=outcome.confidence,
                    reasoning=outcome.reasoning,
                    level_1_deterministic_result=outcome.level_1_deterministic,
                    level_2_semantic_result=outcome.level_2_semantic,
                    level_3_llm_result=outcome.level_3_llm,
                    temporal_analysis_result=outcome.temporal_analysis,
                    model_name="hybrid-deterministic-semantic-v1",
                    prompt_version=PROMPT_VERSION,
                    execution_time_ms=outcome.execution_time_ms,
                    token_cost=outcome.token_cost,
                )
                self.db.add(vres)

                claim.verification_status = outcome.status.value
                claim.error_type = outcome.error_type.value
                claim.confidence = outcome.confidence
                claim.verifier_version = VERIFIER_VERSION
                claim.verified_at = _utcnow()
                created_claims.append(claim)

        self.db.commit()

        self.audit.log(
            actor=actor,
            action="verify",
            entity_type="discharge_summary",
            entity_id=summary.id,
            description=f"Verified {len(created_claims)} atomic claims using {VERIFIER_VERSION}",
        )

        return self.get_summary_verification(summary.id)

    def get_summary_verification(self, summary_id: int) -> Dict[str, Any]:
        summary = self._get_summary_or_404(summary_id)
        claims = (
            self.db.query(SummaryClaim)
            .filter(SummaryClaim.summary_id == summary.id, SummaryClaim.is_deleted == False)
            .order_by(SummaryClaim.id.asc())
            .all()
        )

        total = len(claims)
        counts = defaultdict(int)
        by_error = defaultdict(int)
        by_section: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        ev_covered = 0
        critical_errs = 0

        for c in claims:
            counts[c.verification_status] += 1
            if c.error_type and c.error_type != "NONE":
                by_error[c.error_type] += 1
            if c.evidences:
                ev_covered += 1
            if c.verification_status in HALLUCINATION_STATUSES and c.criticality in {"CRITICAL", "HIGH"}:
                critical_errs += 1
            resp = self._serialize_claim(c)
            by_section[c.section_name].append(resp)

        # Detect critical omissions independently from source documents
        docs = (
            self.db.query(Document)
            .filter(Document.encounter_id == summary.encounter_id, Document.is_deleted == False, Document.processing_status != "QUARANTINED")
            .all()
        )
        source_corpus = "\n".join(d.raw_text or "" for d in docs)
        summary_corpus = "\n".join(s.content or "" for s in summary.sections)
        omissions = detect_critical_omissions(source_corpus, summary_corpus)

        supported = counts["SUPPORTED"]
        factuality_pct = round((supported / total) * 100.0, 2) if total > 0 else 0.0
        coverage_pct = round((ev_covered / total) * 100.0, 2) if total > 0 else 0.0

        return {
            "summary_id": summary.id,
            "total_claims": total,
            "supported_claims": supported,
            "partially_supported_claims": counts["PARTIALLY_SUPPORTED"],
            "unsupported_claims": counts["UNSUPPORTED"],
            "contradicted_claims": counts["CONTRADICTED"],
            "temporally_inconsistent_claims": counts["TEMPORALLY_INCONSISTENT"],
            "unverifiable_claims": counts["UNVERIFIABLE"],
            "critical_errors_count": critical_errs,
            "overall_factuality_score": factuality_pct,
            "evidence_coverage_rate": coverage_pct,
            "verifier_version": VERIFIER_VERSION,
            "verified_at": claims[-1].verified_at.isoformat() if claims and claims[-1].verified_at else None,
            "claims_by_section": dict(by_section),
            "claims_by_error_type": dict(by_error),
            "omissions": omissions,
        }

    def _serialize_claim(self, claim: SummaryClaim) -> Dict[str, Any]:
        evs = []
        for e in claim.evidences:
            doc = self.db.query(Document).filter(Document.id == e.document_id).first() if e.document_id else None
            evs.append({
                "id": e.id,
                "evidence_id": e.evidence_id,
                "claim_id": e.claim_id,
                "document_id": e.document_id,
                "document_title": doc.file_name if doc else None,
                "page_number": e.page_number,
                "source_text": e.source_text,
                "match_type": e.match_type,
                "retrieval_score": e.retrieval_score,
                "evidence_rank": e.evidence_rank,
                "is_contradictory": e.is_contradictory,
                "created_at": e.created_at.isoformat(),
            })
        latest_res = claim.verification_results[-1] if claim.verification_results else None
        return {
            "id": claim.id,
            "claim_id": claim.claim_id,
            "summary_id": claim.summary_id,
            "encounter_id": claim.encounter_id,
            "patient_id": claim.patient_id,
            "section_name": claim.section_name,
            "claim_text": claim.claim_text,
            "claim_type": claim.claim_type,
            "source_status": claim.source_status,
            "verification_status": claim.verification_status,
            "error_type": claim.error_type,
            "confidence": claim.confidence,
            "criticality": claim.criticality,
            "verifier_version": claim.verifier_version,
            "verified_at": claim.verified_at.isoformat() if claim.verified_at else None,
            "doctor_reviewed": claim.doctor_reviewed,
            "doctor_review_status": claim.doctor_review_status,
            "doctor_notes": claim.doctor_notes,
            "reasoning": latest_res.reasoning if latest_res else None,
            "temporal_analysis": latest_res.temporal_analysis_result if latest_res else None,
            "evidences": evs,
            "created_at": claim.created_at.isoformat(),
        }

    def list_summary_claims(self, summary_id: int) -> List[Dict[str, Any]]:
        self._get_summary_or_404(summary_id)
        claims = (
            self.db.query(SummaryClaim)
            .filter(SummaryClaim.summary_id == summary_id, SummaryClaim.is_deleted == False)
            .order_by(SummaryClaim.id.asc())
            .all()
        )
        return [self._serialize_claim(c) for c in claims]

    def get_claim(self, claim_id: int) -> Dict[str, Any]:
        c = self.db.query(SummaryClaim).filter(SummaryClaim.id == claim_id, SummaryClaim.is_deleted == False).first()
        if not c:
            raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found")
        return self._serialize_claim(c)

    def review_claim(self, claim_id: int, req: SummaryClaimReviewRequest, actor: str = "Dr. K. S. Sharma") -> Dict[str, Any]:
        c = self.db.query(SummaryClaim).filter(SummaryClaim.id == claim_id, SummaryClaim.is_deleted == False).first()
        if not c:
            raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found")
        before = {"verification_status": c.verification_status, "error_type": c.error_type}
        c.doctor_reviewed = True
        c.doctor_review_status = req.doctor_review_status
        c.doctor_notes = req.doctor_notes
        if req.override_status:
            c.verification_status = req.override_status.value
        if req.override_error_type:
            c.error_type = req.override_error_type.value
        self.db.commit()
        self.db.refresh(c)
        self.audit.log(
            actor=actor,
            action="review_claim",
            entity_type="summary_claim",
            entity_id=c.id,
            description=f"Claim review: {req.doctor_review_status}",
            before_state=before,
            after_state={"verification_status": c.verification_status, "error_type": c.error_type, "notes": req.doctor_notes},
        )
        return self._serialize_claim(c)

    # ------------------------------------------------------------------
    # Experiment Runner: Baseline vs Proposed Comparison
    # ------------------------------------------------------------------
    def create_and_run_experiment(self, req: ExperimentCreate) -> Dict[str, Any]:
        exp = Experiment(
            experiment_id=req.experiment_id or f"EXP-{uuid.uuid4().hex[:8].upper()}",
            name=req.name,
            description=req.description,
            dataset_version=req.dataset_version,
            dataset_split=req.dataset_split.value,
            generator_model=req.generator_model,
            generator_version=req.generator_version,
            verifier_model=req.verifier_model,
            verifier_version=req.verifier_version,
            baseline_model=req.baseline_model or "naive-lexical-baseline",
            baseline_version=req.baseline_version or "baseline-v1.0",
            prompt_version=req.prompt_version,
            configuration_json=req.configuration_json or {},
            status="running",
            started_at=_utcnow(),
        )
        self.db.add(exp)
        self.db.flush()

        # Query frozen gold-standard claims for dataset split (never exposes perturbation metadata to verifier!)
        q = self.db.query(GoldStandardAnnotation).filter(GoldStandardAnnotation.is_deleted == False)
        if req.dataset_split.value != "all":
            q = q.filter(GoldStandardAnnotation.dataset_split == req.dataset_split.value)
        golds = q.all()

        proposed_records: List[Dict[str, Any]] = []
        baseline_records: List[Dict[str, Any]] = []

        for g in golds:
            claim = self.db.query(SummaryClaim).filter(SummaryClaim.id == g.claim_id).first()
            if not claim:
                continue

            # Scenario 17 Research Integrity: exclude synthetic demo records when exclude_synthetic=True
            if (req.configuration_json or {}).get("exclude_synthetic") is True:
                from app.models.db import Patient
                pat = self.db.query(Patient).filter(Patient.id == claim.patient_id).first()
                if pat and pat.data_source == "SYNTHETIC":
                    continue

            # 1. Proposed Hybrid Verifier (blind to gold & perturbation metadata)
            cands = retrieve_evidence_for_claim(
                self.db,
                encounter_id=claim.encounter_id,
                claim_text=claim.claim_text,
                patient_id=claim.patient_id,
                top_k=5,
            )
            outcome = verify_claim_hybrid(
                claim_text=claim.claim_text,
                claim_type=ClaimType(claim.claim_type) if claim.claim_type in ClaimType._value2member_map_ else ClaimType.OTHER,
                evidences=cands,
            )
            p_gold_hal = g.gold_status in HALLUCINATION_STATUSES
            p_pred_hal = outcome.status.value in HALLUCINATION_STATUSES
            self.db.add(ExperimentResult(
                experiment_id=exp.id,
                claim_id=claim.id,
                gold_annotation_id=g.id,
                verifier_type=VerifierType.PROPOSED_HYBRID.value,
                predicted_status=outcome.status.value,
                predicted_error_type=outcome.error_type.value,
                gold_status=g.gold_status,
                gold_error_type=g.gold_error_type,
                is_correct=(outcome.status.value == g.gold_status),
                is_hallucination_detected=(p_gold_hal and p_pred_hal),
                is_false_positive=(not p_gold_hal and p_pred_hal),
                is_false_negative=(p_gold_hal and not p_pred_hal),
                confidence=outcome.confidence,
                latency_ms=outcome.execution_time_ms,
                tokens_used=outcome.token_cost,
            ))
            proposed_records.append({
                "gold_status": g.gold_status,
                "gold_error_type": g.gold_error_type,
                "predicted_status": outcome.status.value,
            })

            # 2. Baseline Verifier on the exact same frozen source records
            docs = self.db.query(Document).filter(Document.encounter_id == claim.encounter_id, Document.is_deleted == False).all()
            raw_corpus = "\n".join(d.raw_text or "" for d in docs)
            b_status, b_err, b_conf, _ = _baseline_simple_verify(claim.claim_text, raw_corpus)
            b_pred_hal = b_status.value in HALLUCINATION_STATUSES
            self.db.add(ExperimentResult(
                experiment_id=exp.id,
                claim_id=claim.id,
                gold_annotation_id=g.id,
                verifier_type=VerifierType.BASELINE_LLM_JUDGE.value,
                predicted_status=b_status.value,
                predicted_error_type=b_err.value,
                gold_status=g.gold_status,
                gold_error_type=g.gold_error_type,
                is_correct=(b_status.value == g.gold_status),
                is_hallucination_detected=(p_gold_hal and b_pred_hal),
                is_false_positive=(not p_gold_hal and b_pred_hal),
                is_false_negative=(p_gold_hal and not b_pred_hal),
                confidence=b_conf,
                latency_ms=1.0,
                tokens_used=0,
            ))
            baseline_records.append({
                "gold_status": g.gold_status,
                "gold_error_type": g.gold_error_type,
                "predicted_status": b_status.value,
            })

        proposed_metrics = compute_verification_metrics(proposed_records)
        baseline_metrics = compute_verification_metrics(baseline_records)
        exp.summary_metrics_json = {
            "proposed": proposed_metrics,
            "baseline": baseline_metrics,
            "delta_f1": round(proposed_metrics["hallucination_f1"] - baseline_metrics["hallucination_f1"], 4),
            "delta_accuracy": round(proposed_metrics["accuracy"] - baseline_metrics["accuracy"], 4),
        }
        exp.status = "completed"
        exp.completed_at = _utcnow()
        self.db.commit()
        self.db.refresh(exp)
        return self._serialize_experiment(exp)

    def _serialize_experiment(self, exp: Experiment) -> Dict[str, Any]:
        return {
            "id": exp.id,
            "experiment_id": exp.experiment_id,
            "name": exp.name,
            "description": exp.description,
            "dataset_version": exp.dataset_version,
            "dataset_split": exp.dataset_split,
            "generator_model": exp.generator_model,
            "generator_version": exp.generator_version,
            "verifier_model": exp.verifier_model,
            "verifier_version": exp.verifier_version,
            "baseline_model": exp.baseline_model,
            "baseline_version": exp.baseline_version,
            "prompt_version": exp.prompt_version,
            "status": exp.status,
            "started_at": exp.started_at.isoformat() if exp.started_at else None,
            "completed_at": exp.completed_at.isoformat() if exp.completed_at else None,
            "summary_metrics_json": exp.summary_metrics_json or {},
            "total_claims_evaluated": len(exp.results) // 2 if exp.results else 0,
            "created_at": exp.created_at.isoformat(),
        }

    def list_experiments(self) -> List[Dict[str, Any]]:
        exps = self.db.query(Experiment).filter(Experiment.is_deleted == False).order_by(Experiment.created_at.desc()).all()
        return [self._serialize_experiment(e) for e in exps]

    def get_experiment(self, experiment_id: int) -> Dict[str, Any]:
        exp = self.db.query(Experiment).filter(Experiment.id == experiment_id, Experiment.is_deleted == False).first()
        if not exp:
            raise HTTPException(status_code=404, detail=f"Experiment {experiment_id} not found")
        return self._serialize_experiment(exp)
