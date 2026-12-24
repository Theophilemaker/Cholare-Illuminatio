"""Elections with a secret vote, offices of the choir and leadership from elections

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-24 18:28:42.859644

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0016'
down_revision: Union[str, Sequence[str], None] = '0015'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OFFICES = [  # only a start: everything can be changed on the screen
    ("Chairperson", "Leads the choir and speaks for it.", 12), ("Vice Chairperson", "Helps the Chairperson and stands in when the Chairperson is absent.", 12), ("Secretary", "Keeps the records and writes the minutes.", 6),
    ("Vice Secretary", "Helps the Secretary.", 6), ("Treasurer", "Keeps the money and reports about it.", 12), ("Vice Treasurer", "Helps the Treasurer.", 6), ("Music Director", "Leads the singing and the rehearsals.", 12),
    ("Assistant Music Director", "Helps the Music Director.", 6), ("Head of Discipline", "Takes care of attendance and good order.", 6), ("Head of Public Relations", "Speaks with partners, guests and the media.", 6)]


def upgrade() -> None:
    op.create_table('leadership_offices',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('description', sa.Text(), server_default='', nullable=False),
    sa.Column('responsibilities', sa.Text(), server_default='', nullable=False),
    sa.Column('requirements', sa.Text(), server_default='', nullable=False),
    sa.Column('rules', sa.Text(), server_default='', nullable=False),
    sa.Column('seats', sa.Integer(), server_default='1', nullable=False),
    sa.Column('term_months', sa.Integer(), server_default='24', nullable=False),
    sa.Column('min_months', sa.Integer(), server_default='0', nullable=False),
    sa.Column('position', sa.Integer(), server_default='0', nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_leadership_offices')),
    sa.UniqueConstraint('name', name=op.f('uq_leadership_offices_name'))
    )
    op.create_table('elections',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('description', sa.Text(), server_default='', nullable=False),
    sa.Column('rules', sa.Text(), nullable=False),
    sa.Column('status', sa.String(length=12), server_default='draft', nullable=False),
    sa.Column('method', sa.String(length=10), server_default='single', nullable=False),
    sa.Column('min_months', sa.Integer(), server_default='0', nullable=False),
    sa.Column('min_attendance', sa.Integer(), server_default='0', nullable=False),
    sa.Column('quorum', sa.Integer(), server_default='50', nullable=False),
    sa.Column('majority', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('self_nomination', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('others_nominate', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('documents_needed', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('check_posts', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('nominate_from', sa.DateTime(timezone=True), nullable=True),
    sa.Column('nominate_until', sa.DateTime(timezone=True), nullable=True),
    sa.Column('opens_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ends_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('excluded', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False),
    sa.Column('submitted_by', sa.UUID(), nullable=True),
    sa.Column('approved_by', sa.UUID(), nullable=True),
    sa.Column('rules_approved_on', sa.Date(), nullable=True),
    sa.Column('rules_reference', sa.String(length=300), server_default='', nullable=False),
    sa.Column('seal', sa.String(length=64), server_default='', nullable=False),
    sa.Column('result', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('parent_id', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("method in ('single','seats')", name=op.f('ck_elections_method')),
    sa.CheckConstraint("status in ('draft','pending','scheduled','open','closed','verifying','published','cancelled')", name=op.f('ck_elections_status')),
    sa.CheckConstraint('quorum between 0 and 100 and min_attendance between 0 and 100', name=op.f('ck_elections_percent')),
    sa.ForeignKeyConstraint(['approved_by'], ['users.id'], name=op.f('fk_elections_approved_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['parent_id'], ['elections.id'], name=op.f('fk_elections_parent_id'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['submitted_by'], ['users.id'], name=op.f('fk_elections_submitted_by'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_elections'))
    )
    op.create_index(op.f('ix_elections_status'), 'elections', ['status'], unique=False)
    op.create_table('election_ballots',
    sa.Column('ref', sa.String(length=14), nullable=False),
    sa.Column('election_id', sa.UUID(), nullable=False),
    sa.Column('sealed', sa.Text(), nullable=False),
    sa.ForeignKeyConstraint(['election_id'], ['elections.id'], name=op.f('fk_election_ballots_election_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('ref', name=op.f('pk_election_ballots'))
    )
    op.create_index(op.f('ix_election_ballots_election_id'), 'election_ballots', ['election_id'], unique=False)
    op.create_table('election_committee',
    sa.Column('election_id', sa.UUID(), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('decision', sa.String(length=10), server_default='', nullable=False),
    sa.Column('note', sa.String(length=1000), server_default='', nullable=False),
    sa.Column('decided_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['election_id'], ['elections.id'], name=op.f('fk_election_committee_election_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_election_committee_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('election_id', 'user_id', name=op.f('pk_election_committee'))
    )
    op.create_table('election_log',
    sa.Column('election_id', sa.UUID(), nullable=False),
    sa.Column('number', sa.Integer(), nullable=False),
    sa.Column('action', sa.String(length=40), nullable=False),
    sa.Column('detail', sa.Text(), server_default='', nullable=False),
    sa.Column('by_name', sa.String(length=160), nullable=False),
    sa.Column('at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('signature', sa.String(length=64), nullable=False),
    sa.ForeignKeyConstraint(['election_id'], ['elections.id'], name=op.f('fk_election_log_election_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('election_id', 'number', name=op.f('pk_election_log'))
    )
    op.create_table('election_positions',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('election_id', sa.UUID(), nullable=False),
    sa.Column('office_id', sa.UUID(), nullable=True),
    sa.Column('position', sa.Integer(), server_default='0', nullable=False),
    sa.Column('title', sa.String(length=80), nullable=False),
    sa.Column('description', sa.Text(), server_default='', nullable=False),
    sa.Column('responsibilities', sa.Text(), server_default='', nullable=False),
    sa.Column('requirements', sa.Text(), server_default='', nullable=False),
    sa.Column('rules', sa.Text(), server_default='', nullable=False),
    sa.Column('seats', sa.Integer(), server_default='1', nullable=False),
    sa.Column('term_months', sa.Integer(), server_default='24', nullable=False),
    sa.Column('min_months', sa.Integer(), server_default='0', nullable=False),
    sa.ForeignKeyConstraint(['election_id'], ['elections.id'], name=op.f('fk_election_positions_election_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['office_id'], ['leadership_offices.id'], name=op.f('fk_election_positions_office_id'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_election_positions'))
    )
    op.create_index(op.f('ix_election_positions_election_id'), 'election_positions', ['election_id'], unique=False)
    op.create_table('election_voters',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('election_id', sa.UUID(), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=True),
    sa.Column('voted', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.ForeignKeyConstraint(['election_id'], ['elections.id'], name=op.f('fk_election_voters_election_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_election_voters_user_id'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_election_voters')),
    sa.UniqueConstraint('election_id', 'user_id', name='uq_election_voters_person')
    )
    op.create_table('election_candidates',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('position_id', sa.UUID(), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=True),
    sa.Column('nominated_by', sa.UUID(), nullable=True),
    sa.Column('name', sa.String(length=160), nullable=False),
    sa.Column('profile', postgresql.JSONB(astext_type=sa.Text()), server_default='{}', nullable=False),
    sa.Column('photo_id', sa.UUID(), nullable=True),
    sa.Column('document_ids', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False),
    sa.Column('status', sa.String(length=10), server_default='asked', nullable=False),
    sa.Column('reason', sa.String(length=1000), server_default='', nullable=False),
    sa.CheckConstraint("status in ('asked','submitted','reviewing','info','approved','rejected','withdrawn')", name=op.f('ck_election_candidates_status')),
    sa.ForeignKeyConstraint(['nominated_by'], ['users.id'], name=op.f('fk_election_candidates_nominated_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['photo_id'], ['private_files.id'], name=op.f('fk_election_candidates_photo_id'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['position_id'], ['election_positions.id'], name=op.f('fk_election_candidates_position_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_election_candidates_user_id'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_election_candidates')),
    sa.UniqueConstraint('position_id', 'user_id', name='uq_election_candidates_person')
    )
    op.create_index(op.f('ix_election_candidates_position_id'), 'election_candidates', ['position_id'], unique=False)
    op.create_table('election_posts',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('candidate_id', sa.UUID(), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='waiting', nullable=False),
    sa.Column('reason', sa.String(length=500), server_default='', nullable=False),
    sa.Column('reports', sa.Integer(), server_default='0', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status in ('waiting','published','removed')", name=op.f('ck_election_posts_status')),
    sa.ForeignKeyConstraint(['candidate_id'], ['election_candidates.id'], name=op.f('fk_election_posts_candidate_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_election_posts'))
    )
    op.create_index(op.f('ix_election_posts_candidate_id'), 'election_posts', ['candidate_id'], unique=False)
    op.add_column('leaders', sa.Column('user_id', sa.UUID(), nullable=True))
    op.add_column('leaders', sa.Column('office_id', sa.UUID(), nullable=True))
    op.add_column('leaders', sa.Column('election_id', sa.UUID(), nullable=True))
    op.create_foreign_key(op.f('fk_leaders_election_id'), 'leaders', 'elections', ['election_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key(op.f('fk_leaders_office_id'), 'leaders', 'leadership_offices', ['office_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key(op.f('fk_leaders_user_id'), 'leaders', 'users', ['user_id'], ['id'], ondelete='SET NULL')
    op.drop_constraint('ck_private_files_kind', 'private_files', type_='check')
    op.create_check_constraint('ck_private_files_kind', 'private_files', "kind in ('form','receipt','election')")
    op.execute("insert into role_permissions (role_code, permission) select code, 'elections.manage' from roles where code in ('president', 'vice_president', 'secretary') on conflict do nothing")
    for i, (name, about, months) in enumerate(OFFICES):
        op.execute(f"insert into leadership_offices (name, responsibilities, min_months, position) values ('{name}', '{about}', {months}, {i})")


def downgrade() -> None:
    op.execute("delete from role_permissions where permission = 'elections.manage'")
    op.execute("update election_candidates set photo_id = null")
    op.execute("delete from private_files where kind = 'election'")
    op.drop_constraint('ck_private_files_kind', 'private_files', type_='check')
    op.create_check_constraint('ck_private_files_kind', 'private_files', "kind in ('form','receipt')")
    op.drop_constraint(op.f('fk_leaders_user_id'), 'leaders', type_='foreignkey')
    op.drop_constraint(op.f('fk_leaders_office_id'), 'leaders', type_='foreignkey')
    op.drop_constraint(op.f('fk_leaders_election_id'), 'leaders', type_='foreignkey')
    op.drop_column('leaders', 'election_id')
    op.drop_column('leaders', 'office_id')
    op.drop_column('leaders', 'user_id')
    op.drop_index(op.f('ix_election_posts_candidate_id'), table_name='election_posts')
    op.drop_table('election_posts')
    op.drop_index(op.f('ix_election_candidates_position_id'), table_name='election_candidates')
    op.drop_table('election_candidates')
    op.drop_table('election_voters')
    op.drop_index(op.f('ix_election_positions_election_id'), table_name='election_positions')
    op.drop_table('election_positions')
    op.drop_table('election_log')
    op.drop_table('election_committee')
    op.drop_index(op.f('ix_election_ballots_election_id'), table_name='election_ballots')
    op.drop_table('election_ballots')
    op.drop_index(op.f('ix_elections_status'), table_name='elections')
    op.drop_table('elections')
    op.drop_table('leadership_offices')
