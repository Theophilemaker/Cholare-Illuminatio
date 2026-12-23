import type { Lang } from './i18n';

/* Browsers do not all know Kinyarwanda dates, so the names are written here. The order is always day, month, year. */
const MONTH: Record<Lang, string[]> = {
  en: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
  fr: ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'],
  rw: ['Mutarama', 'Gashyantare', 'Werurwe', 'Mata', 'Gicurasi', 'Kamena', 'Nyakanga', 'Kanama', 'Nzeri', 'Ukwakira', 'Ugushyingo', 'Ukuboza'],
  sw: ['Januari', 'Februari', 'Machi', 'Aprili', 'Mei', 'Juni', 'Julai', 'Agosti', 'Septemba', 'Oktoba', 'Novemba', 'Desemba'],
};
const DAY: Record<Lang, string[]> = {
  en: ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'], fr: ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche'],
  rw: ['Kuwa mbere', 'Kuwa kabiri', 'Kuwa gatatu', 'Kuwa kane', 'Kuwa gatanu', 'Kuwa gatandatu', 'Ku cyumweru'], sw: ['Jumatatu', 'Jumanne', 'Jumatano', 'Alhamisi', 'Ijumaa', 'Jumamosi', 'Jumapili'],
};
let current: Lang = 'en';
/** Browser only. Pages made on the server pass the language themselves, because one server answers many visitors at once. */
export const setDateLang = (l: Lang) => { if (typeof window !== 'undefined') current = l; };
export const month = (n: number, lang: Lang = current) => MONTH[lang][n];
export const weekday = (n: number, lang: Lang = current) => DAY[lang][n];

function parts(iso: string, tz: string) {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: tz, weekday: 'short', year: 'numeric', month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(iso)).map((x) => [x.type, x.value]));
  return { y: p.year, m: +p.month - 1, d: +p.day, w: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].indexOf(p.weekday), t: `${p.hour}:${p.minute}` };
}
type Style = 'full' | 'time' | 'daymonth' | 'month' | 'daynumber' | 'monthshort' | 'iso';
export function when(iso: string, tz: string, style: Style = 'full', lang: Lang = current) {
  const p = parts(iso, tz);
  switch (style) {
    case 'time': return p.t;
    case 'daynumber': return String(p.d);
    case 'monthshort': return MONTH[lang][p.m].slice(0, lang === 'rw' ? 4 : 3);
    case 'iso': return `${p.y}-${String(p.m + 1).padStart(2, '0')}-${String(p.d).padStart(2, '0')}`;
    case 'daymonth': return `${p.d} ${MONTH[lang][p.m]}`;
    default: return `${DAY[lang][p.w]} ${p.d} ${MONTH[lang][p.m]} ${p.y}, ${p.t}`;
  }
}
/** A calendar date such as 2027-01-20, without any time zone. */
export function day(iso: string, lang: Lang = current, year = true) {
  const [y, m, d] = iso.slice(0, 10).split('-').map(Number);
  return `${d} ${MONTH[lang][m - 1]}${year ? ` ${y}` : ''}`;
}

/** A saved time shown in the choir's time zone, as a datetime-local value. */
export function toLocalInput(iso: string | null, tz: string) {
  if (!iso) return '';
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(iso)).map((x) => [x.type, x.value]));
  return `${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}`;
}
/** The opposite: what was typed means that time in the choir's time zone, wherever the person is. */
export function fromLocalInput(v: string, tz: string) {
  if (!v) return null;
  const guess = Date.parse(v + ':00Z');
  let off = Date.parse(toLocalInput(new Date(guess).toISOString(), tz) + ':00Z') - guess;
  off = Date.parse(toLocalInput(new Date(guess - off).toISOString(), tz) + ':00Z') - (guess - off);
  return new Date(guess - off).toISOString();
}
export const slugify = (s: string) => s.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 100);

/** Text from the server with English dates inside, such as "Monday 05 January, 18:00". */
export function dates(text: string) {
  if (current === 'en') return text;
  return text
    .replace(new RegExp(`\\b(${DAY.en.join('|')}) (?=\\d)`, 'g'), (_, w) => `${DAY[current][DAY.en.indexOf(w)]} `)
    .replace(new RegExp(`\\b0?(\\d{1,2}) (${MONTH.en.join('|')})`, 'g'), (_, d, m) => `${d} ${MONTH[current][MONTH.en.indexOf(m)]}`);
}
