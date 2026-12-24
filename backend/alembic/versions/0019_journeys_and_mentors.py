"""Money, files and purpose of journeys; what a mentor offers

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-24 21:14:59.063249

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0019'
down_revision: Union[str, Sequence[str], None] = '0018'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(op.f('ck_attachments_kind'), 'attachments', type_='check')
    op.create_check_constraint(op.f('ck_attachments_kind'), 'attachments', "kind in ('event','meeting','task','travel')")
    op.add_column('alumni_profiles', sa.Column('mentor_topics', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False))
    op.add_column('alumni_profiles', sa.Column('mentor_skills', sa.String(length=500), server_default='', nullable=False))
    op.add_column('alumni_profiles', sa.Column('mentor_places', sa.Integer(), server_default='2', nullable=False))
    op.add_column('finance_entries', sa.Column('travel_id', sa.UUID(), nullable=True))
    op.create_index(op.f('ix_finance_entries_travel_id'), 'finance_entries', ['travel_id'], unique=False)
    op.create_foreign_key(op.f('fk_finance_entries_travel_id'), 'finance_entries', 'travels', ['travel_id'], ['id'], ondelete='SET NULL')
    op.add_column('travels', sa.Column('purpose', sa.String(length=500), server_default='', nullable=False))
    op.add_column('travels', sa.Column('budget', sa.BigInteger(), server_default='0', nullable=False))


def downgrade() -> None:
    op.execute("delete from attachments where kind = 'travel'")
    op.drop_constraint(op.f('ck_attachments_kind'), 'attachments', type_='check')
    op.create_check_constraint(op.f('ck_attachments_kind'), 'attachments', "kind in ('event','meeting','task')")
    op.drop_column('travels', 'budget')
    op.drop_column('travels', 'purpose')
    op.drop_constraint(op.f('fk_finance_entries_travel_id'), 'finance_entries', type_='foreignkey')
    op.drop_index(op.f('ix_finance_entries_travel_id'), table_name='finance_entries')
    op.drop_column('finance_entries', 'travel_id')
    op.drop_column('alumni_profiles', 'mentor_places')
    op.drop_column('alumni_profiles', 'mentor_skills')
    op.drop_column('alumni_profiles', 'mentor_topics')
