export const when = (iso: string, tz: string, o: Intl.DateTimeFormatOptions = { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }) =>
  new Intl.DateTimeFormat('en-GB', { timeZone: tz, ...o }).format(new Date(iso));
export const day = (iso: string) => new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' }).format(new Date(iso));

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
