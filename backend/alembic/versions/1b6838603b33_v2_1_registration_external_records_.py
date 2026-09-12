"""v2_1_registration_external_records_examination

Revision ID: 1b6838603b33
Revises: c1b5d3d8c8ff
Create Date: 2026-09-11 13:59:00.665097

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1b6838603b33'
down_revision: Union[str, None] = 'c1b5d3d8c8ff'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Update existing tables with new v2.1 columns
    with op.batch_alter_table('discharge_summaries', schema=None) as batch_op:
        batch_op.add_column(sa.Column('summary_type', sa.String(length=50), nullable=False, server_default='discharge'))
        batch_op.create_index(batch_op.f('ix_discharge_summaries_summary_type'), ['summary_type'], unique=False)

    with op.batch_alter_table('documents', schema=None) as batch_op:
        batch_op.add_column(sa.Column('source_hospital', sa.String(length=200), nullable=True))
        batch_op.add_column(sa.Column('document_date', sa.Date(), nullable=True))
        batch_op.add_column(sa.Column('is_external', sa.Boolean(), nullable=False, server_default='0'))
        batch_op.create_index(batch_op.f('ix_documents_is_external'), ['is_external'], unique=False)

    with op.batch_alter_table('encounters', schema=None) as batch_op:
        batch_op.add_column(sa.Column('encounter_type', sa.String(length=50), nullable=False, server_default='inpatient'))
        batch_op.create_index(batch_op.f('ix_encounters_encounter_type'), ['encounter_type'], unique=False)

    with op.batch_alter_table('patients', schema=None) as batch_op:
        batch_op.add_column(sa.Column('referring_doctor', sa.String(length=200), nullable=True))
        batch_op.add_column(sa.Column('referring_hospital', sa.String(length=200), nullable=True))
        batch_op.add_column(sa.Column('insurance_provider', sa.String(length=200), nullable=True))
        batch_op.add_column(sa.Column('insurance_policy_number', sa.String(length=100), nullable=True))

    # Create new examination_findings table
    op.create_table(
        'examination_findings',
        sa.Column('id', sa.Integer(), autoincrement=True, primary_key=True),
        sa.Column('encounter_id', sa.Integer(), sa.ForeignKey('encounters.id'), nullable=False, unique=True),
        sa.Column('bp_systolic', sa.Integer(), nullable=True),
        sa.Column('bp_diastolic', sa.Integer(), nullable=True),
        sa.Column('heart_rate', sa.Integer(), nullable=True),
        sa.Column('spo2', sa.Float(), nullable=True),
        sa.Column('respiratory_rate', sa.Integer(), nullable=True),
        sa.Column('temperature', sa.Float(), nullable=True),
        sa.Column('weight_kg', sa.Float(), nullable=True),
        sa.Column('height_cm', sa.Float(), nullable=True),
        sa.Column('bmi', sa.Float(), nullable=True),
        sa.Column('heart_sounds', sa.String(length=100), nullable=True),
        sa.Column('murmurs', sa.String(length=200), nullable=True),
        sa.Column('jvp', sa.String(length=100), nullable=True),
        sa.Column('pedal_edema', sa.String(length=100), nullable=True),
        sa.Column('breath_sounds', sa.String(length=100), nullable=True),
        sa.Column('added_sounds', sa.String(length=200), nullable=True),
        sa.Column('pallor', sa.Boolean(), default=False),
        sa.Column('cyanosis', sa.Boolean(), default=False),
        sa.Column('clubbing', sa.Boolean(), default=False),
        sa.Column('lymphadenopathy', sa.Boolean(), default=False),
        sa.Column('additional_findings', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column('is_deleted', sa.Boolean(), default=False)
    )
    op.create_index('ix_examination_findings_encounter_id', 'examination_findings', ['encounter_id'], unique=True)


def downgrade() -> None:
    op.drop_table('examination_findings')
    with op.batch_alter_table('patients', schema=None) as batch_op:
        batch_op.drop_column('insurance_policy_number')
        batch_op.drop_column('insurance_provider')
        batch_op.drop_column('referring_hospital')
        batch_op.drop_column('referring_doctor')

    with op.batch_alter_table('encounters', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_encounters_encounter_type'))
        batch_op.drop_column('encounter_type')

    with op.batch_alter_table('documents', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_documents_is_external'))
        batch_op.drop_column('is_external')
        batch_op.drop_column('document_date')
        batch_op.drop_column('source_hospital')

    with op.batch_alter_table('discharge_summaries', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_discharge_summaries_summary_type'))
        batch_op.drop_column('summary_type')
