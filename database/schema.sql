-- CIMS database for PostgreSQL 14 or newer (Neon included). Made from backend/alembic, so it always matches the program.
-- For a NEW, empty database. Use EITHER this file OR 'alembic upgrade head', not both. Then run: python -m app.cli seed
BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001

CREATE TABLE ai_providers (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    name VARCHAR(60) NOT NULL, 
    base_url VARCHAR(300) NOT NULL, 
    api_key_enc TEXT NOT NULL, 
    key_hint VARCHAR(10) DEFAULT '' NOT NULL, 
    model VARCHAR(120) DEFAULT '' NOT NULL, 
    priority INTEGER DEFAULT '1' NOT NULL, 
    is_enabled BOOLEAN DEFAULT false NOT NULL, 
    last_test_ok BOOLEAN, 
    last_test_message VARCHAR(300) DEFAULT '' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_ai_providers PRIMARY KEY (id)
);

CREATE TABLE alumni_profiles (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    email VARCHAR(254) NOT NULL, 
    full_name VARCHAR(120) NOT NULL, 
    phone VARCHAR(30) DEFAULT '' NOT NULL, 
    years_active VARCHAR(40) DEFAULT '' NOT NULL, 
    voice_family VARCHAR(30) DEFAULT '' NOT NULL, 
    occupation VARCHAR(160) DEFAULT '' NOT NULL, 
    location VARCHAR(120) DEFAULT '' NOT NULL, 
    story TEXT DEFAULT '' NOT NULL, 
    offers_mentorship BOOLEAN DEFAULT false NOT NULL, 
    consent_directory BOOLEAN DEFAULT false NOT NULL, 
    status VARCHAR(20) DEFAULT 'pending' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_alumni_profiles PRIMARY KEY (id)
);

CREATE INDEX ix_alumni_profiles_email ON alumni_profiles (email);

CREATE TABLE email_log (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    recipient VARCHAR(254) NOT NULL, 
    template VARCHAR(40) NOT NULL, 
    subject VARCHAR(200) NOT NULL, 
    status VARCHAR(20) NOT NULL, 
    error VARCHAR(300) DEFAULT '' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_email_log PRIMARY KEY (id)
);

CREATE INDEX ix_email_log_created_at ON email_log (created_at);

CREATE TABLE faqs (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    question VARCHAR(300) NOT NULL, 
    answer TEXT NOT NULL, 
    position INTEGER DEFAULT '0' NOT NULL, 
    is_published BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_faqs PRIMARY KEY (id)
);

CREATE TABLE greeting_templates (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    style VARCHAR(30) DEFAULT 'spiritual' NOT NULL, 
    body TEXT NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_greeting_templates PRIMARY KEY (id)
);

CREATE TABLE job_runs (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    job VARCHAR(40) NOT NULL, 
    trigger VARCHAR(20) NOT NULL, 
    status VARCHAR(20) NOT NULL, 
    detail JSONB DEFAULT '{}' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_job_runs PRIMARY KEY (id)
);

CREATE INDEX ix_job_runs_created_at ON job_runs (created_at);

CREATE TABLE media_assets (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(160) DEFAULT '' NOT NULL, 
    alt_text VARCHAR(300) DEFAULT '' NOT NULL, 
    caption VARCHAR(300) DEFAULT '' NOT NULL, 
    category VARCHAR(30) DEFAULT 'general' NOT NULL, 
    in_gallery BOOLEAN DEFAULT false NOT NULL, 
    is_public BOOLEAN DEFAULT true NOT NULL, 
    storage_backend VARCHAR(20) NOT NULL, 
    storage_key VARCHAR(200) NOT NULL, 
    original_name VARCHAR(200) DEFAULT '' NOT NULL, 
    mime VARCHAR(60) NOT NULL, 
    width INTEGER NOT NULL, 
    height INTEGER NOT NULL, 
    size_bytes INTEGER NOT NULL, 
    widths JSONB NOT NULL, 
    uploaded_by UUID, 
    deleted_at TIMESTAMP WITH TIME ZONE, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_media_assets PRIMARY KEY (id)
);

CREATE TABLE newsletter_subscribers (
    email VARCHAR(254) NOT NULL, 
    unsubscribe_token VARCHAR(64) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_newsletter_subscribers PRIMARY KEY (email), 
    CONSTRAINT uq_newsletter_subscribers_unsubscribe_token UNIQUE (unsubscribe_token)
);

CREATE TABLE rate_limits (
    key VARCHAR(200) NOT NULL, 
    window_start TIMESTAMP WITH TIME ZONE NOT NULL, 
    count INTEGER NOT NULL, 
    CONSTRAINT pk_rate_limits PRIMARY KEY (key)
);

CREATE TABLE roles (
    code VARCHAR(40) NOT NULL, 
    name VARCHAR(80) NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    is_full_access BOOLEAN DEFAULT false NOT NULL, 
    is_leadership BOOLEAN DEFAULT false NOT NULL, 
    position INTEGER DEFAULT '100' NOT NULL, 
    CONSTRAINT pk_roles PRIMARY KEY (code)
);

CREATE TABLE songs (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    composer VARCHAR(160) DEFAULT '' NOT NULL, 
    arranger VARCHAR(160) DEFAULT '' NOT NULL, 
    language VARCHAR(60) DEFAULT '' NOT NULL, 
    category VARCHAR(80) DEFAULT '' NOT NULL, 
    difficulty VARCHAR(20) DEFAULT '' NOT NULL, 
    voice_parts VARCHAR(80) DEFAULT 'SATB' NOT NULL, 
    learning_status VARCHAR(30) DEFAULT 'planned' NOT NULL, 
    notes TEXT DEFAULT '' NOT NULL, 
    is_public BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_songs PRIMARY KEY (id)
);

CREATE TABLE submissions (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    reference VARCHAR(20) NOT NULL, 
    kind VARCHAR(20) DEFAULT 'contact' NOT NULL, 
    full_name VARCHAR(120) NOT NULL, 
    email VARCHAR(254) NOT NULL, 
    phone VARCHAR(30) DEFAULT '' NOT NULL, 
    subject VARCHAR(160) NOT NULL, 
    message TEXT NOT NULL, 
    status VARCHAR(20) DEFAULT 'new' NOT NULL, 
    history JSONB DEFAULT '[]' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_submissions PRIMARY KEY (id), 
    CONSTRAINT uq_submissions_reference UNIQUE (reference)
);

CREATE TABLE videos (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    category VARCHAR(40) DEFAULT 'performance' NOT NULL, 
    provider VARCHAR(20) DEFAULT 'youtube' NOT NULL, 
    youtube_id VARCHAR(20) NOT NULL, 
    recorded_on DATE, 
    is_featured BOOLEAN DEFAULT false NOT NULL, 
    is_published BOOLEAN DEFAULT false NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_videos PRIMARY KEY (id)
);

CREATE TABLE choir_families (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    name VARCHAR(60) NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    image_id UUID, 
    leader_id UUID, 
    position INTEGER DEFAULT '0' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_choir_families PRIMARY KEY (id), 
    CONSTRAINT fk_choir_families_image_id FOREIGN KEY(image_id) REFERENCES media_assets (id) ON DELETE SET NULL, 
    CONSTRAINT uq_choir_families_name UNIQUE (name)
);

CREATE TABLE hero_slides (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    eyebrow VARCHAR(80) DEFAULT '' NOT NULL, 
    title VARCHAR(120) NOT NULL, 
    subtitle VARCHAR(160) DEFAULT '' NOT NULL, 
    caption VARCHAR(400) DEFAULT '' NOT NULL, 
    primary_label VARCHAR(40) DEFAULT '' NOT NULL, 
    primary_url VARCHAR(300) DEFAULT '' NOT NULL, 
    secondary_label VARCHAR(40) DEFAULT '' NOT NULL, 
    secondary_url VARCHAR(300) DEFAULT '' NOT NULL, 
    image_id UUID, 
    fallback_image VARCHAR(200) DEFAULT '' NOT NULL, 
    focal_x INTEGER DEFAULT '50' NOT NULL, 
    focal_y INTEGER DEFAULT '40' NOT NULL, 
    overlay INTEGER DEFAULT '70' NOT NULL, 
    position INTEGER DEFAULT '0' NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_hero_slides PRIMARY KEY (id), 
    CONSTRAINT fk_hero_slides_image_id FOREIGN KEY(image_id) REFERENCES media_assets (id) ON DELETE SET NULL
);

CREATE TABLE leaders (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    name VARCHAR(120) NOT NULL, 
    role_title VARCHAR(80) NOT NULL, 
    message TEXT DEFAULT '' NOT NULL, 
    image_id UUID, 
    start_date DATE, 
    end_date DATE, 
    position INTEGER DEFAULT '0' NOT NULL, 
    is_published BOOLEAN DEFAULT false NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_leaders PRIMARY KEY (id), 
    CONSTRAINT fk_leaders_image_id FOREIGN KEY(image_id) REFERENCES media_assets (id) ON DELETE SET NULL
);

CREATE TABLE news_posts (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    slug VARCHAR(160) NOT NULL, 
    kind VARCHAR(20) DEFAULT 'news' NOT NULL, 
    audience VARCHAR(20) DEFAULT 'public' NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    summary VARCHAR(400) DEFAULT '' NOT NULL, 
    body TEXT DEFAULT '' NOT NULL, 
    image_id UUID, 
    is_published BOOLEAN DEFAULT false NOT NULL, 
    published_on DATE, 
    expires_on DATE, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_news_posts PRIMARY KEY (id), 
    CONSTRAINT fk_news_posts_image_id FOREIGN KEY(image_id) REFERENCES media_assets (id) ON DELETE SET NULL, 
    CONSTRAINT uq_news_posts_slug UNIQUE (slug)
);

CREATE TABLE pages (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    slug VARCHAR(120) NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    subtitle VARCHAR(300) DEFAULT '' NOT NULL, 
    body TEXT DEFAULT '' NOT NULL, 
    image_id UUID, 
    is_published BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_pages PRIMARY KEY (id), 
    CONSTRAINT fk_pages_image_id FOREIGN KEY(image_id) REFERENCES media_assets (id) ON DELETE SET NULL, 
    CONSTRAINT uq_pages_slug UNIQUE (slug)
);

CREATE TABLE role_permissions (
    role_code VARCHAR(40) NOT NULL, 
    permission VARCHAR(60) NOT NULL, 
    CONSTRAINT pk_role_permissions PRIMARY KEY (role_code, permission), 
    CONSTRAINT fk_role_permissions_role_code FOREIGN KEY(role_code) REFERENCES roles (code) ON DELETE CASCADE
);

CREATE TABLE events (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    kind VARCHAR(30) DEFAULT 'event' NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    summary VARCHAR(300) DEFAULT '' NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    starts_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    ends_at TIMESTAMP WITH TIME ZONE, 
    venue VARCHAR(200) DEFAULT '' NOT NULL, 
    audience VARCHAR(20) DEFAULT 'public' NOT NULL, 
    family_id UUID, 
    image_id UUID, 
    status VARCHAR(20) DEFAULT 'draft' NOT NULL, 
    registration_open BOOLEAN DEFAULT false NOT NULL, 
    capacity INTEGER, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_events PRIMARY KEY (id), 
    CONSTRAINT ck_events_status CHECK (status in ('draft','published','cancelled','archived')), 
    CONSTRAINT ck_events_times CHECK (ends_at is null or ends_at >= starts_at), 
    CONSTRAINT fk_events_family_id FOREIGN KEY(family_id) REFERENCES choir_families (id) ON DELETE SET NULL, 
    CONSTRAINT fk_events_image_id FOREIGN KEY(image_id) REFERENCES media_assets (id) ON DELETE SET NULL
);

CREATE INDEX ix_events_starts_at ON events (starts_at);

CREATE TABLE users (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    email VARCHAR(254) NOT NULL, 
    full_name VARCHAR(120) NOT NULL, 
    phone VARCHAR(30) DEFAULT '' NOT NULL, 
    password_hash TEXT, 
    must_change_password BOOLEAN DEFAULT false NOT NULL, 
    email_verified_at TIMESTAMP WITH TIME ZONE, 
    account_status VARCHAR(20) DEFAULT 'active' NOT NULL, 
    membership_status VARCHAR(20) DEFAULT 'pending' NOT NULL, 
    membership_number VARCHAR(30), 
    joined_on DATE, 
    family_id UUID, 
    photo_id UUID, 
    totp_secret_enc TEXT, 
    totp_enabled BOOLEAN DEFAULT false NOT NULL, 
    totp_last_step BIGINT DEFAULT '0' NOT NULL, 
    failed_logins INTEGER DEFAULT '0' NOT NULL, 
    locked_until TIMESTAMP WITH TIME ZONE, 
    last_login_at TIMESTAMP WITH TIME ZONE, 
    email_updates BOOLEAN DEFAULT false NOT NULL, 
    terms_accepted_at TIMESTAMP WITH TIME ZONE, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_users PRIMARY KEY (id), 
    CONSTRAINT ck_users_account_status CHECK (account_status in ('active','suspended','deactivated')), 
    CONSTRAINT ck_users_membership_status CHECK (membership_status in ('pending','info_requested','approved','rejected')), 
    CONSTRAINT ck_users_email_lower CHECK (email = lower(email)), 
    CONSTRAINT fk_users_family_id FOREIGN KEY(family_id) REFERENCES choir_families (id) ON DELETE SET NULL, 
    CONSTRAINT fk_users_photo_id FOREIGN KEY(photo_id) REFERENCES media_assets (id) ON DELETE SET NULL, 
    CONSTRAINT uq_users_email UNIQUE (email), 
    CONSTRAINT uq_users_membership_number UNIQUE (membership_number)
);

CREATE INDEX ix_users_family_id ON users (family_id);

CREATE INDEX ix_users_membership_status ON users (membership_status);

CREATE TABLE ai_usage (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID, 
    assistant VARCHAR(40) NOT NULL, 
    provider VARCHAR(60) DEFAULT '' NOT NULL, 
    model VARCHAR(120) DEFAULT '' NOT NULL, 
    ok BOOLEAN NOT NULL, 
    tokens INTEGER DEFAULT '0' NOT NULL, 
    seconds FLOAT DEFAULT '0' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_ai_usage PRIMARY KEY (id), 
    CONSTRAINT fk_ai_usage_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_ai_usage_created_at ON ai_usage (created_at);

CREATE TABLE attendance_records (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    event_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    status VARCHAR(10) NOT NULL, 
    note VARCHAR(200) DEFAULT '' NOT NULL, 
    recorded_by UUID, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_attendance_records PRIMARY KEY (id), 
    CONSTRAINT ck_attendance_status CHECK (status in ('present','absent','late','excused')), 
    CONSTRAINT fk_attendance_records_event_id FOREIGN KEY(event_id) REFERENCES events (id) ON DELETE CASCADE, 
    CONSTRAINT fk_attendance_records_recorded_by FOREIGN KEY(recorded_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_attendance_records_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_attendance_records_event_id_user_id UNIQUE (event_id, user_id)
);

CREATE INDEX ix_attendance_records_user_id ON attendance_records (user_id);

CREATE TABLE audit_logs (
    id BIGSERIAL NOT NULL, 
    actor_id UUID, 
    actor_name VARCHAR(120) DEFAULT '' NOT NULL, 
    action VARCHAR(60) NOT NULL, 
    target_type VARCHAR(40) DEFAULT '' NOT NULL, 
    target_id VARCHAR(60) DEFAULT '' NOT NULL, 
    summary VARCHAR(300) DEFAULT '' NOT NULL, 
    before JSONB, 
    after JSONB, 
    ip VARCHAR(60) DEFAULT '' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_audit_logs PRIMARY KEY (id), 
    CONSTRAINT fk_audit_logs_actor_id FOREIGN KEY(actor_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_audit_logs_action ON audit_logs (action);

CREATE INDEX ix_audit_logs_created_at ON audit_logs (created_at);

CREATE TABLE birthday_celebrations (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    year INTEGER NOT NULL, 
    greeting TEXT NOT NULL, 
    announced BOOLEAN DEFAULT false NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_birthday_celebrations PRIMARY KEY (id), 
    CONSTRAINT fk_birthday_celebrations_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_birthday_celebrations_user_id_year UNIQUE (user_id, year)
);

CREATE TABLE event_registrations (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    event_id UUID NOT NULL, 
    user_id UUID, 
    full_name VARCHAR(120) NOT NULL, 
    email VARCHAR(254) NOT NULL, 
    phone VARCHAR(30) DEFAULT '' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_event_registrations PRIMARY KEY (id), 
    CONSTRAINT fk_event_registrations_event_id FOREIGN KEY(event_id) REFERENCES events (id) ON DELETE CASCADE, 
    CONSTRAINT fk_event_registrations_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT uq_event_registrations_event_id_email UNIQUE (event_id, email)
);

CREATE TABLE login_sessions (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    token_hash VARCHAR(64) NOT NULL, 
    mfa_passed BOOLEAN DEFAULT true NOT NULL, 
    remember BOOLEAN DEFAULT false NOT NULL, 
    user_agent VARCHAR(255) DEFAULT '' NOT NULL, 
    ip VARCHAR(60) DEFAULT '' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    last_seen_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    CONSTRAINT pk_login_sessions PRIMARY KEY (id), 
    CONSTRAINT fk_login_sessions_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_login_sessions_token_hash UNIQUE (token_hash)
);

CREATE INDEX ix_login_sessions_user_id ON login_sessions (user_id);

CREATE TABLE member_profiles (
    user_id UUID NOT NULL, 
    preferred_name VARCHAR(80) DEFAULT '' NOT NULL, 
    date_of_birth DATE, 
    birthday_visibility VARCHAR(20) DEFAULT 'private' NOT NULL, 
    show_birth_year BOOLEAN DEFAULT false NOT NULL, 
    applicant_category VARCHAR(20) DEFAULT '' NOT NULL, 
    institution VARCHAR(160) DEFAULT '' NOT NULL, 
    college VARCHAR(160) DEFAULT '' NOT NULL, 
    department VARCHAR(160) DEFAULT '' NOT NULL, 
    programme VARCHAR(160) DEFAULT '' NOT NULL, 
    year_of_study INTEGER, 
    student_number VARCHAR(60) DEFAULT '' NOT NULL, 
    graduation_year INTEGER, 
    occupation VARCHAR(160) DEFAULT '' NOT NULL, 
    address VARCHAR(240) DEFAULT '' NOT NULL, 
    emergency_contact VARCHAR(240) DEFAULT '' NOT NULL, 
    vocal_range VARCHAR(40) DEFAULT '' NOT NULL, 
    interests TEXT DEFAULT '' NOT NULL, 
    biography TEXT DEFAULT '' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_member_profiles PRIMARY KEY (user_id), 
    CONSTRAINT ck_profile_category CHECK (applicant_category in ('','student','graduate','other')), 
    CONSTRAINT ck_profile_birthday_visibility CHECK (birthday_visibility in ('choir','leadership','private')), 
    CONSTRAINT fk_member_profiles_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE membership_events (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    actor_id UUID, 
    from_status VARCHAR(20) NOT NULL, 
    to_status VARCHAR(20) NOT NULL, 
    note TEXT DEFAULT '' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_membership_events PRIMARY KEY (id), 
    CONSTRAINT fk_membership_events_actor_id FOREIGN KEY(actor_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_membership_events_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_membership_events_user_id ON membership_events (user_id);

CREATE TABLE notifications (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    body TEXT DEFAULT '' NOT NULL, 
    url VARCHAR(300) DEFAULT '' NOT NULL, 
    read_at TIMESTAMP WITH TIME ZONE, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_notifications PRIMARY KEY (id), 
    CONSTRAINT fk_notifications_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_notifications_user_created ON notifications (user_id, created_at);

CREATE TABLE oauth_identities (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    provider VARCHAR(20) NOT NULL, 
    subject VARCHAR(255) NOT NULL, 
    email VARCHAR(254) DEFAULT '' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_oauth_identities PRIMARY KEY (id), 
    CONSTRAINT fk_oauth_identities_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_oauth_identities_provider_subject UNIQUE (provider, subject)
);

CREATE INDEX ix_oauth_identities_user_id ON oauth_identities (user_id);

CREATE TABLE one_time_tokens (
    token_hash VARCHAR(64) NOT NULL, 
    user_id UUID NOT NULL, 
    purpose VARCHAR(20) NOT NULL, 
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    used_at TIMESTAMP WITH TIME ZONE, 
    CONSTRAINT pk_one_time_tokens PRIMARY KEY (token_hash), 
    CONSTRAINT fk_one_time_tokens_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_one_time_tokens_user_id ON one_time_tokens (user_id);

CREATE TABLE site_settings (
    group_key VARCHAR(40) NOT NULL, 
    value JSONB NOT NULL, 
    updated_by UUID, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_site_settings PRIMARY KEY (group_key), 
    CONSTRAINT fk_site_settings_updated_by FOREIGN KEY(updated_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE TABLE user_roles (
    user_id UUID NOT NULL, 
    role_code VARCHAR(40) NOT NULL, 
    assigned_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_user_roles PRIMARY KEY (user_id, role_code), 
    CONSTRAINT fk_user_roles_role_code FOREIGN KEY(role_code) REFERENCES roles (code) ON DELETE CASCADE, 
    CONSTRAINT fk_user_roles_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

ALTER TABLE media_assets ADD CONSTRAINT fk_media_assets_uploaded_by FOREIGN KEY(uploaded_by) REFERENCES users (id) ON DELETE SET NULL;

ALTER TABLE choir_families ADD CONSTRAINT fk_choir_families_leader_id FOREIGN KEY(leader_id) REFERENCES users (id) ON DELETE SET NULL;

INSERT INTO alembic_version (version_num) VALUES ('0001') RETURNING alembic_version.version_num;

-- Running upgrade 0001 -> 0002

CREATE TABLE finance_categories (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    name VARCHAR(80) NOT NULL, 
    kind VARCHAR(10) NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_finance_categories PRIMARY KEY (id), 
    CONSTRAINT ck_finance_categories_kind CHECK (kind in ('income','expense')), 
    CONSTRAINT uq_finance_categories_kind_name UNIQUE (kind, name)
);

CREATE TABLE budgets (
    year INTEGER NOT NULL, 
    category_id UUID NOT NULL, 
    amount NUMERIC(14, 2) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_budgets PRIMARY KEY (year, category_id), 
    CONSTRAINT ck_budgets_amount CHECK (amount >= 0), 
    CONSTRAINT fk_budgets_category_id FOREIGN KEY(category_id) REFERENCES finance_categories (id) ON DELETE CASCADE
);

CREATE TABLE committees (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    name VARCHAR(120) NOT NULL, 
    mandate TEXT DEFAULT '' NOT NULL, 
    chair_id UUID, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_committees PRIMARY KEY (id), 
    CONSTRAINT fk_committees_chair_id FOREIGN KEY(chair_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT uq_committees_name UNIQUE (name)
);

CREATE INDEX ix_committees_chair_id ON committees (chair_id);

CREATE TABLE event_replies (
    event_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    answer VARCHAR(10) NOT NULL, 
    note VARCHAR(200) DEFAULT '' NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_event_replies PRIMARY KEY (event_id, user_id), 
    CONSTRAINT ck_event_replies_answer CHECK (answer in ('yes','no','maybe')), 
    CONSTRAINT fk_event_replies_event_id FOREIGN KEY(event_id) REFERENCES events (id) ON DELETE CASCADE, 
    CONSTRAINT fk_event_replies_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_event_replies_user_id ON event_replies (user_id);

CREATE TABLE finance_entries (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    number VARCHAR(20) NOT NULL, 
    kind VARCHAR(10) NOT NULL, 
    amount NUMERIC(14, 2) NOT NULL, 
    currency VARCHAR(3) NOT NULL, 
    occurred_on DATE NOT NULL, 
    category_id UUID NOT NULL, 
    description VARCHAR(300) NOT NULL, 
    party VARCHAR(160) DEFAULT '' NOT NULL, 
    method VARCHAR(20) DEFAULT 'cash' NOT NULL, 
    external_ref VARCHAR(80) DEFAULT '' NOT NULL, 
    receipt_id UUID, 
    status VARCHAR(10) DEFAULT 'pending' NOT NULL, 
    created_by UUID, 
    decided_by UUID, 
    decided_at TIMESTAMP WITH TIME ZONE, 
    note VARCHAR(500) DEFAULT '' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_finance_entries PRIMARY KEY (id), 
    CONSTRAINT ck_finance_entries_kind CHECK (kind in ('income','expense')), 
    CONSTRAINT ck_finance_entries_two_people CHECK (status <> 'approved' or decided_by is distinct from created_by), 
    CONSTRAINT ck_finance_entries_status CHECK (status in ('pending','approved','rejected','voided')), 
    CONSTRAINT ck_finance_entries_amount CHECK (amount > 0), 
    CONSTRAINT fk_finance_entries_category_id FOREIGN KEY(category_id) REFERENCES finance_categories (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_finance_entries_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_finance_entries_decided_by FOREIGN KEY(decided_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_finance_entries_receipt_id FOREIGN KEY(receipt_id) REFERENCES media_assets (id) ON DELETE SET NULL, 
    CONSTRAINT uq_finance_entries_number UNIQUE (number)
);

CREATE INDEX ix_finance_entries_category_id ON finance_entries (category_id);

CREATE INDEX ix_finance_entries_occurred_on ON finance_entries (occurred_on);

CREATE INDEX ix_finance_entries_status ON finance_entries (status);

CREATE TABLE committee_members (
    committee_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    CONSTRAINT pk_committee_members PRIMARY KEY (committee_id, user_id), 
    CONSTRAINT fk_committee_members_committee_id FOREIGN KEY(committee_id) REFERENCES committees (id) ON DELETE CASCADE, 
    CONSTRAINT fk_committee_members_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_committee_members_user_id ON committee_members (user_id);

CREATE TABLE meetings (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    starts_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    venue VARCHAR(200) DEFAULT '' NOT NULL, 
    committee_id UUID, 
    agenda TEXT DEFAULT '' NOT NULL, 
    status VARCHAR(20) DEFAULT 'planned' NOT NULL, 
    minutes TEXT DEFAULT '' NOT NULL, 
    minutes_status VARCHAR(20) DEFAULT 'draft' NOT NULL, 
    minutes_by UUID, 
    approved_by UUID, 
    approved_at TIMESTAMP WITH TIME ZONE, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_meetings PRIMARY KEY (id), 
    CONSTRAINT ck_meetings_minutes_status CHECK (minutes_status in ('draft','submitted','approved')), 
    CONSTRAINT ck_meetings_status CHECK (status in ('planned','held','cancelled')), 
    CONSTRAINT fk_meetings_approved_by FOREIGN KEY(approved_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_meetings_committee_id FOREIGN KEY(committee_id) REFERENCES committees (id) ON DELETE SET NULL, 
    CONSTRAINT fk_meetings_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_meetings_minutes_by FOREIGN KEY(minutes_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_meetings_committee_id ON meetings (committee_id);

CREATE INDEX ix_meetings_starts_at ON meetings (starts_at);

CREATE TABLE decisions (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    number VARCHAR(20) NOT NULL, 
    meeting_id UUID, 
    title VARCHAR(200) NOT NULL, 
    detail TEXT DEFAULT '' NOT NULL, 
    decided_on DATE NOT NULL, 
    responsible_id UUID, 
    status VARCHAR(20) DEFAULT 'open' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_decisions PRIMARY KEY (id), 
    CONSTRAINT ck_decisions_status CHECK (status in ('open','in_progress','done','withdrawn')), 
    CONSTRAINT fk_decisions_meeting_id FOREIGN KEY(meeting_id) REFERENCES meetings (id) ON DELETE SET NULL, 
    CONSTRAINT fk_decisions_responsible_id FOREIGN KEY(responsible_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT uq_decisions_number UNIQUE (number)
);

CREATE INDEX ix_decisions_meeting_id ON decisions (meeting_id);

CREATE TABLE meeting_people (
    meeting_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    presence VARCHAR(10) DEFAULT 'invited' NOT NULL, 
    CONSTRAINT pk_meeting_people PRIMARY KEY (meeting_id, user_id), 
    CONSTRAINT ck_meeting_people_presence CHECK (presence in ('invited','present','absent','excused')), 
    CONSTRAINT fk_meeting_people_meeting_id FOREIGN KEY(meeting_id) REFERENCES meetings (id) ON DELETE CASCADE, 
    CONSTRAINT fk_meeting_people_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_meeting_people_user_id ON meeting_people (user_id);

CREATE TABLE tasks (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    priority VARCHAR(10) DEFAULT 'normal' NOT NULL, 
    status VARCHAR(20) DEFAULT 'pending' NOT NULL, 
    due_on DATE, 
    committee_id UUID, 
    meeting_id UUID, 
    created_by UUID, 
    completed_at TIMESTAMP WITH TIME ZONE, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_tasks PRIMARY KEY (id), 
    CONSTRAINT ck_tasks_priority CHECK (priority in ('low','normal','high','urgent')), 
    CONSTRAINT ck_tasks_status CHECK (status in ('pending','in_progress','under_review','completed','cancelled')), 
    CONSTRAINT fk_tasks_committee_id FOREIGN KEY(committee_id) REFERENCES committees (id) ON DELETE SET NULL, 
    CONSTRAINT fk_tasks_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_tasks_meeting_id FOREIGN KEY(meeting_id) REFERENCES meetings (id) ON DELETE SET NULL
);

CREATE INDEX ix_tasks_committee_id ON tasks (committee_id);

CREATE INDEX ix_tasks_due_on ON tasks (due_on);

CREATE INDEX ix_tasks_meeting_id ON tasks (meeting_id);

CREATE INDEX ix_tasks_status ON tasks (status);

CREATE TABLE task_assignees (
    task_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    CONSTRAINT pk_task_assignees PRIMARY KEY (task_id, user_id), 
    CONSTRAINT fk_task_assignees_task_id FOREIGN KEY(task_id) REFERENCES tasks (id) ON DELETE CASCADE, 
    CONSTRAINT fk_task_assignees_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_task_assignees_user_id ON task_assignees (user_id);

CREATE TABLE task_updates (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    task_id UUID NOT NULL, 
    user_id UUID, 
    status VARCHAR(20) NOT NULL, 
    note TEXT DEFAULT '' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_task_updates PRIMARY KEY (id), 
    CONSTRAINT fk_task_updates_task_id FOREIGN KEY(task_id) REFERENCES tasks (id) ON DELETE CASCADE, 
    CONSTRAINT fk_task_updates_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_task_updates_task_id ON task_updates (task_id);

insert into role_permissions (role_code, permission) select code, 'committees.manage' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'tasks.manage' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'meetings.manage' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'finance.view' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'tasks.manage' from roles where code = 'maestro' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'committees.manage' from roles where code = 'secretary' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'tasks.manage' from roles where code = 'secretary' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'meetings.manage' from roles where code = 'secretary' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'finance.view' from roles where code = 'treasurer' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'finance.manage' from roles where code = 'treasurer' on conflict do nothing;

update roles set description = 'Records income, expenses and budgets. Another leader approves.' where code = 'treasurer';

UPDATE alembic_version SET version_num='0002' WHERE alembic_version.version_num = '0001';

-- Running upgrade 0002 -> 0003

CREATE TABLE stored_files (
    key VARCHAR(300) NOT NULL, 
    mime VARCHAR(60) NOT NULL, 
    data BYTEA NOT NULL, 
    CONSTRAINT pk_stored_files PRIMARY KEY (key)
);

UPDATE alembic_version SET version_num='0003' WHERE alembic_version.version_num = '0002';

-- Running upgrade 0003 -> 0004

CREATE TABLE music_feedback (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    author_id UUID, 
    text TEXT NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_music_feedback PRIMARY KEY (id), 
    CONSTRAINT fk_music_feedback_author_id FOREIGN KEY(author_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_music_feedback_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_music_feedback_user_id ON music_feedback (user_id);

CREATE TABLE music_resources (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    kind VARCHAR(20) NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    body TEXT DEFAULT '' NOT NULL, 
    objectives TEXT DEFAULT '' NOT NULL, 
    topic VARCHAR(20) DEFAULT 'song' NOT NULL, 
    level VARCHAR(10) DEFAULT 'easy' NOT NULL, 
    song_id UUID, 
    family_id UUID, 
    youtube_id VARCHAR(20) DEFAULT '' NOT NULL, 
    is_assigned BOOLEAN DEFAULT false NOT NULL, 
    due_on DATE, 
    rights_note VARCHAR(300) DEFAULT '' NOT NULL, 
    is_published BOOLEAN DEFAULT false NOT NULL, 
    file_backend VARCHAR(20) DEFAULT '' NOT NULL, 
    file_key VARCHAR(300) DEFAULT '' NOT NULL, 
    file_name VARCHAR(200) DEFAULT '' NOT NULL, 
    file_mime VARCHAR(60) DEFAULT '' NOT NULL, 
    file_size INTEGER DEFAULT '0' NOT NULL, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_music_resources PRIMARY KEY (id), 
    CONSTRAINT ck_music_resources_kind CHECK (kind in ('sheet','audio','lyrics','video','lesson','exercise')), 
    CONSTRAINT ck_music_resources_level CHECK (level in ('easy','medium','hard')), 
    CONSTRAINT fk_music_resources_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_music_resources_family_id FOREIGN KEY(family_id) REFERENCES choir_families (id) ON DELETE SET NULL, 
    CONSTRAINT fk_music_resources_song_id FOREIGN KEY(song_id) REFERENCES songs (id) ON DELETE SET NULL
);

CREATE INDEX ix_music_resources_family_id ON music_resources (family_id);

CREATE INDEX ix_music_resources_kind ON music_resources (kind);

CREATE INDEX ix_music_resources_song_id ON music_resources (song_id);

CREATE TABLE practice_goals (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    target_on DATE, 
    progress INTEGER DEFAULT '0' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_practice_goals PRIMARY KEY (id), 
    CONSTRAINT ck_practice_goals_progress CHECK (progress between 0 and 100), 
    CONSTRAINT fk_practice_goals_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_practice_goals_user_id ON practice_goals (user_id);

CREATE TABLE practice_sessions (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    practised_on DATE NOT NULL, 
    minutes INTEGER NOT NULL, 
    note VARCHAR(500) DEFAULT '' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_practice_sessions PRIMARY KEY (id), 
    CONSTRAINT ck_practice_sessions_minutes CHECK (minutes between 1 and 600), 
    CONSTRAINT fk_practice_sessions_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_practice_sessions_user_id ON practice_sessions (user_id);

CREATE TABLE practice_slots (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    weekday INTEGER NOT NULL, 
    minutes INTEGER NOT NULL, 
    focus VARCHAR(200) DEFAULT '' NOT NULL, 
    CONSTRAINT pk_practice_slots PRIMARY KEY (id), 
    CONSTRAINT ck_practice_slots_values CHECK (weekday between 0 and 6 and minutes between 5 and 300), 
    CONSTRAINT fk_practice_slots_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_practice_slots_user_id ON practice_slots (user_id);

CREATE TABLE quizzes (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    category VARCHAR(20) DEFAULT 'theory' NOT NULL, 
    level VARCHAR(10) DEFAULT 'easy' NOT NULL, 
    family_id UUID, 
    is_published BOOLEAN DEFAULT false NOT NULL, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_quizzes PRIMARY KEY (id), 
    CONSTRAINT fk_quizzes_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_quizzes_family_id FOREIGN KEY(family_id) REFERENCES choir_families (id) ON DELETE SET NULL
);

CREATE TABLE rehearsal_items (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    event_id UUID NOT NULL, 
    position INTEGER NOT NULL, 
    minutes INTEGER NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    song_id UUID, 
    family_id UUID, 
    instructions VARCHAR(1000) DEFAULT '' NOT NULL, 
    CONSTRAINT pk_rehearsal_items PRIMARY KEY (id), 
    CONSTRAINT fk_rehearsal_items_event_id FOREIGN KEY(event_id) REFERENCES events (id) ON DELETE CASCADE, 
    CONSTRAINT fk_rehearsal_items_family_id FOREIGN KEY(family_id) REFERENCES choir_families (id) ON DELETE SET NULL, 
    CONSTRAINT fk_rehearsal_items_song_id FOREIGN KEY(song_id) REFERENCES songs (id) ON DELETE SET NULL
);

CREATE INDEX ix_rehearsal_items_event_id ON rehearsal_items (event_id);

CREATE TABLE rehearsal_reviews (
    event_id UUID NOT NULL, 
    objectives TEXT DEFAULT '' NOT NULL, 
    went_well TEXT DEFAULT '' NOT NULL, 
    to_improve TEXT DEFAULT '' NOT NULL, 
    next_steps TEXT DEFAULT '' NOT NULL, 
    share_review BOOLEAN DEFAULT false NOT NULL, 
    updated_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_rehearsal_reviews PRIMARY KEY (event_id), 
    CONSTRAINT fk_rehearsal_reviews_event_id FOREIGN KEY(event_id) REFERENCES events (id) ON DELETE CASCADE, 
    CONSTRAINT fk_rehearsal_reviews_updated_by FOREIGN KEY(updated_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE TABLE translations (
    lang VARCHAR(2) NOT NULL, 
    source_hash VARCHAR(64) NOT NULL, 
    kind VARCHAR(10) NOT NULL, 
    source TEXT NOT NULL, 
    target TEXT NOT NULL, 
    updated_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_translations PRIMARY KEY (lang, source_hash), 
    CONSTRAINT ck_translations_lang CHECK (lang in ('fr','rw','sw')), 
    CONSTRAINT fk_translations_updated_by FOREIGN KEY(updated_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_translations_kind ON translations (kind);

CREATE TABLE quiz_attempts (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    quiz_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    score INTEGER NOT NULL, 
    total INTEGER NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_quiz_attempts PRIMARY KEY (id), 
    CONSTRAINT fk_quiz_attempts_quiz_id FOREIGN KEY(quiz_id) REFERENCES quizzes (id) ON DELETE CASCADE, 
    CONSTRAINT fk_quiz_attempts_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_quiz_attempts_quiz_id ON quiz_attempts (quiz_id);

CREATE INDEX ix_quiz_attempts_user_id ON quiz_attempts (user_id);

CREATE TABLE quiz_questions (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    quiz_id UUID NOT NULL, 
    position INTEGER NOT NULL, 
    kind VARCHAR(10) NOT NULL, 
    prompt VARCHAR(500) NOT NULL, 
    options JSONB DEFAULT '[]' NOT NULL, 
    answers JSONB NOT NULL, 
    explanation VARCHAR(800) DEFAULT '' NOT NULL, 
    CONSTRAINT pk_quiz_questions PRIMARY KEY (id), 
    CONSTRAINT fk_quiz_questions_quiz_id FOREIGN KEY(quiz_id) REFERENCES quizzes (id) ON DELETE CASCADE
);

CREATE INDEX ix_quiz_questions_quiz_id ON quiz_questions (quiz_id);

CREATE TABLE resource_use (
    resource_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    opened INTEGER DEFAULT '0' NOT NULL, 
    last_opened_at TIMESTAMP WITH TIME ZONE, 
    done_at TIMESTAMP WITH TIME ZONE, 
    CONSTRAINT pk_resource_use PRIMARY KEY (resource_id, user_id), 
    CONSTRAINT fk_resource_use_resource_id FOREIGN KEY(resource_id) REFERENCES music_resources (id) ON DELETE CASCADE, 
    CONSTRAINT fk_resource_use_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_resource_use_user_id ON resource_use (user_id);

ALTER TABLE users ADD COLUMN language VARCHAR(2) DEFAULT 'en' NOT NULL;

insert into role_permissions (role_code, permission) select code, 'music.teach' from roles where code = 'maestro' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'translations.manage' from roles where code = 'secretary' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'translations.manage' from roles where code = 'vice_president' on conflict do nothing;

update pages set body = replace(body, 'The member library arrives in a later phase.', 'Members find them under **Music learning** in their dashboard.') where body like '%' || 'The member library arrives in a later phase.' || '%';

update pages set body = replace(body, 'Learning paths, practice plans and quizzes are planned for a later phase.', 'In their dashboard they find lessons, a practice planner, quizzes and feedback from the Maestro.') where body like '%' || 'Learning paths, practice plans and quizzes are planned for a later phase.' || '%';

UPDATE alembic_version SET version_num='0004' WHERE alembic_version.version_num = '0003';

-- Running upgrade 0004 -> 0005

CREATE TABLE awards (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    kind VARCHAR(20) NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    awarded_on DATE NOT NULL, 
    is_shared BOOLEAN DEFAULT true NOT NULL, 
    text TEXT DEFAULT '' NOT NULL, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_awards PRIMARY KEY (id), 
    CONSTRAINT fk_awards_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_awards_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_awards_user_id ON awards (user_id);

CREATE TABLE care_requests (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    reference VARCHAR(20) NOT NULL, 
    kind VARCHAR(20) NOT NULL, 
    subject VARCHAR(160) NOT NULL, 
    message TEXT NOT NULL, 
    user_id UUID, 
    code_hash VARCHAR(64) DEFAULT '' NOT NULL, 
    hidden_from UUID, 
    status VARCHAR(20) DEFAULT 'new' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    closed_at TIMESTAMP WITH TIME ZONE, 
    CONSTRAINT pk_care_requests PRIMARY KEY (id), 
    CONSTRAINT ck_care_requests_kind CHECK (kind in ('suggestion','concern','complaint','prayer','welfare','safeguarding')), 
    CONSTRAINT ck_care_requests_status CHECK (status in ('new','in_progress','closed')), 
    CONSTRAINT fk_care_requests_hidden_from FOREIGN KEY(hidden_from) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_care_requests_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_care_requests_reference UNIQUE (reference)
);

CREATE INDEX ix_care_requests_kind ON care_requests (kind);

CREATE INDEX ix_care_requests_user_id ON care_requests (user_id);

CREATE TABLE documents (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    category VARCHAR(30) NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    audience VARCHAR(10) DEFAULT 'leaders' NOT NULL, 
    is_archived BOOLEAN DEFAULT false NOT NULL, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_documents PRIMARY KEY (id), 
    CONSTRAINT ck_documents_audience CHECK (audience in ('people','leaders','members','public')), 
    CONSTRAINT fk_documents_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_documents_category ON documents (category);

CREATE TABLE guestbook_entries (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    name VARCHAR(120) NOT NULL, 
    place VARCHAR(120) DEFAULT '' NOT NULL, 
    event_id UUID, 
    message TEXT NOT NULL, 
    status VARCHAR(10) DEFAULT 'pending' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_guestbook_entries PRIMARY KEY (id), 
    CONSTRAINT ck_guestbook_entries_status CHECK (status in ('pending','approved','hidden')), 
    CONSTRAINT fk_guestbook_entries_event_id FOREIGN KEY(event_id) REFERENCES events (id) ON DELETE SET NULL
);

CREATE INDEX ix_guestbook_entries_status ON guestbook_entries (status);

CREATE TABLE inventory_items (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    code VARCHAR(30) NOT NULL, 
    name VARCHAR(160) NOT NULL, 
    category VARCHAR(20) NOT NULL, 
    quantity INTEGER DEFAULT '1' NOT NULL, 
    in_repair INTEGER DEFAULT '0' NOT NULL, 
    missing INTEGER DEFAULT '0' NOT NULL, 
    condition VARCHAR(10) DEFAULT 'good' NOT NULL, 
    location VARCHAR(160) DEFAULT '' NOT NULL, 
    serial_number VARCHAR(80) DEFAULT '' NOT NULL, 
    bought_on DATE, 
    value NUMERIC(14, 2), 
    keeper_id UUID, 
    can_request BOOLEAN DEFAULT true NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    notes TEXT DEFAULT '' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_inventory_items PRIMARY KEY (id), 
    CONSTRAINT ck_inventory_items_numbers CHECK (quantity >= 0 and in_repair >= 0 and missing >= 0), 
    CONSTRAINT fk_inventory_items_keeper_id FOREIGN KEY(keeper_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT uq_inventory_items_code UNIQUE (code)
);

CREATE INDEX ix_inventory_items_category ON inventory_items (category);

CREATE TABLE polls (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    family_id UUID, 
    is_anonymous BOOLEAN DEFAULT true NOT NULL, 
    results VARCHAR(10) DEFAULT 'closed' NOT NULL, 
    status VARCHAR(10) DEFAULT 'draft' NOT NULL, 
    closes_at TIMESTAMP WITH TIME ZONE, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_polls PRIMARY KEY (id), 
    CONSTRAINT ck_polls_results CHECK (results in ('voted','closed','leaders')), 
    CONSTRAINT ck_polls_status CHECK (status in ('draft','open','closed')), 
    CONSTRAINT fk_polls_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_polls_family_id FOREIGN KEY(family_id) REFERENCES choir_families (id) ON DELETE SET NULL
);

CREATE TABLE care_notes (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    request_id UUID NOT NULL, 
    author_id UUID, 
    from_sender BOOLEAN DEFAULT false NOT NULL, 
    to_sender BOOLEAN DEFAULT false NOT NULL, 
    text TEXT NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_care_notes PRIMARY KEY (id), 
    CONSTRAINT fk_care_notes_author_id FOREIGN KEY(author_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_care_notes_request_id FOREIGN KEY(request_id) REFERENCES care_requests (id) ON DELETE CASCADE
);

CREATE INDEX ix_care_notes_request_id ON care_notes (request_id);

CREATE TABLE care_views (
    request_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    first_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    last_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_care_views PRIMARY KEY (request_id, user_id), 
    CONSTRAINT fk_care_views_request_id FOREIGN KEY(request_id) REFERENCES care_requests (id) ON DELETE CASCADE, 
    CONSTRAINT fk_care_views_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE document_opens (
    id BIGSERIAL NOT NULL, 
    document_id UUID NOT NULL, 
    number INTEGER NOT NULL, 
    user_id UUID, 
    opened_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_document_opens PRIMARY KEY (id), 
    CONSTRAINT fk_document_opens_document_id FOREIGN KEY(document_id) REFERENCES documents (id) ON DELETE CASCADE, 
    CONSTRAINT fk_document_opens_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_document_opens_document_id ON document_opens (document_id);

CREATE TABLE document_people (
    document_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    CONSTRAINT pk_document_people PRIMARY KEY (document_id, user_id), 
    CONSTRAINT fk_document_people_document_id FOREIGN KEY(document_id) REFERENCES documents (id) ON DELETE CASCADE, 
    CONSTRAINT fk_document_people_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE document_versions (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    document_id UUID NOT NULL, 
    number INTEGER NOT NULL, 
    status VARCHAR(10) DEFAULT 'draft' NOT NULL, 
    note VARCHAR(500) DEFAULT '' NOT NULL, 
    file_backend VARCHAR(20) NOT NULL, 
    file_key VARCHAR(300) NOT NULL, 
    file_name VARCHAR(200) NOT NULL, 
    file_mime VARCHAR(100) NOT NULL, 
    file_size INTEGER NOT NULL, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    submitted_at TIMESTAMP WITH TIME ZONE, 
    decided_by UUID, 
    decided_at TIMESTAMP WITH TIME ZONE, 
    decision_note TEXT DEFAULT '' NOT NULL, 
    CONSTRAINT pk_document_versions PRIMARY KEY (id), 
    CONSTRAINT ck_document_versions_status CHECK (status in ('draft','review','returned','approved')), 
    CONSTRAINT fk_document_versions_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_document_versions_decided_by FOREIGN KEY(decided_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_document_versions_document_id FOREIGN KEY(document_id) REFERENCES documents (id) ON DELETE CASCADE, 
    CONSTRAINT uq_document_versions_number UNIQUE (document_id, number)
);

CREATE TABLE inventory_events (
    id BIGSERIAL NOT NULL, 
    item_id UUID NOT NULL, 
    kind VARCHAR(20) NOT NULL, 
    quantity INTEGER DEFAULT '0' NOT NULL, 
    person VARCHAR(120) DEFAULT '' NOT NULL, 
    note VARCHAR(500) DEFAULT '' NOT NULL, 
    actor_id UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_inventory_events PRIMARY KEY (id), 
    CONSTRAINT fk_inventory_events_actor_id FOREIGN KEY(actor_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_inventory_events_item_id FOREIGN KEY(item_id) REFERENCES inventory_items (id) ON DELETE CASCADE
);

CREATE INDEX ix_inventory_events_item_id ON inventory_events (item_id);

CREATE TABLE inventory_loans (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    item_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    quantity INTEGER NOT NULL, 
    status VARCHAR(10) DEFAULT 'requested' NOT NULL, 
    reason VARCHAR(500) DEFAULT '' NOT NULL, 
    out_on DATE, 
    due_on DATE, 
    returned_on DATE, 
    decision_note VARCHAR(500) DEFAULT '' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_inventory_loans PRIMARY KEY (id), 
    CONSTRAINT ck_inventory_loans_status CHECK (status in ('requested','out','returned','refused','cancelled')), 
    CONSTRAINT ck_inventory_loans_quantity CHECK (quantity > 0), 
    CONSTRAINT fk_inventory_loans_item_id FOREIGN KEY(item_id) REFERENCES inventory_items (id) ON DELETE CASCADE, 
    CONSTRAINT fk_inventory_loans_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_inventory_loans_item_id ON inventory_loans (item_id);

CREATE INDEX ix_inventory_loans_user_id ON inventory_loans (user_id);

CREATE TABLE poll_questions (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    poll_id UUID NOT NULL, 
    position INTEGER DEFAULT '0' NOT NULL, 
    kind VARCHAR(10) NOT NULL, 
    prompt VARCHAR(500) NOT NULL, 
    options JSONB DEFAULT '[]' NOT NULL, 
    is_required BOOLEAN DEFAULT true NOT NULL, 
    CONSTRAINT pk_poll_questions PRIMARY KEY (id), 
    CONSTRAINT fk_poll_questions_poll_id FOREIGN KEY(poll_id) REFERENCES polls (id) ON DELETE CASCADE
);

CREATE INDEX ix_poll_questions_poll_id ON poll_questions (poll_id);

CREATE TABLE poll_responses (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    poll_id UUID NOT NULL, 
    user_id UUID, 
    answers JSONB NOT NULL, 
    CONSTRAINT pk_poll_responses PRIMARY KEY (id), 
    CONSTRAINT fk_poll_responses_poll_id FOREIGN KEY(poll_id) REFERENCES polls (id) ON DELETE CASCADE, 
    CONSTRAINT fk_poll_responses_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_poll_responses_poll_id ON poll_responses (poll_id);

CREATE TABLE poll_voters (
    poll_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    CONSTRAINT pk_poll_voters PRIMARY KEY (poll_id, user_id), 
    CONSTRAINT fk_poll_voters_poll_id FOREIGN KEY(poll_id) REFERENCES polls (id) ON DELETE CASCADE, 
    CONSTRAINT fk_poll_voters_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

insert into role_permissions (role_code, permission) select code, 'documents.manage' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'documents.approve' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'recognition.manage' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'polls.manage' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'inventory.manage' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'care.feedback' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'care.welfare' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'documents.manage' from roles where code = 'maestro' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'recognition.manage' from roles where code = 'maestro' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'polls.manage' from roles where code = 'maestro' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'inventory.manage' from roles where code = 'maestro' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'documents.manage' from roles where code = 'secretary' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'recognition.manage' from roles where code = 'secretary' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'polls.manage' from roles where code = 'secretary' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'inventory.manage' from roles where code = 'secretary' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'care.feedback' from roles where code = 'secretary' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'inventory.manage' from roles where code = 'treasurer' on conflict do nothing;

UPDATE alembic_version SET version_num='0005' WHERE alembic_version.version_num = '0004';

-- Running upgrade 0005 -> 0006

CREATE TABLE certificate_templates (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    name VARCHAR(120) NOT NULL, 
    kind VARCHAR(20) NOT NULL, 
    language VARCHAR(2) DEFAULT 'en' NOT NULL, 
    title VARCHAR(120) NOT NULL, 
    body TEXT NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_certificate_templates PRIMARY KEY (id), 
    CONSTRAINT uq_certificate_templates_name UNIQUE (name)
);

CREATE TABLE history_entries (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    happened_on DATE NOT NULL, 
    precision VARCHAR(5) DEFAULT 'day' NOT NULL, 
    kind VARCHAR(20) DEFAULT 'milestone' NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    body TEXT DEFAULT '' NOT NULL, 
    source VARCHAR(300) DEFAULT '' NOT NULL, 
    image_id UUID, 
    is_published BOOLEAN DEFAULT false NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_history_entries PRIMARY KEY (id), 
    CONSTRAINT fk_history_entries_image_id FOREIGN KEY(image_id) REFERENCES media_assets (id) ON DELETE SET NULL
);

CREATE INDEX ix_history_entries_happened_on ON history_entries (happened_on);

CREATE TABLE annual_reports (
    year INTEGER NOT NULL, 
    foreword TEXT DEFAULT '' NOT NULL, 
    highlights TEXT DEFAULT '' NOT NULL, 
    challenges TEXT DEFAULT '' NOT NULL, 
    plans TEXT DEFAULT '' NOT NULL, 
    updated_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_annual_reports PRIMARY KEY (year), 
    CONSTRAINT fk_annual_reports_updated_by FOREIGN KEY(updated_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE TABLE certificates (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    number VARCHAR(20) NOT NULL, 
    code VARCHAR(20) NOT NULL, 
    user_id UUID, 
    holder_name VARCHAR(120) NOT NULL, 
    kind VARCHAR(20) NOT NULL, 
    language VARCHAR(2) DEFAULT 'en' NOT NULL, 
    title VARCHAR(120) NOT NULL, 
    body TEXT NOT NULL, 
    event_id UUID, 
    signers JSONB DEFAULT '[]' NOT NULL, 
    issued_on DATE NOT NULL, 
    issued_by UUID, 
    revoked_at TIMESTAMP WITH TIME ZONE, 
    revoke_reason VARCHAR(300) DEFAULT '' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_certificates PRIMARY KEY (id), 
    CONSTRAINT fk_certificates_event_id FOREIGN KEY(event_id) REFERENCES events (id) ON DELETE SET NULL, 
    CONSTRAINT fk_certificates_issued_by FOREIGN KEY(issued_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_certificates_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT uq_certificates_code UNIQUE (code), 
    CONSTRAINT uq_certificates_number UNIQUE (number)
);

CREATE INDEX ix_certificates_user_id ON certificates (user_id);

CREATE TABLE handovers (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    office VARCHAR(120) NOT NULL, 
    outgoing_id UUID, 
    incoming_id UUID, 
    due_on DATE, 
    status VARCHAR(10) DEFAULT 'writing' NOT NULL, 
    summary TEXT DEFAULT '' NOT NULL, 
    projects TEXT DEFAULT '' NOT NULL, 
    contacts TEXT DEFAULT '' NOT NULL, 
    advice TEXT DEFAULT '' NOT NULL, 
    items JSONB DEFAULT '[]' NOT NULL, 
    document_ids JSONB DEFAULT '[]' NOT NULL, 
    submitted_at TIMESTAMP WITH TIME ZONE, 
    completed_at TIMESTAMP WITH TIME ZONE, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_handovers PRIMARY KEY (id), 
    CONSTRAINT ck_handovers_status CHECK (status in ('writing','ready','completed')), 
    CONSTRAINT fk_handovers_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_handovers_incoming_id FOREIGN KEY(incoming_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_handovers_outgoing_id FOREIGN KEY(outgoing_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_handovers_incoming_id ON handovers (incoming_id);

CREATE INDEX ix_handovers_outgoing_id ON handovers (outgoing_id);

CREATE TABLE mentorships (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    mentee_id UUID NOT NULL, 
    mentor_id UUID, 
    wished_id UUID, 
    topic VARCHAR(20) NOT NULL, 
    goal TEXT NOT NULL, 
    status VARCHAR(10) DEFAULT 'requested' NOT NULL, 
    note VARCHAR(500) DEFAULT '' NOT NULL, 
    started_on DATE, 
    ended_on DATE, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_mentorships PRIMARY KEY (id), 
    CONSTRAINT ck_mentorships_status CHECK (status in ('requested','proposed','active','ended','declined','cancelled')), 
    CONSTRAINT fk_mentorships_mentee_id FOREIGN KEY(mentee_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT fk_mentorships_mentor_id FOREIGN KEY(mentor_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_mentorships_wished_id FOREIGN KEY(wished_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_mentorships_mentee_id ON mentorships (mentee_id);

CREATE INDEX ix_mentorships_mentor_id ON mentorships (mentor_id);

CREATE INDEX ix_mentorships_status ON mentorships (status);

CREATE TABLE opportunities (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    kind VARCHAR(20) DEFAULT 'job' NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    organisation VARCHAR(160) DEFAULT '' NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    url VARCHAR(300) DEFAULT '' NOT NULL, 
    closes_on DATE, 
    status VARCHAR(10) DEFAULT 'pending' NOT NULL, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_opportunities PRIMARY KEY (id), 
    CONSTRAINT ck_opportunities_status CHECK (status in ('pending','approved','closed')), 
    CONSTRAINT fk_opportunities_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_opportunities_status ON opportunities (status);

CREATE TABLE contributions (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    alumni_id UUID NOT NULL, 
    kind VARCHAR(20) NOT NULL, 
    description VARCHAR(300) NOT NULL, 
    given_on DATE NOT NULL, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_contributions PRIMARY KEY (id), 
    CONSTRAINT fk_contributions_alumni_id FOREIGN KEY(alumni_id) REFERENCES alumni_profiles (id) ON DELETE CASCADE, 
    CONSTRAINT fk_contributions_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_contributions_alumni_id ON contributions (alumni_id);

ALTER TABLE alumni_profiles ADD COLUMN user_id UUID;

ALTER TABLE alumni_profiles ADD COLUMN share_contact BOOLEAN DEFAULT false NOT NULL;

ALTER TABLE alumni_profiles ADD CONSTRAINT uq_alumni_profiles_user_id UNIQUE (user_id);

ALTER TABLE alumni_profiles ADD CONSTRAINT fk_alumni_profiles_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL;

insert into role_permissions (role_code, permission) select code, 'history.manage' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'certificates.issue' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'handover.manage' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'reports.annual' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'history.manage' from roles where code = 'secretary' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'reports.annual' from roles where code = 'secretary' on conflict do nothing;

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Certificate of Membership (English)', 'membership', 'en', 'Certificate of Membership', 'is an approved member of our choir and sings with us in faith and service.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Certificat d’adhésion (Français)', 'membership', 'fr', 'Certificat d’adhésion', 'est membre de notre chœur et chante avec nous dans la foi et le service.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Icyemezo cy’Ubunyamuryango (Kinyarwanda)', 'membership', 'rw', 'Icyemezo cy’Ubunyamuryango', 'ni umunyamuryango wemewe wa korali yacu, aririmbana natwe ukwemera n’umurimo.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Cheti cha Uanachama (Kiswahili)', 'membership', 'sw', 'Cheti cha Uanachama', 'ni mwanachama aliyeidhinishwa wa kwaya yetu, anayeimba nasi kwa imani na huduma.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Certificate of Participation (English)', 'participation', 'en', 'Certificate of Participation', 'took part in {event}. We thank you for your voice, your time and your joy.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Certificat de participation (Français)', 'participation', 'fr', 'Certificat de participation', 'a participé à {event}. Nous vous remercions pour votre voix, votre temps et votre joie.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Icyemezo cy’Ubwitabire (Kinyarwanda)', 'participation', 'rw', 'Icyemezo cy’Ubwitabire', 'yitabiriye {event}. Turagushimira ijwi ryawe, igihe cyawe n’ibyishimo watuzaniye.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Cheti cha Ushiriki (Kiswahili)', 'participation', 'sw', 'Cheti cha Ushiriki', 'alishiriki katika {event}. Tunakushukuru kwa sauti yako, muda wako na furaha yako.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Certificate of Training (English)', 'training', 'en', 'Certificate of Training', 'completed the training {event} and showed good progress in choral music.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Certificat de formation (Français)', 'training', 'fr', 'Certificat de formation', 'a suivi la formation {event} et a montré de bons progrès en musique chorale.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Icyemezo cy’Amahugurwa (Kinyarwanda)', 'training', 'rw', 'Icyemezo cy’Amahugurwa', 'yarangije amahugurwa {event} kandi yagaragaje iterambere mu muziki wa korali.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Cheti cha Mafunzo (Kiswahili)', 'training', 'sw', 'Cheti cha Mafunzo', 'alikamilisha mafunzo {event} na kuonyesha maendeleo mazuri katika muziki wa kwaya.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Certificate of Service (English)', 'service', 'en', 'Certificate of Service', 'served the choir with faithfulness and love. We are grateful for this service.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Certificat de service (Français)', 'service', 'fr', 'Certificat de service', 'a servi le chœur avec fidélité et amour. Nous sommes reconnaissants pour ce service.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Icyemezo cy’Ishimwe ry’Umurimo (Kinyarwanda)', 'service', 'rw', 'Icyemezo cy’Ishimwe ry’Umurimo', 'yakoreye korali mu budahemuka no mu rukundo. Turashimira uyu murimo.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Cheti cha Huduma (Kiswahili)', 'service', 'sw', 'Cheti cha Huduma', 'aliitumikia kwaya kwa uaminifu na upendo. Tunashukuru kwa huduma hii.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Certificate of Leadership (English)', 'leadership', 'en', 'Certificate of Leadership', 'led with wisdom and humility and helped our choir to grow.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Certificat de leadership (Français)', 'leadership', 'fr', 'Certificat de leadership', 'a dirigé avec sagesse et humilité et a aidé notre chœur à grandir.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Icyemezo cy’Ubuyobozi (Kinyarwanda)', 'leadership', 'rw', 'Icyemezo cy’Ubuyobozi', 'yayoboranye ubwenge no kwicisha bugufi, afasha korali yacu gukura.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Cheti cha Uongozi (Kiswahili)', 'leadership', 'sw', 'Cheti cha Uongozi', 'aliongoza kwa hekima na unyenyekevu na kuisaidia kwaya yetu kukua.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Certificate of Achievement (English)', 'achievement', 'en', 'Certificate of Achievement', 'reached an outstanding result in music and is an example for others.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Certificat de réussite (Français)', 'achievement', 'fr', 'Certificat de réussite', 'a obtenu un résultat remarquable en musique et est un exemple pour les autres.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Icyemezo cy’Ibyagezweho (Kinyarwanda)', 'achievement', 'rw', 'Icyemezo cy’Ibyagezweho', 'yageze ku musaruro udasanzwe mu muziki kandi abera abandi urugero.');

INSERT INTO certificate_templates (name, kind, language, title, body) VALUES ('Cheti cha Mafanikio (Kiswahili)', 'achievement', 'sw', 'Cheti cha Mafanikio', 'alipata matokeo bora katika muziki na ni mfano kwa wengine.');

UPDATE alembic_version SET version_num='0006' WHERE alembic_version.version_num = '0005';

-- Running upgrade 0006 -> 0007

CREATE TABLE ai_answers (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    assistant VARCHAR(40) NOT NULL, 
    question TEXT NOT NULL, 
    answer TEXT NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_ai_answers PRIMARY KEY (id), 
    CONSTRAINT fk_ai_answers_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_ai_answers_user_id ON ai_answers (user_id);

CREATE TABLE automation_runs (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    code VARCHAR(40) NOT NULL, 
    key VARCHAR(120) NOT NULL, 
    trigger VARCHAR(10) NOT NULL, 
    status VARCHAR(10) NOT NULL, 
    attempts INTEGER DEFAULT '1' NOT NULL, 
    detail JSONB DEFAULT '{}' NOT NULL, 
    draft_title VARCHAR(160) DEFAULT '' NOT NULL, 
    draft TEXT DEFAULT '' NOT NULL, 
    error VARCHAR(200) DEFAULT '' NOT NULL, 
    decided_by UUID, 
    started_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    finished_at TIMESTAMP WITH TIME ZONE, 
    CONSTRAINT pk_automation_runs PRIMARY KEY (id), 
    CONSTRAINT ck_automation_runs_status CHECK (status in ('running','ok','failed','waiting','rejected')), 
    CONSTRAINT fk_automation_runs_decided_by FOREIGN KEY(decided_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT uq_automation_runs_key UNIQUE (key)
);

CREATE INDEX ix_automation_runs_code ON automation_runs (code);

CREATE INDEX ix_automation_runs_started_at ON automation_runs (started_at);

CREATE INDEX ix_automation_runs_status ON automation_runs (status);

CREATE TABLE automations (
    code VARCHAR(40) NOT NULL, 
    is_enabled BOOLEAN DEFAULT true NOT NULL, 
    params JSONB DEFAULT '{}' NOT NULL, 
    updated_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_automations PRIMARY KEY (code), 
    CONSTRAINT fk_automations_updated_by FOREIGN KEY(updated_by) REFERENCES users (id) ON DELETE SET NULL
);

ALTER TABLE users ADD COLUMN muted JSONB DEFAULT '[]' NOT NULL;

insert into user_roles (user_id, role_code)
                  select ur.user_id, 'super_admin' from user_roles ur join users u on u.id = ur.user_id
                  where ur.role_code = 'admin' and u.account_status = 'active' and exists (select 1 from roles where code = 'super_admin')
                    and not exists (select 1 from user_roles x join users y on y.id = x.user_id where x.role_code = 'super_admin' and y.account_status = 'active')
                  on conflict do nothing;

update roles set is_full_access = false where code in ('admin', 'president');

update roles set description = 'Owner of the system. Holds everything of the Admin and the President, for emergencies.' where code = 'super_admin';

update roles set description = 'Developer of CIMS: website, design, texts, AI keys, settings and technical health.' where code = 'admin';

update roles set description = 'Leads everything about the choir: members, activities, music, finance, care, documents and leaders.' where code = 'president';

insert into role_permissions (role_code, permission) select role_code, 'news.manage' from role_permissions where permission = 'content.manage' on conflict do nothing;

delete from role_permissions where permission = 'content.manage';

insert into role_permissions (role_code, permission) select code, 'content.manage' from roles where code = 'admin' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'news.manage' from roles where code = 'admin' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'media.manage' from roles where code = 'admin' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'music.manage' from roles where code = 'admin' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'translations.manage' from roles where code = 'admin' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'submissions.manage' from roles where code = 'admin' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'members.view' from roles where code = 'admin' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'users.manage' from roles where code = 'admin' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'roles.manage' from roles where code = 'admin' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'ai.use' from roles where code = 'admin' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'ai.configure' from roles where code = 'admin' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'settings.manage' from roles where code = 'admin' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'audit.view' from roles where code = 'admin' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'automation.manage' from roles where code = 'admin' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'developer.manage' from roles where code = 'admin' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'news.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'media.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'events.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'attendance.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'music.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'music.teach' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'translations.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'members.view' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'members.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'families.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'users.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'roles.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'committees.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'tasks.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'meetings.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'finance.view' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'finance.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'finance.approve' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'submissions.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'history.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'certificates.issue' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'handover.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'reports.annual' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'documents.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'documents.approve' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'recognition.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'polls.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'inventory.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'care.feedback' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'care.welfare' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'care.safeguarding' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'alumni.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'birthdays.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'ai.use' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'reports.view' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'settings.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'audit.view' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'automation.manage' from roles where code = 'president' on conflict do nothing;

UPDATE alembic_version SET version_num='0007' WHERE alembic_version.version_num = '0006';

-- Running upgrade 0007 -> 0008

CREATE TABLE form_defs (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    audience VARCHAR(10) DEFAULT 'members' NOT NULL, 
    fields JSONB DEFAULT '[]' NOT NULL, 
    steps JSONB DEFAULT '[]' NOT NULL, 
    status VARCHAR(10) DEFAULT 'draft' NOT NULL, 
    closes_at TIMESTAMP WITH TIME ZONE, 
    once BOOLEAN DEFAULT false NOT NULL, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_form_defs PRIMARY KEY (id), 
    CONSTRAINT ck_form_defs_audience CHECK (audience in ('members','leaders','public')), 
    CONSTRAINT ck_form_defs_status CHECK (status in ('draft','open','closed')), 
    CONSTRAINT fk_form_defs_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE TABLE private_videos (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    category VARCHAR(40) DEFAULT 'rehearsal' NOT NULL, 
    recorded_on DATE, 
    audience VARCHAR(10) DEFAULT 'members' NOT NULL, 
    family_id UUID, 
    people_ids JSONB DEFAULT '[]' NOT NULL, 
    file_key VARCHAR(200) NOT NULL, 
    file_mime VARCHAR(60) NOT NULL, 
    file_size BIGINT NOT NULL, 
    status VARCHAR(10) DEFAULT 'uploading' NOT NULL, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_private_videos PRIMARY KEY (id), 
    CONSTRAINT ck_private_videos_audience CHECK (audience in ('members','family','leaders','people')), 
    CONSTRAINT ck_private_videos_status CHECK (status in ('uploading','ready')), 
    CONSTRAINT fk_private_videos_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_private_videos_family_id FOREIGN KEY(family_id) REFERENCES choir_families (id) ON DELETE SET NULL
);

CREATE TABLE travels (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    event_id UUID, 
    coordinator_id UUID, 
    destination VARCHAR(200) NOT NULL, 
    meeting_point VARCHAR(200) DEFAULT '' NOT NULL, 
    leaves_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    returns_at TIMESTAMP WITH TIME ZONE, 
    status VARCHAR(10) DEFAULT 'draft' NOT NULL, 
    advice TEXT DEFAULT '' NOT NULL, 
    vehicles JSONB DEFAULT '[]' NOT NULL, 
    rooms JSONB DEFAULT '[]' NOT NULL, 
    timetable JSONB DEFAULT '[]' NOT NULL, 
    checklist JSONB DEFAULT '[]' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_travels PRIMARY KEY (id), 
    CONSTRAINT ck_travels_status CHECK (status in ('draft','open','done','cancelled')), 
    CONSTRAINT ck_travels_times CHECK (returns_at is null or returns_at >= leaves_at), 
    CONSTRAINT fk_travels_coordinator_id FOREIGN KEY(coordinator_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_travels_event_id FOREIGN KEY(event_id) REFERENCES events (id) ON DELETE SET NULL
);

CREATE INDEX ix_travels_leaves_at ON travels (leaves_at);

CREATE TABLE youtube_channel (
    id SERIAL NOT NULL, 
    channel_id VARCHAR(40) NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    refresh_token_enc TEXT NOT NULL, 
    problem VARCHAR(200) DEFAULT '' NOT NULL, 
    connected_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_youtube_channel PRIMARY KEY (id), 
    CONSTRAINT fk_youtube_channel_connected_by FOREIGN KEY(connected_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE TABLE youtube_uploads (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    title VARCHAR(100) NOT NULL, 
    category VARCHAR(40) NOT NULL, 
    recorded_on DATE, 
    wanted VARCHAR(10) NOT NULL, 
    session_enc TEXT NOT NULL, 
    size BIGINT NOT NULL, 
    sent BIGINT DEFAULT '0' NOT NULL, 
    video_id UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    CONSTRAINT pk_youtube_uploads PRIMARY KEY (id), 
    CONSTRAINT fk_youtube_uploads_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT fk_youtube_uploads_video_id FOREIGN KEY(video_id) REFERENCES videos (id) ON DELETE SET NULL
);

CREATE TABLE form_entries (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    reference VARCHAR(20) NOT NULL, 
    form_id UUID NOT NULL, 
    user_id UUID, 
    name VARCHAR(120) NOT NULL, 
    email VARCHAR(254) DEFAULT '' NOT NULL, 
    fields JSONB NOT NULL, 
    answers JSONB NOT NULL, 
    steps JSONB DEFAULT '[]' NOT NULL, 
    step INTEGER DEFAULT '0' NOT NULL, 
    status VARCHAR(10) DEFAULT 'waiting' NOT NULL, 
    history JSONB DEFAULT '[]' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_form_entries PRIMARY KEY (id), 
    CONSTRAINT ck_form_entries_status CHECK (status in ('waiting','returned','approved','rejected','received','withdrawn')), 
    CONSTRAINT fk_form_entries_form_id FOREIGN KEY(form_id) REFERENCES form_defs (id) ON DELETE RESTRICT, 
    CONSTRAINT fk_form_entries_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT uq_form_entries_reference UNIQUE (reference)
);

CREATE INDEX ix_form_entries_form_id ON form_entries (form_id);

CREATE INDEX ix_form_entries_status ON form_entries (status);

CREATE INDEX ix_form_entries_user_id ON form_entries (user_id);

CREATE TABLE travel_people (
    travel_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    answer VARCHAR(10) DEFAULT '' NOT NULL, 
    needs VARCHAR(500) DEFAULT '' NOT NULL, 
    vehicle VARCHAR(12) DEFAULT '' NOT NULL, 
    room VARCHAR(12) DEFAULT '' NOT NULL, 
    CONSTRAINT pk_travel_people PRIMARY KEY (travel_id, user_id), 
    CONSTRAINT ck_travel_people_answer CHECK (answer in ('','yes','no')), 
    CONSTRAINT fk_travel_people_travel_id FOREIGN KEY(travel_id) REFERENCES travels (id) ON DELETE CASCADE, 
    CONSTRAINT fk_travel_people_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_travel_people_user_id ON travel_people (user_id);

ALTER TABLE events ADD COLUMN checklist JSONB DEFAULT '[]' NOT NULL;

ALTER TABLE videos ADD COLUMN youtube_privacy VARCHAR(10) DEFAULT '' NOT NULL;

insert into role_permissions (role_code, permission) select code, 'forms.manage' from roles where code = 'admin' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'travel.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'forms.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'travel.manage' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'forms.manage' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'travel.manage' from roles where code = 'secretary' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'forms.manage' from roles where code = 'secretary' on conflict do nothing;

UPDATE alembic_version SET version_num='0008' WHERE alembic_version.version_num = '0007';

-- Running upgrade 0008 -> 0009

CREATE TABLE follow_ups (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    by_id UUID, 
    kind VARCHAR(10) NOT NULL, 
    note VARCHAR(1000) DEFAULT '' NOT NULL, 
    next_on DATE, 
    is_done BOOLEAN DEFAULT false NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_follow_ups PRIMARY KEY (id), 
    CONSTRAINT ck_follow_ups_kind CHECK (kind in ('call','visit','message','talk')), 
    CONSTRAINT fk_follow_ups_by_id FOREIGN KEY(by_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_follow_ups_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_follow_ups_next_on ON follow_ups (next_on);

CREATE INDEX ix_follow_ups_user_id ON follow_ups (user_id);

insert into role_permissions (role_code, permission) select code, 'members.follow' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'members.follow' from roles where code = 'vice_president' on conflict do nothing;

update roles set name = 'Director of Music' where code = 'maestro' and name = 'Maestro';

update roles set position = position + 1 where code in ('family_leader', 'member', 'alumni');

UPDATE alembic_version SET version_num='0009' WHERE alembic_version.version_num = '0008';

-- Running upgrade 0009 -> 0010

CREATE TABLE themes (
    code VARCHAR(40) NOT NULL, 
    name VARCHAR(60) NOT NULL, 
    description VARCHAR(200) DEFAULT '' NOT NULL, 
    category VARCHAR(20) NOT NULL, 
    light JSONB NOT NULL, 
    dark JSONB NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    is_builtin BOOLEAN DEFAULT false NOT NULL, 
    position INTEGER DEFAULT '0' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_themes PRIMARY KEY (code), 
    CONSTRAINT uq_themes_name UNIQUE (name)
);

CREATE TABLE vocal_sections (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    name VARCHAR(60) NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    image_id UUID, 
    leader_id UUID, 
    assistant_id UUID, 
    position INTEGER DEFAULT '0' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_vocal_sections PRIMARY KEY (id), 
    CONSTRAINT fk_vocal_sections_assistant_id FOREIGN KEY(assistant_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_vocal_sections_image_id FOREIGN KEY(image_id) REFERENCES media_assets (id) ON DELETE SET NULL, 
    CONSTRAINT fk_vocal_sections_leader_id FOREIGN KEY(leader_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT uq_vocal_sections_name UNIQUE (name)
);

CREATE TABLE group_moves (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    kind VARCHAR(10) NOT NULL, 
    from_name VARCHAR(60) DEFAULT '' NOT NULL, 
    to_name VARCHAR(60) DEFAULT '' NOT NULL, 
    reason VARCHAR(300) DEFAULT '' NOT NULL, 
    by_id UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_group_moves PRIMARY KEY (id), 
    CONSTRAINT ck_group_moves_kind CHECK (kind in ('section','family')), 
    CONSTRAINT fk_group_moves_by_id FOREIGN KEY(by_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_group_moves_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_group_moves_user_id ON group_moves (user_id);

CREATE TABLE group_posts (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    section_id UUID, 
    family_id UUID, 
    title VARCHAR(160) NOT NULL, 
    body TEXT DEFAULT '' NOT NULL, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_group_posts PRIMARY KEY (id), 
    CONSTRAINT ck_group_posts_one CHECK ((section_id is null) <> (family_id is null)), 
    CONSTRAINT fk_group_posts_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_group_posts_family_id FOREIGN KEY(family_id) REFERENCES choir_families (id) ON DELETE CASCADE, 
    CONSTRAINT fk_group_posts_section_id FOREIGN KEY(section_id) REFERENCES vocal_sections (id) ON DELETE CASCADE
);

CREATE INDEX ix_group_posts_family_id ON group_posts (family_id);

CREATE INDEX ix_group_posts_section_id ON group_posts (section_id);

CREATE TABLE user_preferences (
    user_id UUID NOT NULL, 
    look JSONB NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_user_preferences PRIMARY KEY (user_id), 
    CONSTRAINT fk_user_preferences_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE attendance_requests (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    event_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    wanted VARCHAR(10) NOT NULL, 
    note VARCHAR(300) NOT NULL, 
    status VARCHAR(10) DEFAULT 'waiting' NOT NULL, 
    decided_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_attendance_requests PRIMARY KEY (id), 
    CONSTRAINT ck_attendance_requests_status CHECK (status in ('waiting','accepted','declined')), 
    CONSTRAINT ck_attendance_requests_wanted CHECK (wanted in ('present','late','excused')), 
    CONSTRAINT fk_attendance_requests_decided_by FOREIGN KEY(decided_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_attendance_requests_event_id FOREIGN KEY(event_id) REFERENCES events (id) ON DELETE CASCADE, 
    CONSTRAINT fk_attendance_requests_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_attendance_requests_event_id_user_id UNIQUE (event_id, user_id)
);

ALTER TABLE choir_families ADD COLUMN assistant_id UUID;

ALTER TABLE choir_families ADD CONSTRAINT fk_choir_families_assistant_id FOREIGN KEY(assistant_id) REFERENCES users (id) ON DELETE SET NULL;

ALTER TABLE events ADD COLUMN section_id UUID;

ALTER TABLE events ADD COLUMN category VARCHAR(60) DEFAULT '' NOT NULL;

ALTER TABLE events ADD COLUMN coordinator_id UUID;

ALTER TABLE events ADD COLUMN proposed_by UUID;

ALTER TABLE events ADD COLUMN budget INTEGER;

ALTER TABLE events ADD COLUMN decision_note VARCHAR(500) DEFAULT '' NOT NULL;

ALTER TABLE events ADD COLUMN outcome TEXT DEFAULT '' NOT NULL;

CREATE INDEX ix_events_category ON events (category);

ALTER TABLE events ADD CONSTRAINT fk_events_proposed_by FOREIGN KEY(proposed_by) REFERENCES users (id) ON DELETE SET NULL;

ALTER TABLE events ADD CONSTRAINT fk_events_section_id FOREIGN KEY(section_id) REFERENCES vocal_sections (id) ON DELETE SET NULL;

ALTER TABLE events ADD CONSTRAINT fk_events_coordinator_id FOREIGN KEY(coordinator_id) REFERENCES users (id) ON DELETE SET NULL;

ALTER TABLE music_resources ADD COLUMN section_id UUID;

DROP INDEX ix_music_resources_family_id;

CREATE INDEX ix_music_resources_section_id ON music_resources (section_id);

ALTER TABLE music_resources DROP CONSTRAINT fk_music_resources_family_id;

ALTER TABLE music_resources ADD CONSTRAINT fk_music_resources_section_id FOREIGN KEY(section_id) REFERENCES vocal_sections (id) ON DELETE SET NULL;

ALTER TABLE polls ADD COLUMN section_id UUID;

ALTER TABLE polls ADD CONSTRAINT fk_polls_section_id FOREIGN KEY(section_id) REFERENCES vocal_sections (id) ON DELETE SET NULL;

ALTER TABLE private_videos ADD COLUMN section_id UUID;

ALTER TABLE private_videos ADD CONSTRAINT fk_private_videos_section_id FOREIGN KEY(section_id) REFERENCES vocal_sections (id) ON DELETE SET NULL;

ALTER TABLE quizzes ADD COLUMN section_id UUID;

ALTER TABLE quizzes DROP CONSTRAINT fk_quizzes_family_id;

ALTER TABLE quizzes ADD CONSTRAINT fk_quizzes_section_id FOREIGN KEY(section_id) REFERENCES vocal_sections (id) ON DELETE SET NULL;

ALTER TABLE rehearsal_items ADD COLUMN section_id UUID;

ALTER TABLE rehearsal_items DROP CONSTRAINT fk_rehearsal_items_family_id;

ALTER TABLE rehearsal_items ADD CONSTRAINT fk_rehearsal_items_section_id FOREIGN KEY(section_id) REFERENCES vocal_sections (id) ON DELETE SET NULL;

ALTER TABLE users ADD COLUMN section_id UUID;

CREATE INDEX ix_users_section_id ON users (section_id);

ALTER TABLE users ADD CONSTRAINT fk_users_section_id FOREIGN KEY(section_id) REFERENCES vocal_sections (id) ON DELETE SET NULL;

insert into vocal_sections (id, name, description, image_id, leader_id, position, created_at) select id, name, description, image_id, leader_id, position, created_at from choir_families where name ~* '^(sopran|alto|t[eé]nor|bass)';

update users set section_id = family_id where family_id in (select id from vocal_sections);

update events set section_id = family_id where family_id in (select id from vocal_sections);

update polls set section_id = family_id where family_id in (select id from vocal_sections);

update private_videos set section_id = family_id where family_id in (select id from vocal_sections);

update music_resources set section_id = family_id where family_id in (select id from vocal_sections);

update quizzes set section_id = family_id where family_id in (select id from vocal_sections);

update rehearsal_items set section_id = family_id where family_id in (select id from vocal_sections);

update users set family_id = null where section_id is not null;

update events set family_id = null where section_id is not null;

update polls set family_id = null where section_id is not null;

update private_videos set family_id = null where section_id is not null;

ALTER TABLE private_videos DROP CONSTRAINT ck_private_videos_audience;

update private_videos set audience = 'section' where audience = 'family' and section_id is not null;

ALTER TABLE private_videos ADD CONSTRAINT ck_private_videos_audience CHECK (audience in ('members','section','family','leaders','people'));

ALTER TABLE events DROP CONSTRAINT ck_events_status;

ALTER TABLE events ADD CONSTRAINT ck_events_status CHECK (status in ('draft','published','cancelled','archived','proposed','declined','private'));

ALTER TABLE music_resources DROP COLUMN family_id;

ALTER TABLE quizzes DROP COLUMN family_id;

ALTER TABLE rehearsal_items DROP COLUMN family_id;

delete from choir_families where id in (select id from vocal_sections);

insert into roles (code, name, description, is_full_access, is_leadership, position)
                  select 'vocal_leader', 'Vocal Section Leader', 'Leads one voice: attendance, practice and announcements of the voice.', false, true, position from roles where code = 'family_leader';

update roles set position = position + 1 where code in ('family_leader', 'member', 'alumni');

update roles set description = 'Leads one mixed family: its members, activities and announcements.' where code = 'family_leader' and description = 'Records attendance for their own family.';

insert into user_roles (user_id, role_code) select distinct leader_id, 'vocal_leader' from vocal_sections where leader_id is not null and exists (select 1 from roles where code = 'vocal_leader');

delete from user_roles where role_code = 'family_leader' and user_id in (select leader_id from vocal_sections where leader_id is not null) and user_id not in (select leader_id from choir_families where leader_id is not null);

update users set full_name = replace(full_name, ' Family Leader', ' Vocal Leader') where full_name in ('Soprano Family Leader', 'Alto Family Leader', 'Tenor Family Leader', 'Bass Family Leader');

insert into role_permissions (role_code, permission) select code, 'sections.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'social.manage' from roles where code = 'president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'sections.manage' from roles where code = 'maestro' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'social.manage' from roles where code = 'vice_president' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'families.manage' from roles where code = 'member_followup' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'social.manage' from roles where code = 'member_followup' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'members.manage' from roles where code = 'member_followup' on conflict do nothing;

insert into role_permissions (role_code, permission) select code, 'themes.manage' from roles where code = 'admin' on conflict do nothing;

delete from role_permissions where permission = 'families.manage' and role_code in ('maestro', 'vice_president');

insert into themes (code, name, description, category, light, dark, is_builtin, position) values ('navy-gold', 'Premium Navy & Gold', 'The official colours of Chorale Illuminatio.', 'classic', '{"primary": "#071C46", "secondary": "#1D3FBF", "accent": "#F5B51B", "background": "#F7F8FC", "surface": "#EEF2FB", "card": "#FFFFFF", "border": "#DFE4EF", "text": "#0B1B3F", "muted": "#52607F", "success": "#17713F", "warning": "#8A5A00", "danger": "#B3261E", "information": "#1D5FA8"}', '{"primary": "#071C46", "secondary": "#A9C0FF", "accent": "#F5B51B", "background": "#081226", "surface": "#152750", "card": "#0F1E3D", "border": "#26375F", "text": "#E8EDF9", "muted": "#A9B5D1", "success": "#7FDBA6", "warning": "#F3C766", "danger": "#FF9C93", "information": "#93C5FD"}', true, 0);

insert into themes (code, name, description, category, light, dark, is_builtin, position) values ('midnight-executive', 'Midnight Executive', 'Dark navy and slate with a quiet gold.', 'professional', '{"primary": "#0F172A", "secondary": "#334E8C", "accent": "#D9B45B", "background": "#F1F4F9", "surface": "#E4E9F2", "card": "#FFFFFF", "border": "#D3DAE6", "text": "#111A2E", "muted": "#4E5B73", "success": "#17713F", "warning": "#8A5A00", "danger": "#B3261E", "information": "#1D5FA8"}', '{"primary": "#0B1120", "secondary": "#9DB4E8", "accent": "#D9B45B", "background": "#060A14", "surface": "#1A2437", "card": "#101828", "border": "#2B3850", "text": "#E6EAF2", "muted": "#A3AEC2", "success": "#7FDBA6", "warning": "#F3C766", "danger": "#FF9C93", "information": "#93C5FD"}', true, 1);

insert into themes (code, name, description, category, light, dark, is_builtin, position) values ('corporate-blue', 'Corporate Blue', 'Clear blue, white and grey for office work.', 'professional', '{"primary": "#0B3A75", "secondary": "#1557B0", "accent": "#7CC4FF", "background": "#F5F7FA", "surface": "#E6EEF8", "card": "#FFFFFF", "border": "#D6DEE8", "text": "#14243A", "muted": "#4F5D70", "success": "#17713F", "warning": "#8A5A00", "danger": "#B3261E", "information": "#1D5FA8"}', '{"primary": "#0A2F60", "secondary": "#8CC0FF", "accent": "#7CC4FF", "background": "#0A1320", "surface": "#17293F", "card": "#101E30", "border": "#29405C", "text": "#E6EEF7", "muted": "#A5B5C8", "success": "#7FDBA6", "warning": "#F3C766", "danger": "#FF9C93", "information": "#93C5FD"}', true, 2);

insert into themes (code, name, description, category, light, dark, is_builtin, position) values ('elegant-ivory', 'Elegant Ivory', 'Warm ivory paper with champagne gold.', 'warm', '{"primary": "#3A2A16", "secondary": "#7A3E00", "accent": "#E3C078", "background": "#FBF5E8", "surface": "#F4E9D2", "card": "#FFFCF5", "border": "#E4D5B7", "text": "#33261A", "muted": "#6B5738", "success": "#2F6630", "warning": "#7D5200", "danger": "#9C2A18", "information": "#2B5C86"}', '{"primary": "#2B1F11", "secondary": "#EBC98B", "accent": "#E3C078", "background": "#17110A", "surface": "#33271A", "card": "#221A11", "border": "#4A3A27", "text": "#F5EBDA", "muted": "#C6B498", "success": "#7FDBA6", "warning": "#F3C766", "danger": "#FF9C93", "information": "#93C5FD"}', true, 3);

insert into themes (code, name, description, category, light, dark, is_builtin, position) values ('emerald-professional', 'Emerald Professional', 'Deep emerald and clean white.', 'nature', '{"primary": "#064E3B", "secondary": "#0B6B50", "accent": "#F2C94C", "background": "#F4F9F7", "surface": "#E1F1EA", "card": "#FFFFFF", "border": "#CFE2DA", "text": "#0E2A22", "muted": "#48635A", "success": "#17713F", "warning": "#8A5A00", "danger": "#B3261E", "information": "#1D5FA8"}', '{"primary": "#053D2F", "secondary": "#7FE0BC", "accent": "#F2C94C", "background": "#06140F", "surface": "#123328", "card": "#0B231B", "border": "#1F4A3B", "text": "#E3F3EC", "muted": "#9FBFB2", "success": "#7FDBA6", "warning": "#F3C766", "danger": "#FF9C93", "information": "#93C5FD"}', true, 4);

insert into themes (code, name, description, category, light, dark, is_builtin, position) values ('royal-purple', 'Royal Purple', 'Purple and violet for feast days.', 'classic', '{"primary": "#3B1A6E", "secondary": "#6A2FC4", "accent": "#E3B6FF", "background": "#F9F6FD", "surface": "#EEE6FA", "card": "#FFFFFF", "border": "#DFD3EF", "text": "#23123F", "muted": "#5F5277", "success": "#17713F", "warning": "#8A5A00", "danger": "#B3261E", "information": "#1D5FA8"}', '{"primary": "#2E1457", "secondary": "#CDB0FF", "accent": "#E3B6FF", "background": "#110A1D", "surface": "#2A1C44", "card": "#1C1230", "border": "#41305F", "text": "#EFE8FA", "muted": "#B9AACF", "success": "#7FDBA6", "warning": "#F3C766", "danger": "#FF9C93", "information": "#93C5FD"}', true, 5);

insert into themes (code, name, description, category, light, dark, is_builtin, position) values ('minimal-slate', 'Minimal Slate', 'Slate, silver and white. Nothing distracts.', 'minimal', '{"primary": "#334155", "secondary": "#3B5470", "accent": "#E2E8F0", "background": "#F8FAFC", "surface": "#EDF1F5", "card": "#FFFFFF", "border": "#DAE0E8", "text": "#1E293B", "muted": "#52606F", "success": "#17713F", "warning": "#8A5A00", "danger": "#B3261E", "information": "#1D5FA8"}', '{"primary": "#1E293B", "secondary": "#B6C6DA", "accent": "#E2E8F0", "background": "#0D131C", "surface": "#212C3B", "card": "#161F2C", "border": "#344255", "text": "#E8EDF3", "muted": "#A6B2C1", "success": "#7FDBA6", "warning": "#F3C766", "danger": "#FF9C93", "information": "#93C5FD"}', true, 6);

insert into themes (code, name, description, category, light, dark, is_builtin, position) values ('ocean-breeze', 'Ocean Breeze', 'Deep teal and fresh cyan.', 'nature', '{"primary": "#0B4650", "secondary": "#0B6777", "accent": "#67E3F0", "background": "#F2FAFB", "surface": "#DDF1F4", "card": "#FFFFFF", "border": "#C9E0E4", "text": "#0C2A30", "muted": "#456067", "success": "#17713F", "warning": "#8A5A00", "danger": "#B3261E", "information": "#1D5FA8"}', '{"primary": "#083840", "secondary": "#7ADCEA", "accent": "#67E3F0", "background": "#051316", "surface": "#10323A", "card": "#0A2329", "border": "#1F4A53", "text": "#E0F3F6", "muted": "#9CBDC4", "success": "#7FDBA6", "warning": "#F3C766", "danger": "#FF9C93", "information": "#93C5FD"}', true, 7);

insert into themes (code, name, description, category, light, dark, is_builtin, position) values ('rose-elegance', 'Rose Elegance', 'Burgundy with soft rose.', 'warm', '{"primary": "#5E1430", "secondary": "#A01F52", "accent": "#F9B4C6", "background": "#FDF6F8", "surface": "#F9E6EC", "card": "#FFFFFF", "border": "#EED3DB", "text": "#34101E", "muted": "#75535F", "success": "#17713F", "warning": "#8A5A00", "danger": "#B3261E", "information": "#1D5FA8"}', '{"primary": "#4A0F26", "secondary": "#FFADC4", "accent": "#F9B4C6", "background": "#1A0A10", "surface": "#3A1A27", "card": "#27111A", "border": "#57303F", "text": "#FAE8EE", "muted": "#CFA9B6", "success": "#7FDBA6", "warning": "#F3C766", "danger": "#FF9C93", "information": "#93C5FD"}', true, 8);

insert into themes (code, name, description, category, light, dark, is_builtin, position) values ('graphite-modern', 'Graphite Modern', 'Charcoal with a bright orange.', 'minimal', '{"primary": "#26292E", "secondary": "#A34400", "accent": "#FF9F45", "background": "#F6F6F7", "surface": "#EAEBED", "card": "#FFFFFF", "border": "#D9DBDF", "text": "#1D2024", "muted": "#575C64", "success": "#17713F", "warning": "#8A5A00", "danger": "#B3261E", "information": "#1D5FA8"}', '{"primary": "#1B1D21", "secondary": "#FFB677", "accent": "#FF9F45", "background": "#0F1012", "surface": "#2A2D32", "card": "#1A1C1F", "border": "#3B3F46", "text": "#ECEDEF", "muted": "#AEB3BB", "success": "#7FDBA6", "warning": "#F3C766", "danger": "#FF9C93", "information": "#93C5FD"}', true, 9);

update site_settings set value = value || case value->>'default_theme' when 'dark' then '{"default_theme":"navy-gold","default_mode":"dark"}'::jsonb when 'candle' then '{"default_theme":"elegant-ivory","default_mode":"light"}'::jsonb
                  when 'auto' then '{"default_theme":"navy-gold","default_mode":"system"}'::jsonb else '{"default_theme":"navy-gold","default_mode":"light"}'::jsonb end where group_key = 'identity' and value ? 'default_theme';

update pages set subtitle = replace(subtitle, 'Four voices, one harmony', 'Different voices, one home') where position('Four voices, one harmony' in subtitle) > 0;

update pages set body = replace(body, 'Four voices, one harmony', 'Different voices, one home') where position('Four voices, one harmony' in body) > 0;

update faqs set question = replace(question, 'Four voices, one harmony', 'Different voices, one home') where position('Four voices, one harmony' in question) > 0;

update faqs set answer = replace(answer, 'Four voices, one harmony', 'Different voices, one home') where position('Four voices, one harmony' in answer) > 0;

update site_settings set value = replace(value::text, 'Four voices, one harmony', 'Different voices, one home')::jsonb where group_key = 'home' and position('Four voices, one harmony' in value::text) > 0;

update pages set subtitle = replace(subtitle, 'as one choir of four families: Soprano, Alto, Tenor and Bass.', 'as one choir: four voices in music, and mixed families in daily life.') where position('as one choir of four families: Soprano, Alto, Tenor and Bass.' in subtitle) > 0;

update pages set body = replace(body, 'as one choir of four families: Soprano, Alto, Tenor and Bass.', 'as one choir: four voices in music, and mixed families in daily life.') where position('as one choir of four families: Soprano, Alto, Tenor and Bass.' in body) > 0;

update hero_slides set subtitle = replace(subtitle, 'as one choir of four families: Soprano, Alto, Tenor and Bass.', 'as one choir: four voices in music, and mixed families in daily life.') where position('as one choir of four families: Soprano, Alto, Tenor and Bass.' in subtitle) > 0;

update faqs set question = replace(question, 'as one choir of four families: Soprano, Alto, Tenor and Bass.', 'as one choir: four voices in music, and mixed families in daily life.') where position('as one choir of four families: Soprano, Alto, Tenor and Bass.' in question) > 0;

update faqs set answer = replace(answer, 'as one choir of four families: Soprano, Alto, Tenor and Bass.', 'as one choir: four voices in music, and mixed families in daily life.') where position('as one choir of four families: Soprano, Alto, Tenor and Bass.' in answer) > 0;

update site_settings set value = replace(value::text, 'as one choir of four families: Soprano, Alto, Tenor and Bass.', 'as one choir: four voices in music, and mixed families in daily life.')::jsonb where group_key = 'home' and position('as one choir of four families: Soprano, Alto, Tenor and Bass.' in value::text) > 0;

update pages set subtitle = replace(subtitle, 'Four families, one voice', 'Four voices, one harmony') where position('Four families, one voice' in subtitle) > 0;

update pages set body = replace(body, 'Four families, one voice', 'Four voices, one harmony') where position('Four families, one voice' in body) > 0;

update hero_slides set subtitle = replace(subtitle, 'Four families, one voice', 'Four voices, one harmony') where position('Four families, one voice' in subtitle) > 0;

update faqs set question = replace(question, 'Four families, one voice', 'Four voices, one harmony') where position('Four families, one voice' in question) > 0;

update faqs set answer = replace(answer, 'Four families, one voice', 'Four voices, one harmony') where position('Four families, one voice' in answer) > 0;

update site_settings set value = replace(value::text, 'Four families, one voice', 'Four voices, one harmony')::jsonb where group_key = 'home' and position('Four families, one voice' in value::text) > 0;

update pages set subtitle = replace(subtitle, 'We are organised in four vocal families: Soprano, Alto, Tenor and Bass. Each family has a leader who helps its members learn, attend and support one another.', 'In music we are four voices: Soprano, Alto, Tenor and Bass. Each voice has its own leader.

In daily life we are mixed families. A family brings together members of every voice, so that nobody stays alone and all support one another.') where position('We are organised in four vocal families: Soprano, Alto, Tenor and Bass. Each family has a leader who helps its members learn, attend and support one another.' in subtitle) > 0;

update pages set body = replace(body, 'We are organised in four vocal families: Soprano, Alto, Tenor and Bass. Each family has a leader who helps its members learn, attend and support one another.', 'In music we are four voices: Soprano, Alto, Tenor and Bass. Each voice has its own leader.

In daily life we are mixed families. A family brings together members of every voice, so that nobody stays alone and all support one another.') where position('We are organised in four vocal families: Soprano, Alto, Tenor and Bass. Each family has a leader who helps its members learn, attend and support one another.' in body) > 0;

update hero_slides set subtitle = replace(subtitle, 'We are organised in four vocal families: Soprano, Alto, Tenor and Bass. Each family has a leader who helps its members learn, attend and support one another.', 'In music we are four voices: Soprano, Alto, Tenor and Bass. Each voice has its own leader.

In daily life we are mixed families. A family brings together members of every voice, so that nobody stays alone and all support one another.') where position('We are organised in four vocal families: Soprano, Alto, Tenor and Bass. Each family has a leader who helps its members learn, attend and support one another.' in subtitle) > 0;

update faqs set question = replace(question, 'We are organised in four vocal families: Soprano, Alto, Tenor and Bass. Each family has a leader who helps its members learn, attend and support one another.', 'In music we are four voices: Soprano, Alto, Tenor and Bass. Each voice has its own leader.

In daily life we are mixed families. A family brings together members of every voice, so that nobody stays alone and all support one another.') where position('We are organised in four vocal families: Soprano, Alto, Tenor and Bass. Each family has a leader who helps its members learn, attend and support one another.' in question) > 0;

update faqs set answer = replace(answer, 'We are organised in four vocal families: Soprano, Alto, Tenor and Bass. Each family has a leader who helps its members learn, attend and support one another.', 'In music we are four voices: Soprano, Alto, Tenor and Bass. Each voice has its own leader.

In daily life we are mixed families. A family brings together members of every voice, so that nobody stays alone and all support one another.') where position('We are organised in four vocal families: Soprano, Alto, Tenor and Bass. Each family has a leader who helps its members learn, attend and support one another.' in answer) > 0;

update site_settings set value = replace(value::text, 'We are organised in four vocal families: Soprano, Alto, Tenor and Bass. Each family has a leader who helps its members learn, attend and support one another.', 'In music we are four voices: Soprano, Alto, Tenor and Bass. Each voice has its own leader.

In daily life we are mixed families. A family brings together members of every voice, so that nobody stays alone and all support one another.')::jsonb where group_key = 'home' and position('We are organised in four vocal families: Soprano, Alto, Tenor and Bass. Each family has a leader who helps its members learn, attend and support one another.' in value::text) > 0;

update pages set subtitle = replace(subtitle, 'After approval you receive a member number and your choir family.', 'After approval you receive a member number, your voice and your choir family.') where position('After approval you receive a member number and your choir family.' in subtitle) > 0;

update pages set body = replace(body, 'After approval you receive a member number and your choir family.', 'After approval you receive a member number, your voice and your choir family.') where position('After approval you receive a member number and your choir family.' in body) > 0;

update hero_slides set subtitle = replace(subtitle, 'After approval you receive a member number and your choir family.', 'After approval you receive a member number, your voice and your choir family.') where position('After approval you receive a member number and your choir family.' in subtitle) > 0;

update faqs set question = replace(question, 'After approval you receive a member number and your choir family.', 'After approval you receive a member number, your voice and your choir family.') where position('After approval you receive a member number and your choir family.' in question) > 0;

update faqs set answer = replace(answer, 'After approval you receive a member number and your choir family.', 'After approval you receive a member number, your voice and your choir family.') where position('After approval you receive a member number and your choir family.' in answer) > 0;

update site_settings set value = replace(value::text, 'After approval you receive a member number and your choir family.', 'After approval you receive a member number, your voice and your choir family.')::jsonb where group_key = 'home' and position('After approval you receive a member number and your choir family.' in value::text) > 0;

update pages set subtitle = replace(subtitle, 'work in their own family and', 'work in their own voice and') where position('work in their own family and' in subtitle) > 0;

update pages set body = replace(body, 'work in their own family and', 'work in their own voice and') where position('work in their own family and' in body) > 0;

update hero_slides set subtitle = replace(subtitle, 'work in their own family and', 'work in their own voice and') where position('work in their own family and' in subtitle) > 0;

update faqs set question = replace(question, 'work in their own family and', 'work in their own voice and') where position('work in their own family and' in question) > 0;

update faqs set answer = replace(answer, 'work in their own family and', 'work in their own voice and') where position('work in their own family and' in answer) > 0;

update site_settings set value = replace(value::text, 'work in their own family and', 'work in their own voice and')::jsonb where group_key = 'home' and position('work in their own family and' in value::text) > 0;

update pages set subtitle = replace(subtitle, 'Which voice family will I sing in?', 'Which voice will I sing?') where position('Which voice family will I sing in?' in subtitle) > 0;

update pages set body = replace(body, 'Which voice family will I sing in?', 'Which voice will I sing?') where position('Which voice family will I sing in?' in body) > 0;

update hero_slides set subtitle = replace(subtitle, 'Which voice family will I sing in?', 'Which voice will I sing?') where position('Which voice family will I sing in?' in subtitle) > 0;

update faqs set question = replace(question, 'Which voice family will I sing in?', 'Which voice will I sing?') where position('Which voice family will I sing in?' in question) > 0;

update faqs set answer = replace(answer, 'Which voice family will I sing in?', 'Which voice will I sing?') where position('Which voice family will I sing in?' in answer) > 0;

update site_settings set value = replace(value::text, 'Which voice family will I sing in?', 'Which voice will I sing?')::jsonb where group_key = 'home' and position('Which voice family will I sing in?' in value::text) > 0;

update pages set subtitle = replace(subtitle, 'Choir leaders place each member in the Soprano, Alto, Tenor or Bass family.', 'The Director of Music places each member in Soprano, Alto, Tenor or Bass. The choir also has mixed families, where members of every voice support one another.') where position('Choir leaders place each member in the Soprano, Alto, Tenor or Bass family.' in subtitle) > 0;

update pages set body = replace(body, 'Choir leaders place each member in the Soprano, Alto, Tenor or Bass family.', 'The Director of Music places each member in Soprano, Alto, Tenor or Bass. The choir also has mixed families, where members of every voice support one another.') where position('Choir leaders place each member in the Soprano, Alto, Tenor or Bass family.' in body) > 0;

update hero_slides set subtitle = replace(subtitle, 'Choir leaders place each member in the Soprano, Alto, Tenor or Bass family.', 'The Director of Music places each member in Soprano, Alto, Tenor or Bass. The choir also has mixed families, where members of every voice support one another.') where position('Choir leaders place each member in the Soprano, Alto, Tenor or Bass family.' in subtitle) > 0;

update faqs set question = replace(question, 'Choir leaders place each member in the Soprano, Alto, Tenor or Bass family.', 'The Director of Music places each member in Soprano, Alto, Tenor or Bass. The choir also has mixed families, where members of every voice support one another.') where position('Choir leaders place each member in the Soprano, Alto, Tenor or Bass family.' in question) > 0;

update faqs set answer = replace(answer, 'Choir leaders place each member in the Soprano, Alto, Tenor or Bass family.', 'The Director of Music places each member in Soprano, Alto, Tenor or Bass. The choir also has mixed families, where members of every voice support one another.') where position('Choir leaders place each member in the Soprano, Alto, Tenor or Bass family.' in answer) > 0;

update site_settings set value = replace(value::text, 'Choir leaders place each member in the Soprano, Alto, Tenor or Bass family.', 'The Director of Music places each member in Soprano, Alto, Tenor or Bass. The choir also has mixed families, where members of every voice support one another.')::jsonb where group_key = 'home' and position('Choir leaders place each member in the Soprano, Alto, Tenor or Bass family.' in value::text) > 0;

insert into pages (slug, title, subtitle, body) select 'our-choir/voices', 'Vocal Sections', 'Four voices, one harmony', '' where exists (select 1 from pages) on conflict do nothing;

UPDATE alembic_version SET version_num='0010' WHERE alembic_version.version_num = '0009';

-- Running upgrade 0010 -> 0011

update roles set is_full_access = true, position = 0, description = case when description = 'Developer of CIMS: website, design, texts, AI keys, settings and technical health.' then 'Owner and developer of CIMS. Can open and change everything.' else description end where code = 'admin';

insert into user_roles (user_id, role_code) select user_id, 'admin' from user_roles where role_code = 'super_admin' on conflict do nothing;

update form_defs set steps = replace(steps::text, '"super_admin"', '"admin"')::jsonb where steps::text like '%"super_admin"%';

update form_entries set steps = replace(steps::text, '"super_admin"', '"admin"')::jsonb where steps::text like '%"super_admin"%';

delete from user_roles where role_code = 'super_admin';

delete from role_permissions where role_code = 'super_admin';

delete from roles where code = 'super_admin';

update users set full_name = 'Admin 2' where full_name = 'Super Admin';

UPDATE alembic_version SET version_num='0011' WHERE alembic_version.version_num = '0010';

-- Running upgrade 0011 -> 0012

CREATE TABLE attachments (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    kind VARCHAR(10) NOT NULL, 
    target_id UUID NOT NULL, 
    file_backend VARCHAR(20) NOT NULL, 
    file_key VARCHAR(300) NOT NULL, 
    file_name VARCHAR(200) NOT NULL, 
    file_mime VARCHAR(100) NOT NULL, 
    file_size INTEGER NOT NULL, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_attachments PRIMARY KEY (id), 
    CONSTRAINT ck_attachments_kind CHECK (kind in ('event','meeting','task')), 
    CONSTRAINT fk_attachments_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_attachments_target_id ON attachments (target_id);

CREATE TABLE birthday_wishes (
    user_id UUID NOT NULL, 
    from_id UUID NOT NULL, 
    year INTEGER NOT NULL, 
    wish INTEGER NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_birthday_wishes PRIMARY KEY (user_id, from_id, year), 
    CONSTRAINT fk_birthday_wishes_from_id FOREIGN KEY(from_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT fk_birthday_wishes_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE change_requests (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    field VARCHAR(20) NOT NULL, 
    "old" VARCHAR(120) DEFAULT '' NOT NULL, 
    "new" VARCHAR(120) NOT NULL, 
    status VARCHAR(10) DEFAULT 'waiting' NOT NULL, 
    note VARCHAR(300) DEFAULT '' NOT NULL, 
    decided_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_change_requests PRIMARY KEY (id), 
    CONSTRAINT ck_change_requests_field CHECK (field in ('full_name')), 
    CONSTRAINT ck_change_requests_status CHECK (status in ('waiting','accepted','declined')), 
    CONSTRAINT fk_change_requests_decided_by FOREIGN KEY(decided_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_change_requests_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_change_requests_user_id ON change_requests (user_id);

ALTER TABLE member_profiles ADD COLUMN wedding_on DATE;

ALTER TABLE member_profiles ADD COLUMN wedding_greeting VARCHAR(10) DEFAULT 'no' NOT NULL;

ALTER TABLE users ADD COLUMN public_leader VARCHAR(4) DEFAULT 'auto' NOT NULL;

ALTER TABLE users ADD COLUMN public_text VARCHAR(400) DEFAULT '' NOT NULL;

ALTER TABLE users ADD COLUMN public_photo BOOLEAN DEFAULT true NOT NULL;

ALTER TABLE users ADD COLUMN card_code VARCHAR(32);

ALTER TABLE users ADD CONSTRAINT uq_users_card_code UNIQUE (card_code);

ALTER TABLE users ADD CONSTRAINT ck_users_public_leader CHECK (public_leader in ('auto','yes','no'));

ALTER TABLE member_profiles ADD CONSTRAINT ck_profile_wedding_greeting CHECK (wedding_greeting in ('no','me','choir'));

update roles set position = position + 1 where code in ('vocal_leader', 'family_leader', 'member', 'alumni');

UPDATE alembic_version SET version_num='0012' WHERE alembic_version.version_num = '0011';

-- Running upgrade 0012 -> 0013

CREATE TABLE server_secrets (
    key VARCHAR(40) NOT NULL, 
    value_enc TEXT NOT NULL, 
    CONSTRAINT pk_server_secrets PRIMARY KEY (key)
);

CREATE TABLE email_texts (
    key VARCHAR(40) NOT NULL, 
    lang VARCHAR(2) NOT NULL, 
    text VARCHAR(2000) NOT NULL, 
    updated_by UUID, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_email_texts PRIMARY KEY (key, lang), 
    CONSTRAINT fk_email_texts_updated_by FOREIGN KEY(updated_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE TABLE push_subscriptions (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    endpoint VARCHAR(1000) NOT NULL, 
    p256dh VARCHAR(120) NOT NULL, 
    auth VARCHAR(40) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_push_subscriptions PRIMARY KEY (id), 
    CONSTRAINT fk_push_subscriptions_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_push_subscriptions_endpoint UNIQUE (endpoint)
);

CREATE INDEX ix_push_subscriptions_user_id ON push_subscriptions (user_id);

CREATE TABLE saved_reports (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    name VARCHAR(120) NOT NULL, 
    source VARCHAR(20) NOT NULL, 
    setup JSONB NOT NULL, 
    is_shared BOOLEAN DEFAULT false NOT NULL, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_saved_reports PRIMARY KEY (id), 
    CONSTRAINT fk_saved_reports_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE CASCADE
);

UPDATE alembic_version SET version_num='0013' WHERE alembic_version.version_num = '0012';

-- Running upgrade 0013 -> 0014

CREATE TABLE livestreams (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    description VARCHAR(1000) DEFAULT '' NOT NULL, 
    youtube_id VARCHAR(20) DEFAULT '' NOT NULL, 
    starts_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    ends_at TIMESTAMP WITH TIME ZONE, 
    audience VARCHAR(10) DEFAULT 'public' NOT NULL, 
    image_id UUID, 
    is_published BOOLEAN DEFAULT false NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_livestreams PRIMARY KEY (id), 
    CONSTRAINT ck_livestreams_audience CHECK (audience in ('public','members')), 
    CONSTRAINT ck_livestreams_times CHECK (ends_at is null or ends_at > starts_at), 
    CONSTRAINT fk_livestreams_image_id FOREIGN KEY(image_id) REFERENCES media_assets (id) ON DELETE SET NULL
);

CREATE INDEX ix_livestreams_starts_at ON livestreams (starts_at);

CREATE TABLE automation_rules (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    name VARCHAR(100) NOT NULL, 
    trigger VARCHAR(20) NOT NULL, 
    params JSONB DEFAULT '{}' NOT NULL, 
    target VARCHAR(60) NOT NULL, 
    title VARCHAR(120) NOT NULL, 
    message VARCHAR(600) DEFAULT '' NOT NULL, 
    is_enabled BOOLEAN DEFAULT true NOT NULL, 
    last_run_at TIMESTAMP WITH TIME ZONE, 
    last_count INTEGER DEFAULT '0' NOT NULL, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_automation_rules PRIMARY KEY (id), 
    CONSTRAINT fk_automation_rules_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE TABLE dashboard_layouts (
    user_id UUID NOT NULL, 
    layout JSONB NOT NULL, 
    CONSTRAINT pk_dashboard_layouts PRIMARY KEY (user_id), 
    CONSTRAINT fk_dashboard_layouts_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE finance_statements (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    method VARCHAR(20) NOT NULL, 
    ends_on DATE NOT NULL, 
    opening NUMERIC(14, 2) NOT NULL, 
    closing NUMERIC(14, 2) NOT NULL, 
    note VARCHAR(500) DEFAULT '' NOT NULL, 
    is_closed BOOLEAN DEFAULT false NOT NULL, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_finance_statements PRIMARY KEY (id), 
    CONSTRAINT ck_finance_statements_method CHECK (method in ('cash','mobile_money','bank','cheque','other')), 
    CONSTRAINT fk_finance_statements_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT uq_finance_statements_period UNIQUE (method, ends_on)
);

CREATE TABLE page_proposals (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    page_id UUID NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    subtitle VARCHAR(300) DEFAULT '' NOT NULL, 
    body TEXT DEFAULT '' NOT NULL, 
    status VARCHAR(10) DEFAULT 'waiting' NOT NULL, 
    note VARCHAR(500) DEFAULT '' NOT NULL, 
    created_by UUID, 
    decided_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_page_proposals PRIMARY KEY (id), 
    CONSTRAINT ck_page_proposals_status CHECK (status in ('waiting','published','returned')), 
    CONSTRAINT fk_page_proposals_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_page_proposals_decided_by FOREIGN KEY(decided_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_page_proposals_page_id FOREIGN KEY(page_id) REFERENCES pages (id) ON DELETE CASCADE
);

CREATE INDEX ix_page_proposals_page_id ON page_proposals (page_id);

CREATE INDEX ix_page_proposals_status ON page_proposals (status);

CREATE TABLE finance_matches (
    entry_id UUID NOT NULL, 
    statement_id UUID NOT NULL, 
    CONSTRAINT pk_finance_matches PRIMARY KEY (entry_id), 
    CONSTRAINT fk_finance_matches_entry_id FOREIGN KEY(entry_id) REFERENCES finance_entries (id) ON DELETE CASCADE, 
    CONSTRAINT fk_finance_matches_statement_id FOREIGN KEY(statement_id) REFERENCES finance_statements (id) ON DELETE CASCADE
);

CREATE INDEX ix_finance_matches_statement_id ON finance_matches (statement_id);

CREATE TABLE document_texts (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    document_id UUID NOT NULL, 
    version_id UUID NOT NULL, 
    number INTEGER NOT NULL, 
    body TEXT NOT NULL, 
    CONSTRAINT pk_document_texts PRIMARY KEY (id), 
    CONSTRAINT fk_document_texts_document_id FOREIGN KEY(document_id) REFERENCES documents (id) ON DELETE CASCADE, 
    CONSTRAINT fk_document_texts_version_id FOREIGN KEY(version_id) REFERENCES document_versions (id) ON DELETE CASCADE, 
    CONSTRAINT uq_document_texts_number UNIQUE (version_id, number)
);

CREATE INDEX ix_document_texts_document_id ON document_texts (document_id);

CREATE INDEX ix_document_texts_search ON document_texts USING gin (to_tsvector('simple', body));

ALTER TABLE hero_slides ADD COLUMN image_ids JSONB DEFAULT '[]' NOT NULL;

ALTER TABLE member_profiles ADD COLUMN free_times JSONB DEFAULT '[]' NOT NULL;

ALTER TABLE users DROP CONSTRAINT ck_users_membership_status;

ALTER TABLE users ADD CONSTRAINT ck_users_membership_status CHECK (membership_status in ('pending','under_review','info_requested','approved','rejected','archived'));

insert into role_permissions (role_code, permission) select code, 'pages.propose' from roles where code in ('president', 'vice_president', 'secretary') on conflict do nothing;

UPDATE alembic_version SET version_num='0014' WHERE alembic_version.version_num = '0013';

-- Running upgrade 0014 -> 0015

CREATE TABLE private_files (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    kind VARCHAR(10) NOT NULL, 
    file_backend VARCHAR(20) NOT NULL, 
    file_key VARCHAR(300) NOT NULL, 
    file_name VARCHAR(200) NOT NULL, 
    file_mime VARCHAR(100) NOT NULL, 
    file_size INTEGER NOT NULL, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_private_files PRIMARY KEY (id), 
    CONSTRAINT ck_private_files_kind CHECK (kind in ('form','receipt')), 
    CONSTRAINT fk_private_files_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_private_files_created_by ON private_files (created_by);

CREATE TABLE event_ratings (
    event_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    stars INTEGER NOT NULL, 
    comment VARCHAR(600) DEFAULT '' NOT NULL, 
    CONSTRAINT pk_event_ratings PRIMARY KEY (event_id, user_id), 
    CONSTRAINT ck_event_ratings_stars CHECK (stars between 1 and 5), 
    CONSTRAINT fk_event_ratings_event_id FOREIGN KEY(event_id) REFERENCES events (id) ON DELETE CASCADE, 
    CONSTRAINT fk_event_ratings_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

ALTER TABLE ai_providers ADD COLUMN price NUMERIC(10, 4) DEFAULT '0' NOT NULL;

ALTER TABLE documents ADD COLUMN summary TEXT DEFAULT '' NOT NULL;

ALTER TABLE documents ADD COLUMN summary_status VARCHAR(10) DEFAULT '' NOT NULL;

ALTER TABLE finance_entries ADD COLUMN receipt_file_id UUID;

ALTER TABLE finance_entries ADD CONSTRAINT fk_finance_entries_receipt_file_id FOREIGN KEY(receipt_file_id) REFERENCES private_files (id) ON DELETE SET NULL;

ALTER TABLE songs ADD COLUMN skills VARCHAR(1000) DEFAULT '' NOT NULL;

ALTER TABLE songs ADD COLUMN guidance TEXT DEFAULT '' NOT NULL;

ALTER TABLE tasks ADD COLUMN category VARCHAR(20) DEFAULT '' NOT NULL;

UPDATE alembic_version SET version_num='0015' WHERE alembic_version.version_num = '0014';

-- Running upgrade 0015 -> 0016

CREATE TABLE leadership_offices (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    name VARCHAR(80) NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    responsibilities TEXT DEFAULT '' NOT NULL, 
    requirements TEXT DEFAULT '' NOT NULL, 
    rules TEXT DEFAULT '' NOT NULL, 
    seats INTEGER DEFAULT '1' NOT NULL, 
    term_months INTEGER DEFAULT '24' NOT NULL, 
    min_months INTEGER DEFAULT '0' NOT NULL, 
    position INTEGER DEFAULT '0' NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_leadership_offices PRIMARY KEY (id), 
    CONSTRAINT uq_leadership_offices_name UNIQUE (name)
);

CREATE TABLE elections (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    rules TEXT NOT NULL, 
    status VARCHAR(12) DEFAULT 'draft' NOT NULL, 
    method VARCHAR(10) DEFAULT 'single' NOT NULL, 
    min_months INTEGER DEFAULT '0' NOT NULL, 
    min_attendance INTEGER DEFAULT '0' NOT NULL, 
    quorum INTEGER DEFAULT '50' NOT NULL, 
    majority BOOLEAN DEFAULT false NOT NULL, 
    self_nomination BOOLEAN DEFAULT true NOT NULL, 
    others_nominate BOOLEAN DEFAULT true NOT NULL, 
    documents_needed BOOLEAN DEFAULT false NOT NULL, 
    check_posts BOOLEAN DEFAULT true NOT NULL, 
    nominate_from TIMESTAMP WITH TIME ZONE, 
    nominate_until TIMESTAMP WITH TIME ZONE, 
    opens_at TIMESTAMP WITH TIME ZONE, 
    ends_at TIMESTAMP WITH TIME ZONE, 
    excluded JSONB DEFAULT '[]' NOT NULL, 
    submitted_by UUID, 
    approved_by UUID, 
    rules_approved_on DATE, 
    rules_reference VARCHAR(300) DEFAULT '' NOT NULL, 
    seal VARCHAR(64) DEFAULT '' NOT NULL, 
    result JSONB, 
    published_at TIMESTAMP WITH TIME ZONE, 
    parent_id UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_elections PRIMARY KEY (id), 
    CONSTRAINT ck_elections_method CHECK (method in ('single','seats')), 
    CONSTRAINT ck_elections_status CHECK (status in ('draft','pending','scheduled','open','closed','verifying','published','cancelled')), 
    CONSTRAINT ck_elections_percent CHECK (quorum between 0 and 100 and min_attendance between 0 and 100), 
    CONSTRAINT fk_elections_approved_by FOREIGN KEY(approved_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_elections_parent_id FOREIGN KEY(parent_id) REFERENCES elections (id) ON DELETE SET NULL, 
    CONSTRAINT fk_elections_submitted_by FOREIGN KEY(submitted_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_elections_status ON elections (status);

CREATE TABLE election_ballots (
    ref VARCHAR(14) NOT NULL, 
    election_id UUID NOT NULL, 
    sealed TEXT NOT NULL, 
    CONSTRAINT pk_election_ballots PRIMARY KEY (ref), 
    CONSTRAINT fk_election_ballots_election_id FOREIGN KEY(election_id) REFERENCES elections (id) ON DELETE CASCADE
);

CREATE INDEX ix_election_ballots_election_id ON election_ballots (election_id);

CREATE TABLE election_committee (
    election_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    decision VARCHAR(10) DEFAULT '' NOT NULL, 
    note VARCHAR(1000) DEFAULT '' NOT NULL, 
    decided_at TIMESTAMP WITH TIME ZONE, 
    CONSTRAINT pk_election_committee PRIMARY KEY (election_id, user_id), 
    CONSTRAINT fk_election_committee_election_id FOREIGN KEY(election_id) REFERENCES elections (id) ON DELETE CASCADE, 
    CONSTRAINT fk_election_committee_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE election_log (
    election_id UUID NOT NULL, 
    number INTEGER NOT NULL, 
    action VARCHAR(40) NOT NULL, 
    detail TEXT DEFAULT '' NOT NULL, 
    by_name VARCHAR(160) NOT NULL, 
    at TIMESTAMP WITH TIME ZONE NOT NULL, 
    signature VARCHAR(64) NOT NULL, 
    CONSTRAINT pk_election_log PRIMARY KEY (election_id, number), 
    CONSTRAINT fk_election_log_election_id FOREIGN KEY(election_id) REFERENCES elections (id) ON DELETE CASCADE
);

CREATE TABLE election_positions (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    election_id UUID NOT NULL, 
    office_id UUID, 
    position INTEGER DEFAULT '0' NOT NULL, 
    title VARCHAR(80) NOT NULL, 
    description TEXT DEFAULT '' NOT NULL, 
    responsibilities TEXT DEFAULT '' NOT NULL, 
    requirements TEXT DEFAULT '' NOT NULL, 
    rules TEXT DEFAULT '' NOT NULL, 
    seats INTEGER DEFAULT '1' NOT NULL, 
    term_months INTEGER DEFAULT '24' NOT NULL, 
    min_months INTEGER DEFAULT '0' NOT NULL, 
    CONSTRAINT pk_election_positions PRIMARY KEY (id), 
    CONSTRAINT fk_election_positions_election_id FOREIGN KEY(election_id) REFERENCES elections (id) ON DELETE CASCADE, 
    CONSTRAINT fk_election_positions_office_id FOREIGN KEY(office_id) REFERENCES leadership_offices (id) ON DELETE SET NULL
);

CREATE INDEX ix_election_positions_election_id ON election_positions (election_id);

CREATE TABLE election_voters (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    election_id UUID NOT NULL, 
    user_id UUID, 
    voted BOOLEAN DEFAULT false NOT NULL, 
    CONSTRAINT pk_election_voters PRIMARY KEY (id), 
    CONSTRAINT fk_election_voters_election_id FOREIGN KEY(election_id) REFERENCES elections (id) ON DELETE CASCADE, 
    CONSTRAINT fk_election_voters_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT uq_election_voters_person UNIQUE (election_id, user_id)
);

CREATE TABLE election_candidates (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    position_id UUID NOT NULL, 
    user_id UUID, 
    nominated_by UUID, 
    name VARCHAR(160) NOT NULL, 
    profile JSONB DEFAULT '{}' NOT NULL, 
    photo_id UUID, 
    document_ids JSONB DEFAULT '[]' NOT NULL, 
    status VARCHAR(10) DEFAULT 'asked' NOT NULL, 
    reason VARCHAR(1000) DEFAULT '' NOT NULL, 
    CONSTRAINT pk_election_candidates PRIMARY KEY (id), 
    CONSTRAINT ck_election_candidates_status CHECK (status in ('asked','submitted','reviewing','info','approved','rejected','withdrawn')), 
    CONSTRAINT fk_election_candidates_nominated_by FOREIGN KEY(nominated_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_election_candidates_photo_id FOREIGN KEY(photo_id) REFERENCES private_files (id) ON DELETE SET NULL, 
    CONSTRAINT fk_election_candidates_position_id FOREIGN KEY(position_id) REFERENCES election_positions (id) ON DELETE CASCADE, 
    CONSTRAINT fk_election_candidates_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT uq_election_candidates_person UNIQUE (position_id, user_id)
);

CREATE INDEX ix_election_candidates_position_id ON election_candidates (position_id);

CREATE TABLE election_posts (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    candidate_id UUID NOT NULL, 
    body TEXT NOT NULL, 
    status VARCHAR(10) DEFAULT 'waiting' NOT NULL, 
    reason VARCHAR(500) DEFAULT '' NOT NULL, 
    reports INTEGER DEFAULT '0' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_election_posts PRIMARY KEY (id), 
    CONSTRAINT ck_election_posts_status CHECK (status in ('waiting','published','removed')), 
    CONSTRAINT fk_election_posts_candidate_id FOREIGN KEY(candidate_id) REFERENCES election_candidates (id) ON DELETE CASCADE
);

CREATE INDEX ix_election_posts_candidate_id ON election_posts (candidate_id);

ALTER TABLE leaders ADD COLUMN user_id UUID;

ALTER TABLE leaders ADD COLUMN office_id UUID;

ALTER TABLE leaders ADD COLUMN election_id UUID;

ALTER TABLE leaders ADD CONSTRAINT fk_leaders_election_id FOREIGN KEY(election_id) REFERENCES elections (id) ON DELETE SET NULL;

ALTER TABLE leaders ADD CONSTRAINT fk_leaders_office_id FOREIGN KEY(office_id) REFERENCES leadership_offices (id) ON DELETE SET NULL;

ALTER TABLE leaders ADD CONSTRAINT fk_leaders_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL;

ALTER TABLE private_files DROP CONSTRAINT ck_private_files_kind;

ALTER TABLE private_files ADD CONSTRAINT ck_private_files_kind CHECK (kind in ('form','receipt','election'));

insert into role_permissions (role_code, permission) select code, 'elections.manage' from roles where code in ('president', 'vice_president', 'secretary') on conflict do nothing;

insert into leadership_offices (name, responsibilities, min_months, position) values ('Chairperson', 'Leads the choir and speaks for it.', 12, 0);

insert into leadership_offices (name, responsibilities, min_months, position) values ('Vice Chairperson', 'Helps the Chairperson and stands in when the Chairperson is absent.', 12, 1);

insert into leadership_offices (name, responsibilities, min_months, position) values ('Secretary', 'Keeps the records and writes the minutes.', 6, 2);

insert into leadership_offices (name, responsibilities, min_months, position) values ('Vice Secretary', 'Helps the Secretary.', 6, 3);

insert into leadership_offices (name, responsibilities, min_months, position) values ('Treasurer', 'Keeps the money and reports about it.', 12, 4);

insert into leadership_offices (name, responsibilities, min_months, position) values ('Vice Treasurer', 'Helps the Treasurer.', 6, 5);

insert into leadership_offices (name, responsibilities, min_months, position) values ('Music Director', 'Leads the singing and the rehearsals.', 12, 6);

insert into leadership_offices (name, responsibilities, min_months, position) values ('Assistant Music Director', 'Helps the Music Director.', 6, 7);

insert into leadership_offices (name, responsibilities, min_months, position) values ('Head of Discipline', 'Takes care of attendance and good order.', 6, 8);

insert into leadership_offices (name, responsibilities, min_months, position) values ('Head of Public Relations', 'Speaks with partners, guests and the media.', 6, 9);

UPDATE alembic_version SET version_num='0016' WHERE alembic_version.version_num = '0015';

-- Running upgrade 0016 -> 0017

CREATE TABLE backup_jobs (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    trigger VARCHAR(10) NOT NULL, 
    status VARCHAR(10) NOT NULL, 
    records INTEGER DEFAULT '0' NOT NULL, 
    size INTEGER DEFAULT '0' NOT NULL, 
    sha256 VARCHAR(64) DEFAULT '' NOT NULL, 
    file_key VARCHAR(200) DEFAULT '' NOT NULL, 
    error VARCHAR(200) DEFAULT '' NOT NULL, 
    tested_at TIMESTAMP WITH TIME ZONE, 
    test_ok BOOLEAN, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_backup_jobs PRIMARY KEY (id)
);

CREATE TABLE absences (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    from_on DATE NOT NULL, 
    until_on DATE NOT NULL, 
    reason VARCHAR(500) NOT NULL, 
    status VARCHAR(10) DEFAULT 'waiting' NOT NULL, 
    note VARCHAR(300) DEFAULT '' NOT NULL, 
    decided_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_absences PRIMARY KEY (id), 
    CONSTRAINT ck_absences_status CHECK (status in ('waiting','accepted','declined','withdrawn')), 
    CONSTRAINT ck_absences_days CHECK (until_on >= from_on), 
    CONSTRAINT fk_absences_decided_by FOREIGN KEY(decided_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_absences_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_absences_status ON absences (status);

CREATE INDEX ix_absences_user_id ON absences (user_id);

CREATE TABLE designs (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    data JSONB NOT NULL, 
    status VARCHAR(10) DEFAULT 'draft' NOT NULL, 
    note VARCHAR(500) DEFAULT '' NOT NULL, 
    created_by UUID, 
    decided_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_designs PRIMARY KEY (id), 
    CONSTRAINT ck_designs_status CHECK (status in ('draft','waiting','approved','returned')), 
    CONSTRAINT fk_designs_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_designs_decided_by FOREIGN KEY(decided_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_designs_status ON designs (status);

CREATE TABLE nominations (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    kind VARCHAR(20) NOT NULL, 
    reason VARCHAR(1000) NOT NULL, 
    status VARCHAR(10) DEFAULT 'waiting' NOT NULL, 
    note VARCHAR(500) DEFAULT '' NOT NULL, 
    created_by UUID, 
    decided_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_nominations PRIMARY KEY (id), 
    CONSTRAINT ck_nominations_status CHECK (status in ('waiting','accepted','declined')), 
    CONSTRAINT fk_nominations_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_nominations_decided_by FOREIGN KEY(decided_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_nominations_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_nominations_status ON nominations (status);

CREATE TABLE outreach_projects (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    kind VARCHAR(20) DEFAULT 'other' NOT NULL, 
    goal TEXT NOT NULL, 
    place VARCHAR(200) DEFAULT '' NOT NULL, 
    starts_on DATE, 
    ends_on DATE, 
    budget BIGINT DEFAULT '0' NOT NULL, 
    status VARCHAR(10) DEFAULT 'proposed' NOT NULL, 
    note VARCHAR(500) DEFAULT '' NOT NULL, 
    coordinator_id UUID, 
    created_by UUID, 
    decided_by UUID, 
    helped INTEGER DEFAULT '0' NOT NULL, 
    outcome TEXT DEFAULT '' NOT NULL, 
    image_id UUID, 
    is_public BOOLEAN DEFAULT false NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_outreach_projects PRIMARY KEY (id), 
    CONSTRAINT ck_outreach_projects_status CHECK (status in ('proposed','declined','running','done','cancelled')), 
    CONSTRAINT fk_outreach_projects_coordinator_id FOREIGN KEY(coordinator_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_outreach_projects_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_outreach_projects_decided_by FOREIGN KEY(decided_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_outreach_projects_image_id FOREIGN KEY(image_id) REFERENCES media_assets (id) ON DELETE SET NULL
);

CREATE INDEX ix_outreach_projects_status ON outreach_projects (status);

CREATE TABLE security_events (
    id BIGSERIAL NOT NULL, 
    user_id UUID, 
    kind VARCHAR(20) NOT NULL, 
    device VARCHAR(255) DEFAULT '' NOT NULL, 
    ip VARCHAR(60) DEFAULT '' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_security_events PRIMARY KEY (id), 
    CONSTRAINT fk_security_events_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_security_events_created_at ON security_events (created_at);

CREATE INDEX ix_security_events_kind ON security_events (kind);

CREATE INDEX ix_security_events_user_id ON security_events (user_id);

CREATE TABLE text_translations (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    kind VARCHAR(20) DEFAULT 'announcement' NOT NULL, 
    source_lang VARCHAR(2) DEFAULT 'en' NOT NULL, 
    source TEXT NOT NULL, 
    targets JSONB DEFAULT '{}' NOT NULL, 
    status VARCHAR(10) DEFAULT 'draft' NOT NULL, 
    created_by UUID, 
    approved_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_text_translations PRIMARY KEY (id), 
    CONSTRAINT ck_text_translations_status CHECK (status in ('draft','waiting','approved')), 
    CONSTRAINT fk_text_translations_approved_by FOREIGN KEY(approved_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_text_translations_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_text_translations_status ON text_translations (status);

CREATE TABLE track_marks (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    song_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    seconds FLOAT NOT NULL, 
    label VARCHAR(120) NOT NULL, 
    CONSTRAINT pk_track_marks PRIMARY KEY (id), 
    CONSTRAINT fk_track_marks_song_id FOREIGN KEY(song_id) REFERENCES songs (id) ON DELETE CASCADE, 
    CONSTRAINT fk_track_marks_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_track_marks_user_id ON track_marks (user_id);

CREATE TABLE vocal_exercises (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    about VARCHAR(1000) DEFAULT '' NOT NULL, 
    notes JSONB NOT NULL, 
    bpm INTEGER DEFAULT '72' NOT NULL, 
    level VARCHAR(10) DEFAULT 'easy' NOT NULL, 
    section_id UUID, 
    is_assigned BOOLEAN DEFAULT false NOT NULL, 
    due_on DATE, 
    is_published BOOLEAN DEFAULT true NOT NULL, 
    created_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_vocal_exercises PRIMARY KEY (id), 
    CONSTRAINT fk_vocal_exercises_created_by FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_vocal_exercises_section_id FOREIGN KEY(section_id) REFERENCES vocal_sections (id) ON DELETE SET NULL
);

CREATE TABLE voice_recordings (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    note VARCHAR(1000) DEFAULT '' NOT NULL, 
    song_id UUID, 
    is_shared BOOLEAN DEFAULT false NOT NULL, 
    feedback VARCHAR(2000) DEFAULT '' NOT NULL, 
    feedback_by UUID, 
    file_backend VARCHAR(20) NOT NULL, 
    file_key VARCHAR(300) NOT NULL, 
    file_name VARCHAR(200) NOT NULL, 
    file_mime VARCHAR(100) NOT NULL, 
    file_size INTEGER NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_voice_recordings PRIMARY KEY (id), 
    CONSTRAINT fk_voice_recordings_feedback_by FOREIGN KEY(feedback_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_voice_recordings_song_id FOREIGN KEY(song_id) REFERENCES songs (id) ON DELETE SET NULL, 
    CONSTRAINT fk_voice_recordings_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_voice_recordings_user_id ON voice_recordings (user_id);

CREATE TABLE mentor_sessions (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    mentorship_id UUID NOT NULL, 
    at TIMESTAMP WITH TIME ZONE NOT NULL, 
    topic VARCHAR(200) NOT NULL, 
    note VARCHAR(1000) DEFAULT '' NOT NULL, 
    is_done BOOLEAN DEFAULT false NOT NULL, 
    CONSTRAINT pk_mentor_sessions PRIMARY KEY (id), 
    CONSTRAINT fk_mentor_sessions_mentorship_id FOREIGN KEY(mentorship_id) REFERENCES mentorships (id) ON DELETE CASCADE
);

CREATE INDEX ix_mentor_sessions_mentorship_id ON mentor_sessions (mentorship_id);

CREATE TABLE outreach_volunteers (
    project_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    hours INTEGER DEFAULT '0' NOT NULL, 
    CONSTRAINT pk_outreach_volunteers PRIMARY KEY (project_id, user_id), 
    CONSTRAINT fk_outreach_volunteers_project_id FOREIGN KEY(project_id) REFERENCES outreach_projects (id) ON DELETE CASCADE, 
    CONSTRAINT fk_outreach_volunteers_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE programme_items (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    event_id UUID NOT NULL, 
    position INTEGER NOT NULL, 
    song_id UUID, 
    title VARCHAR(200) NOT NULL, 
    status VARCHAR(12) DEFAULT 'not_started' NOT NULL, 
    target_on DATE, 
    responsible_id UUID, 
    needs VARCHAR(1000) DEFAULT '' NOT NULL, 
    voices JSONB DEFAULT '{}' NOT NULL, 
    CONSTRAINT pk_programme_items PRIMARY KEY (id), 
    CONSTRAINT fk_programme_items_event_id FOREIGN KEY(event_id) REFERENCES events (id) ON DELETE CASCADE, 
    CONSTRAINT fk_programme_items_responsible_id FOREIGN KEY(responsible_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_programme_items_song_id FOREIGN KEY(song_id) REFERENCES songs (id) ON DELETE SET NULL
);

CREATE INDEX ix_programme_items_event_id ON programme_items (event_id);

CREATE TABLE score_notes (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    resource_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    page INTEGER NOT NULL, 
    kind VARCHAR(10) NOT NULL, 
    x FLOAT DEFAULT '0' NOT NULL, 
    y FLOAT DEFAULT '0' NOT NULL, 
    w FLOAT DEFAULT '0' NOT NULL, 
    words VARCHAR(500) DEFAULT '' NOT NULL, 
    is_public BOOLEAN DEFAULT false NOT NULL, 
    CONSTRAINT pk_score_notes PRIMARY KEY (id), 
    CONSTRAINT ck_score_notes_kind CHECK (kind in ('note','mark','bookmark')), 
    CONSTRAINT fk_score_notes_resource_id FOREIGN KEY(resource_id) REFERENCES music_resources (id) ON DELETE CASCADE, 
    CONSTRAINT fk_score_notes_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_score_notes_resource_id ON score_notes (resource_id);

CREATE TABLE vocal_results (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    user_id UUID NOT NULL, 
    exercise_id UUID, 
    title VARCHAR(160) NOT NULL, 
    score INTEGER NOT NULL, 
    cents JSONB DEFAULT '[]' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_vocal_results PRIMARY KEY (id), 
    CONSTRAINT ck_vocal_results_score CHECK (score between 0 and 100), 
    CONSTRAINT fk_vocal_results_exercise_id FOREIGN KEY(exercise_id) REFERENCES vocal_exercises (id) ON DELETE SET NULL, 
    CONSTRAINT fk_vocal_results_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_vocal_results_user_id ON vocal_results (user_id);

ALTER TABLE events ADD COLUMN reply_until TIMESTAMP WITH TIME ZONE;

ALTER TABLE finance_entries ADD COLUMN project_id UUID;

CREATE INDEX ix_finance_entries_project_id ON finance_entries (project_id);

ALTER TABLE finance_entries ADD CONSTRAINT fk_finance_entries_project_id FOREIGN KEY(project_id) REFERENCES outreach_projects (id) ON DELETE SET NULL;

ALTER TABLE history_entries ADD COLUMN youtube_id VARCHAR(20) DEFAULT '' NOT NULL;

ALTER TABLE history_entries ADD COLUMN document_id UUID;

ALTER TABLE history_entries ADD COLUMN event_id UUID;

ALTER TABLE history_entries ADD CONSTRAINT fk_history_entries_event_id FOREIGN KEY(event_id) REFERENCES events (id) ON DELETE SET NULL;

ALTER TABLE history_entries ADD CONSTRAINT fk_history_entries_document_id FOREIGN KEY(document_id) REFERENCES documents (id) ON DELETE SET NULL;

insert into role_permissions (role_code, permission) select code, 'outreach.manage' from roles where code in ('president', 'vice_president', 'secretary', 'member_followup') on conflict do nothing;

insert into vocal_exercises (title, about, notes, bpm, level) values ('Five steps up and down', 'The first exercise of each day. Sing on one vowel, softly and without a break.', '[[60, 1], [62, 1], [64, 1], [65, 1], [67, 2], [65, 1], [64, 1], [62, 1], [60, 2]]', 72, 'easy');

insert into vocal_exercises (title, about, notes, bpm, level) values ('Long and quiet notes', 'Hold each note without letting it fall. Breathe before each one.', '[[60, 4], [64, 4], [67, 4], [64, 4], [60, 4]]', 66, 'easy');

insert into vocal_exercises (title, about, notes, bpm, level) values ('Broken chord', 'Jump without sliding. Think of the high note before you sing it.', '[[60, 1], [64, 1], [67, 1], [72, 2], [67, 1], [64, 1], [60, 2]]', 76, 'medium');

insert into vocal_exercises (title, about, notes, bpm, level) values ('Thirds', 'Small jumps up the scale. Listen after each second note.', '[[60, 1], [64, 1], [62, 1], [65, 1], [64, 1], [67, 1], [65, 1], [69, 1], [67, 2], [60, 2]]', 72, 'medium');

insert into vocal_exercises (title, about, notes, bpm, level) values ('Half steps', 'The smallest steps are the hardest. Sing slowly.', '[[60, 2], [61, 2], [62, 2], [63, 2], [64, 2], [63, 2], [62, 2], [61, 2], [60, 2]]', 66, 'hard');

UPDATE alembic_version SET version_num='0017' WHERE alembic_version.version_num = '0016';

-- Running upgrade 0017 -> 0018

CREATE TABLE award_kinds (
    code VARCHAR(20) NOT NULL, 
    name VARCHAR(80) NOT NULL, 
    about VARCHAR(300) DEFAULT '' NOT NULL, 
    icon VARCHAR(20) DEFAULT 'star' NOT NULL, 
    colour VARCHAR(10) DEFAULT 'gold' NOT NULL, 
    position INTEGER DEFAULT '0' NOT NULL, 
    is_active BOOLEAN DEFAULT true NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_award_kinds PRIMARY KEY (code)
);

CREATE TABLE backup_files (
    key VARCHAR(300) NOT NULL, 
    backend VARCHAR(20) NOT NULL, 
    mime VARCHAR(100) NOT NULL, 
    size INTEGER NOT NULL, 
    sha256 VARCHAR(64) NOT NULL, 
    gone_at TIMESTAMP WITH TIME ZONE, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_backup_files PRIMARY KEY (key)
);

CREATE TABLE card_events (
    id BIGSERIAL NOT NULL, 
    user_id UUID NOT NULL, 
    kind VARCHAR(10) NOT NULL, 
    by_id UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_card_events PRIMARY KEY (id), 
    CONSTRAINT fk_card_events_by_id FOREIGN KEY(by_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_card_events_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_card_events_user_id ON card_events (user_id);

CREATE TABLE restore_logs (
    id UUID DEFAULT gen_random_uuid() NOT NULL, 
    done_on DATE NOT NULL, 
    kind VARCHAR(10) NOT NULL, 
    reason VARCHAR(500) NOT NULL, 
    result VARCHAR(500) DEFAULT '' NOT NULL, 
    by_id UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_restore_logs PRIMARY KEY (id), 
    CONSTRAINT fk_restore_logs_by_id FOREIGN KEY(by_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE TABLE resource_people (
    resource_id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    due_on DATE, 
    given_by UUID, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    CONSTRAINT pk_resource_people PRIMARY KEY (resource_id, user_id), 
    CONSTRAINT fk_resource_people_given_by FOREIGN KEY(given_by) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT fk_resource_people_resource_id FOREIGN KEY(resource_id) REFERENCES music_resources (id) ON DELETE CASCADE, 
    CONSTRAINT fk_resource_people_user_id FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_resource_people_user_id ON resource_people (user_id);

ALTER TABLE awards ADD COLUMN certificate_id UUID;

ALTER TABLE awards ADD CONSTRAINT fk_awards_certificate_id FOREIGN KEY(certificate_id) REFERENCES certificates (id) ON DELETE SET NULL;

ALTER TABLE care_requests ADD COLUMN file_backend VARCHAR(20) DEFAULT '' NOT NULL;

ALTER TABLE care_requests ADD COLUMN file_key VARCHAR(300) DEFAULT '' NOT NULL;

ALTER TABLE care_requests ADD COLUMN file_name VARCHAR(200) DEFAULT '' NOT NULL;

ALTER TABLE care_requests ADD COLUMN file_mime VARCHAR(100) DEFAULT '' NOT NULL;

ALTER TABLE care_requests ADD COLUMN file_size INTEGER DEFAULT '0' NOT NULL;

ALTER TABLE mentorships ADD COLUMN feedback JSONB DEFAULT '{}' NOT NULL;

ALTER TABLE music_resources ADD COLUMN timing JSONB DEFAULT '[]' NOT NULL;

ALTER TABLE resource_use ADD COLUMN pages JSONB DEFAULT '[]' NOT NULL;

ALTER TABLE resource_use ADD COLUMN page_count INTEGER DEFAULT '0' NOT NULL;

ALTER TABLE resource_use ADD COLUMN last_page INTEGER DEFAULT '0' NOT NULL;

ALTER TABLE vocal_results ADD COLUMN rhythm INTEGER;

ALTER TABLE vocal_results ADD COLUMN timing JSONB DEFAULT '[]' NOT NULL;

ALTER TABLE attendance_records DROP CONSTRAINT ck_attendance_status;

ALTER TABLE attendance_records ADD CONSTRAINT ck_attendance_status CHECK (status in ('present','absent','late','excused','pending','na'));

insert into award_kinds (code, name, about, icon, colour, position) values ('attendance', 'Faithful attendance', 'Came to almost every activity.', 'calendar', 'blue', 0);

insert into award_kinds (code, name, about, icon, colour, position) values ('commitment', 'Commitment', 'Keeps promises, also when it is hard.', 'flame', 'wine', 1);

insert into award_kinds (code, name, about, icon, colour, position) values ('improvement', 'Musical progress', 'Sings clearly better than before.', 'sprout', 'green', 2);

insert into award_kinds (code, name, about, icon, colour, position) values ('service', 'Service', 'Works for others without being asked.', 'hands', 'teal', 3);

insert into award_kinds (code, name, about, icon, colour, position) values ('leadership', 'Good leadership', 'Guides others with patience.', 'crown', 'gold', 4);

insert into award_kinds (code, name, about, icon, colour, position) values ('achievement', 'Achievement', 'Reached something special.', 'trophy', 'gold', 5);

insert into award_kinds (code, name, about, icon, colour, position) values ('performance', 'Outstanding performance', 'Sang or played with great care.', 'mic', 'purple', 6);

insert into award_kinds (code, name, about, icon, colour, position) values ('community', 'Community service', 'Helped people outside the choir.', 'heart', 'wine', 7);

insert into award_kinds (code, name, about, icon, colour, position) values ('years', 'Long membership', 'Many faithful years in the choir.', 'medal', 'blue', 8);

UPDATE alembic_version SET version_num='0018' WHERE alembic_version.version_num = '0017';

-- Running upgrade 0018 -> 0019

ALTER TABLE attachments DROP CONSTRAINT ck_attachments_kind;

ALTER TABLE attachments ADD CONSTRAINT ck_attachments_kind CHECK (kind in ('event','meeting','task','travel'));

ALTER TABLE alumni_profiles ADD COLUMN mentor_topics JSONB DEFAULT '[]' NOT NULL;

ALTER TABLE alumni_profiles ADD COLUMN mentor_skills VARCHAR(500) DEFAULT '' NOT NULL;

ALTER TABLE alumni_profiles ADD COLUMN mentor_places INTEGER DEFAULT '2' NOT NULL;

ALTER TABLE finance_entries ADD COLUMN travel_id UUID;

CREATE INDEX ix_finance_entries_travel_id ON finance_entries (travel_id);

ALTER TABLE finance_entries ADD CONSTRAINT fk_finance_entries_travel_id FOREIGN KEY(travel_id) REFERENCES travels (id) ON DELETE SET NULL;

ALTER TABLE travels ADD COLUMN purpose VARCHAR(500) DEFAULT '' NOT NULL;

ALTER TABLE travels ADD COLUMN budget BIGINT DEFAULT '0' NOT NULL;

UPDATE alembic_version SET version_num='0019' WHERE alembic_version.version_num = '0018';

COMMIT;

