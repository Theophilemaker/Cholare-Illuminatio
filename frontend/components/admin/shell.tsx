'use client';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useRef, useState, type ReactNode } from 'react';
import { Bell, ExternalLink, LogOut, Menu, Search, X } from 'lucide-react';
import { api } from '@/lib/api';
import { LangSelect, TextSize, ThemeSelect } from '../controls';
import { PasswordForm, SessionGate, useUser } from '../session';
import { Logo, useTx } from '../ui';

const FirstPassword = () => { const tx = useTx(); const { user, reload } = useUser(); return <main className="grid min-h-dvh place-items-center bg-navy p-4"><div className="w-full max-w-lg rounded-2xl bg-card p-7"><h1 className="text-3xl">{tx('Welcome,')}{' '}{user.full_name}</h1><p className="mb-5 mt-2 text-muted">{tx('Choose your own password to open your dashboard. The temporary one will stop working.')}</p><PasswordForm first onDone={reload} /></div></main>; };

type Item = [label: string, href: string, need?: string | ((u: ReturnType<typeof useUser>) => boolean)];
const GROUPS: [string, Item[]][] = [
  ['My CIMS', [['Dashboard', '/dashboard'], ['My profile', '/dashboard/profile'], ['Events and rehearsals', '/dashboard/events', (u) => u.user.is_member], ['Tasks', '/dashboard/tasks', (u) => u.user.is_member], ['Forms', '/dashboard/forms', (u) => u.user.is_member], ['Journeys', '/dashboard/travel', (u) => u.user.is_member], ['Meetings', '/dashboard/meetings', (u) => u.user.is_member], ['Committees', '/dashboard/committees', (u) => u.user.is_member],
    ['Music learning', '/dashboard/music', (u) => u.user.is_member], ['Private videos', '/dashboard/videos', (u) => u.user.is_member],
    ['Alumni area', '/dashboard/alumni', (u) => u.user.is_alum], ['Documents', '/dashboard/documents'], ['Polls and surveys', '/dashboard/polls', (u) => u.user.is_member], ['Recognition', '/dashboard/recognition', (u) => u.user.is_member], ['Inventory', '/dashboard/inventory', (u) => u.user.is_member],
    ['Feedback and care', '/dashboard/care', (u) => u.user.is_member], ['Birthdays', '/dashboard/birthdays', (u) => u.user.is_member],
    ['Certificates', '/dashboard/certificates'], ['Mentorship', '/dashboard/mentorship', (u) => u.user.is_member || u.user.is_alum], ['Jobs and opportunities', '/dashboard/opportunities', (u) => u.user.is_member || u.user.is_alum], ['Leadership handover', '/dashboard/handover', (u) => u.user.is_member],
    ['AI assistants', '/dashboard/ai', (u) => u.user.is_member || u.can('ai.use')], ['Notifications', '/dashboard/notifications'], ['Security', '/dashboard/security']]],
  ['Website', [['Design and banner', '/dashboard/admin/design', 'content.manage'], ['Pictures', '/dashboard/admin/media', 'media.manage'], ['Pages', '/dashboard/admin/pages', 'content.manage'], ['News', '/dashboard/admin/news', 'news.manage'],
    ['Choir history', '/dashboard/admin/history', 'history.manage'], ['Leadership page', '/dashboard/admin/leaders', 'news.manage'], ['Questions and answers', '/dashboard/admin/faqs', 'news.manage'], ['Songs', '/dashboard/admin/songs', 'music.manage'], ['Videos', '/dashboard/admin/videos', 'music.manage']]],
  ['Choir', [['Members', '/dashboard/admin/members', 'members.view'], ['Follow-up of members', '/dashboard/admin/followup', 'members.follow'], ['Choir families', '/dashboard/admin/families', 'families.manage'], ['Manage activities', '/dashboard/admin/events', 'events.manage'],
    ['Form builder', '/dashboard/admin/form-builder', 'forms.manage'], ['Attendance', '/dashboard/attendance', (u) => u.can('attendance.manage') || u.user.roles.some((r) => r.code === 'family_leader')], ['Messages', '/dashboard/admin/messages', 'submissions.manage'], ['Guestbook', '/dashboard/admin/guestbook', 'submissions.manage'], ['Alumni', '/dashboard/admin/alumni', 'alumni.manage'],
    ['Birthday greetings', '/dashboard/admin/greetings', 'birthdays.manage'], ['Finance', '/dashboard/finance', 'finance.view'], ['Reports', '/dashboard/admin/reports', 'reports.view'], ['Printable reports', '/dashboard/reports', 'reports.view']]],
  ['Control', [['Staff accounts and roles', '/dashboard/admin/users', 'users.manage'], ['Languages', '/dashboard/admin/languages', 'translations.manage'], ['Automation Centre', '/dashboard/admin/automation', 'automation.manage'], ['AI settings', '/dashboard/admin/ai', 'ai.configure'], ['Developer', '/dashboard/admin/developer', 'developer.manage'], ['System settings', '/dashboard/admin/system', 'settings.manage'], ['Activity log and undo', '/dashboard/admin/activity', 'audit.view']]],
];

function Nav({ close }: { close?: () => void }) { const tx = useTx();
  const u = useUser(); const path = usePathname();
  return <nav aria-label={tx('Dashboard')} className="space-y-5">{GROUPS.map(([g, items]) => { const shown = items.filter(([, , n]) => !n || (typeof n === 'string' ? u.can(n) : n(u)));
    return shown.length > 0 && <div key={g}><h2 className="mb-1 px-3 font-sans text-sm font-semibold text-gold">{tx(g)}</h2><ul>{shown.map(([l, h]) => <li key={h}><Link href={h} onClick={close} aria-current={path === h ? 'page' : undefined} className="block rounded-lg px-3 py-2.5 text-[.9375rem] text-white/90 hover:bg-white/10 aria-[current]:bg-white/15 aria-[current]:font-semibold aria-[current]:text-white">{tx(l)}</Link></li>)}</ul></div>; })}</nav>;
}

function Frame({ children }: { children: ReactNode }) { const tx = useTx();
  const { user } = useUser(); const path = usePathname();
  const [open, setOpen] = useState(false); const [unread, setUnread] = useState(0); const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { api('/notifications').then((d) => setUnread(d.unread)).catch(() => {}); }, [path]);
  useEffect(() => { const d = ref.current!; if (open && !d.open) d.showModal(); if (!open && d.open) d.close(); }, [open]);
  const out = async () => { try { await api('/auth/logout', 'POST'); } finally { location.assign('/'); } };
  return <div className="lg:grid lg:grid-cols-[17rem_1fr] print:block">
    <aside className="no-print sticky top-0 hidden h-dvh overflow-y-auto bg-navy p-4 lg:block"><Link href="/" className="mb-6 block px-2" aria-label={tx('Go to the website')}><Logo onDark /></Link><Nav /></aside>
    <dialog ref={ref} aria-label={tx('Menu')} onClose={() => setOpen(false)} onClick={(e) => e.target === ref.current && setOpen(false)} className="m-0 h-dvh max-h-none w-[min(20rem,86vw)] max-w-none bg-navy p-4 text-white"><div className="mb-4 flex flex-wrap items-center justify-between gap-2"><LangSelect /><ThemeSelect /><TextSize /><button aria-label={tx('Close')} onClick={() => setOpen(false)} className="grid size-11 place-items-center"><X /></button></div><Nav close={() => setOpen(false)} /></dialog>
    <div className="min-w-0">
      <header className="sticky top-0 z-20 flex min-h-16 flex-wrap items-center gap-2 bg-navy px-4 text-white lg:border-l lg:border-white/15">
        <button onClick={() => setOpen(true)} aria-label={tx('Open the menu')} className="grid size-11 place-items-center lg:hidden"><Menu /></button>
        <Link href="/" className="flex min-h-11 items-center gap-1.5 text-sm whitespace-nowrap font-semibold hover:underline"><span className="max-[359px]:sr-only">{tx('Website')}</span><ExternalLink size={15} aria-hidden /></Link>
        <div className="ml-auto flex flex-wrap items-center justify-end gap-2 sm:gap-3"><Link href="/dashboard/search" aria-label={tx('Search in CIMS')} title={tx('Search in CIMS')} className="grid size-11 place-items-center"><Search size={20} /></Link><span className="hidden items-center gap-3 md:flex"><LangSelect /><ThemeSelect /><TextSize /></span>
          <Link href="/dashboard/notifications" aria-label={tx('Notifications, {0} new', unread)} className="relative grid size-11 place-items-center"><Bell size={21} />{unread > 0 && <span className="absolute right-0.5 top-0.5 grid h-5 min-w-5 place-items-center rounded-full bg-gold px-1 text-xs font-bold text-navy">{unread}</span>}</Link>
          <Link href="/dashboard/profile" className="flex items-center gap-2.5">{user.photo_id ? <img src={`/api/media/${user.photo_id}/320`} alt="" className="size-9 rounded-full object-cover" /> : <span className="grid size-9 place-items-center rounded-full bg-gold font-bold text-navy">{user.full_name[0]}</span>}<span className="hidden text-sm leading-tight md:block"><strong className="block">{user.full_name}</strong>{tx(user.roles[0]?.name ?? 'Applicant')}</span></Link>
          <button onClick={out} aria-label={tx('Sign out')} title={tx('Sign out')} className="grid size-11 place-items-center"><LogOut size={20} /></button></div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-8 print:max-w-none print:p-0">{children}</main>
    </div></div>;
}
export function Shell({ children }: { children: ReactNode }) { return <SessionGate passwordScreen={<FirstPassword />}><Frame>{children}</Frame></SessionGate>; }
