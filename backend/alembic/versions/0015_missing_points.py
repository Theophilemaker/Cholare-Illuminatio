"""Evaluation of activities, files in forms, PDF receipts, summaries of documents, task categories, song guidance and AI cost

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-24 17:51:08.138537

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0015'
down_revision: Union[str, Sequence[str], None] = '0014'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('private_files',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('kind', sa.String(length=10), nullable=False),
    sa.Column('file_backend', sa.String(length=20), nullable=False),
    sa.Column('file_key', sa.String(length=300), nullable=False),
    sa.Column('file_name', sa.String(length=200), nullable=False),
    sa.Column('file_mime', sa.String(length=100), nullable=False),
    sa.Column('file_size', sa.Integer(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("kind in ('form','receipt')", name=op.f('ck_private_files_kind')),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_private_files_created_by'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_private_files'))
    )
    op.create_index(op.f('ix_private_files_created_by'), 'private_files', ['created_by'], unique=False)
    op.create_table('event_ratings',
    sa.Column('event_id', sa.UUID(), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('stars', sa.Integer(), nullable=False),
    sa.Column('comment', sa.String(length=600), server_default='', nullable=False),
    sa.CheckConstraint('stars between 1 and 5', name=op.f('ck_event_ratings_stars')),
    sa.ForeignKeyConstraint(['event_id'], ['events.id'], name=op.f('fk_event_ratings_event_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_event_ratings_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('event_id', 'user_id', name=op.f('pk_event_ratings'))
    )
    op.add_column('ai_providers', sa.Column('price', sa.Numeric(precision=10, scale=4), server_default='0', nullable=False))
    op.add_column('documents', sa.Column('summary', sa.Text(), server_default='', nullable=False))
    op.add_column('documents', sa.Column('summary_status', sa.String(length=10), server_default='', nullable=False))
    op.add_column('finance_entries', sa.Column('receipt_file_id', sa.UUID(), nullable=True))
    op.create_foreign_key(op.f('fk_finance_entries_receipt_file_id'), 'finance_entries', 'private_files', ['receipt_file_id'], ['id'], ondelete='SET NULL')
    op.add_column('songs', sa.Column('skills', sa.String(length=1000), server_default='', nullable=False))
    op.add_column('songs', sa.Column('guidance', sa.Text(), server_default='', nullable=False))
    op.add_column('tasks', sa.Column('category', sa.String(length=20), server_default='', nullable=False))


def downgrade() -> None:
    op.drop_column('tasks', 'category')
    op.drop_column('songs', 'guidance')
    op.drop_column('songs', 'skills')
    op.drop_constraint(op.f('fk_finance_entries_receipt_file_id'), 'finance_entries', type_='foreignkey')
    op.drop_column('finance_entries', 'receipt_file_id')
    op.drop_column('documents', 'summary_status')
    op.drop_column('documents', 'summary')
    op.drop_column('ai_providers', 'price')
    op.drop_table('event_ratings')
    op.drop_index(op.f('ix_private_files_created_by'), table_name='private_files')
    op.drop_table('private_files')
