"""daily life

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-24 14:19:53.211049

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0012'
down_revision: Union[str, Sequence[str], None] = '0011'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('attachments',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('kind', sa.String(length=10), nullable=False),
    sa.Column('target_id', sa.UUID(), nullable=False),
    sa.Column('file_backend', sa.String(length=20), nullable=False),
    sa.Column('file_key', sa.String(length=300), nullable=False),
    sa.Column('file_name', sa.String(length=200), nullable=False),
    sa.Column('file_mime', sa.String(length=100), nullable=False),
    sa.Column('file_size', sa.Integer(), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("kind in ('event','meeting','task')", name=op.f('ck_attachments_kind')),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_attachments_created_by'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_attachments'))
    )
    op.create_index(op.f('ix_attachments_target_id'), 'attachments', ['target_id'], unique=False)
    op.create_table('birthday_wishes',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('from_id', sa.UUID(), nullable=False),
    sa.Column('year', sa.Integer(), nullable=False),
    sa.Column('wish', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['from_id'], ['users.id'], name=op.f('fk_birthday_wishes_from_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_birthday_wishes_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', 'from_id', 'year', name=op.f('pk_birthday_wishes'))
    )
    op.create_table('change_requests',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('field', sa.String(length=20), nullable=False),
    sa.Column('old', sa.String(length=120), server_default='', nullable=False),
    sa.Column('new', sa.String(length=120), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='waiting', nullable=False),
    sa.Column('note', sa.String(length=300), server_default='', nullable=False),
    sa.Column('decided_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("field in ('full_name')", name=op.f('ck_change_requests_field')),
    sa.CheckConstraint("status in ('waiting','accepted','declined')", name=op.f('ck_change_requests_status')),
    sa.ForeignKeyConstraint(['decided_by'], ['users.id'], name=op.f('fk_change_requests_decided_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_change_requests_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_change_requests'))
    )
    op.create_index(op.f('ix_change_requests_user_id'), 'change_requests', ['user_id'], unique=False)
    op.add_column('member_profiles', sa.Column('wedding_on', sa.Date(), nullable=True))
    op.add_column('member_profiles', sa.Column('wedding_greeting', sa.String(length=10), server_default='no', nullable=False))
    op.add_column('users', sa.Column('public_leader', sa.String(length=4), server_default='auto', nullable=False))
    op.add_column('users', sa.Column('public_text', sa.String(length=400), server_default='', nullable=False))
    op.add_column('users', sa.Column('public_photo', sa.Boolean(), server_default=sa.text('true'), nullable=False))
    op.add_column('users', sa.Column('card_code', sa.String(length=32), nullable=True))
    op.create_unique_constraint(op.f('uq_users_card_code'), 'users', ['card_code'])
    op.create_check_constraint(op.f('ck_users_public_leader'), 'users', "public_leader in ('auto','yes','no')")
    op.create_check_constraint(op.f('ck_profile_wedding_greeting'), 'member_profiles', "wedding_greeting in ('no','me','choir')")
    # Room in the order of the list for the Alumni Coordinator. "app.cli seed" adds the role and its first account.
    op.execute("update roles set position = position + 1 where code in ('vocal_leader', 'family_leader', 'member', 'alumni')")


def downgrade() -> None:
    """Files of activities stay in the storage, but CIMS no longer knows them."""
    op.execute("delete from user_roles where role_code = 'alumni_coordinator'")
    op.execute("delete from role_permissions where role_code = 'alumni_coordinator'")
    op.execute("delete from roles where code = 'alumni_coordinator'")
    op.execute("update roles set position = position - 1 where code in ('vocal_leader', 'family_leader', 'member', 'alumni')")
    op.drop_constraint(op.f('uq_users_card_code'), 'users', type_='unique')
    op.drop_column('users', 'card_code')
    op.drop_column('users', 'public_photo')
    op.drop_column('users', 'public_text')
    op.drop_column('users', 'public_leader')
    op.drop_column('member_profiles', 'wedding_greeting')
    op.drop_column('member_profiles', 'wedding_on')
    op.drop_index(op.f('ix_change_requests_user_id'), table_name='change_requests')
    op.drop_table('change_requests')
    op.drop_table('birthday_wishes')
    op.drop_index(op.f('ix_attachments_target_id'), table_name='attachments')
    op.drop_table('attachments')
