import type { Word } from './i18n';
export type NavItem = { key: Word; href: string; children?: { key: Word; href: string }[] };
export const NAV: NavItem[] = [
  { key: 'home', href: '/' },
  { key: 'about', href: '/about/our-story', children: [
    { key: 'story', href: '/about/our-story' }, { key: 'mission', href: '/about/mission-and-vision' }, { key: 'history', href: '/about/history' }, { key: 'values', href: '/about/motto-and-values' }] },
  { key: 'choir', href: '/our-choir/leadership', children: [
    { key: 'leadership', href: '/our-choir/leadership' }, { key: 'voices', href: '/our-choir/voices' }, { key: 'families', href: '/our-choir/families' }, { key: 'membership', href: '/our-choir/membership' }, { key: 'join', href: '/join' }] },
  { key: 'activities', href: '/activities/events', children: [
    { key: 'rehearsals', href: '/activities/rehearsals' }, { key: 'events', href: '/activities/events' }, { key: 'performances', href: '/activities/performances' }, { key: 'calendar', href: '/activities/calendar' }] },
  { key: 'music', href: '/music/repertoire', children: [
    { key: 'repertoire', href: '/music/repertoire' }, { key: 'library', href: '/music/library' }, { key: 'learning', href: '/music/learning' }, { key: 'development', href: '/music/development' }] },
  { key: 'media', href: '/media/gallery', children: [{ key: 'gallery', href: '/media/gallery' }, { key: 'videos', href: '/media/videos' }, { key: 'performances', href: '/activities/performances' }] },
  { key: 'news', href: '/news', children: [
    { key: 'announcements', href: '/news/announcements' }, { key: 'latest', href: '/news' }, { key: 'achievements', href: '/news/achievements' }, { key: 'upcoming', href: '/activities/events' }] },
  { key: 'alumni', href: '/alumni', children: [
    { key: 'alumniHome', href: '/alumni' }, { key: 'directory', href: '/alumni/directory' }, { key: 'stories', href: '/alumni/stories' }, { key: 'reunions', href: '/alumni/events' },
    { key: 'mentorship', href: '/alumni/mentorship' }, { key: 'giveBack', href: '/alumni/give-back' }, { key: 'alumniRegister', href: '/alumni/register' }, { key: 'coordinator', href: '/alumni/contact' }] },
  { key: 'contact', href: '/contact' },
];
