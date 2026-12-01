"""
Research Evaluation Metrics (Section 25-27 of Master Prompt & Section 26 of Clinical Intelligence).
Maintains three separate metric families:
  A. Extraction quality (CER, WER, numeric exact-match)
  B. Summary factuality & hallucination detection (Accuracy, Precision, Recall, F1, FPR, FNR, Confusion Matrix, Evidence Traceability)
  C. Physician agreement (exact agreement, Cohen's kappa)
"""

from typing import Any, Dict, List, Tuple


HALLUCINATION_STATUSES = {"UNSUPPORTED", "CONTRADICTED", "TEMPORALLY_INCONSISTENT"}


def _edit_distance(seq1: List[Any], seq2: List[Any]) -> int:
    m, n = len(seq1), len(seq2)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev = dp[0]
        dp[0] = i
        for j in range(1, n + 1):
            temp = dp[j]
            cost = 0 if seq1[i - 1] == seq2[j - 1] else 1
            dp[j] = min(dp[j] + 1, dp[j - 1] + 1, prev + cost)
            prev = temp
    return dp[n]


def compute_cer(reference: str, hypothesis: str) -> float:
    """Character Error Rate (CER)."""
    ref = list(reference or "")
    hyp = list(hypothesis or "")
    if not ref:
        return 0.0 if not hyp else 1.0
    return round(_edit_distance(ref, hyp) / len(ref), 4)


def compute_wer(reference: str, hypothesis: str) -> float:
    """Word Error Rate (WER)."""
    ref = (reference or "").split()
    hyp = (hypothesis or "").split()
    if not ref:
        return 0.0 if not hyp else 1.0
    return round(_edit_distance(ref, hyp) / len(ref), 4)


def compute_verification_metrics(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Compute full claim-level & hallucination detection metrics from paired (gold_status, predicted_status) records.
    """
    total = len(records)
    if total == 0:
        return {
            "sample_size": 0,
            "accuracy": 0.0,
            "hallucination_precision": 0.0,
            "hallucination_recall": 0.0,
            "hallucination_f1": 0.0,
            "false_positive_rate": 0.0,
            "false_negative_rate": 0.0,
            "confusion_matrix": {"tp": 0, "fp": 0, "tn": 0, "fn": 0},
            "by_error_type": {},
        }

    exact_correct = 0
    tp = fp = tn = fn = 0
    by_error: Dict[str, Dict[str, int]] = {}

    for r in records:
        gold = str(r.get("gold_status", "SUPPORTED")).upper()
        pred = str(r.get("predicted_status", "SUPPORTED")).upper()
        gold_err = str(r.get("gold_error_type", "NONE") or "NONE").upper()

        if gold == pred:
            exact_correct += 1

        gold_is_hal = gold in HALLUCINATION_STATUSES
        pred_is_hal = pred in HALLUCINATION_STATUSES

        if gold_is_hal and pred_is_hal:
            tp += 1
        elif not gold_is_hal and pred_is_hal:
            fp += 1
        elif not gold_is_hal and not pred_is_hal:
            tn += 1
        else:
            fn += 1

        if gold_err != "NONE":
            bucket = by_error.setdefault(gold_err, {"total": 0, "detected": 0})
            bucket["total"] += 1
            if pred_is_hal:
                bucket["detected"] += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0

    by_error_rates = {
        k: {"total": v["total"], "detected": v["detected"], "recall": round(v["detected"] / v["total"], 4)}
        for k, v in by_error.items()
    }

    return {
        "sample_size": total,
        "accuracy": round(exact_correct / total, 4),
        "hallucination_precision": round(precision, 4),
        "hallucination_recall": round(recall, 4),
        "hallucination_f1": round(f1, 4),
        "false_positive_rate": round(fpr, 4),
        "false_negative_rate": round(fnr, 4),
        "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "by_error_type": by_error_rates,
    }


def compute_cohens_kappa(pairs: List[Tuple[str, str]]) -> Dict[str, float]:
    """Compute observed agreement and Cohen's kappa between AI verifier and independent physician."""
    n = len(pairs)
    if n == 0:
        return {"agreement_rate": 0.0, "cohens_kappa": 0.0}
    agree = sum(1 for a, b in pairs if a == b)
    po = agree / n

    labels = sorted({x for p in pairs for x in p})
    pe = 0.0
    for lbl in labels:
        p_a = sum(1 for a, _ in pairs if a == lbl) / n
        p_b = sum(1 for _, b in pairs if b == lbl) / n
        pe += p_a * p_b

    kappa = (po - pe) / (1.0 - pe) if abs(1.0 - pe) > 1e-9 else 1.0
    return {"agreement_rate": round(po, 4), "cohens_kappa": round(kappa, 4)}
