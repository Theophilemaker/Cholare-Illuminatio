"""Badges, sheet music for one person, rhythm, words that follow the music, files with requests, card history, copies of files

Revision ID: 0018
Revises: 0017
Create Date: 2026-12-24 20:46:36.962052

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0018'
down_revision: Union[str, Sequence[str], None] = '0017'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


KINDS = [('attendance', 'Faithful attendance', 'Came to almost every activity.', 'calendar', 'blue'), ('commitment', 'Commitment', 'Keeps promises, also when it is hard.', 'flame', 'wine'), ('improvement', 'Musical progress', 'Sings clearly better than before.', 'sprout', 'green'), ('service', 'Service', 'Works for others without being asked.', 'hands', 'teal'), ('leadership', 'Good leadership', 'Guides others with patience.', 'crown', 'gold'), ('achievement', 'Achievement', 'Reached something special.', 'trophy', 'gold'), ('performance', 'Outstanding performance', 'Sang or played with great care.', 'mic', 'purple'), ('community', 'Community service', 'Helped people outside the choir.', 'heart', 'wine'), ('years', 'Long membership', 'Many faithful years in the choir.', 'medal', 'blue')]


def upgrade() -> None:
    op.create_table('award_kinds',
    sa.Column('code', sa.String(length=20), nullable=False),
    sa.Column('name', sa.String(length=80), nullable=False),
    sa.Column('about', sa.String(length=300), server_default='', nullable=False),
    sa.Column('icon', sa.String(length=20), server_default='star', nullable=False),
    sa.Column('colour', sa.String(length=10), server_default='gold', nullable=False),
    sa.Column('position', sa.Integer(), server_default='0', nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('code', name=op.f('pk_award_kinds'))
    )
    op.create_table('backup_files',
    sa.Column('key', sa.String(length=300), nullable=False),
    sa.Column('backend', sa.String(length=20), nullable=False),
    sa.Column('mime', sa.String(length=100), nullable=False),
    sa.Column('size', sa.Integer(), nullable=False),
    sa.Column('sha256', sa.String(length=64), nullable=False),
    sa.Column('gone_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('key', name=op.f('pk_backup_files'))
    )
    op.create_table('card_events',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('kind', sa.String(length=10), nullable=False),
    sa.Column('by_id', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['by_id'], ['users.id'], name=op.f('fk_card_events_by_id'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_card_events_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_card_events'))
    )
    op.create_index(op.f('ix_card_events_user_id'), 'card_events', ['user_id'], unique=False)
    op.create_table('restore_logs',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('done_on', sa.Date(), nullable=False),
    sa.Column('kind', sa.String(length=10), nullable=False),
    sa.Column('reason', sa.String(length=500), nullable=False),
    sa.Column('result', sa.String(length=500), server_default='', nullable=False),
    sa.Column('by_id', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['by_id'], ['users.id'], name=op.f('fk_restore_logs_by_id'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_restore_logs'))
    )
    op.create_table('resource_people',
    sa.Column('resource_id', sa.UUID(), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('due_on', sa.Date(), nullable=True),
    sa.Column('given_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['given_by'], ['users.id'], name=op.f('fk_resource_people_given_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['resource_id'], ['music_resources.id'], name=op.f('fk_resource_people_resource_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_resource_people_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('resource_id', 'user_id', name=op.f('pk_resource_people'))
    )
    op.create_index(op.f('ix_resource_people_user_id'), 'resource_people', ['user_id'], unique=False)
    op.add_column('awards', sa.Column('certificate_id', sa.UUID(), nullable=True))
    op.create_foreign_key(op.f('fk_awards_certificate_id'), 'awards', 'certificates', ['certificate_id'], ['id'], ondelete='SET NULL')
    op.add_column('care_requests', sa.Column('file_backend', sa.String(length=20), server_default='', nullable=False))
    op.add_column('care_requests', sa.Column('file_key', sa.String(length=300), server_default='', nullable=False))
    op.add_column('care_requests', sa.Column('file_name', sa.String(length=200), server_default='', nullable=False))
    op.add_column('care_requests', sa.Column('file_mime', sa.String(length=100), server_default='', nullable=False))
    op.add_column('care_requests', sa.Column('file_size', sa.Integer(), server_default='0', nullable=False))
    op.add_column('mentorships', sa.Column('feedback', postgresql.JSONB(astext_type=sa.Text()), server_default='{}', nullable=False))
    op.add_column('music_resources', sa.Column('timing', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False))
    op.add_column('resource_use', sa.Column('pages', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False))
    op.add_column('resource_use', sa.Column('page_count', sa.Integer(), server_default='0', nullable=False))
    op.add_column('resource_use', sa.Column('last_page', sa.Integer(), server_default='0', nullable=False))
    op.add_column('vocal_results', sa.Column('rhythm', sa.Integer(), nullable=True))
    op.add_column('vocal_results', sa.Column('timing', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False))
    op.drop_constraint(op.f('ck_attendance_status'), 'attendance_records', type_='check')
    op.create_check_constraint(op.f('ck_attendance_status'), 'attendance_records', "status in ('present','absent','late','excused','pending','na')")
    for n, (code, name, about, icon, colour) in enumerate(KINDS):
        op.execute(f"insert into award_kinds (code, name, about, icon, colour, position) values ('{code}', '{name}', '{about}', '{icon}', '{colour}', {n})")


def downgrade() -> None:
    op.execute("delete from attendance_records where status in ('pending', 'na')")
    op.drop_constraint(op.f('ck_attendance_status'), 'attendance_records', type_='check')
    op.create_check_constraint(op.f('ck_attendance_status'), 'attendance_records', "status in ('present','absent','late','excused')")
    op.drop_column('vocal_results', 'timing')
    op.drop_column('vocal_results', 'rhythm')
    op.drop_column('resource_use', 'last_page')
    op.drop_column('resource_use', 'page_count')
    op.drop_column('resource_use', 'pages')
    op.drop_column('music_resources', 'timing')
    op.drop_column('mentorships', 'feedback')
    op.drop_column('care_requests', 'file_size')
    op.drop_column('care_requests', 'file_mime')
    op.drop_column('care_requests', 'file_name')
    op.drop_column('care_requests', 'file_key')
    op.drop_column('care_requests', 'file_backend')
    op.drop_constraint(op.f('fk_awards_certificate_id'), 'awards', type_='foreignkey')
    op.drop_column('awards', 'certificate_id')
    op.drop_index(op.f('ix_resource_people_user_id'), table_name='resource_people')
    op.drop_table('resource_people')
    op.drop_table('restore_logs')
    op.drop_index(op.f('ix_card_events_user_id'), table_name='card_events')
    op.drop_table('card_events')
    op.drop_table('backup_files')
    op.drop_table('award_kinds')
