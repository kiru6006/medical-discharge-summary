"""v3_1_clinical_document_intelligence

Revision ID: 5a9b3c4d5e6f
Revises: 4f892a01bcde
Create Date: 2026-12-01 15:52:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '5a9b3c4d5e6f'
down_revision: Union[str, None] = '4f892a01bcde'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _table_exists(name: str) -> bool:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    return name in insp.get_table_names()


def _column_exists(table: str, col: str) -> bool:
    conn = op.get_bind()
    insp = sa.inspect(conn)
    return col in [c['name'] for c in insp.get_columns(table)]


def upgrade() -> None:
    # Extend documents table safely
    doc_cols = [
        ('checksum_sha256', sa.Column('checksum_sha256', sa.String(length=64), nullable=True)),
        ('clinical_department', sa.Column('clinical_department', sa.String(length=100), nullable=True)),
        ('author_name', sa.Column('author_name', sa.String(length=200), nullable=True)),
        ('professional_role', sa.Column('professional_role', sa.String(length=100), nullable=True)),
        ('clinical_event_date', sa.Column('clinical_event_date', sa.Date(), nullable=True)),
        ('uploading_user', sa.Column('uploading_user', sa.String(length=200), nullable=True, server_default='Dr. K. S. Sharma')),
        ('processing_status', sa.Column('processing_status', sa.String(length=40), nullable=False, server_default='UPLOADED')),
        ('review_status', sa.Column('review_status', sa.String(length=40), nullable=False, server_default='NOT_REVIEWED')),
        ('quarantine_reason', sa.Column('quarantine_reason', sa.Text(), nullable=True)),
        ('has_handwriting', sa.Column('has_handwriting', sa.Boolean(), nullable=False, server_default='0')),
        ('has_tables', sa.Column('has_tables', sa.Boolean(), nullable=False, server_default='0')),
        ('has_charts', sa.Column('has_charts', sa.Boolean(), nullable=False, server_default='0')),
        ('security_flags', sa.Column('security_flags', sa.JSON(), nullable=True)),
    ]
    missing_cols = [(n, c) for n, c in doc_cols if not _column_exists('documents', n)]
    if missing_cols:
        with op.batch_alter_table('documents', schema=None) as batch_op:
            for _, col in missing_cols:
                batch_op.add_column(col)

    if not _table_exists('document_pages'):
        op.create_table(
            'document_pages',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('document_id', sa.Integer(), nullable=False),
            sa.Column('page_number', sa.Integer(), nullable=False),
            sa.Column('page_category', sa.String(length=80), server_default='unclassified', nullable=False),
            sa.Column('clinical_department', sa.String(length=100), nullable=True),
            sa.Column('professional_role', sa.String(length=100), nullable=True),
            sa.Column('document_date', sa.Date(), nullable=True),
            sa.Column('original_image_path', sa.String(length=1000), nullable=True),
            sa.Column('processed_image_path', sa.String(length=1000), nullable=True),
            sa.Column('native_text', sa.Text(), nullable=True),
            sa.Column('ocr_text', sa.Text(), nullable=True),
            sa.Column('ocr_confidence', sa.Float(), nullable=True),
            sa.Column('has_text', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('has_tables', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('has_handwriting', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('has_images', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('has_charts', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('tables_json', sa.JSON(), nullable=True),
            sa.Column('charts_json', sa.JSON(), nullable=True),
            sa.Column('extraction_status', sa.String(length=40), server_default='EXTRACTED', nullable=False),
            sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
            sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id'),
        )

    if not _table_exists('evidence_spans'):
        op.create_table(
            'evidence_spans',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('evidence_uid', sa.String(length=100), nullable=False),
            sa.Column('document_id', sa.Integer(), nullable=False),
            sa.Column('page_id', sa.Integer(), nullable=True),
            sa.Column('page_number', sa.Integer(), server_default='1', nullable=False),
            sa.Column('original_text', sa.Text(), nullable=False),
            sa.Column('char_start', sa.Integer(), nullable=True),
            sa.Column('char_end', sa.Integer(), nullable=True),
            sa.Column('bounding_box', sa.JSON(), nullable=True),
            sa.Column('table_row', sa.Integer(), nullable=True),
            sa.Column('table_col', sa.Integer(), nullable=True),
            sa.Column('evidence_type', sa.String(length=40), server_default='native_text', nullable=False),
            sa.Column('clinical_event_date', sa.DateTime(), nullable=True),
            sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
            sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['page_id'], ['document_pages.id'], ondelete='SET NULL'),
            sa.PrimaryKeyConstraint('id'),
        )

    if not _table_exists('clinical_facts'):
        op.create_table(
            'clinical_facts',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('fact_uid', sa.String(length=100), nullable=False),
            sa.Column('patient_id', sa.Integer(), nullable=False),
            sa.Column('encounter_id', sa.Integer(), nullable=False),
            sa.Column('document_id', sa.Integer(), nullable=False),
            sa.Column('evidence_span_id', sa.Integer(), nullable=True),
            sa.Column('master_category', sa.String(length=5), nullable=False),
            sa.Column('fact_type', sa.String(length=60), nullable=False),
            sa.Column('fact_label', sa.String(length=200), server_default='', nullable=False),
            sa.Column('original_text', sa.Text(), nullable=False),
            sa.Column('original_value', sa.String(length=300), nullable=True),
            sa.Column('original_unit', sa.String(length=80), nullable=True),
            sa.Column('normalized_value', sa.String(length=300), nullable=True),
            sa.Column('normalized_unit', sa.String(length=80), nullable=True),
            sa.Column('normalized_term', sa.String(length=200), nullable=True),
            sa.Column('conversion_method', sa.String(length=100), nullable=True),
            sa.Column('structured_payload', sa.JSON(), nullable=True),
            sa.Column('extraction_status', sa.String(length=40), server_default='EXTRACTED', nullable=False),
            sa.Column('clinical_event_status', sa.String(length=40), server_default='CURRENT', nullable=False),
            sa.Column('negation_status', sa.String(length=30), server_default='AFFIRMED', nullable=False),
            sa.Column('uncertainty_status', sa.String(length=40), server_default='CERTAIN', nullable=False),
            sa.Column('verification_status', sa.String(length=40), server_default='UNVERIFIABLE', nullable=False),
            sa.Column('human_review_status', sa.String(length=40), server_default='NOT_REVIEWED', nullable=False),
            sa.Column('clinical_event_date', sa.DateTime(), nullable=True),
            sa.Column('documentation_date', sa.DateTime(), nullable=True),
            sa.Column('source_author', sa.String(length=200), nullable=True),
            sa.Column('professional_role', sa.String(length=100), nullable=True),
            sa.Column('department', sa.String(length=100), nullable=True),
            sa.Column('extraction_confidence', sa.Float(), server_default='0.85', nullable=False),
            sa.Column('extraction_version', sa.String(length=50), server_default='ci-v3.1', nullable=False),
            sa.Column('parser_version', sa.String(length=50), server_default='multiformat-v1', nullable=False),
            sa.Column('duplicate_group_id', sa.String(length=100), nullable=True),
            sa.Column('is_duplicate_mention', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('conflict_group_id', sa.String(length=100), nullable=True),
            sa.Column('is_conflicting', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('conflict_details', sa.JSON(), nullable=True),
            sa.Column('assigned_reviewer_role', sa.String(length=100), nullable=True),
            sa.Column('assigned_reviewer_name', sa.String(length=200), nullable=True),
            sa.Column('error_origins', sa.JSON(), nullable=True),
            sa.Column('reviewed_value', sa.String(length=300), nullable=True),
            sa.Column('reviewed_category', sa.String(length=5), nullable=True),
            sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
            sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['encounter_id'], ['encounters.id'], ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['evidence_span_id'], ['evidence_spans.id'], ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id'),
        )

    if not _table_exists('physician_reviews'):
        op.create_table(
            'physician_reviews',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('review_uid', sa.String(length=100), nullable=False),
            sa.Column('patient_id', sa.Integer(), nullable=False),
            sa.Column('encounter_id', sa.Integer(), nullable=False),
            sa.Column('target_type', sa.String(length=40), nullable=False),
            sa.Column('target_id', sa.Integer(), nullable=False),
            sa.Column('reviewer_id', sa.String(length=100), nullable=False),
            sa.Column('reviewer_name', sa.String(length=200), nullable=False),
            sa.Column('reviewer_role', sa.String(length=100), nullable=False),
            sa.Column('original_value', sa.JSON(), nullable=True),
            sa.Column('reviewed_value', sa.JSON(), nullable=True),
            sa.Column('decision', sa.String(length=50), nullable=False),
            sa.Column('correction_reason', sa.Text(), nullable=True),
            sa.Column('assigned_to_role', sa.String(length=100), nullable=True),
            sa.Column('evidence_span_id', sa.Integer(), nullable=True),
            sa.Column('review_version', sa.Integer(), server_default='1', nullable=False),
            sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
            sa.ForeignKeyConstraint(['encounter_id'], ['encounters.id'], ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['evidence_span_id'], ['evidence_spans.id'], ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id'),
        )

    if not _table_exists('processing_jobs'):
        op.create_table(
            'processing_jobs',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('job_uid', sa.String(length=100), nullable=False),
            sa.Column('document_id', sa.Integer(), nullable=False),
            sa.Column('stage', sa.String(length=50), nullable=False),
            sa.Column('status', sa.String(length=30), server_default='PENDING', nullable=False),
            sa.Column('retry_count', sa.Integer(), server_default='0', nullable=False),
            sa.Column('error_details', sa.Text(), nullable=True),
            sa.Column('metrics_json', sa.JSON(), nullable=True),
            sa.Column('started_at', sa.DateTime(), nullable=True),
            sa.Column('completed_at', sa.DateTime(), nullable=True),
            sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
            sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id'),
        )

    if not _table_exists('clinical_report_summaries'):
        op.create_table(
            'clinical_report_summaries',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('patient_id', sa.Integer(), nullable=False),
            sa.Column('encounter_id', sa.Integer(), nullable=True),
            sa.Column('document_id', sa.Integer(), nullable=True),
            sa.Column('summary_scope', sa.String(length=40), nullable=False),
            sa.Column('scope_key', sa.String(length=100), server_default='all', nullable=False),
            sa.Column('summary_text', sa.Text(), nullable=False),
            sa.Column('source_fact_ids', sa.JSON(), nullable=True),
            sa.Column('evidence_refs', sa.JSON(), nullable=True),
            sa.Column('includes_unreviewed', sa.Boolean(), server_default='1', nullable=False),
            sa.Column('unresolved_contradictions_count', sa.Integer(), server_default='0', nullable=False),
            sa.Column('model_version', sa.String(length=100), server_default='deterministic-evidence-synthesizer-v1', nullable=False),
            sa.Column('prompt_version', sa.String(length=100), server_default='SUMMARY_SYNTH_V1', nullable=False),
            sa.Column('summary_version', sa.Integer(), server_default='1', nullable=False),
            sa.Column('verification_status', sa.String(length=40), server_default='PENDING', nullable=False),
            sa.Column('review_status', sa.String(length=40), server_default='NOT_REVIEWED', nullable=False),
            sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
            sa.ForeignKeyConstraint(['document_id'], ['documents.id'], ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['encounter_id'], ['encounters.id'], ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id'),
        )


def downgrade() -> None:
    for tbl in ['clinical_report_summaries', 'processing_jobs', 'physician_reviews', 'clinical_facts', 'evidence_spans', 'document_pages']:
        if _table_exists(tbl):
            op.drop_table(tbl)
