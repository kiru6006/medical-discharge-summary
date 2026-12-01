"""REST API endpoints for Research Factuality Verification, Claims & Experiments."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.verification.schemas import (
    SummaryClaimReviewRequest,
    ExperimentCreate,
)
from app.verification.service import VerificationService

router = APIRouter(tags=["Factuality Verification & Research"])


@router.post("/summaries/{summary_id}/verify")
def verify_summary(summary_id: int, db: Session = Depends(get_db)):
    """Extract atomic claims, retrieve independent raw evidence, and run hybrid factuality verification."""
    return VerificationService(db).verify_summary(summary_id)


@router.get("/summaries/{summary_id}/verification")
def get_summary_verification(summary_id: int, db: Session = Depends(get_db)):
    """Retrieve aggregate verification overview, error taxonomy counts, and critical omissions."""
    return VerificationService(db).get_summary_verification(summary_id)


@router.get("/summaries/{summary_id}/claims")
def list_summary_claims(summary_id: int, db: Session = Depends(get_db)):
    return VerificationService(db).list_summary_claims(summary_id)


@router.get("/claims/{claim_id}")
def get_claim(claim_id: int, db: Session = Depends(get_db)):
    return VerificationService(db).get_claim(claim_id)


@router.get("/claims/{claim_id}/evidence")
def get_claim_evidence(claim_id: int, db: Session = Depends(get_db)):
    claim = VerificationService(db).get_claim(claim_id)
    return claim.get("evidences", [])


@router.post("/claims/{claim_id}/review")
def review_claim(claim_id: int, req: SummaryClaimReviewRequest, db: Session = Depends(get_db)):
    return VerificationService(db).review_claim(claim_id, req)


@router.get("/experiments")
def list_experiments(db: Session = Depends(get_db)):
    return VerificationService(db).list_experiments()


@router.post("/experiments", status_code=status.HTTP_201_CREATED)
def create_and_run_experiment(req: ExperimentCreate, db: Session = Depends(get_db)):
    return VerificationService(db).create_and_run_experiment(req)


@router.get("/experiments/{experiment_id}")
def get_experiment(experiment_id: int, db: Session = Depends(get_db)):
    return VerificationService(db).get_experiment(experiment_id)


@router.get("/experiments/{experiment_id}/metrics")
def get_experiment_metrics(experiment_id: int, db: Session = Depends(get_db)):
    exp = VerificationService(db).get_experiment(experiment_id)
    return exp.get("summary_metrics_json", {})


@router.get("/experiments/{experiment_id}/comparison")
def get_experiment_comparison(experiment_id: int, db: Session = Depends(get_db)):
    exp = VerificationService(db).get_experiment(experiment_id)
    metrics = exp.get("summary_metrics_json", {})
    return {
        "experiment_id": exp["experiment_id"],
        "name": exp["name"],
        "proposed": metrics.get("proposed", {}),
        "baseline": metrics.get("baseline", {}),
        "delta_f1": metrics.get("delta_f1", 0.0),
        "delta_accuracy": metrics.get("delta_accuracy", 0.0),
    }
