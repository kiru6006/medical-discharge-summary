"""
Claim Extraction & Classification Engine (Research Phase 2).
Decomposes AI-generated clinical summaries into atomic SummaryClaims without
determining truth (strict separation between extraction and verification).
Supports composite sentence decomposition (H7).
"""

import re
from dataclasses import dataclass
from typing import List, Tuple

from app.verification.schemas import ClaimType, CriticalityLevel


PROMPT_ID = "CLAIM_EXTRACTOR_V1"
PROMPT_VERSION = "1.0.0"


@dataclass
class ExtractedClaimDraft:
    claim_text: str
    claim_type: ClaimType
    section_name: str
    criticality: CriticalityLevel
    is_composite_part: bool = False


CLAIM_TYPE_RULES: List[Tuple[ClaimType, CriticalityLevel, List[str]]] = [
    (ClaimType.ECHOCARDIOGRAM, CriticalityLevel.HIGH, [r"\blvef\b", r"\bejection\s+fraction\b", r"\becho\b", r"\brwma\b", r"\bmitral\b", r"\baortic\b", r"\btricuspid\b", r"\bvalve\b"]),
    (ClaimType.CATHETERIZATION, CriticalityLevel.HIGH, [r"\bangiogram\b", r"\bangiography\b", r"\blad\b", r"\blcx\b", r"\brca\b", r"\blmca\b", r"\btimi\b", r"\bstenosis\b", r"\bcath\b"]),
    (ClaimType.ECG, CriticalityLevel.HIGH, [r"\becg\b", r"\bekg\b", r"\bsinus\s+rhythm\b", r"\bst[\s-]?elevation\b", r"\bqtc\b", r"\batrial\s+fibrillation\b"]),
    (ClaimType.PROCEDURE, CriticalityLevel.CRITICAL, [r"\bpci\b", r"\bcabg\b", r"\bangioplasty\b", r"\bstent\b", r"\bunderwent\b", r"\bsurgery\b", r"\bpacemaker\b"]),
    (ClaimType.MEDICATION, CriticalityLevel.CRITICAL, [r"\baspirin\b", r"\becosprin\b", r"\bclopidogrel\b", r"\bticagrelor\b", r"\bprasugrel\b", r"\batorvastatin\b", r"\brosuvastatin\b", r"\bmetoprolol\b", r"\bcarvedilol\b", r"\bramipril\b", r"\bapixaban\b", r"\bwarfarin\b", r"\bheparin\b", r"\bmg\b", r"\bprescribed\b", r"\bdiscontinued\b", r"\badministered\b"]),
    (ClaimType.LAB_RESULT, CriticalityLevel.HIGH, [r"\btroponin\b", r"\bcreatinine\b", r"\bpotassium\b", r"\bhba1c\b", r"\bldl\b", r"\bhemoglobin\b", r"\bhb\b", r"\bmg/dl\b", r"\bmmol/l\b", r"\bng/ml\b", r"\bg/dl\b"]),
    (ClaimType.VITAL, CriticalityLevel.MEDIUM, [r"\bbp\b", r"\bblood\s+pressure\b", r"\bheart\s+rate\b", r"\bspo2\b", r"\bmmhg\b", r"\bbpm\b"]),
    (ClaimType.DIAGNOSIS, CriticalityLevel.CRITICAL, [r"\bstemi\b", r"\bnstemi\b", r"\bacs\b", r"\bmyocardial\s+infarction\b", r"\bcad\b", r"\bcoronary\s+artery\s+disease\b", r"\bheart\s+failure\b", r"\bdiagnosis\b"]),
    (ClaimType.COMORBIDITY, CriticalityLevel.MEDIUM, [r"\bhypertension\b", r"\bdiabetes\b", r"\bckd\b", r"\bchronic\s+kidney\b", r"\bdyslipidemia\b", r"\bsmok\w*\b"]),
    (ClaimType.SYMPTOM, CriticalityLevel.MEDIUM, [r"\bchest\s+pain\b", r"\bbreathlessness\b", r"\bdyspnea\b", r"\bpalpitation\b", r"\bsyncope\b"]),
    (ClaimType.TEMPORAL_EVENT, CriticalityLevel.HIGH, [r"\bimproved\s+from\b", r"\bdeclined\s+from\b", r"\bdecreased\s+from\b", r"\bincreased\s+from\b", r"\bbefore\b", r"\bafter\b", r"\blatest\b", r"\bprevious\b", r"\bsubsequently\b"]),
    (ClaimType.DEMOGRAPHIC, CriticalityLevel.LOW, [r"\byear[\s-]?old\b", r"\bmale\b", r"\bfemale\b", r"\bmrn\b", r"\badmitted\s+on\b"]),
    (ClaimType.CLINICAL_STATUS, CriticalityLevel.LOW, [r"\bstable\b", r"\bhemodynamically\b", r"\bdischarged\b", r"\bfollow[\s-]?up\b"]),
]


def classify_claim(claim_text: str) -> Tuple[ClaimType, CriticalityLevel]:
    low = claim_text.lower()
    # Temporal change phrasing gets prioritized if explicit longitudinal change words exist
    if re.search(r"\b(improved\s+from|declined\s+from|decreased\s+from|increased\s+from|performed\s+after|performed\s+before)\b", low):
        return ClaimType.TEMPORAL_EVENT, CriticalityLevel.HIGH
    for c_type, crit, patterns in CLAIM_TYPE_RULES:
        for pat in patterns:
            if re.search(pat, low):
                return c_type, crit
    return ClaimType.OTHER, CriticalityLevel.LOW


def _decompose_composite_sentence(sentence: str) -> List[Tuple[str, bool]]:
    """Decompose multi-fact sentences (e.g. 'Patient has CAD, underwent PCI in 2024 and currently has LVEF 42%.') into atomic clauses."""
    # Check if sentence has multiple distinct clinical facts joined by ';', ', and ', or ' and '
    # Avoid breaking single comparative claims like 'LVEF declined from 55% to 42%'
    if re.search(r"\bfrom\s+\d+.*\bto\s+\d+", sentence, re.IGNORECASE):
        return [(sentence, False)]

    parts = [p.strip(" ,.;") for p in re.split(r";|\band\s+(?=(?:currently|underwent|has|had|was|is|lvef|ldl|hba1c|patient|prescribed))", sentence, flags=re.IGNORECASE) if p.strip()]
    if len(parts) > 1:
        expanded: List[Tuple[str, bool]] = []
        for p in parts:
            sub = [s.strip(" ,.;") for s in re.split(r",\s+(?=(?:underwent|has|had|currently|prescribed|lvef|ldl|hba1c|troponin))", p, flags=re.IGNORECASE) if s.strip()]
            for s in sub:
                if len(s) >= 8:
                    expanded.append((s, True))
        if len(expanded) > 1:
            return expanded
    return [(sentence, False)]


def extract_claims_from_text(summary_text: str, section_name: str = "general") -> List[ExtractedClaimDraft]:
    """Extract atomic clinical claims from summary text without judging truth."""
    if not summary_text or not summary_text.strip():
        return []

    claims: List[ExtractedClaimDraft] = []
    # Split lines first, strip markdown bullet markers / headers / source tags
    for raw_line in summary_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("> **DRAFT") or line.startswith("> **WARNING"):
            continue
        # Remove markdown bullet & bold markers and trailing *(Source: ...)* citations
        clean = re.sub(r"^[-*•\d.]+\s+", "", line)
        clean = re.sub(r"\*\(Source:[^)]+\)\*", "", clean).strip()
        clean = clean.replace("**", "").strip()
        if len(clean) < 10:
            continue

        # Split into sentences while preserving decimals like 8.1 (no space after dot) and titles like Dr.
        sentences = re.split(r"(?<!\bDr)(?<!\bMr)(?<!\bMs)\.(?:\s+|$)", clean)
        for sent in sentences:
            sent = sent.strip()
            if len(sent) < 8:
                continue
            for clause, is_comp in _decompose_composite_sentence(sent):
                c_type, crit = classify_claim(clause)
                claims.append(ExtractedClaimDraft(
                    claim_text=clause,
                    claim_type=c_type,
                    section_name=section_name,
                    criticality=crit,
                    is_composite_part=is_comp,
                ))
    return claims
