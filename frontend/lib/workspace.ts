import { AudioLines, CalendarOff, ChartSpline, DatabaseBackup, FileMusic, Gauge, HandHelping, ImagePlus, Inbox, ListOrdered, MicVocal, ShieldAlert, SlidersHorizontal, Award, BarChart3, Bell, BookOpen, Bot, BriefcaseBusiness, Cake, CalendarClock, CalendarDays, CircleHelp, ClipboardCheck, ClipboardList, Code2, FilePen, FileSearch, FileText, Files, FolderOpen, GalleryVerticalEnd, Gift, Globe, GraduationCap, HandHeart, HeartHandshake, Hourglass, House, IdCard, Images, KeyRound, Landmark, Languages, LayoutDashboard, LayoutGrid, ListChecks, ListMusic, Mail, MailOpen, MessageCircleQuestion, MessagesSquare, Mic2, MonitorPlay, Music, Network, Newspaper, Package, Palette, PartyPopper, Plane, Printer, Radio, ScrollText, ServerCog, Settings, ShieldCheck, Sparkles, Star, Table2, UserCog, UserRound, UserRoundSearch, Users, UsersRound, Vote, Wallet, Workflow, type LucideIcon } from 'lucide-react';
import type { User } from './types';

export type Who = { user: User; can: (p: string) => boolean };
export type Page = { label: string; href: string; icon: LucideIcon; about: string; need?: string | ((w: Who) => boolean) };
export type Hub = { id: string; label: string; about: string; icon: LucideIcon; group: 'mine' | 'lead' | 'control'; pages: Page[] };

const member = (w: Who) => w.user.is_member;
const alum = (w: Who) => w.user.is_member || w.user.is_alum;
const leads = (w: Who, k?: 'section' | 'family') => (k ? w.user.leads?.[k].length : (w.user.leads?.section.length ?? 0) + (w.user.leads?.family.length ?? 0)) ? true : false;
const p = (label: string, href: string, icon: LucideIcon, about: string, need?: Page['need']): Page => ({ label, href: '/dashboard/' + href, icon, about, need });

/** The sidebar shows only these groups. Each group opens a page of its own, and its pages link to each other. */
export const HUBS: Hub[] = [
  { id: 'choir', label: 'My choir', about: 'Your voice, your family and the life of the choir.', icon: UsersRound, group: 'mine', pages: [
    p('My voice', 'my-voice', Mic2, 'Leader, members and announcements of your voice.', member), p('My family', 'my-family', House, 'Your mixed family, its leader and its activities.', member),
    p('Member card', 'card', IdCard, 'Your QR code for the check-in at rehearsals.', member),
    p('Birthdays', 'birthdays', Cake, 'Who celebrates soon.', member), p('Recognition', 'recognition', Star, 'Thank you to those who serve.', member), p('Committees', 'committees', Network, 'The teams of the choir and their members.', member),
    p('Elections and leadership', 'elections', Landmark, 'Candidates, the secret vote and the leaders.', (w) => w.user.is_member || w.can('elections.manage')), p('Polls and surveys', 'polls', Vote, 'Give your opinion.', member), p('Feedback and care', 'care', HeartHandshake, 'Suggestions, prayer and support, in private.', member)] },
  { id: 'activities', label: 'Activities', about: 'What happens, when, and what you prepare.', icon: CalendarDays, group: 'mine', pages: [
    p('Events and rehearsals', 'events', CalendarDays, 'Dates, places, your answer and your attendance.', member), p('Absences', 'absences', CalendarOff, 'Tell your leaders when you are away.', member), p('Tasks', 'tasks', ListChecks, 'What you do for the choir.', member), p('Meetings', 'meetings', MessagesSquare, 'Agendas, minutes and decisions.', member),
    p('Journeys', 'travel', Plane, 'Transport, rooms and timetable.', member), p('Forms', 'forms', ClipboardList, 'Ask, report or register.', member), p('Service to others', 'outreach', HandHelping, 'Projects of the choir for people in need.', member)] },
  { id: 'music', label: 'Music', about: 'Learn your part and practise.', icon: Music, group: 'mine', pages: [
    p('Music learning', 'music', GraduationCap, 'Lessons, library, practice and quizzes.', member), p('Practice studio', 'tracks', SlidersHorizontal, 'Hear each voice alone, slower or in a loop.', member), p('Vocal training', 'vocal', MicVocal, 'Sing after a melody and see your pitch.', member), p('My voice portfolio', 'voice', AudioLines, 'Your recordings, goals and progress.', member), p('Sheet music', 'scores', FileMusic, 'Read, mark and write your own notes.', member), p('Performance planner', 'programmes', ListOrdered, 'Songs and readiness for each concert.', member), p('Private videos', 'videos', MonitorPlay, 'Recordings for signed-in members only.', member)] },
  { id: 'documents', label: 'Documents and tools', about: 'Papers, certificates and helpers.', icon: FolderOpen, group: 'mine', pages: [
    p('Documents', 'documents', FileText, 'Rules, reports and other approved files.'), p('Ask the documents', 'ask', FileSearch, 'Answers from the papers of the choir.', (w) => w.user.is_member || w.user.is_alum || w.can('ai.use')), p('Certificates', 'certificates', Award, 'Your certificates and their numbers.'), p('AI assistants', 'ai', Bot, 'Help with writing, learning and planning.', (w) => w.user.is_member || w.can('ai.use')),
    p('Card and poster studio', 'designs', ImagePlus, 'Invitations, greetings and posters.', member), p('Inventory', 'inventory', Package, 'Instruments, uniforms and what you borrowed.', member), p('Leadership handover', 'handover', KeyRound, 'What a leader passes on to the next one.', member)] },
  { id: 'alumni', label: 'Alumni and mentoring', about: 'Former members, mentors and opportunities.', icon: GraduationCap, group: 'mine', pages: [
    p('Alumni area', 'alumni', Users, 'Reunions, directory and your details.', (w) => w.user.is_alum), p('Mentorship', 'mentorship', HandHeart, 'Learn from somebody with experience.', alum), p('Jobs and opportunities', 'opportunities', BriefcaseBusiness, 'Work, training and scholarships.', alum)] },
  { id: 'centre', label: 'Command centre', about: 'Your work, your decisions and what the numbers show.', icon: Gauge, group: 'lead', pages: [
    p('Command centre', 'command', Gauge, 'One view that follows your role.', (w) => !!w.user.is_leader || leads(w)), p('Approval centre', 'approvals', Inbox, 'Everything that waits for a decision.', member), p('Performance insights', 'insights', ChartSpline, 'Numbers, changes and ideas.', (w) => w.can('reports.view') || leads(w)), p('Translation desk', 'translate', Languages, 'One text in four languages.', (w) => w.can('translations.manage') || w.can('news.manage'))] },
  { id: 'people', label: 'Members and families', about: 'Applications, voices, mixed families and follow-up.', icon: UsersRound, group: 'lead', pages: [
    p('Members', 'admin/members', Users, 'Applications and member records.', 'members.view'), p('Place members', 'admin/placement', LayoutGrid, 'Put members in a voice and in a mixed family.', (w) => ['families.manage', 'sections.manage'].some(w.can)),
    p('Choir families', 'admin/families', House, 'Make mixed families and choose their leaders.', 'families.manage'), p('Vocal sections', 'admin/sections', Mic2, 'The four voices and their leaders.', 'sections.manage'),
    p('Follow-up of members', 'admin/followup', UserRoundSearch, 'Who needs a call or a visit.', 'members.follow'), p('Attendance', 'attendance', ClipboardCheck, 'Record who came and answer corrections.', (w) => w.can('attendance.manage') || leads(w)),
    p('Alumni', 'admin/alumni', GraduationCap, 'Approve and edit alumni records.', 'alumni.manage')] },
  { id: 'programme', label: 'Programme', about: 'Plan activities, celebrations and forms.', icon: PartyPopper, group: 'lead', pages: [
    p('Manage activities', 'admin/events', CalendarDays, 'Rehearsals, concerts and other events.', 'events.manage'), p('Social activities', 'social', PartyPopper, 'Family gatherings, celebrations and visits.', (w) => w.can('social.manage') || leads(w, 'family')),
    p('Evaluation of activities', 'admin/evaluations', ClipboardCheck, 'What went well, and what to improve next time.', 'events.manage'), p('Livestreams', 'admin/streams', Radio, 'Masses and concerts, live on the website.', 'events.manage'), p('When people are free', 'free-times', CalendarClock, 'Choose a good day for a rehearsal.', 'events.manage'), p('Birthday greetings', 'admin/greetings', Gift, 'The texts that CIMS sends on a birthday.', 'birthdays.manage'), p('Form builder', 'admin/form-builder', ClipboardList, 'Make your own forms.', 'forms.manage')] },
  { id: 'reports', label: 'Finance and reports', about: 'Money, numbers and printed reports.', icon: BarChart3, group: 'lead', pages: [
    p('Finance', 'finance', Wallet, 'Income, expenses, budget and approval.', 'finance.view'), p('Reports', 'admin/reports', BarChart3, 'Members and attendance in numbers.', 'reports.view'), p('Report builder', 'report-builder', Table2, 'Choose columns, dates and groups, then download.', 'reports.view'), p('Printable reports', 'reports', Printer, 'The year, an activity or a committee on paper.', 'reports.view')] },
  { id: 'website', label: 'Website', about: 'Everything that visitors see.', icon: Globe, group: 'control', pages: [
    p('Design and banner', 'admin/design', LayoutDashboard, 'Logo, banner, sign-in pages and footer.', 'content.manage'), p('Pages', 'admin/pages', Files, 'Titles, texts and pictures of each page.', 'content.manage'), p('Page texts', 'pages', FilePen, 'Texts of the leaders that wait for the Admin.', 'pages.propose'), p('News', 'admin/news', Newspaper, 'News and announcements.', 'news.manage'),
    p('Pictures', 'admin/media', Images, 'Upload and arrange pictures.', 'media.manage'), p('Videos', 'admin/videos', GalleryVerticalEnd, 'Public videos from YouTube.', 'music.manage'), p('Songs', 'admin/songs', ListMusic, 'The repertoire of the choir.', 'music.manage'),
    p('Leadership page', 'admin/leaders', Landmark, 'The leaders shown to visitors.', 'news.manage'), p('Choir history', 'admin/history', Hourglass, 'Milestones with their sources.', 'history.manage'), p('Questions and answers', 'admin/faqs', MessageCircleQuestion, 'What visitors often ask.', 'news.manage'),
    p('Email texts', 'admin/emails', MailOpen, 'The words of the emails that CIMS sends.', 'content.manage'), p('Messages', 'admin/messages', Mail, 'Messages from the contact form.', 'submissions.manage'), p('Guestbook', 'admin/guestbook', BookOpen, 'Check the words of guests.', 'submissions.manage')] },
  { id: 'system', label: 'System', about: 'Accounts, themes, languages and technical settings.', icon: ServerCog, group: 'control', pages: [
    p('Staff accounts and roles', 'admin/users', UserCog, 'Who may do what.', 'users.manage'), p('Theme management', 'admin/themes', Palette, 'Approve, switch off or add themes.', 'themes.manage'), p('Languages', 'admin/languages', Languages, 'Correct the translations.', 'translations.manage'),
    p('Automation Centre', 'admin/automation', Workflow, 'Work that CIMS does by itself.', 'automation.manage'), p('AI settings', 'admin/ai', Sparkles, 'Keys, models and limits.', 'ai.configure'), p('Developer', 'admin/developer', Code2, 'Technical health, versions and style code.', 'developer.manage'),
    p('Security centre', 'admin/security', ShieldAlert, 'Sign-ins, wrong passwords and leaders without two-step sign-in.', (w) => w.can('audit.view') && w.can('users.manage')), p('Backup and recovery', 'admin/backups', DatabaseBackup, 'Encrypted copies and how to get data back.', 'developer.manage'), p('System settings', 'admin/system', Settings, 'Registration, security and time zone.', 'settings.manage'), p('Activity log and undo', 'admin/activity', ScrollText, 'Who changed what, and when.', 'audit.view')] },
  { id: 'settings', label: 'My settings', about: 'Your details, your security and how CIMS looks for you.', icon: Settings, group: 'mine', pages: [
    p('My profile', 'profile', UserRound, 'Your details, photo and privacy.'), p('Appearance and themes', 'appearance', Palette, 'Colours, brightness, text size and movement.'), p('Security', 'security', ShieldCheck, 'Password, two-step sign-in and devices.'), p('Notifications', 'notifications', Bell, 'Your messages and what you want to hear about.'), p('Help Centre', 'help', CircleHelp, 'Short steps for each page.')] },
];
export const GROUPS: [Hub['group'], string][] = [['mine', 'For me'], ['lead', 'Lead the choir'], ['control', 'Website and system']];

export function hubsFor(w: Who): Hub[] {
  return HUBS.map((h) => ({ ...h, pages: h.pages.filter((x) => !x.need || (typeof x.need === 'string' ? w.can(x.need) : x.need(w))) })).filter((h) => h.pages.length);
}
/** Where am I? The longest address wins, so /dashboard/admin/alumni is not the alumni area. */
export function locate(hubs: Hub[], path: string): { hub?: Hub; page?: Page } {
  const id = /^\/dashboard\/hub\/([a-z]+)/.exec(path)?.[1];
  if (id) return { hub: hubs.find((h) => h.id === id) };
  let best: { hub?: Hub; page?: Page } = {};
  for (const hub of hubs) for (const page of hub.pages) if ((path === page.href || path.startsWith(page.href + '/')) && page.href.length > (best.page?.href.length ?? 0)) best = { hub, page };
  return best;
}
/** A group with one page needs no page of its own. */
export const hubHref = (h: Hub) => (h.pages.length === 1 ? h.pages[0].href : `/dashboard/hub/${h.id}`);
