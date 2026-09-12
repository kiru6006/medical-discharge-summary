"""v2_2_priority_cards_fields

Revision ID: 38346ef5005e
Revises: 1b6838603b33
Create Date: 2026-09-11 16:53:04.900823

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '38346ef5005e'
down_revision: Union[str, None] = '1b6838603b33'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('summary_sections', schema=None) as batch_op:
        batch_op.add_column(sa.Column('priority', sa.String(length=20), nullable=False, server_default='standard'))
        batch_op.add_column(sa.Column('section_format', sa.String(length=30), nullable=False, server_default='text'))
        batch_op.add_column(sa.Column('edited_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('auto_promoted', sa.Boolean(), nullable=False, server_default='0'))
        batch_op.create_index(batch_op.f('ix_summary_sections_priority'), ['priority'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('summary_sections', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_summary_sections_priority'))
        batch_op.drop_column('auto_promoted')
        batch_op.drop_column('edited_at')
        batch_op.drop_column('section_format')
        batch_op.drop_column('priority')
