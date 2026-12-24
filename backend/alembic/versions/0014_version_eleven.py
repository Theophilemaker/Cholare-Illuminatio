"""Several pictures, livestreams, own automations, text of documents, page proposals, free times, dashboard order and finance comparison

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-24 15:36:53.552108

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0014'
down_revision: Union[str, Sequence[str], None] = '0013'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('livestreams',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('description', sa.String(length=1000), server_default='', nullable=False),
    sa.Column('youtube_id', sa.String(length=20), server_default='', nullable=False),
    sa.Column('starts_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('ends_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('audience', sa.String(length=10), server_default='public', nullable=False),
    sa.Column('image_id', sa.UUID(), nullable=True),
    sa.Column('is_published', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("audience in ('public','members')", name=op.f('ck_livestreams_audience')),
    sa.CheckConstraint('ends_at is null or ends_at > starts_at', name=op.f('ck_livestreams_times')),
    sa.ForeignKeyConstraint(['image_id'], ['media_assets.id'], name=op.f('fk_livestreams_image_id'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_livestreams'))
    )
    op.create_index(op.f('ix_livestreams_starts_at'), 'livestreams', ['starts_at'], unique=False)
    op.create_table('automation_rules',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('trigger', sa.String(length=20), nullable=False),
    sa.Column('params', postgresql.JSONB(astext_type=sa.Text()), server_default='{}', nullable=False),
    sa.Column('target', sa.String(length=60), nullable=False),
    sa.Column('title', sa.String(length=120), nullable=False),
    sa.Column('message', sa.String(length=600), server_default='', nullable=False),
    sa.Column('is_enabled', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('last_run_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('last_count', sa.Integer(), server_default='0', nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_automation_rules_created_by'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_automation_rules'))
    )
    op.create_table('dashboard_layouts',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('layout', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_dashboard_layouts_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', name=op.f('pk_dashboard_layouts'))
    )
    op.create_table('finance_statements',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('method', sa.String(length=20), nullable=False),
    sa.Column('ends_on', sa.Date(), nullable=False),
    sa.Column('opening', sa.Numeric(precision=14, scale=2), nullable=False),
    sa.Column('closing', sa.Numeric(precision=14, scale=2), nullable=False),
    sa.Column('note', sa.String(length=500), server_default='', nullable=False),
    sa.Column('is_closed', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("method in ('cash','mobile_money','bank','cheque','other')", name=op.f('ck_finance_statements_method')),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_finance_statements_created_by'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_finance_statements')),
    sa.UniqueConstraint('method', 'ends_on', name='uq_finance_statements_period')
    )
    op.create_table('page_proposals',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('page_id', sa.UUID(), nullable=False),
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('subtitle', sa.String(length=300), server_default='', nullable=False),
    sa.Column('body', sa.Text(), server_default='', nullable=False),
    sa.Column('status', sa.String(length=10), server_default='waiting', nullable=False),
    sa.Column('note', sa.String(length=500), server_default='', nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('decided_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status in ('waiting','published','returned')", name=op.f('ck_page_proposals_status')),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_page_proposals_created_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['decided_by'], ['users.id'], name=op.f('fk_page_proposals_decided_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['page_id'], ['pages.id'], name=op.f('fk_page_proposals_page_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_page_proposals'))
    )
    op.create_index(op.f('ix_page_proposals_page_id'), 'page_proposals', ['page_id'], unique=False)
    op.create_index(op.f('ix_page_proposals_status'), 'page_proposals', ['status'], unique=False)
    op.create_table('finance_matches',
    sa.Column('entry_id', sa.UUID(), nullable=False),
    sa.Column('statement_id', sa.UUID(), nullable=False),
    sa.ForeignKeyConstraint(['entry_id'], ['finance_entries.id'], name=op.f('fk_finance_matches_entry_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['statement_id'], ['finance_statements.id'], name=op.f('fk_finance_matches_statement_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('entry_id', name=op.f('pk_finance_matches'))
    )
    op.create_index(op.f('ix_finance_matches_statement_id'), 'finance_matches', ['statement_id'], unique=False)
    op.create_table('document_texts',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('document_id', sa.UUID(), nullable=False),
    sa.Column('version_id', sa.UUID(), nullable=False),
    sa.Column('number', sa.Integer(), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['document_id'], ['documents.id'], name=op.f('fk_document_texts_document_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['version_id'], ['document_versions.id'], name=op.f('fk_document_texts_version_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_document_texts')),
    sa.UniqueConstraint('version_id', 'number', name='uq_document_texts_number')
    )
    op.create_index(op.f('ix_document_texts_document_id'), 'document_texts', ['document_id'], unique=False)
    op.create_index('ix_document_texts_search', 'document_texts', [sa.literal_column("to_tsvector('simple', body)")], unique=False, postgresql_using='gin')
    op.add_column('hero_slides', sa.Column('image_ids', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False))
    op.add_column('member_profiles', sa.Column('free_times', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False))
    op.drop_constraint('ck_users_membership_status', 'users', type_='check')
    op.create_check_constraint('ck_users_membership_status', 'users', "membership_status in ('pending','under_review','info_requested','approved','rejected','archived')")
    op.execute("insert into role_permissions (role_code, permission) select code, 'pages.propose' from roles where code in ('president', 'vice_president', 'secretary') on conflict do nothing")


def downgrade() -> None:
    op.execute("delete from role_permissions where permission = 'pages.propose'")
    op.execute("update users set membership_status = 'pending' where membership_status = 'under_review'")
    op.execute("update users set membership_status = 'rejected' where membership_status = 'archived'")
    op.drop_constraint('ck_users_membership_status', 'users', type_='check')
    op.create_check_constraint('ck_users_membership_status', 'users', "membership_status in ('pending','info_requested','approved','rejected')")
    op.drop_column('member_profiles', 'free_times')
    op.drop_column('hero_slides', 'image_ids')
    op.drop_index('ix_document_texts_search', table_name='document_texts', postgresql_using='gin')
    op.drop_index(op.f('ix_document_texts_document_id'), table_name='document_texts')
    op.drop_table('document_texts')
    op.drop_index(op.f('ix_finance_matches_statement_id'), table_name='finance_matches')
    op.drop_table('finance_matches')
    op.drop_index(op.f('ix_page_proposals_status'), table_name='page_proposals')
    op.drop_index(op.f('ix_page_proposals_page_id'), table_name='page_proposals')
    op.drop_table('page_proposals')
    op.drop_table('finance_statements')
    op.drop_table('dashboard_layouts')
    op.drop_table('automation_rules')
    op.drop_index(op.f('ix_livestreams_starts_at'), table_name='livestreams')
    op.drop_table('livestreams')
