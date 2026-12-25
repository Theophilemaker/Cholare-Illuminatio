import type { Word } from './i18n';
export type NavChild = { key: Word; href: string; label?: string };
export type NavItem = NavChild & { children?: NavChild[] };
export const NAV: NavItem[] = [
  { key: 'home', href: '/' },
  { key: 'about', href: '/about/our-story', children: [
    { key: 'story', href: '/about/our-story' }, { key: 'mission', href: '/about/mission-and-vision' }, { key: 'history', href: '/about/history' }, { key: 'values', href: '/about/motto-and-values' }, { key: 'numbers', href: '/numbers' }] },
  { key: 'choir', href: '/our-choir/leadership', children: [
    { key: 'leadership', href: '/our-choir/leadership' }, { key: 'voices', href: '/our-choir/voices' }, { key: 'families', href: '/our-choir/families' }, { key: 'membership', href: '/our-choir/membership' }, { key: 'network', href: '/network' }, { key: 'exchange', href: '/exchange' }, { key: 'global', href: '/global-choir' }, { key: 'join', href: '/join' }] },
  { key: 'activities', href: '/activities/events', children: [
    { key: 'rehearsals', href: '/activities/rehearsals' }, { key: 'events', href: '/activities/events' }, { key: 'signature', href: '/signature-concert' }, { key: 'performances', href: '/activities/performances' }, { key: 'calendar', href: '/activities/calendar' }, { key: 'service', href: '/service' }, { key: 'languages', href: '/performance' }] },
  { key: 'music', href: '/music/repertoire', children: [
    { key: 'repertoire', href: '/music/repertoire' }, { key: 'library', href: '/music/library' }, { key: 'learning', href: '/music/learning' }, { key: 'development', href: '/music/development' }, { key: 'heritage', href: '/heritage' }, { key: 'research', href: '/research' }] },
  { key: 'media', href: '/media/gallery', children: [{ key: 'gallery', href: '/media/gallery' }, { key: 'videos', href: '/media/videos' }, { key: 'special', href: '/media/videos?group=special_event' }, { key: 'live', href: '/live' }, { key: 'performances', href: '/activities/performances' }] },
  { key: 'news', href: '/news', children: [
    { key: 'announcements', href: '/news/announcements' }, { key: 'latest', href: '/news' }, { key: 'publications', href: '/publications' }, { key: 'achievements', href: '/news/achievements' }, { key: 'upcoming', href: '/activities/events' }] },
  { key: 'alumni', href: '/alumni', children: [
    { key: 'alumniHome', href: '/alumni' }, { key: 'directory', href: '/alumni/directory' }, { key: 'stories', href: '/alumni/stories' }, { key: 'legacy', href: '/legacy' }, { key: 'reunions', href: '/alumni/events' },
    { key: 'mentorship', href: '/alumni/mentorship' }, { key: 'giveBack', href: '/alumni/give-back' }, { key: 'alumniRegister', href: '/alumni/register' }, { key: 'coordinator', href: '/alumni/contact' }] },
  { key: 'contact', href: '/contact', children: [{ key: 'sponsors', href: '/sponsors' }, { key: 'sendMessage', href: '/contact' }, { key: 'office', href: '/contact#office' }] },
];

/** The menu as the Admin arranged it: own order, hidden parts and own links. */
export function menuOf(m?: { order: string[]; hidden: string[]; extra: { title: string; url: string; under: string }[] }): NavItem[] {
  if (!m) return NAV; const at = (k: string) => { const i = m.order.indexOf(k); return i < 0 ? 100 + NAV.findIndex((n) => n.key === k) : i; };
  const own = (under: string): NavChild[] => m.extra.filter((x) => x.under === under).map((x) => ({ key: 'menu', href: x.url, label: x.title }));
  const list = NAV.filter((n) => !m.hidden.includes(n.key)).sort((a, b) => at(a.key) - at(b.key)).map((n) => { if (!n.children) return n; const children = [...n.children.filter((c) => !m.hidden.includes(`${n.key}.${c.key}`)), ...own(n.key)]; return children.length ? { ...n, children } : { ...n, children: undefined }; });
  return [...list, ...own('')];
}
