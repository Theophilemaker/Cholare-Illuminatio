"""voices and families

Soprano, Alto, Tenor and Bass were kept as "choir families". They are voices. This moves them, with their leaders, members, lessons,
activities and polls, to their own table. Families start empty: Suivi des membres makes them with members of every voice.

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-24 12:33:37.050947

"""
import json
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from app.theme_library import THEMES

# revision identifiers, used by Alembic.
revision: str = '0010'
down_revision: Union[str, Sequence[str], None] = '0009'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

VOICE = "name ~* '^(sopran|alto|t[eé]nor|bass)'"  # also the French and Kiswahili names
GIVE = {"president": ["sections.manage", "social.manage"], "maestro": ["sections.manage"], "vice_president": ["social.manage"],
        "member_followup": ["families.manage", "social.manage", "members.manage"], "admin": ["themes.manage"]}
TEXTS = [
    ("Four voices, one harmony",
     "Different voices, one home"),
    ("as one choir of four families: Soprano, Alto, Tenor and Bass.",
     "as one choir: four voices in music, and mixed families in daily life."),
    ("Four families, one voice",
     "Four voices, one harmony"),
    ("We are organised in four vocal families: Soprano, Alto, Tenor and Bass. Each family has a leader who helps its members learn, attend and support one another.",
     "In music we are four voices: Soprano, Alto, Tenor and Bass. Each voice has its own leader.\n\nIn daily life we are mixed families. A family brings together members of every voice, so that nobody stays alone and all support one another."),
    ("After approval you receive a member number and your choir family.",
     "After approval you receive a member number, your voice and your choir family."),
    ("work in their own family and",
     "work in their own voice and"),
    ("Which voice family will I sing in?",
     "Which voice will I sing?"),
    ("Choir leaders place each member in the Soprano, Alto, Tenor or Bass family.",
     "The Director of Music places each member in Soprano, Alto, Tenor or Bass. The choir also has mixed families, where members of every voice support one another."),
]


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('themes',
    sa.Column('code', sa.String(length=40), nullable=False),
    sa.Column('name', sa.String(length=60), nullable=False),
    sa.Column('description', sa.String(length=200), server_default='', nullable=False),
    sa.Column('category', sa.String(length=20), nullable=False),
    sa.Column('light', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('dark', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('is_builtin', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('position', sa.Integer(), server_default='0', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('code', name=op.f('pk_themes')),
    sa.UniqueConstraint('name', name=op.f('uq_themes_name'))
    )
    op.create_table('vocal_sections',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('name', sa.String(length=60), nullable=False),
    sa.Column('description', sa.Text(), server_default='', nullable=False),
    sa.Column('image_id', sa.UUID(), nullable=True),
    sa.Column('leader_id', sa.UUID(), nullable=True),
    sa.Column('assistant_id', sa.UUID(), nullable=True),
    sa.Column('position', sa.Integer(), server_default='0', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['assistant_id'], ['users.id'], name=op.f('fk_vocal_sections_assistant_id'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['image_id'], ['media_assets.id'], name=op.f('fk_vocal_sections_image_id'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['leader_id'], ['users.id'], name=op.f('fk_vocal_sections_leader_id'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_vocal_sections')),
    sa.UniqueConstraint('name', name=op.f('uq_vocal_sections_name'))
    )
    op.create_table('group_moves',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('kind', sa.String(length=10), nullable=False),
    sa.Column('from_name', sa.String(length=60), server_default='', nullable=False),
    sa.Column('to_name', sa.String(length=60), server_default='', nullable=False),
    sa.Column('reason', sa.String(length=300), server_default='', nullable=False),
    sa.Column('by_id', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("kind in ('section','family')", name=op.f('ck_group_moves_kind')),
    sa.ForeignKeyConstraint(['by_id'], ['users.id'], name=op.f('fk_group_moves_by_id'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_group_moves_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_group_moves'))
    )
    op.create_index(op.f('ix_group_moves_user_id'), 'group_moves', ['user_id'], unique=False)
    op.create_table('group_posts',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('section_id', sa.UUID(), nullable=True),
    sa.Column('family_id', sa.UUID(), nullable=True),
    sa.Column('title', sa.String(length=160), nullable=False),
    sa.Column('body', sa.Text(), server_default='', nullable=False),
    sa.Column('created_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('(section_id is null) <> (family_id is null)', name=op.f('ck_group_posts_one')),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], name=op.f('fk_group_posts_created_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['family_id'], ['choir_families.id'], name=op.f('fk_group_posts_family_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['section_id'], ['vocal_sections.id'], name=op.f('fk_group_posts_section_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_group_posts'))
    )
    op.create_index(op.f('ix_group_posts_family_id'), 'group_posts', ['family_id'], unique=False)
    op.create_index(op.f('ix_group_posts_section_id'), 'group_posts', ['section_id'], unique=False)
    op.create_table('user_preferences',
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('look', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_user_preferences_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('user_id', name=op.f('pk_user_preferences'))
    )
    op.create_table('attendance_requests',
    sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('event_id', sa.UUID(), nullable=False),
    sa.Column('user_id', sa.UUID(), nullable=False),
    sa.Column('wanted', sa.String(length=10), nullable=False),
    sa.Column('note', sa.String(length=300), nullable=False),
    sa.Column('status', sa.String(length=10), server_default='waiting', nullable=False),
    sa.Column('decided_by', sa.UUID(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("status in ('waiting','accepted','declined')", name=op.f('ck_attendance_requests_status')),
    sa.CheckConstraint("wanted in ('present','late','excused')", name=op.f('ck_attendance_requests_wanted')),
    sa.ForeignKeyConstraint(['decided_by'], ['users.id'], name=op.f('fk_attendance_requests_decided_by'), ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['event_id'], ['events.id'], name=op.f('fk_attendance_requests_event_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_attendance_requests_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_attendance_requests')),
    sa.UniqueConstraint('event_id', 'user_id', name=op.f('uq_attendance_requests_event_id_user_id'))
    )
    op.add_column('choir_families', sa.Column('assistant_id', sa.UUID(), nullable=True))
    op.create_foreign_key(op.f('fk_choir_families_assistant_id'), 'choir_families', 'users', ['assistant_id'], ['id'], ondelete='SET NULL')
    op.add_column('events', sa.Column('section_id', sa.UUID(), nullable=True))
    op.add_column('events', sa.Column('category', sa.String(length=60), server_default='', nullable=False))
    op.add_column('events', sa.Column('coordinator_id', sa.UUID(), nullable=True))
    op.add_column('events', sa.Column('proposed_by', sa.UUID(), nullable=True))
    op.add_column('events', sa.Column('budget', sa.Integer(), nullable=True))
    op.add_column('events', sa.Column('decision_note', sa.String(length=500), server_default='', nullable=False))
    op.add_column('events', sa.Column('outcome', sa.Text(), server_default='', nullable=False))
    op.create_index(op.f('ix_events_category'), 'events', ['category'], unique=False)
    op.create_foreign_key(op.f('fk_events_proposed_by'), 'events', 'users', ['proposed_by'], ['id'], ondelete='SET NULL')
    op.create_foreign_key(op.f('fk_events_section_id'), 'events', 'vocal_sections', ['section_id'], ['id'], ondelete='SET NULL')
    op.create_foreign_key(op.f('fk_events_coordinator_id'), 'events', 'users', ['coordinator_id'], ['id'], ondelete='SET NULL')
    op.add_column('music_resources', sa.Column('section_id', sa.UUID(), nullable=True))
    op.drop_index(op.f('ix_music_resources_family_id'), table_name='music_resources')
    op.create_index(op.f('ix_music_resources_section_id'), 'music_resources', ['section_id'], unique=False)
    op.drop_constraint(op.f('fk_music_resources_family_id'), 'music_resources', type_='foreignkey')
    op.create_foreign_key(op.f('fk_music_resources_section_id'), 'music_resources', 'vocal_sections', ['section_id'], ['id'], ondelete='SET NULL')
    op.add_column('polls', sa.Column('section_id', sa.UUID(), nullable=True))
    op.create_foreign_key(op.f('fk_polls_section_id'), 'polls', 'vocal_sections', ['section_id'], ['id'], ondelete='SET NULL')
    op.add_column('private_videos', sa.Column('section_id', sa.UUID(), nullable=True))
    op.create_foreign_key(op.f('fk_private_videos_section_id'), 'private_videos', 'vocal_sections', ['section_id'], ['id'], ondelete='SET NULL')
    op.add_column('quizzes', sa.Column('section_id', sa.UUID(), nullable=True))
    op.drop_constraint(op.f('fk_quizzes_family_id'), 'quizzes', type_='foreignkey')
    op.create_foreign_key(op.f('fk_quizzes_section_id'), 'quizzes', 'vocal_sections', ['section_id'], ['id'], ondelete='SET NULL')
    op.add_column('rehearsal_items', sa.Column('section_id', sa.UUID(), nullable=True))
    op.drop_constraint(op.f('fk_rehearsal_items_family_id'), 'rehearsal_items', type_='foreignkey')
    op.create_foreign_key(op.f('fk_rehearsal_items_section_id'), 'rehearsal_items', 'vocal_sections', ['section_id'], ['id'], ondelete='SET NULL')
    op.add_column('users', sa.Column('section_id', sa.UUID(), nullable=True))
    op.create_index(op.f('ix_users_section_id'), 'users', ['section_id'], unique=False)
    op.create_foreign_key(op.f('fk_users_section_id'), 'users', 'vocal_sections', ['section_id'], ['id'], ondelete='SET NULL')

    # ---- the voices leave the table of the families, with the same id, so every link stays true
    op.execute(f"insert into vocal_sections (id, name, description, image_id, leader_id, position, created_at) select id, name, description, image_id, leader_id, position, created_at from choir_families where {VOICE}")
    for t in ("users", "events", "polls", "private_videos", "music_resources", "quizzes", "rehearsal_items"):
        op.execute(f"update {t} set section_id = family_id where family_id in (select id from vocal_sections)")
    for t in ("users", "events", "polls", "private_videos"):
        op.execute(f"update {t} set family_id = null where section_id is not null")
    op.drop_constraint(op.f("ck_private_videos_audience"), "private_videos")
    op.execute("update private_videos set audience = 'section' where audience = 'family' and section_id is not null")
    op.create_check_constraint(op.f("ck_private_videos_audience"), "private_videos", "audience in ('members','section','family','leaders','people')")
    op.drop_constraint(op.f("ck_events_status"), "events")
    op.create_check_constraint(op.f("ck_events_status"), "events", "status in ('draft','published','cancelled','archived','proposed','declined','private')")
    op.drop_column('music_resources', 'family_id')
    op.drop_column('quizzes', 'family_id')
    op.drop_column('rehearsal_items', 'family_id')
    op.execute("delete from choir_families where id in (select id from vocal_sections)")

    # ---- the leader of a voice and the leader of a family are two offices
    op.execute("""insert into roles (code, name, description, is_full_access, is_leadership, position)
                  select 'vocal_leader', 'Vocal Section Leader', 'Leads one voice: attendance, practice and announcements of the voice.', false, true, position from roles where code = 'family_leader'""")
    op.execute("update roles set position = position + 1 where code in ('family_leader', 'member', 'alumni')")
    op.execute("update roles set description = 'Leads one mixed family: its members, activities and announcements.' where code = 'family_leader' and description = 'Records attendance for their own family.'")
    op.execute("insert into user_roles (user_id, role_code) select distinct leader_id, 'vocal_leader' from vocal_sections where leader_id is not null and exists (select 1 from roles where code = 'vocal_leader')")
    op.execute("delete from user_roles where role_code = 'family_leader' and user_id in (select leader_id from vocal_sections where leader_id is not null) and user_id not in (select leader_id from choir_families where leader_id is not null)")
    op.execute("update users set full_name = replace(full_name, ' Family Leader', ' Vocal Leader') where full_name in ('Soprano Family Leader', 'Alto Family Leader', 'Tenor Family Leader', 'Bass Family Leader')")
    for role, permissions in GIVE.items():
        for p in permissions:
            op.execute(f"insert into role_permissions (role_code, permission) select code, '{p}' from roles where code = '{role}' on conflict do nothing")
    # Suivi des membres makes the families, and the President watches over them.
    op.execute("delete from role_permissions where permission = 'families.manage' and role_code in ('maestro', 'vice_president')")

    # ---- the ten themes, and the old choice of the website
    for i, (c, n, d, k, a, b) in enumerate(THEMES):
        op.execute(f"insert into themes (code, name, description, category, light, dark, is_builtin, position) values ('{c}', '{n}', '{d}', '{k}', '{json.dumps(a)}', '{json.dumps(b)}', true, {i})")
    op.execute("""update site_settings set value = value || case value->>'default_theme' when 'dark' then '{"default_theme":"navy-gold","default_mode":"dark"}'::jsonb when 'candle' then '{"default_theme":"elegant-ivory","default_mode":"light"}'::jsonb
                  when 'auto' then '{"default_theme":"navy-gold","default_mode":"system"}'::jsonb else '{"default_theme":"navy-gold","default_mode":"light"}'::jsonb end where group_key = 'identity' and value ? 'default_theme'""")

    # ---- texts of the first setup that called the voices "families". A text that a leader has changed stays as it is.
    q = lambda x: x.replace("'", "''")  # noqa: E731
    for old, new in TEXTS:
        for table, columns in (("pages", ("subtitle", "body")), ("hero_slides", ("subtitle",)), ("faqs", ("question", "answer"))):
            for c in columns:
                if c == "subtitle" and old.startswith("Four voices") and table != "pages":
                    continue
                op.execute(f"update {table} set {c} = replace({c}, '{q(old)}', '{q(new)}') where position('{q(old)}' in {c}) > 0")
        op.execute(f"update site_settings set value = replace(value::text, '{q(old)}', '{q(new)}')::jsonb where group_key = 'home' and position('{q(old)}' in value::text) > 0")
    op.execute("insert into pages (slug, title, subtitle, body) select 'our-choir/voices', 'Vocal Sections', 'Four voices, one harmony', '' where exists (select 1 from pages) on conflict do nothing")


def downgrade() -> None:
    """Back to one table. A person who has a voice and a family keeps only the voice."""
    op.execute("update choir_families set position = position + 10")
    op.execute("insert into choir_families (id, name, description, image_id, leader_id, position, created_at) select id, name, description, image_id, leader_id, position, created_at from vocal_sections")
    for t in ("users", "events", "polls", "private_videos"):
        op.execute(f"update {t} set family_id = section_id where section_id is not null")
    op.execute("update private_videos set audience = 'family' where audience = 'section'")
    op.drop_constraint(op.f("ck_private_videos_audience"), "private_videos")
    op.create_check_constraint(op.f("ck_private_videos_audience"), "private_videos", "audience in ('members','family','leaders','people')")
    op.execute("update events set status = 'draft' where status in ('proposed', 'declined', 'private')")
    op.drop_constraint(op.f("ck_events_status"), "events")
    op.create_check_constraint(op.f("ck_events_status"), "events", "status in ('draft','published','cancelled','archived')")
    op.execute("insert into user_roles (user_id, role_code) select user_id, 'family_leader' from user_roles where role_code = 'vocal_leader' on conflict do nothing")
    op.execute("delete from user_roles where role_code = 'vocal_leader'")
    op.execute("delete from role_permissions where role_code = 'vocal_leader' or permission in ('sections.manage', 'social.manage', 'themes.manage')")
    op.execute("delete from roles where code = 'vocal_leader'")
    op.execute("update site_settings set value = value - 'default_mode' - 'default_theme' where group_key = 'identity'")
    op.execute("delete from pages where slug = 'our-choir/voices'")
    op.drop_constraint(op.f('fk_users_section_id'), 'users', type_='foreignkey')
    op.drop_index(op.f('ix_users_section_id'), table_name='users')
    op.drop_column('users', 'section_id')
    op.add_column('rehearsal_items', sa.Column('family_id', sa.UUID(), autoincrement=False, nullable=True))
    op.drop_constraint(op.f('fk_rehearsal_items_section_id'), 'rehearsal_items', type_='foreignkey')
    op.create_foreign_key(op.f('fk_rehearsal_items_family_id'), 'rehearsal_items', 'choir_families', ['family_id'], ['id'], ondelete='SET NULL')
    op.execute('update rehearsal_items set family_id = section_id')
    op.drop_column('rehearsal_items', 'section_id')
    op.add_column('quizzes', sa.Column('family_id', sa.UUID(), autoincrement=False, nullable=True))
    op.drop_constraint(op.f('fk_quizzes_section_id'), 'quizzes', type_='foreignkey')
    op.create_foreign_key(op.f('fk_quizzes_family_id'), 'quizzes', 'choir_families', ['family_id'], ['id'], ondelete='SET NULL')
    op.execute('update quizzes set family_id = section_id')
    op.drop_column('quizzes', 'section_id')
    op.drop_constraint(op.f('fk_private_videos_section_id'), 'private_videos', type_='foreignkey')
    op.drop_column('private_videos', 'section_id')
    op.drop_constraint(op.f('fk_polls_section_id'), 'polls', type_='foreignkey')
    op.drop_column('polls', 'section_id')
    op.add_column('music_resources', sa.Column('family_id', sa.UUID(), autoincrement=False, nullable=True))
    op.drop_constraint(op.f('fk_music_resources_section_id'), 'music_resources', type_='foreignkey')
    op.create_foreign_key(op.f('fk_music_resources_family_id'), 'music_resources', 'choir_families', ['family_id'], ['id'], ondelete='SET NULL')
    op.drop_index(op.f('ix_music_resources_section_id'), table_name='music_resources')
    op.create_index(op.f('ix_music_resources_family_id'), 'music_resources', ['family_id'], unique=False)
    op.execute('update music_resources set family_id = section_id')
    op.drop_column('music_resources', 'section_id')
    op.drop_constraint(op.f('fk_events_coordinator_id'), 'events', type_='foreignkey')
    op.drop_constraint(op.f('fk_events_section_id'), 'events', type_='foreignkey')
    op.drop_constraint(op.f('fk_events_proposed_by'), 'events', type_='foreignkey')
    op.drop_index(op.f('ix_events_category'), table_name='events')
    op.drop_column('events', 'outcome')
    op.drop_column('events', 'decision_note')
    op.drop_column('events', 'budget')
    op.drop_column('events', 'proposed_by')
    op.drop_column('events', 'coordinator_id')
    op.drop_column('events', 'category')
    op.drop_column('events', 'section_id')
    op.drop_constraint(op.f('fk_choir_families_assistant_id'), 'choir_families', type_='foreignkey')
    op.drop_column('choir_families', 'assistant_id')
    op.drop_table('attendance_requests')
    op.drop_table('user_preferences')
    op.drop_index(op.f('ix_group_posts_section_id'), table_name='group_posts')
    op.drop_index(op.f('ix_group_posts_family_id'), table_name='group_posts')
    op.drop_table('group_posts')
    op.drop_index(op.f('ix_group_moves_user_id'), table_name='group_moves')
    op.drop_table('group_moves')
    op.drop_table('vocal_sections')
    op.drop_table('themes')
