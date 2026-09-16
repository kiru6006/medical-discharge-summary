"""v3_0_research_verification_models

Revision ID: 4f892a01bcde
Revises: 38346ef5005e
Create Date: 2026-09-16 11:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4f892a01bcde'
down_revision: Union[str, None] = '38346ef5005e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. summary_claims
    op.create_table(
        'summary_claims',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('claim_id', sa.String(length=100), nullable=False),
        sa.Column('summary_id', sa.Integer(), nullable=False),
        sa.Column('encounter_id', sa.Integer(), nullable=False),
        sa.Column('patient_id', sa.Integer(), nullable=False),
        sa.Column('section_name', sa.String(length=100), nullable=False),
        sa.Column('claim_text', sa.Text(), nullable=False),
        sa.Column('claim_type', sa.String(length=50), nullable=False),
        sa.Column('source_status', sa.String(length=50), server_default='GENERATED', nullable=False),
        sa.Column('verification_status', sa.String(length=50), server_default='PENDING', nullable=False),
        sa.Column('error_type', sa.String(length=50), nullable=True),
        sa.Column('confidence', sa.Float(), server_default='0.0', nullable=False),
        sa.Column('criticality', sa.String(length=20), server_default='MEDIUM', nullable=False),
        sa.Column('verifier_version', sa.String(length=100), nullable=True),
        sa.Column('verified_at', sa.DateTime(), nullable=True),
        sa.Column('doctor_reviewed', sa.Boolean(), server_default='0', nullable=False),
        sa.Column('doctor_review_status', sa.String(length=50), nullable=True),
        sa.Column('doctor_notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
        sa.ForeignKeyConstraint(['encounter_id'], ['encounters.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['summary_id'], ['discharge_summaries.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_summary_claims_claim_id', 'summary_claims', ['claim_id'], unique=True)
    op.create_index('ix_summary_claims_summary_id', 'summary_claims', ['summary_id'], unique=False)
    op.create_index('ix_summary_claims_encounter_id', 'summary_claims', ['encounter_id'], unique=False)
    op.create_index('ix_summary_claims_patient_id', 'summary_claims', ['patient_id'], unique=False)
    op.create_index('ix_summary_claims_section_name', 'summary_claims', ['section_name'], unique=False)
    op.create_index('ix_summary_claims_claim_type', 'summary_claims', ['claim_type'], unique=False)
    op.create_index('ix_summary_claims_verification_status', 'summary_claims', ['verification_status'], unique=False)
    op.create_index('ix_summary_claims_error_type', 'summary_claims', ['error_type'], unique=False)
    op.create_index('ix_summary_claims_criticality', 'summary_claims', ['criticality'], unique=False)

    # 2. claim_evidences
    op.create_table(
        'claim_evidences',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('evidence_id', sa.String(length=100), nullable=False),
        sa.Column('claim_id', sa.Integer(), nullable=False),
        sa.Column('document_id', sa.Integer(), nullable=True),
        sa.Column('page_number', sa.Integer(), nullable=True),
        sa.Column('source_text', sa.Text(), nullable=False),
        sa.Column('bounding_box', sa.JSON(), nullable=True),
        sa.Column('match_type', sa.String(length=50), server_default='NORMALIZED_TEXT', nullable=False),
        sa.Column('retrieval_score', sa.Float(), server_default='0.0', nullable=False),
        sa.Column('evidence_rank', sa.Integer(), server_default='1', nullable=False),
        sa.Column('is_contradictory', sa.Boolean(), server_default='0', nullable=False),
        sa.Column('metadata_json', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
        sa.ForeignKeyConstraint(['claim_id'], ['summary_claims.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_claim_evidences_evidence_id', 'claim_evidences', ['evidence_id'], unique=True)
    op.create_index('ix_claim_evidences_claim_id', 'claim_evidences', ['claim_id'], unique=False)
    op.create_index('ix_claim_evidences_document_id', 'claim_evidences', ['document_id'], unique=False)

    # 3. verification_results
    op.create_table(
        'verification_results',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('claim_id', sa.Integer(), nullable=False),
        sa.Column('verifier_type', sa.String(length=50), nullable=False),
        sa.Column('verifier_version', sa.String(length=100), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('error_type', sa.String(length=50), nullable=True),
        sa.Column('confidence', sa.Float(), server_default='0.0', nullable=False),
        sa.Column('reasoning', sa.Text(), nullable=False),
        sa.Column('level_1_deterministic_result', sa.JSON(), nullable=True),
        sa.Column('level_2_semantic_result', sa.JSON(), nullable=True),
        sa.Column('level_3_llm_result', sa.JSON(), nullable=True),
        sa.Column('temporal_analysis_result', sa.JSON(), nullable=True),
        sa.Column('model_name', sa.String(length=100), nullable=True),
        sa.Column('prompt_version', sa.String(length=100), nullable=True),
        sa.Column('execution_time_ms', sa.Float(), nullable=True),
        sa.Column('token_cost', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
        sa.ForeignKeyConstraint(['claim_id'], ['summary_claims.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_verification_results_claim_id', 'verification_results', ['claim_id'], unique=False)
    op.create_index('ix_verification_results_verifier_type', 'verification_results', ['verifier_type'], unique=False)
    op.create_index('ix_verification_results_status', 'verification_results', ['status'], unique=False)

    # 4. verification_experiments
    op.create_table(
        'verification_experiments',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('experiment_id', sa.String(length=100), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('dataset_version', sa.String(length=100), nullable=False),
        sa.Column('dataset_split', sa.String(length=50), server_default='test', nullable=False),
        sa.Column('generator_model', sa.String(length=100), nullable=False),
        sa.Column('generator_version', sa.String(length=100), nullable=False),
        sa.Column('verifier_model', sa.String(length=100), nullable=False),
        sa.Column('verifier_version', sa.String(length=100), nullable=False),
        sa.Column('baseline_model', sa.String(length=100), nullable=True),
        sa.Column('baseline_version', sa.String(length=100), nullable=True),
        sa.Column('prompt_version', sa.String(length=100), nullable=False),
        sa.Column('configuration_json', sa.JSON(), nullable=True),
        sa.Column('status', sa.String(length=50), server_default='created', nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('summary_metrics_json', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_verification_experiments_experiment_id', 'verification_experiments', ['experiment_id'], unique=True)
    op.create_index('ix_verification_experiments_dataset_version', 'verification_experiments', ['dataset_version'], unique=False)
    op.create_index('ix_verification_experiments_status', 'verification_experiments', ['status'], unique=False)

    # 5. gold_standard_annotations
    op.create_table(
        'gold_standard_annotations',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('claim_id', sa.Integer(), nullable=False),
        sa.Column('dataset_name', sa.String(length=100), nullable=False),
        sa.Column('dataset_split', sa.String(length=50), server_default='test', nullable=False),
        sa.Column('gold_status', sa.String(length=50), nullable=False),
        sa.Column('gold_error_type', sa.String(length=50), server_default='NONE', nullable=False),
        sa.Column('criticality', sa.String(length=20), server_default='MEDIUM', nullable=False),
        sa.Column('is_injected_perturbation', sa.Boolean(), server_default='0', nullable=False),
        sa.Column('perturbation_type', sa.String(length=100), nullable=True),
        sa.Column('original_unperturbed_text', sa.Text(), nullable=True),
        sa.Column('evidence_document_id', sa.Integer(), nullable=True),
        sa.Column('evidence_page_number', sa.Integer(), nullable=True),
        sa.Column('evidence_quote', sa.Text(), nullable=True),
        sa.Column('annotator_id', sa.String(length=100), server_default='expert_cardiologist_1', nullable=False),
        sa.Column('clinical_notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
        sa.ForeignKeyConstraint(['claim_id'], ['summary_claims.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['evidence_document_id'], ['documents.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_gold_standard_annotations_claim_id', 'gold_standard_annotations', ['claim_id'], unique=True)
    op.create_index('ix_gold_standard_annotations_dataset_name', 'gold_standard_annotations', ['dataset_name'], unique=False)
    op.create_index('ix_gold_standard_annotations_dataset_split', 'gold_standard_annotations', ['dataset_split'], unique=False)
    op.create_index('ix_gold_standard_annotations_is_injected_perturbation', 'gold_standard_annotations', ['is_injected_perturbation'], unique=False)

    # 6. experiment_results
    op.create_table(
        'experiment_results',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('experiment_id', sa.Integer(), nullable=False),
        sa.Column('claim_id', sa.Integer(), nullable=False),
        sa.Column('gold_annotation_id', sa.Integer(), nullable=True),
        sa.Column('verifier_type', sa.String(length=50), nullable=False),
        sa.Column('predicted_status', sa.String(length=50), nullable=False),
        sa.Column('predicted_error_type', sa.String(length=50), nullable=True),
        sa.Column('gold_status', sa.String(length=50), nullable=True),
        sa.Column('gold_error_type', sa.String(length=50), nullable=True),
        sa.Column('is_correct', sa.Boolean(), server_default='0', nullable=False),
        sa.Column('is_hallucination_detected', sa.Boolean(), server_default='0', nullable=False),
        sa.Column('is_false_positive', sa.Boolean(), server_default='0', nullable=False),
        sa.Column('is_false_negative', sa.Boolean(), server_default='0', nullable=False),
        sa.Column('confidence', sa.Float(), server_default='0.0', nullable=False),
        sa.Column('latency_ms', sa.Float(), nullable=True),
        sa.Column('tokens_used', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
        sa.ForeignKeyConstraint(['claim_id'], ['summary_claims.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['experiment_id'], ['verification_experiments.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['gold_annotation_id'], ['gold_standard_annotations.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_experiment_results_experiment_id', 'experiment_results', ['experiment_id'], unique=False)
    op.create_index('ix_experiment_results_claim_id', 'experiment_results', ['claim_id'], unique=False)


def downgrade() -> None:
    op.drop_table('experiment_results')
    op.drop_table('gold_standard_annotations')
    op.drop_table('verification_experiments')
    op.drop_table('verification_results')
    op.drop_table('claim_evidences')
    op.drop_table('summary_claims')
