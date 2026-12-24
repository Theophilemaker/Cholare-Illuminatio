"""Singing studio, programmes, absences, service projects, designs, translations, security events and backups

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-24 19:39:41.213776

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0017'
down_revision: Union[str, Sequence[str], None] = '0016'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


EXERCISES = [["Five steps up and down", "The first exercise of each day. Sing on one vowel, softly and without a break.", [[60, 1], [62, 1], [64, 1], [65, 1], [67, 2], [65, 1], [64, 1], [62, 1], [60, 2]], 72, "easy"], ["Long and quiet notes", "Hold each note without letting it fall. Breathe before each one.", [[60, 4], [64, 4], [67, 4], [64, 4], [60, 4]], 66, "easy"], ["Broken chord", "Jump without sliding. Think of the high note before you sing it.", [[60, 1], [64, 1], [67, 1], [72, 2], [67, 1], [64, 1], [60, 2]], 76, "medium"], ["Thirds", "Small jumps up the scale. Listen after each second note.", [[60, 1], [64, 1], [62, 1], [65, 1], [64, 1], [67, 1], [65, 1], [69, 1], [67, 2], [60, 2]], 72, "medium"], ["Half steps", "The smallest steps are the hardest. Sing slowly.", [[60, 2], [61, 2], [62, 2], [63, 2], [64, 2], [63, 2], [62, 2], [61, 2], [60, 2]], 66, "hard"]]


def upgrade() -> None:
    op.create_table('backup_jobs',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('trigger', sa.String(length=10), nullable=False),
    sa.Column('status', sa.String(length=10), nullable=False),
    sa.Column('records', sa.Integer(), server_default='0', nullable=False),
    sa.Column('size', sa.Integer(), server_default='0', nullable=False),
    sa.Column('sha256', sa.String(length=64), server_default='', nullable=False),
    sa.Column('file_key', sa.String(length=200), server_default='', nullable=False),
    sa.Column('error', sa.String(length=200), server_default='', nullable=False),
    sa.Column('tested_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('test_ok', sa.Boolean(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_backup_jobs'))
    )
    op.create_table('absences',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('from_on', sa.Date(), nullable=False),
    sa.Column('until_on', sa.Date(), nullable=False),
    sa.Column('reason', sa.String(length=500), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='waiting', nullable=False),
    sa.Column('note', sa.String(length=300), server_default='', nullable=False),
    sa.Column('decided_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status in ('waiting','accepted','declined','withdrawn')", name=op.f('ck_absences_status')),
    sa.CheckConstraint('until_on >= from_on', name=op.f('ck_absences_days')),
    sa.ForeignKeyConstraint(['decided_by'], ['users.id'], name=op.f('fk_absences_decided_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_absences_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_absences'))
    )
    op.create_index(op.f('ix_absences_status'), 'absences', ['status'], unique=False)
    op.create_index(op.f('ix_absences_user_id'), 'absences', ['user_id'], unique=False)
    op.create_table('designs',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('data', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='draft', nullable=False),
    sa.Column('note', sa.String(length=500), server_default='', nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('decided_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status in ('draft','waiting','approved','returned')", name=op.f('ck_designs_status')),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_designs_created_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['decided_by'], ['users.id'], name=op.f('fk_designs_decided_by'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_designs'))
    )
    op.create_index(op.f('ix_designs_status'), 'designs', ['status'], unique=False)
    op.create_table('nominations',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('reason', sa.String(length=1000), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='waiting', nullable=False),
    sa.Column('note', sa.String(length=500), server_default='', nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('decided_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status in ('waiting','accepted','declined')", name=op.f('ck_nominations_status')),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_nominations_created_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['decided_by'], ['users.id'], name=op.f('fk_nominations_decided_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_nominations_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_nominations'))
    )
    op.create_index(op.f('ix_nominations_status'), 'nominations', ['status'], unique=False)
    op.create_table('outreach_projects',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('kind', sa.String(length=20), server_default='other', nullable=False),
    sa.Column('goal', sa.Text(), nullable=False),
    sa.Column('place', sa.String(length=200), server_default='', nullable=False),
    sa.Column('starts_on', sa.Date(), nullable=True),
    sa.Column('ends_on', sa.Date(), nullable=True),
    sa.Column('budget', sa.BigInteger(), server_default='0', nullable=False),
    sa.Column('status', sa.String(length=10), server_default='proposed', nullable=False),
    sa.Column('note', sa.String(length=500), server_default='', nullable=False),
    sa.Column('coordinator_id', sa.UUID(), nullable=True),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('decided_by', sa.UUID(), nullable=True),
    sa.Column('helped', sa.Integer(), server_default='0', nullable=False),
    sa.Column('outcome', sa.Text(), server_default='', nullable=False),
    sa.Column('image_id', sa.UUID(), nullable=True),
    sa.Column('is_public', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status in ('proposed','declined','running','done','cancelled')", name=op.f('ck_outreach_projects_status')),
    sa.ForeignKeyConstraint(['coordinator_id'], ['users.id'], name=op.f('fk_outreach_projects_coordinator_id'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_outreach_projects_created_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['decided_by'], ['users.id'], name=op.f('fk_outreach_projects_decided_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['image_id'], ['media_assets.id'], name=op.f('fk_outreach_projects_image_id'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_outreach_projects'))
    )
    op.create_index(op.f('ix_outreach_projects_status'), 'outreach_projects', ['status'], unique=False)
    op.create_table('security_events',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=True),
    sa.Column('kind', sa.String(length=20), nullable=False),
    sa.Column('device', sa.String(length=255), server_default='', nullable=False),
    sa.Column('ip', sa.String(length=60), server_default='', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_security_events_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_security_events'))
    )
    op.create_index(op.f('ix_security_events_created_at'), 'security_events', ['created_at'], unique=False)
    op.create_index(op.f('ix_security_events_kind'), 'security_events', ['kind'], unique=False)
    op.create_index(op.f('ix_security_events_user_id'), 'security_events', ['user_id'], unique=False)
    op.create_table('text_translations',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('kind', sa.String(length=20), server_default='announcement', nullable=False),
    sa.Column('source_lang', sa.String(length=2), server_default='en', nullable=False),
    sa.Column('source', sa.Text(), nullable=False),
    sa.Column('targets', postgresql.JSONB(astext_type=sa.Text()), server_default='{}', nullable=False),
    sa.Column('status', sa.String(length=10), server_default='draft', nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('approved_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status in ('draft','waiting','approved')", name=op.f('ck_text_translations_status')),
    sa.ForeignKeyConstraint(['approved_by'], ['users.id'], name=op.f('fk_text_translations_approved_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_text_translations_created_by'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_text_translations'))
    )
    op.create_index(op.f('ix_text_translations_status'), 'text_translations', ['status'], unique=False)
    op.create_table('track_marks',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('song_id', sa.UUID(), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('seconds', sa.Float(), nullable=False),
    sa.Column('label', sa.String(length=120), nullable=False),
    sa.ForeignKeyConstraint(['song_id'], ['songs.id'], name=op.f('fk_track_marks_song_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_track_marks_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_track_marks'))
    )
    op.create_index(op.f('ix_track_marks_user_id'), 'track_marks', ['user_id'], unique=False)
    op.create_table('vocal_exercises',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('about', sa.String(length=1000), server_default='', nullable=False),
    sa.Column('notes', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('bpm', sa.Integer(), server_default='72', nullable=False),
    sa.Column('level', sa.String(length=10), server_default='easy', nullable=False),
    sa.Column('section_id', sa.UUID(), nullable=True),
    sa.Column('is_assigned', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('due_on', sa.Date(), nullable=True),
    sa.Column('is_published', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_vocal_exercises_created_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['section_id'], ['vocal_sections.id'], name=op.f('fk_vocal_exercises_section_id'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_vocal_exercises'))
    )
    op.create_table('voice_recordings',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('note', sa.String(length=1000), server_default='', nullable=False),
    sa.Column('song_id', sa.UUID(), nullable=True),
    sa.Column('is_shared', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('feedback', sa.String(length=2000), server_default='', nullable=False),
    sa.Column('feedback_by', sa.UUID(), nullable=True),
    sa.Column('file_backend', sa.String(length=20), nullable=False),
    sa.Column('file_key', sa.String(length=300), nullable=False),
    sa.Column('file_name', sa.String(length=200), nullable=False),
    sa.Column('file_mime', sa.String(length=100), nullable=False),
    sa.Column('file_size', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['feedback_by'], ['users.id'], name=op.f('fk_voice_recordings_feedback_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['song_id'], ['songs.id'], name=op.f('fk_voice_recordings_song_id'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_voice_recordings_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_voice_recordings'))
    )
    op.create_index(op.f('ix_voice_recordings_user_id'), 'voice_recordings', ['user_id'], unique=False)
    op.create_table('mentor_sessions',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('mentorship_id', sa.UUID(), nullable=False),
    sa.Column('at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('topic', sa.String(length=200), nullable=False),
    sa.Column('note', sa.String(length=1000), server_default='', nullable=False),
    sa.Column('is_done', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.ForeignKeyConstraint(['mentorship_id'], ['mentorships.id'], name=op.f('fk_mentor_sessions_mentorship_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_mentor_sessions'))
    )
    op.create_index(op.f('ix_mentor_sessions_mentorship_id'), 'mentor_sessions', ['mentorship_id'], unique=False)
    op.create_table('outreach_volunteers',
    sa.Column('project_id', sa.UUID(), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('hours', sa.Integer(), server_default='0', nullable=False),
    sa.ForeignKeyConstraint(['project_id'], ['outreach_projects.id'], name=op.f('fk_outreach_volunteers_project_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_outreach_volunteers_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('project_id', 'user_id', name=op.f('pk_outreach_volunteers'))
    )
    op.create_table('programme_items',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('event_id', sa.UUID(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('song_id', sa.UUID(), nullable=True),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('status', sa.String(length=12), server_default='not_started', nullable=False),
    sa.Column('target_on', sa.Date(), nullable=True),
    sa.Column('responsible_id', sa.UUID(), nullable=True),
    sa.Column('needs', sa.String(length=1000), server_default='', nullable=False),
    sa.Column('voices', postgresql.JSONB(astext_type=sa.Text()), server_default='{}', nullable=False),
    sa.ForeignKeyConstraint(['event_id'], ['events.id'], name=op.f('fk_programme_items_event_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['responsible_id'], ['users.id'], name=op.f('fk_programme_items_responsible_id'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['song_id'], ['songs.id'], name=op.f('fk_programme_items_song_id'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_programme_items'))
    )
    op.create_index(op.f('ix_programme_items_event_id'), 'programme_items', ['event_id'], unique=False)
    op.create_table('score_notes',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('resource_id', sa.UUID(), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('page', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=10), nullable=False),
    sa.Column('x', sa.Float(), server_default='0', nullable=False),
    sa.Column('y', sa.Float(), server_default='0', nullable=False),
    sa.Column('w', sa.Float(), server_default='0', nullable=False),
    sa.Column('words', sa.String(length=500), server_default='', nullable=False),
    sa.Column('is_public', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.CheckConstraint("kind in ('note','mark','bookmark')", name=op.f('ck_score_notes_kind')),
    sa.ForeignKeyConstraint(['resource_id'], ['music_resources.id'], name=op.f('fk_score_notes_resource_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_score_notes_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_score_notes'))
    )
    op.create_index(op.f('ix_score_notes_resource_id'), 'score_notes', ['resource_id'], unique=False)
    op.create_table('vocal_results',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('exercise_id', sa.UUID(), nullable=True),
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('score', sa.Integer(), nullable=False),
    sa.Column('cents', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('score between 0 and 100', name=op.f('ck_vocal_results_score')),
    sa.ForeignKeyConstraint(['exercise_id'], ['vocal_exercises.id'], name=op.f('fk_vocal_results_exercise_id'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_vocal_results_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_vocal_results'))
    )
    op.create_index(op.f('ix_vocal_results_user_id'), 'vocal_results', ['user_id'], unique=False)
    op.add_column('events', sa.Column('reply_until', sa.DateTime(timezone=True), nullable=True))
    op.add_column('finance_entries', sa.Column('project_id', sa.UUID(), nullable=True))
    op.create_index(op.f('ix_finance_entries_project_id'), 'finance_entries', ['project_id'], unique=False)
    op.create_foreign_key(op.f('fk_finance_entries_project_id'), 'finance_entries', 'outreach_projects', ['project_id'], ['id'], ondelete='SET NULL')
    op.add_column('history_entries', sa.Column('youtube_id', sa.String(length=20), server_default='', nullable=False))
    op.add_column('history_entries', sa.Column('document_id', sa.UUID(), nullable=True))
    op.add_column('history_entries', sa.Column('event_id', sa.UUID(), nullable=True))
    op.create_foreign_key(op.f('fk_history_entries_event_id'), 'history_entries', 'events', ['event_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key(op.f('fk_history_entries_document_id'), 'history_entries', 'documents', ['document_id'], ['id'], ondelete='SET NULL')
    op.execute("insert into role_permissions (role_code, permission) select code, 'outreach.manage' from roles where code in ('president', 'vice_president', 'secretary', 'member_followup') on conflict do nothing")
    for title, about, notes, bpm, level in EXERCISES:
        op.execute(f"insert into vocal_exercises (title, about, notes, bpm, level) values ('{title}', '{about}', '{notes}', {bpm}, '{level}')")


def downgrade() -> None:
    op.execute("delete from role_permissions where permission = 'outreach.manage'")
    op.drop_constraint(op.f('fk_history_entries_document_id'), 'history_entries', type_='foreignkey')
    op.drop_constraint(op.f('fk_history_entries_event_id'), 'history_entries', type_='foreignkey')
    op.drop_column('history_entries', 'event_id')
    op.drop_column('history_entries', 'document_id')
    op.drop_column('history_entries', 'youtube_id')
    op.drop_constraint(op.f('fk_finance_entries_project_id'), 'finance_entries', type_='foreignkey')
    op.drop_index(op.f('ix_finance_entries_project_id'), table_name='finance_entries')
    op.drop_column('finance_entries', 'project_id')
    op.drop_column('events', 'reply_until')
    op.drop_index(op.f('ix_vocal_results_user_id'), table_name='vocal_results')
    op.drop_table('vocal_results')
    op.drop_index(op.f('ix_score_notes_resource_id'), table_name='score_notes')
    op.drop_table('score_notes')
    op.drop_index(op.f('ix_programme_items_event_id'), table_name='programme_items')
    op.drop_table('programme_items')
    op.drop_table('outreach_volunteers')
    op.drop_index(op.f('ix_mentor_sessions_mentorship_id'), table_name='mentor_sessions')
    op.drop_table('mentor_sessions')
    op.drop_index(op.f('ix_voice_recordings_user_id'), table_name='voice_recordings')
    op.drop_table('voice_recordings')
    op.drop_table('vocal_exercises')
    op.drop_index(op.f('ix_track_marks_user_id'), table_name='track_marks')
    op.drop_table('track_marks')
    op.drop_index(op.f('ix_text_translations_status'), table_name='text_translations')
    op.drop_table('text_translations')
    op.drop_index(op.f('ix_security_events_user_id'), table_name='security_events')
    op.drop_index(op.f('ix_security_events_kind'), table_name='security_events')
    op.drop_index(op.f('ix_security_events_created_at'), table_name='security_events')
    op.drop_table('security_events')
    op.drop_index(op.f('ix_outreach_projects_status'), table_name='outreach_projects')
    op.drop_table('outreach_projects')
    op.drop_index(op.f('ix_nominations_status'), table_name='nominations')
    op.drop_table('nominations')
    op.drop_index(op.f('ix_designs_status'), table_name='designs')
    op.drop_table('designs')
    op.drop_index(op.f('ix_absences_user_id'), table_name='absences')
    op.drop_index(op.f('ix_absences_status'), table_name='absences')
    op.drop_table('absences')
    op.drop_table('backup_jobs')
