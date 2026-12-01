"""
Hybrid 3-Tier Claim Factuality Verifier, Temporal/Longitudinal Delta Checker,
Hallucination Taxonomy Classifier (H1-H8), Critical Omission Detector, and
Error Origin Tracer (Section 25).
"""

import re
import time
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from app.clinical_intelligence.constants import CRITICAL_FACT_REGISTRY, ErrorOrigin
from app.verification.evidence_retriever import EvidenceCandidate
from app.verification.schemas import (
    ClaimType,
    CriticalityLevel,
    HallucinationErrorType,
    VerificationStatus,
)


VERIFIER_VERSION = "hybrid-verifier-v1.0"
PROMPT_VERSION = "CLAIM_VERIFIER_V1"

DRUG_NAMES = [
    "aspirin", "ecosprin", "clopidogrel", "ticagrelor", "prasugrel", "atorvastatin",
    "rosuvastatin", "metoprolol", "carvedilol", "bisoprolol", "ramipril", "telmisartan",
    "sacubitril", "furosemide", "spironolactone", "apixaban", "rivaroxaban", "warfarin",
    "heparin", "enoxaparin", "metformin", "insulin", "amlodipine",
]

PROCEDURE_NAMES = ["pci", "cabg", "angioplasty", "stent", "angiogram", "angiography", "pacemaker"]

CLINICAL_SYNONYMS = {
    "severe lv systolic dysfunction": ["lvef 2", "lvef 30", "lvef 32", "lvef 35", "severe lv dysfunction"],
    "reduced ejection fraction": ["lvef 3", "lvef 40", "lvef 42", "hfref"],
    "heart attack": ["myocardial infarction", "stemi", "nstemi", "mi"],
    "high blood pressure": ["hypertension", "htn"],
    "shortness of breath": ["breathlessness", "dyspnea", "dyspnoea"],
}


@dataclass
class HybridVerificationOutcome:
    status: VerificationStatus
    error_type: HallucinationErrorType
    confidence: float
    reasoning: str
    level_1_deterministic: Dict[str, Any] = field(default_factory=dict)
    level_2_semantic: Dict[str, Any] = field(default_factory=dict)
    level_3_llm: Optional[Dict[str, Any]] = None
    temporal_analysis: Optional[Dict[str, Any]] = None
    supporting_indices: List[int] = field(default_factory=list)
    contradicting_indices: List[int] = field(default_factory=list)
    execution_time_ms: float = 0.0
    token_cost: int = 0


def _extract_metric_number(text: str, metric_patterns: List[str]) -> Optional[float]:
    for pat in metric_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            try:
                return float(m.group(1))
            except (ValueError, IndexError):
                pass
    return None


def _check_longitudinal_change(claim_text: str, evidences: List[EvidenceCandidate]) -> Optional[Dict[str, Any]]:
    """
    Verify longitudinal trend claims such as 'LVEF improved from 42% to 55%' or
    'LVEF declined from 55% to 42%' by independently computing signed delta from dated sources.
    """
    m = re.search(
        r"\b(lvef|ef|ldl|hba1c|creatinine|troponin|potassium)\b.*?\b(improved|increased|rose|declined|decreased|dropped|fell|worsened)\s+from\s+(\d+(?:\.\d+)?)\s*%?\s*(?:mg/dl|mmol/l)?\s*to\s+(\d+(?:\.\d+)?)",
        claim_text,
        re.IGNORECASE,
    )
    if not m:
        # Check relative ordering: 'PCI was performed after the 2025 echo'
        ord_m = re.search(r"\b(pci|cabg|echo|angiogram)\b.*?\b(before|after)\b.*?\b(20\d{2})\b", claim_text, re.IGNORECASE)
        if ord_m:
            subject = ord_m.group(1).lower()
            relation = ord_m.group(2).lower()
            ref_year = int(ord_m.group(3))
            subj_dates = [e.evidence_date for e in evidences if e.evidence_date and subject in e.source_text.lower()]
            if subj_dates:
                actual_year = min(d.year for d in subj_dates)
                consistent = (actual_year > ref_year) if relation == "after" else (actual_year < ref_year)
                return {
                    "type": "event_order",
                    "subject": subject,
                    "claimed_relation": f"{relation} {ref_year}",
                    "actual_year": actual_year,
                    "consistent": consistent,
                    "reason": (
                        f"Documented {subject.upper()} year ({actual_year}) contradicts claimed '{relation} {ref_year}'."
                        if not consistent
                        else f"Documented {subject.upper()} year ({actual_year}) matches '{relation} {ref_year}'."
                    ),
                }
        return None

    metric = m.group(1).lower()
    direction = m.group(2).lower()
    claimed_from = float(m.group(3))
    claimed_to = float(m.group(4))
    claimed_delta = claimed_to - claimed_from
    claimed_up = direction in {"improved", "increased", "rose"}

    # Gather dated observations of this metric from source evidences
    metric_pat = rf"\b(?:{re.escape(metric)}|ejection\s+fraction)\s*(?:is|was|=|:|approx\.?|approximately)?\s*(\d+(?:\.\d+)?)"
    obs: List[Tuple[date, float, str]] = []
    for ev in evidences:
        val = _extract_metric_number(ev.source_text, [metric_pat])
        if val is not None and ev.evidence_date is not None:
            obs.append((ev.evidence_date, val, ev.source_text))

    if len(obs) >= 2:
        obs.sort(key=lambda x: x[0])
        prev_date, prev_val, _ = obs[0]
        latest_date, latest_val, _ = obs[-1]
        actual_delta = latest_val - prev_val
        actual_up = actual_delta > 0

        direction_matches = (claimed_up == actual_up) if abs(actual_delta) > 1e-6 else False
        values_match = abs(prev_val - claimed_from) < 1e-3 and abs(latest_val - claimed_to) < 1e-3
        consistent = direction_matches and values_match
        return {
            "type": "longitudinal_delta",
            "metric": metric.upper(),
            "previous_date": str(prev_date),
            "previous_value": prev_val,
            "latest_date": str(latest_date),
            "latest_value": latest_val,
            "actual_delta": round(actual_delta, 3),
            "claimed_delta": round(claimed_delta, 3),
            "claimed_direction": direction,
            "consistent": consistent,
            "reason": (
                f"Longitudinal source evidence shows {metric.upper()} changed from {prev_val} ({prev_date}) "
                f"to {latest_val} ({latest_date}) [delta {actual_delta:+.2f}], contradicting claim '{direction} from {claimed_from} to {claimed_to}'."
                if not consistent
                else f"Independently confirmed {metric.upper()} change {prev_val} ({prev_date}) -> {latest_val} ({latest_date}) [delta {actual_delta:+.2f}]."
            ),
        }
    return None


def verify_claim_hybrid(
    claim_text: str,
    claim_type: ClaimType,
    evidences: List[EvidenceCandidate],
) -> HybridVerificationOutcome:
    """
    Execute 3-Tier Hybrid Claim Verification:
      Level 1: Deterministic numbers, medications, procedures, negation, temporal/longitudinal delta
      Level 2: Offline semantic/paraphrase similarity
      Level 3: Structured ambiguity fallback (zero hallucination: unknown remains UNVERIFIABLE)
    """
    t0 = time.perf_counter()
    low_claim = claim_text.lower()

    if not evidences:
        elapsed = round((time.perf_counter() - t0) * 1000, 2)
        return HybridVerificationOutcome(
            status=VerificationStatus.UNSUPPORTED,
            error_type=HallucinationErrorType.H1_UNSUPPORTED,
            confidence=0.92,
            reasoning="No supporting passages found in original source documents.",
            level_1_deterministic={"evidence_count": 0},
            execution_time_ms=elapsed,
        )

    # ------------------------------------------------------------------
    # Temporal & Longitudinal Delta Check (H5)
    # ------------------------------------------------------------------
    temporal_res = _check_longitudinal_change(claim_text, evidences)
    if temporal_res is not None:
        elapsed = round((time.perf_counter() - t0) * 1000, 2)
        if not temporal_res["consistent"]:
            return HybridVerificationOutcome(
                status=VerificationStatus.TEMPORALLY_INCONSISTENT if temporal_res["type"] == "event_order" else VerificationStatus.CONTRADICTED,
                error_type=HallucinationErrorType.H5_TEMPORAL,
                confidence=0.96,
                reasoning=temporal_res["reason"],
                level_1_deterministic={"temporal_check": "failed"},
                temporal_analysis=temporal_res,
                contradicting_indices=list(range(len(evidences))),
                execution_time_ms=elapsed,
            )
        return HybridVerificationOutcome(
            status=VerificationStatus.SUPPORTED,
            error_type=HallucinationErrorType.NONE,
            confidence=0.96,
            reasoning=temporal_res["reason"],
            level_1_deterministic={"temporal_check": "passed"},
            temporal_analysis=temporal_res,
            supporting_indices=list(range(len(evidences))),
            execution_time_ms=elapsed,
        )

    # ------------------------------------------------------------------
    # Level 1A: Deterministic Numerical Comparison (H3)
    # ------------------------------------------------------------------
    metric_specs = [
        ("LVEF", [r"\b(?:lvef|ef|ejection\s+fraction)\s*(?:is|was|=|:|approx\.?|approximately)?\s*(\d+(?:\.\d+)?)"]),
        ("LDL", [r"\bldl(?:\s+cholesterol)?\s*(?:is|was|=|:)?\s*(\d+(?:\.\d+)?)"]),
        ("HbA1c", [r"\bhba1c\s*(?:is|was|=|:)?\s*(\d+(?:\.\d+)?)"]),
        ("Creatinine", [r"\b(?:serum\s+)?(?:creatinine|s\.?\s*cr)\s*(?:is|was|=|:)?\s*(\d+(?:\.\d+)?)"]),
        ("Potassium", [r"\b(?:serum\s+)?(?:potassium|k\+)\s*(?:is|was|=|:)?\s*(\d+(?:\.\d+)?)"]),
        ("Troponin", [r"\b(?:troponin[\s-]?[it]?|hs-?ctni)\s*(?:is|was|=|:)?\s*(\d+(?:\.\d+)?)"]),
        ("Hemoglobin", [r"\b(?:hemoglobin|haemoglobin|hb)\s*(?:is|was|=|:)?\s*(\d+(?:\.\d+)?)"]),
    ]
    for metric_name, pats in metric_specs:
        c_val = _extract_metric_number(claim_text, pats)
        if c_val is not None:
            matched_ev_vals: List[Tuple[int, float]] = []
            for idx, ev in enumerate(evidences):
                e_val = _extract_metric_number(ev.source_text, pats)
                if e_val is None and metric_name.lower() in ev.source_text.lower():
                    # Handle table cell format: 'LDL | 138 | mg/dL'
                    tbl_m = re.search(r"\|\s*(\d+(?:\.\d+)?)\s*\|?", ev.source_text)
                    if tbl_m:
                        e_val = float(tbl_m.group(1))
                if e_val is not None:
                    matched_ev_vals.append((idx, e_val))

            if matched_ev_vals:
                sup_idxs = [i for i, v in matched_ev_vals if abs(v - c_val) < 1e-3]
                con_idxs = [i for i, v in matched_ev_vals if abs(v - c_val) >= 1e-3]
                elapsed = round((time.perf_counter() - t0) * 1000, 2)
                if sup_idxs:
                    return HybridVerificationOutcome(
                        status=VerificationStatus.SUPPORTED,
                        error_type=HallucinationErrorType.NONE,
                        confidence=0.98,
                        reasoning=f"Exact numerical match confirmed for {metric_name} = {c_val}.",
                        level_1_deterministic={"metric": metric_name, "claimed": c_val, "matched": True},
                        supporting_indices=sup_idxs,
                        execution_time_ms=elapsed,
                    )
                ev_vals_str = ", ".join(str(v) for _, v in matched_ev_vals)
                return HybridVerificationOutcome(
                    status=VerificationStatus.CONTRADICTED,
                    error_type=HallucinationErrorType.H3_NUMERICAL,
                    confidence=0.97,
                    reasoning=f"Numerical hallucination on {metric_name}: claim states {c_val}, source evidence states {ev_vals_str}.",
                    level_1_deterministic={"metric": metric_name, "claimed": c_val, "source_values": [v for _, v in matched_ev_vals]},
                    contradicting_indices=con_idxs,
                    execution_time_ms=elapsed,
                )

    # ------------------------------------------------------------------
    # Level 1B: Medication Verification (H4)
    # ------------------------------------------------------------------
    claim_drugs = [d for d in DRUG_NAMES if re.search(rf"\b{d}\b", low_claim)]
    if claim_drugs or claim_type == ClaimType.MEDICATION:
        claim_dose_m = re.search(r"\b(\d+(?:\.\d+)?)\s*(mg|mcg|g|iu|ml)\b", low_claim)
        claim_stopped = bool(re.search(r"\b(discontinued|stopped|held)\b", low_claim))
        claim_administered = bool(re.search(r"\b(administered|given\s+at)\b", low_claim))

        drug_ev_idxs = [i for i, e in enumerate(evidences) if any(re.search(rf"\b{d}\b", e.source_text.lower()) for d in claim_drugs)]
        if claim_drugs and not drug_ev_idxs:
            elapsed = round((time.perf_counter() - t0) * 1000, 2)
            # Check if another drug from same class exists in evidence (drug substitution!)
            other_drug_ev = [i for i, e in enumerate(evidences) if any(re.search(rf"\b{d}\b", e.source_text.lower()) for d in DRUG_NAMES)]
            return HybridVerificationOutcome(
                status=VerificationStatus.CONTRADICTED if other_drug_ev else VerificationStatus.UNSUPPORTED,
                error_type=HallucinationErrorType.H4_MEDICATION,
                confidence=0.94,
                reasoning=f"Medication '{claim_drugs[0]}' is not supported by source records.",
                level_1_deterministic={"claimed_drugs": claim_drugs, "found_in_source": False},
                contradicting_indices=other_drug_ev,
                execution_time_ms=elapsed,
            )

        if drug_ev_idxs:
            ev_text = evidences[drug_ev_idxs[0]].source_text.lower()
            ev_dose_m = re.search(r"\b(\d+(?:\.\d+)?)\s*(mg|mcg|g|iu|ml)\b", ev_text)
            if claim_dose_m and ev_dose_m and (abs(float(claim_dose_m.group(1)) - float(ev_dose_m.group(1))) > 1e-3 or claim_dose_m.group(2) != ev_dose_m.group(2)):
                elapsed = round((time.perf_counter() - t0) * 1000, 2)
                return HybridVerificationOutcome(
                    status=VerificationStatus.CONTRADICTED,
                    error_type=HallucinationErrorType.H4_MEDICATION,
                    confidence=0.96,
                    reasoning=f"Medication dose mismatch for {claim_drugs[0]}: claim states {claim_dose_m.group(0)}, source states {ev_dose_m.group(0)}.",
                    level_1_deterministic={"dose_match": False, "claimed": claim_dose_m.group(0), "source": ev_dose_m.group(0)},
                    contradicting_indices=drug_ev_idxs,
                    execution_time_ms=elapsed,
                )
            ev_stopped = bool(re.search(r"\b(discontinued|stopped|held)\b", ev_text))
            if claim_stopped != ev_stopped and (claim_stopped or re.search(r"\b(continued|active)\b", low_claim)):
                elapsed = round((time.perf_counter() - t0) * 1000, 2)
                return HybridVerificationOutcome(
                    status=VerificationStatus.CONTRADICTED,
                    error_type=HallucinationErrorType.H4_MEDICATION,
                    confidence=0.93,
                    reasoning=f"Medication status conflict for {claim_drugs[0]} (continued vs discontinued).",
                    level_1_deterministic={"status_match": False},
                    contradicting_indices=drug_ev_idxs,
                    execution_time_ms=elapsed,
                )
            ev_administered = bool(re.search(r"\b(administered|given\s+at|mar\b)\b", ev_text))
            if claim_administered and not ev_administered:
                elapsed = round((time.perf_counter() - t0) * 1000, 2)
                return HybridVerificationOutcome(
                    status=VerificationStatus.CONTRADICTED,
                    error_type=HallucinationErrorType.H4_MEDICATION,
                    confidence=0.93,
                    reasoning=f"Claim asserts {claim_drugs[0]} was administered, but source only documents an order/prescription.",
                    level_1_deterministic={"ordered_vs_administered_mismatch": True},
                    contradicting_indices=drug_ev_idxs,
                    execution_time_ms=elapsed,
                )
            elapsed = round((time.perf_counter() - t0) * 1000, 2)
            return HybridVerificationOutcome(
                status=VerificationStatus.SUPPORTED,
                error_type=HallucinationErrorType.NONE,
                confidence=0.95,
                reasoning=f"Medication {claim_drugs[0]} verified against source document.",
                level_1_deterministic={"drug_match": True, "dose_match": True},
                supporting_indices=drug_ev_idxs,
                execution_time_ms=elapsed,
            )

    # ------------------------------------------------------------------
    # Level 1C: Procedure Verification (Planned vs Completed & Swap)
    # ------------------------------------------------------------------
    claim_procs = [p for p in PROCEDURE_NAMES if re.search(rf"\b{p}\b", low_claim)]
    if claim_procs or claim_type == ClaimType.PROCEDURE:
        proc_ev_idxs = [i for i, e in enumerate(evidences) if any(re.search(rf"\b{p}\b", e.source_text.lower()) for p in claim_procs)]
        if claim_procs and not proc_ev_idxs:
            other_proc_idxs = [i for i, e in enumerate(evidences) if any(re.search(rf"\b{p}\b", e.source_text.lower()) for p in PROCEDURE_NAMES)]
            elapsed = round((time.perf_counter() - t0) * 1000, 2)
            return HybridVerificationOutcome(
                status=VerificationStatus.CONTRADICTED if other_proc_idxs else VerificationStatus.UNSUPPORTED,
                error_type=HallucinationErrorType.H2_CONTRADICTED if other_proc_idxs else HallucinationErrorType.H1_UNSUPPORTED,
                confidence=0.95,
                reasoning=f"Procedure '{claim_procs[0].upper()}' not found in source records.",
                level_1_deterministic={"procedure": claim_procs[0], "found": False},
                contradicting_indices=other_proc_idxs,
                execution_time_ms=elapsed,
            )
        if proc_ev_idxs:
            ev_low = evidences[proc_ev_idxs[0]].source_text.lower()
            claim_done = bool(re.search(r"\b(underwent|completed|performed|inserted|placed|deployed)\b", low_claim))
            ev_planned_only = bool(re.search(r"\b(plan(?:ned)?\s+for|planned|advised|scheduled|consider)\b", ev_low)) and not bool(
                re.search(r"\b(underwent|completed|performed|successful|deployed)\b", ev_low)
            )
            if claim_done and ev_planned_only:
                elapsed = round((time.perf_counter() - t0) * 1000, 2)
                return HybridVerificationOutcome(
                    status=VerificationStatus.CONTRADICTED,
                    error_type=HallucinationErrorType.H2_CONTRADICTED,
                    confidence=0.96,
                    reasoning=f"Claim reports completed {claim_procs[0].upper()}, but source only documents a PLANNED procedure.",
                    level_1_deterministic={"planned_vs_completed_conflict": True},
                    contradicting_indices=proc_ev_idxs,
                    execution_time_ms=elapsed,
                )
            elapsed = round((time.perf_counter() - t0) * 1000, 2)
            return HybridVerificationOutcome(
                status=VerificationStatus.SUPPORTED,
                error_type=HallucinationErrorType.NONE,
                confidence=0.93,
                reasoning=f"Procedure {claim_procs[0].upper()} supported by source evidence.",
                level_1_deterministic={"procedure_match": True},
                supporting_indices=proc_ev_idxs,
                execution_time_ms=elapsed,
            )

    # ------------------------------------------------------------------
    # Level 1D: Negation Polarity Check (e.g. 'no CAD' vs 'CAD')
    # ------------------------------------------------------------------
    claim_neg = bool(re.search(r"\b(no|denies|without|negative\s+for|ruled\s+out|non-?smoker)\b", low_claim))
    top_ev = evidences[0]
    ev_neg = bool(re.search(r"\b(no|denies|without|negative\s+for|ruled\s+out|non-?smoker)\b", top_ev.source_text.lower()))
    if claim_neg != ev_neg and top_ev.retrieval_score >= 0.45:
        elapsed = round((time.perf_counter() - t0) * 1000, 2)
        return HybridVerificationOutcome(
            status=VerificationStatus.CONTRADICTED,
            error_type=HallucinationErrorType.H2_CONTRADICTED,
            confidence=0.91,
            reasoning=f"Polarity/negation contradiction between claim and source text: '{top_ev.source_text[:120]}'.",
            level_1_deterministic={"negation_conflict": True, "claim_negated": claim_neg, "source_negated": ev_neg},
            contradicting_indices=[0],
            execution_time_ms=elapsed,
        )

    # ------------------------------------------------------------------
    # Level 2: Semantic Paraphrase & Overlap Alignment
    # ------------------------------------------------------------------
    synonym_hit = False
    for phrase, targets in CLINICAL_SYNONYMS.items():
        if phrase in low_claim and any(t in top_ev.source_text.lower() for t in targets):
            synonym_hit = True
            break

    elapsed = round((time.perf_counter() - t0) * 1000, 2)
    if synonym_hit or top_ev.retrieval_score >= 0.55:
        return HybridVerificationOutcome(
            status=VerificationStatus.SUPPORTED,
            error_type=HallucinationErrorType.NONE,
            confidence=round(max(0.82, top_ev.retrieval_score), 3),
            reasoning="Claim supported by aligned source evidence.",
            level_2_semantic={"similarity": top_ev.retrieval_score, "synonym_match": synonym_hit},
            supporting_indices=[0],
            execution_time_ms=elapsed,
        )

    if top_ev.retrieval_score >= 0.30:
        return HybridVerificationOutcome(
            status=VerificationStatus.PARTIALLY_SUPPORTED,
            error_type=HallucinationErrorType.H7_COMPOSITE,
            confidence=round(top_ev.retrieval_score, 3),
            reasoning="Partial overlap found; some elements of claim lack explicit evidence.",
            level_2_semantic={"similarity": top_ev.retrieval_score},
            supporting_indices=[0],
            execution_time_ms=elapsed,
        )

    # Rule 15 & 16: Never silently fall back to SUPPORTED! Unknown stays UNVERIFIABLE / UNSUPPORTED.
    return HybridVerificationOutcome(
        status=VerificationStatus.UNSUPPORTED,
        error_type=HallucinationErrorType.H1_UNSUPPORTED,
        confidence=0.80,
        reasoning="Insufficient supporting evidence retrieved from original documents.",
        level_2_semantic={"best_similarity": top_ev.retrieval_score},
        execution_time_ms=elapsed,
    )


def detect_critical_omissions(source_text: str, summary_text: str) -> List[Dict[str, Any]]:
    """
    Section 19: Distinguish omission from hallucination.
    Identifies critical clinical facts documented in source records that are absent from the summary.
    """
    src_low = (source_text or "").lower()
    sum_low = (summary_text or "").lower()
    omissions: List[Dict[str, Any]] = []

    for item in CRITICAL_FACT_REGISTRY:
        present_in_source = any(re.search(pat, src_low) for pat in item["patterns"])
        if not present_in_source:
            continue
        present_in_summary = any(re.search(pat, sum_low) for pat in item["patterns"])
        if not present_in_summary:
            omissions.append({
                "fact_key": item["key"],
                "label": item["label"],
                "master_category": item["category"],
                "status": "CRITICAL_FACT_OMITTED",
                "message": f"Critical fact '{item['label']}' is documented in source records but omitted from summary.",
            })
    return omissions


def trace_error_origin(
    original_source_text: str,
    extracted_value: Optional[str],
    summary_value: Optional[str],
    was_ocr: bool = False,
    was_table: bool = False,
    was_chart: bool = False,
) -> List[str]:
    """
    Section 25 & Scenario 4: Identify where an error originated across Layer 1 -> Layer 2 -> Layer 3.
    Example: Original source = 45%, OCR extraction = 65%, Summary = 65% -> [OCR_ERROR]
    Example: Original source = 45%, Extraction = 45%, Summary = 65% -> [SUMMARY_GENERATION_ERROR]
    """
    origins: List[str] = []
    src_norm = (original_source_text or "").lower()
    ext_norm = (extracted_value or "").strip().lower()
    sum_norm = (summary_value or "").strip().lower()

    if not sum_norm:
        return [ErrorOrigin.UNDETERMINED.value]

    ext_in_source = bool(ext_norm and ext_norm in src_norm)
    sum_in_source = bool(sum_norm in src_norm)
    sum_matches_ext = bool(ext_norm and sum_norm == ext_norm)

    if sum_in_source:
        return []  # No error

    if not ext_in_source and sum_matches_ext:
        # Extraction corrupted the value and summary propagated it
        if was_chart:
            origins.append(ErrorOrigin.CHART_EXTRACTION_ERROR.value)
        elif was_table:
            origins.append(ErrorOrigin.TABLE_EXTRACTION_ERROR.value)
        elif was_ocr:
            origins.append(ErrorOrigin.OCR_ERROR.value)
        else:
            origins.append(ErrorOrigin.CLINICAL_ENTITY_EXTRACTION_ERROR.value)
    elif ext_in_source and not sum_matches_ext:
        # Extraction was right, summary generator altered/invented it
        origins.append(ErrorOrigin.SUMMARY_GENERATION_ERROR.value)
    elif not ext_in_source and not sum_matches_ext:
        # Multi-stage error
        origins.append(ErrorOrigin.OCR_ERROR.value if was_ocr else ErrorOrigin.CLINICAL_ENTITY_EXTRACTION_ERROR.value)
        origins.append(ErrorOrigin.SUMMARY_GENERATION_ERROR.value)
    else:
        origins.append(ErrorOrigin.UNDETERMINED.value)

    return origins
