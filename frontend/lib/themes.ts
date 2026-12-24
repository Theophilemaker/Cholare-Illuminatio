/** The one place that knows how a theme becomes colours. The themes themselves live in the database (see backend/app/theme_library.py). */
export const KEYS = ['primary', 'secondary', 'accent', 'background', 'surface', 'card', 'border', 'text', 'muted', 'success', 'warning', 'danger', 'information'] as const;
export type Palette = Record<(typeof KEYS)[number], string>;
export type Theme = { code: string; name: string; description: string; category: string; light: Palette; dark: Palette };
export const CATEGORIES: [string, string][] = [['classic', 'Classic'], ['professional', 'Professional'], ['warm', 'Warm'], ['nature', 'Nature'], ['minimal', 'Minimal']];
export const MODES = [['light', 'Light'], ['dark', 'Dark'], ['system', 'Same as my device']] as const;
export type Mode = (typeof MODES)[number][0];

/** Text sizes in percent. */
export const SIZES = [90, 100, 112, 125, 150] as const;

/** Everything that one person can choose. */
export type Look = { theme: string; mode: Mode; contrast: 'normal' | 'high'; text: number; density: 'comfortable' | 'compact'; sidebar: 'open' | 'closed'; motion: 'full' | 'reduced'; font: 'normal' | 'readable'; gap: 'normal' | 'wide'; links: 'normal' | 'marked'; cursor: 'normal' | 'large'; guide: 'off' | 'on'; colour: 'normal' | 'grey' };
type Standard = { default_theme: string; default_mode: string; navy: string; gold: string };
export const standardLook = (i: Standard): Look => ({ theme: i.default_theme, mode: i.default_mode as Mode, contrast: 'normal', text: 100, density: 'comfortable', sidebar: 'open', motion: 'full', font: 'normal', gap: 'normal', links: 'normal', cursor: 'normal', guide: 'off', colour: 'normal' });

/* ---------- the copy in this browser: a cookie, so that the server already sends the right colours ---------- */
export const COOKIE = 'cims_look';
const ORDER = ['theme', 'mode', 'contrast', 'text', 'density', 'sidebar', 'motion', 'font', 'gap', 'links', 'cursor', 'guide', 'colour'] as const;
export const writeLook = (l: Look) => ORDER.map((k) => l[k]).join('.');
export function readLook(cookie: string | undefined, std: Look, old: { theme?: string; text?: string } = {}): Look {
  const oneOf = <T extends string>(v: string | undefined, a: readonly T[], d: T) => (a.includes(v as T) ? (v as T) : d);
  const size = (v?: string) => (SIZES.some((s) => String(s) === v) ? Number(v) : 100);
  if (!cookie) // a choice from before version 8
    return { ...std, text: size(old.text), ...(({ light: { mode: 'light' }, dark: { mode: 'dark' }, auto: { mode: 'system' }, candle: { theme: 'elegant-ivory', mode: 'light' }, contrast: { mode: 'dark', contrast: 'high' } } as Record<string, Partial<Look>>)[old.theme ?? ''] ?? {}) };
  const [theme, mode, contrast, text, density, sidebar, motion, font, gap, links, cursor, guide, colour] = cookie.split('.');
  return { theme: /^[a-z0-9-]{1,40}$/.test(theme) ? theme : std.theme, mode: oneOf(mode, ['light', 'dark', 'system'], std.mode), contrast: oneOf(contrast, ['normal', 'high'], 'normal'), text: size(text),
    density: oneOf(density, ['comfortable', 'compact'], 'comfortable'), sidebar: oneOf(sidebar, ['open', 'closed'], 'open'), motion: oneOf(motion, ['full', 'reduced'], 'full'),
    font: oneOf(font, ['normal', 'readable'], 'normal'), gap: oneOf(gap, ['normal', 'wide'], 'normal'), links: oneOf(links, ['normal', 'marked'], 'normal'), cursor: oneOf(cursor, ['normal', 'large'], 'normal'), guide: oneOf(guide, ['off', 'on'], 'off'), colour: oneOf(colour, ['normal', 'grey'], 'normal') };
}

/* ---------- theme -> CSS variables ---------- */
const OFFICIAL = 'navy-gold';
/** The official theme follows the brand colours of the choir (also the colours of the Church year). */
export function palette(t: Theme, dark: boolean, brand: { navy: string; gold: string }): Palette {
  const p = dark ? t.dark : t.light;
  return t.code === OFFICIAL ? { ...p, primary: brand.navy, accent: brand.gold } : p;
}
export function vars(p: Palette, dark: boolean): Record<string, string> {
  return { '--navy': p.primary, '--gold': p.accent, '--link': p.secondary, '--page': p.background, '--tint': p.surface, '--card': p.card, '--line': p.border, '--ink': p.text, '--muted': p.muted,
    '--good': p.success, '--warn': p.warning, '--bad': p.danger, '--info': p.information, '--heading': dark ? '#ffffff' : p.primary,
    // The four voices keep their colour in every theme, so nobody has to learn them again.
    ...(dark ? { '--v1': '#338ced', '--v2': '#e76624', '--v3': '#00a888', '--v4': '#d28e05' } : { '--v1': '#257de0', '--v2': '#f47230', '--v3': '#00b894', '--v4': '#f2a600' }) };
}
const block = (p: Palette, dark: boolean) => Object.entries(vars(p, dark)).map(([k, v]) => `${k}:${/^#[0-9a-fA-F]{3,8}$/.test(v) ? v : '#000'}`).join(';') + `;color-scheme:${dark ? 'dark' : 'light'}`;
export const pickTheme = (all: Theme[], code: string, std: string) => all.find((t) => t.code === code) ?? all.find((t) => t.code === std) ?? all[0];
export function themeCss(all: Theme[], look: Pick<Look, 'theme' | 'mode'>, brand: Standard): string {
  const t = pickTheme(all, look.theme, brand.default_theme);
  if (!t) return `:root{--navy:${brand.navy};--gold:${brand.gold}}`;
  const l = block(palette(t, false, brand), false), d = block(palette(t, true, brand), true);
  return look.mode === 'dark' ? `:root{${d}}` : look.mode === 'light' ? `:root{${l}}` : `:root{${l}}@media(prefers-color-scheme:dark){:root{${d}}}`;
}
/** The attributes on <html> that the style sheet reads. */
export const htmlData = (l: Look) => ({ 'data-text': String(l.text), 'data-size': l.text > 100 ? 'big' : 'normal', 'data-contrast': l.contrast, 'data-density': l.density, 'data-motion': l.motion, 'data-font': l.font, 'data-gap': l.gap, 'data-links': l.links, 'data-cursor': l.cursor, 'data-colour': l.colour });

/** Brand colours for the seasons of the Church year. Every pair is a dark colour with a bright one, so texts stay readable. */
export const SEASONS: [name: string, dark: string, bright: string][] = [
  ['Illuminatio', '#071C46', '#F5B51B'], ['Advent', '#2E1A47', '#E8B4D0'], ['Christmas', '#0B3D2E', '#F2C14E'], ['Lent', '#3B1547', '#D9C2F0'], ['Easter', '#0A3A5C', '#FFD966'], ['Pentecost', '#6B1010', '#FFC857'], ['Ordinary Time', '#1B4332', '#D8C46A'],
];
