"""v3_2_patient_360_his_workspace

Revision ID: 6b1c2d3e4f5a
Revises: 5a9b3c4d5e6f
Create Date: 2026-12-01 17:12:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '6b1c2d3e4f5a'
down_revision: Union[str, None] = '5a9b3c4d5e6f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _table_exists(name: str) -> bool:
    insp = sa.inspect(op.get_bind())
    return name in insp.get_table_names()


def _column_exists(table: str, col: str) -> bool:
    insp = sa.inspect(op.get_bind())
    return col in [c['name'] for c in insp.get_columns(table)]


def upgrade() -> None:
    if not _table_exists('organizations'):
        op.create_table(
            'organizations',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('org_code', sa.String(length=50), nullable=False),
            sa.Column('name', sa.String(length=200), nullable=False),
            sa.Column('city', sa.String(length=100), nullable=True),
            sa.Column('status', sa.String(length=30), server_default='ACTIVE', nullable=False),
            sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
            sa.PrimaryKeyConstraint('id'),
        )

    if not _table_exists('departments'):
        op.create_table(
            'departments',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('organization_id', sa.Integer(), nullable=False),
            sa.Column('dept_code', sa.String(length=50), nullable=False),
            sa.Column('name', sa.String(length=150), nullable=False),
            sa.Column('specialty', sa.String(length=100), nullable=False),
            sa.Column('status', sa.String(length=30), server_default='ACTIVE', nullable=False),
            sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
            sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id'),
        )

    if not _table_exists('healthcare_professionals'):
        op.create_table(
            'healthcare_professionals',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('professional_uid', sa.String(length=80), nullable=False),
            sa.Column('username', sa.String(length=100), nullable=False),
            sa.Column('display_name', sa.String(length=200), nullable=False),
            sa.Column('email', sa.String(length=200), nullable=True),
            sa.Column('organization_id', sa.Integer(), nullable=False),
            sa.Column('department_id', sa.Integer(), nullable=True),
            sa.Column('professional_role', sa.String(length=80), nullable=False),
            sa.Column('specialty', sa.String(length=100), server_default='cardiology', nullable=False),
            sa.Column('access_all_org_patients', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('is_researcher', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('is_admin', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('demo_secret_hash', sa.String(length=128), nullable=True),
            sa.Column('review_responsibilities', sa.JSON(), nullable=True),
            sa.Column('status', sa.String(length=30), server_default='ACTIVE', nullable=False),
            sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
            sa.ForeignKeyConstraint(['department_id'], ['departments.id'], ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id'),
        )

    if not _table_exists('physician_sessions'):
        op.create_table(
            'physician_sessions',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('token_hash', sa.String(length=128), nullable=False),
            sa.Column('professional_id', sa.Integer(), nullable=False),
            sa.Column('expires_at', sa.DateTime(), nullable=False),
            sa.Column('is_active', sa.Boolean(), server_default='1', nullable=False),
            sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
            sa.ForeignKeyConstraint(['professional_id'], ['healthcare_professionals.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id'),
        )

    # Extend patients table safely
    pat_cols = [
        ('organization_id', sa.Column('organization_id', sa.Integer(), nullable=True)),
        ('primary_physician_id', sa.Column('primary_physician_id', sa.Integer(), nullable=True)),
        ('primary_department_id', sa.Column('primary_department_id', sa.Integer(), nullable=True)),
        ('preferred_language', sa.Column('preferred_language', sa.String(length=50), nullable=True)),
        ('emergency_contact_relationship', sa.Column('emergency_contact_relationship', sa.String(length=80), nullable=True)),
        ('registration_source', sa.Column('registration_source', sa.String(length=60), nullable=True, server_default='OPD_DESK')),
        ('registration_status', sa.Column('registration_status', sa.String(length=40), nullable=False, server_default='ACTIVE')),
        ('known_allergies', sa.Column('known_allergies', sa.JSON(), nullable=True)),
        ('past_medical_history_summary', sa.Column('past_medical_history_summary', sa.Text(), nullable=True)),
        ('past_surgical_history_summary', sa.Column('past_surgical_history_summary', sa.Text(), nullable=True)),
        ('risk_factors_summary', sa.Column('risk_factors_summary', sa.JSON(), nullable=True)),
        ('data_source', sa.Column('data_source', sa.String(length=50), nullable=False, server_default='SYNTHETIC')),
        ('external_source_id', sa.Column('external_source_id', sa.String(length=120), nullable=True)),
        ('external_dataset_name', sa.Column('external_dataset_name', sa.String(length=120), nullable=True)),
    ]
    missing_pat = [c for n, c in pat_cols if not _column_exists('patients', n)]
    if missing_pat:
        with op.batch_alter_table('patients', schema=None) as batch_op:
            for col in missing_pat:
                batch_op.add_column(col)

    # Extend encounters table safely
    enc_cols = [
        ('organization_id', sa.Column('organization_id', sa.Integer(), nullable=True)),
        ('department_id', sa.Column('department_id', sa.Integer(), nullable=True)),
        ('primary_physician_id', sa.Column('primary_physician_id', sa.Integer(), nullable=True)),
        ('referring_encounter_id', sa.Column('referring_encounter_id', sa.Integer(), nullable=True)),
        ('reason_for_visit', sa.Column('reason_for_visit', sa.Text(), nullable=True)),
        ('chief_complaint', sa.Column('chief_complaint', sa.Text(), nullable=True)),
        ('clinical_status_code', sa.Column('clinical_status_code', sa.String(length=50), nullable=True)),
        ('started_at', sa.Column('started_at', sa.DateTime(), nullable=True)),
        ('ended_at', sa.Column('ended_at', sa.DateTime(), nullable=True)),
        ('data_source', sa.Column('data_source', sa.String(length=50), nullable=False, server_default='SYNTHETIC')),
    ]
    missing_enc = [c for n, c in enc_cols if not _column_exists('encounters', n)]
    if missing_enc:
        with op.batch_alter_table('encounters', schema=None) as batch_op:
            for col in missing_enc:
                batch_op.add_column(col)

    if not _table_exists('care_team_assignments'):
        op.create_table(
            'care_team_assignments',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('assignment_uid', sa.String(length=80), nullable=False),
            sa.Column('patient_id', sa.Integer(), nullable=False),
            sa.Column('encounter_id', sa.Integer(), nullable=False),
            sa.Column('professional_id', sa.Integer(), nullable=False),
            sa.Column('role_in_encounter', sa.String(length=80), nullable=False),
            sa.Column('access_scope', sa.String(length=40), server_default='FULL_CLINICAL', nullable=False),
            sa.Column('review_responsibility', sa.String(length=100), nullable=True),
            sa.Column('assigned_at', sa.DateTime(), nullable=False),
            sa.Column('ended_at', sa.DateTime(), nullable=True),
            sa.Column('status', sa.String(length=30), server_default='ACTIVE', nullable=False),
            sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
            sa.ForeignKeyConstraint(['encounter_id'], ['encounters.id'], ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['professional_id'], ['healthcare_professionals.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id'),
        )

    if not _table_exists('inpatient_admissions'):
        op.create_table(
            'inpatient_admissions',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('admission_uid', sa.String(length=80), nullable=False),
            sa.Column('encounter_id', sa.Integer(), nullable=False),
            sa.Column('admission_datetime', sa.DateTime(), nullable=False),
            sa.Column('admission_type', sa.String(length=50), server_default='EMERGENCY', nullable=False),
            sa.Column('reason_for_admission', sa.Text(), nullable=True),
            sa.Column('referring_physician', sa.String(length=200), nullable=True),
            sa.Column('admitting_physician_id', sa.Integer(), nullable=True),
            sa.Column('treating_physician_id', sa.Integer(), nullable=True),
            sa.Column('ward', sa.String(length=80), nullable=True),
            sa.Column('room', sa.String(length=40), nullable=True),
            sa.Column('bed', sa.String(length=40), nullable=True),
            sa.Column('initial_assessment', sa.Text(), nullable=True),
            sa.Column('admission_status', sa.String(length=40), server_default='ADMITTED', nullable=False),
            sa.Column('discharge_condition', sa.String(length=200), nullable=True),
            sa.Column('discharge_advice', sa.Text(), nullable=True),
            sa.Column('follow_up_date', sa.Date(), nullable=True),
            sa.Column('discharged_at', sa.DateTime(), nullable=True),
            sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
            sa.ForeignKeyConstraint(['admitting_physician_id'], ['healthcare_professionals.id'], ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['encounter_id'], ['encounters.id'], ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['treating_physician_id'], ['healthcare_professionals.id'], ondelete='SET NULL'),
            sa.PrimaryKeyConstraint('id'),
        )

    if not _table_exists('outpatient_consultations'):
        op.create_table(
            'outpatient_consultations',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('consultation_uid', sa.String(length=80), nullable=False),
            sa.Column('encounter_id', sa.Integer(), nullable=False),
            sa.Column('consultation_datetime', sa.DateTime(), nullable=False),
            sa.Column('visit_type', sa.String(length=50), server_default='FIRST', nullable=False),
            sa.Column('consulting_physician_id', sa.Integer(), nullable=True),
            sa.Column('referral_source', sa.String(length=200), nullable=True),
            sa.Column('chief_complaints', sa.Text(), nullable=True),
            sa.Column('consultation_reason', sa.Text(), nullable=True),
            sa.Column('vitals_json', sa.JSON(), nullable=True),
            sa.Column('clinical_assessment', sa.Text(), nullable=True),
            sa.Column('documented_diagnosis', sa.String(length=500), nullable=True),
            sa.Column('investigations_ordered', sa.JSON(), nullable=True),
            sa.Column('medications_prescribed', sa.JSON(), nullable=True),
            sa.Column('treatment_advice', sa.Text(), nullable=True),
            sa.Column('follow_up_date', sa.Date(), nullable=True),
            sa.Column('visit_status', sa.String(length=40), server_default='REGISTERED', nullable=False),
            sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
            sa.ForeignKeyConstraint(['consulting_physician_id'], ['healthcare_professionals.id'], ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['encounter_id'], ['encounters.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id'),
        )

    if not _table_exists('clinical_note_entries'):
        op.create_table(
            'clinical_note_entries',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('note_uid', sa.String(length=80), nullable=False),
            sa.Column('patient_id', sa.Integer(), nullable=False),
            sa.Column('encounter_id', sa.Integer(), nullable=False),
            sa.Column('author_id', sa.Integer(), nullable=True),
            sa.Column('author_name', sa.String(length=200), nullable=False),
            sa.Column('professional_role', sa.String(length=80), nullable=False),
            sa.Column('department', sa.String(length=100), nullable=True),
            sa.Column('template_type', sa.String(length=60), nullable=False),
            sa.Column('master_category', sa.String(length=5), server_default='S', nullable=False),
            sa.Column('title', sa.String(length=250), nullable=False),
            sa.Column('content', sa.Text(), nullable=False),
            sa.Column('structured_sections', sa.JSON(), nullable=True),
            sa.Column('event_datetime', sa.DateTime(), nullable=False),
            sa.Column('note_status', sa.String(length=30), server_default='DRAFT', nullable=False),
            sa.Column('version', sa.Integer(), server_default='1', nullable=False),
            sa.Column('parent_note_id', sa.Integer(), nullable=True),
            sa.Column('amendment_reason', sa.Text(), nullable=True),
            sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
            sa.ForeignKeyConstraint(['author_id'], ['healthcare_professionals.id'], ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['encounter_id'], ['encounters.id'], ondelete='CASCADE'),
            sa.ForeignKeyConstraint(['parent_note_id'], ['clinical_note_entries.id'], ondelete='SET NULL'),
            sa.ForeignKeyConstraint(['patient_id'], ['patients.id'], ondelete='CASCADE'),
            sa.PrimaryKeyConstraint('id'),
        )

    if not _table_exists('dataset_import_records'):
        op.create_table(
            'dataset_import_records',
            sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
            sa.Column('import_uid', sa.String(length=80), nullable=False),
            sa.Column('organization_id', sa.Integer(), nullable=True),
            sa.Column('dataset_name', sa.String(length=150), nullable=False),
            sa.Column('adapter_type', sa.String(length=60), nullable=False),
            sa.Column('source_url', sa.String(length=500), nullable=True),
            sa.Column('dataset_version', sa.String(length=80), server_default='1.0', nullable=False),
            sa.Column('license', sa.String(length=200), server_default='CC BY 4.0 / Synthetic', nullable=False),
            sa.Column('source_checksum', sa.String(length=64), nullable=False),
            sa.Column('source_schema', sa.JSON(), nullable=True),
            sa.Column('mapping_version', sa.String(length=60), server_default='v1.0', nullable=False),
            sa.Column('data_category', sa.String(length=60), server_default='PUBLIC_DATASET', nullable=False),
            sa.Column('is_dry_run', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('records_total', sa.Integer(), server_default='0', nullable=False),
            sa.Column('records_imported', sa.Integer(), server_default='0', nullable=False),
            sa.Column('records_skipped_duplicate', sa.Integer(), server_default='0', nullable=False),
            sa.Column('records_failed', sa.Integer(), server_default='0', nullable=False),
            sa.Column('validation_errors', sa.JSON(), nullable=True),
            sa.Column('id_mappings', sa.JSON(), nullable=True),
            sa.Column('status', sa.String(length=40), server_default='COMPLETED', nullable=False),
            sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
            sa.Column('is_deleted', sa.Boolean(), server_default='0', nullable=False),
            sa.ForeignKeyConstraint(['organization_id'], ['organizations.id'], ondelete='SET NULL'),
            sa.PrimaryKeyConstraint('id'),
        )


def downgrade() -> None:
    for tbl in [
        'dataset_import_records',
        'clinical_note_entries',
        'outpatient_consultations',
        'inpatient_admissions',
        'care_team_assignments',
        'physician_sessions',
        'healthcare_professionals',
        'departments',
        'organizations',
    ]:
        if _table_exists(tbl):
            op.drop_table(tbl)
