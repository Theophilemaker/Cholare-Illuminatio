export type Effect = 'mix' | 'fade' | 'ripple';
export type Media = { id: string; alt: string; title: string; caption: string; description: string; taken_on: string | null; place: string; credit: string; width: number; height: number; widths: number[]; category: string; in_gallery: boolean; is_public: boolean; size_bytes: number; created_at: string; album?: Album | null };
export type Album = { id: string; title: string; description: string; happened_on: string | null; place: string; credit: string; count?: number; cover?: string | null };
export type Highlight = { icon: string; title: string; text: string; url: string };
export type Site = {
  custom: { css: string };
  identity: { name: string; motto: string; phrase: string; slogan: string; description: string; logo: Media | null; navy: string; gold: string; default_theme: string; default_mode: string };
  themes: import('./themes').Theme[];
  login_page: { title: string; subtitle: string; caption: string; caption_highlight: string; image: Media | null; images: Media[]; seconds: number; effect: Effect; focal_x: number; focal_y: number; overlay: number };
  register_page: { title: string; subtitle: string; headline: string; text: string; benefits: string[]; image: Media | null; images: Media[]; seconds: number; effect: Effect; focal_x: number; focal_y: number; overlay: number };
  home: {
    slide_seconds: number; transition: Effect; notice: string; notice_url: string; intro_title: string; intro_text: string; mission: string; vision: string; values: string[];
    highlights: Highlight[]; show_numbers: boolean; show_sponsors: boolean; updates_title: string; pillars: Highlight[]; pillars_title: string; pillars_text: string; alumni_title: string; alumni_text: string; join_title: string; join_text: string;
  } & Record<`show_${string}`, boolean>;
  contact: { email: string; phone: string; location: string; map_url: string; rehearsal_place: string; rehearsal_map_url: string; tiktok: string; whatsapp: string; facebook: string; youtube: string; x: string; instagram: string; linkedin: string; more_social: { title: string; url: string }[]; office_name: string; office_hours: string; office_text: string; rehearsal_times: string; reply_text: string; map_embed: string; image: Media | null };
  menu: { order: string[]; hidden: string[]; extra: { title: string; url: string; under: string }[] }; video_groups: { items: { key: string; name: string }[] }; live_now: boolean;
  footer: { copyright: string; install_title: string; install_text: string; developer_name?: string; developer_url?: string; developer2_name?: string; developer2_url?: string; developer3_name?: string; developer3_url?: string };
  film: { show: boolean; title: string; subtitle: string; text: string; primary_label: string; primary_url: string; film_id: string | null; youtube_id: string };
  banner_pictures: Media[]; maintenance: string; registration_open: boolean; ai_public_assistant: boolean; timezone: string;
};
export type Slide = { id: string; eyebrow: string; title: string; subtitle: string; caption: string; primary_label: string; primary_url: string; secondary_label: string; secondary_url: string; image: Media | null; images: Media[]; fallback_image: string; focal_x: number; focal_y: number; overlay: number };
export type EventItem = { id: string; kind: string; title: string; summary: string; description: string; starts_at: string; ends_at: string | null; venue: string; audience: string; status: string; registration_open: boolean; capacity: number | null; image: Media | null; my_attendance?: string | null };
export type NewsItem = { id: string; slug: string; kind: string; title: string; summary: string; body: string; published_on: string | null; created_at: string; image: Media | null; link_url?: string; link_label?: string };
export type Family = { id: string; name: string; description: string; image: Media | null };
export type LeaderItem = { id: string; name: string; role_title: string; message: string; voice?: string; image: Media | null };
export type VideoItem = { id: string; title: string; description: string; category: string; youtube_id: string; recorded_on: string | null };
export type User = {
  id: string; email: string; full_name: string; phone: string; preferred_name: string; photo_id: string | null; account_status: string; membership_status: string; membership_number: string | null;
  joined_on: string | null; email_verified: boolean; section: { id: string; name: string } | null; leads?: { section: { id: string; name: string }[]; family: { id: string; name: string }[] }; family: { id: string; name: string } | null; roles: { code: string; name: string }[]; permissions: string[]; is_full_access: boolean;
  info_due?: { title: string; token: string; must: boolean; closes_on: string | null } | null; is_leader: boolean; is_member: boolean; is_alum: boolean; locked?: boolean; public_leader?: string; must_change_password: boolean; totp_enabled: boolean; has_password: boolean; language: string; created_at?: string; last_login_at?: string | null;
};
export type Stream = { id: string; title: string; description: string; youtube_id: string; starts_at: string; ends_at: string | null; image: Media | null; state: 'live' | 'next' | 'past' };
export type Limits = { member: boolean; can_download: boolean; directory: boolean } & Record<'gallery' | 'videos' | 'songs', { shown: number; total: number }>;
