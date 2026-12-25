'use client';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { motion } from 'motion/react';
import { Bell, ChevronRight, ExternalLink, LayoutDashboard, LogOut, Menu, Palette, PanelLeftClose, PanelLeftOpen, Search, ShieldCheck, UserRound, X } from 'lucide-react';
import { api } from '@/lib/api';
import { GROUPS, hubHref, hubsFor, locate, type Hub } from '@/lib/workspace';
import { Access } from '../access';
import { LangSelect, ThemeSelect } from '../controls';
import { OfflineBoot } from '../offline';
import { leavePhone } from '../push';
import { PasswordForm, SessionGate, useUser } from '../session';
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from '../shadcn/dropdown-menu';
import { Tip, TooltipProvider } from '../shadcn/tooltip';
import { useLook } from '../theme';
import { Logo, useSite, useTx } from '../ui';

const FirstPassword = () => { const tx = useTx(); const { user, reload } = useUser(); return <main className="grid min-h-dvh place-items-center bg-navy p-4"><div className="w-full max-w-lg rounded-2xl bg-card p-7"><h1 className="text-3xl">{tx('Welcome,')}{' '}{user.full_name}</h1><p className="mb-5 mt-2 text-muted">{tx('Choose your own password to open your dashboard. The temporary one will stop working.')}</p><PasswordForm first onDone={reload} /></div></main>; };

export const useHubs = () => { const u = useUser(); return useMemo(() => hubsFor(u), [u.user]); }; // eslint-disable-line

function Nav({ close, small, id }: { close?: () => void; small?: boolean; id: string }) { const tx = useTx();
  const hubs = useHubs(); const path = usePathname(); const here = locate(hubs, path).hub?.id;
  const Item = ({ label, href, icon: I, on }: { label: string; href: string; icon: Hub['icon']; on: boolean }) => <li><Tip text={small ? tx(label) : ''}><Link href={href} onClick={close} aria-current={on ? 'page' : undefined} aria-label={small ? tx(label) : undefined}
    className={`relative flex min-h-11 items-center gap-3 rounded-xl px-3 text-[.9375rem] transition-colors ${on ? 'font-semibold text-white' : 'text-white/85 hover:bg-white/10 hover:text-white'} ${small ? 'justify-center' : ''}`}>
    {on && <motion.span layoutId={`here-${id}`} className="absolute inset-0 rounded-xl border-l-[3px] border-gold bg-white/15" transition={{ duration: 0.25, ease: [0.2, 0.7, 0.2, 1] }} />}
    <I size={20} aria-hidden className={`relative shrink-0 ${on ? 'text-gold' : ''}`} />{!small && <span className="relative min-w-0">{tx(label)}</span>}</Link></Tip></li>;
  return <nav aria-label={tx('Dashboard')} className="space-y-4"><ul><Item label="Dashboard" href="/dashboard" icon={LayoutDashboard} on={path === '/dashboard'} /></ul>
    {GROUPS.map(([g, name]) => { const list = hubs.filter((h) => h.group === g); return list.length > 0 && <div key={g}>{small ? <hr className="mx-2 mb-3 border-white/20" /> : <h2 className="mb-1 px-3 font-sans text-sm font-medium text-white/75">{tx(name)}</h2>}
      <ul className="space-y-0.5">{list.map((h) => <Item key={h.id} label={h.pages.length === 1 ? h.pages[0].label : h.label} href={hubHref(h)} icon={h.icon} on={here === h.id} />)}</ul></div>; })}</nav>;
}

/** Where am I, and which pages belong together. */
function Trail() { const tx = useTx();
  const path = usePathname(); const { hub, page } = locate(useHubs(), path); const row = useRef<HTMLUListElement>(null);
  useEffect(() => { const a = row.current?.querySelector<HTMLElement>('[aria-current]')?.parentElement; if (a && row.current) row.current.scrollLeft = a.offsetLeft - row.current.clientWidth / 2 + a.clientWidth / 2; }, [path]);
  if (!hub) return null; const many = hub.pages.length > 1;
  return <div className="no-print mb-6"><nav aria-label={tx('You are here')}><ol className="flex flex-wrap items-center gap-1 text-sm text-muted"><li><Link href="/dashboard" className="inline-block py-1 hover:text-link hover:underline">{tx('Dashboard')}</Link></li>
      {many && <li className="flex items-center gap-1"><ChevronRight size={14} aria-hidden />{page ? <Link href={hubHref(hub)} className="inline-block py-1 hover:text-link hover:underline">{tx(hub.label)}</Link> : <span aria-current="page">{tx(hub.label)}</span>}</li>}{page && <li className="flex items-center gap-1"><ChevronRight size={14} aria-hidden /><span aria-current="page" className="text-ink">{tx(page.label)}</span></li>}</ol></nav>
    {page && many && <nav aria-label={tx(hub.label)} className="mt-2 border-b border-line"><ul ref={row} className="relative flex gap-1 overflow-x-auto [scrollbar-width:none] lg:flex-wrap lg:overflow-visible">{hub.pages.map((x) => { const on = x.href === page.href; return <li key={x.href} className="relative shrink-0"><Link href={x.href} aria-current={on ? 'page' : undefined} className={`flex min-h-11 items-center gap-2 whitespace-nowrap rounded-t-lg px-3 text-[.9375rem] transition-colors ${on ? 'font-semibold text-ink' : 'text-muted hover:bg-tint hover:text-ink'}`}><x.icon size={16} aria-hidden />{tx(x.label)}</Link>
      {on && <motion.span layoutId="tab" className="absolute inset-x-2 bottom-0 h-[3px] rounded-t bg-link" transition={{ duration: 0.25, ease: [0.2, 0.7, 0.2, 1] }} />}</li>; })}</ul></nav>}</div>;
}

function Person({ onOut }: { onOut: () => void }) { const tx = useTx(); const { user } = useUser();
  const L = ({ href, icon: I, children }: { href: string; icon: typeof Bell; children: string }) => <DropdownMenuItem asChild><Link href={href}><I size={17} aria-hidden />{tx(children)}</Link></DropdownMenuItem>;
  return <DropdownMenu><DropdownMenuTrigger aria-label={tx('My menu')} className="flex min-h-11 items-center gap-2.5 rounded-xl px-1.5 text-left transition-colors hover:bg-white/10 data-[state=open]:bg-white/10">{user.photo_id ? <img src={`/api/media/${user.photo_id}/320`} alt="" className="size-9 rounded-full object-cover" /> : <span className="grid size-9 place-items-center rounded-full bg-gold font-bold text-navy">{user.full_name[0]}</span>}
      <span className="hidden max-w-40 text-sm leading-tight md:block"><strong className="block truncate">{user.full_name}</strong><span className="block truncate">{tx(user.roles[0]?.name ?? 'Applicant')}</span></span></DropdownMenuTrigger>
    <DropdownMenuContent align="end"><div className="px-3 py-2 md:hidden"><strong className="block">{user.full_name}</strong><span className="text-sm text-muted">{tx(user.roles[0]?.name ?? 'Applicant')}</span></div><L href="/dashboard/profile" icon={UserRound}>My profile</L><L href="/dashboard/appearance" icon={Palette}>Appearance and themes</L><L href="/dashboard/security" icon={ShieldCheck}>Security</L><L href="/" icon={ExternalLink}>Go to the website</L>
      <DropdownMenuSeparator /><DropdownMenuItem onSelect={onOut}><LogOut size={17} aria-hidden />{tx('Sign out')}</DropdownMenuItem></DropdownMenuContent></DropdownMenu>;
}

/** The President asked for the details of every member. The form comes first; the dashboard opens right after it. */
function InfoFirst() { const tx = useTx(); const due = useUser().user.info_due!;
  return <main className="grid min-h-dvh place-items-center bg-navy p-4"><div className="w-full max-w-lg rounded-2xl border-t-4 border-gold bg-card p-7"><h1 className="text-3xl">{due.title}</h1><p className="mb-6 mt-3 text-muted">{tx('The leaders ask every member to complete the own details and a photo. It takes five minutes. Then your dashboard opens.')}</p><div className="flex flex-wrap gap-3"><Link href={`/info/${due.token}`} className="btn-gold">{tx('Open the form')}</Link><button className="btn-soft" onClick={async () => { await api('/auth/logout', 'POST'); location.assign('/'); }}>{tx('Sign out')}</button></div></div></main>;
}
const First = ({ children }: { children: ReactNode }) => { const { user } = useUser(); return user.info_due?.must ? <InfoFirst /> : children; };

function Frame({ children }: { children: ReactNode }) { const tx = useTx();
  const path = usePathname(); const router = useRouter(); const { site } = useSite(); const { look, set, adopt } = useLook(); const small = look.sidebar === 'closed';
  const { user } = useUser(); const [open, setOpen] = useState(false); const [unread, setUnread] = useState(0); const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { api('/notifications').then((d) => setUnread(d.unread)).catch(() => {}); }, [path]);
  useEffect(() => { const d = ref.current!; if (open && !d.open) d.showModal(); if (!open && d.open) d.close(); }, [open]);
  const out = async () => { try { const { queue } = await import('@/lib/offline'); const left = await queue().catch(() => []); if (left.length && !window.confirm(tx('{0} things on this phone were not sent yet. If you sign out, they are lost. Sign out?', left.length))) return; await leavePhone(); await api('/auth/logout', 'POST'); } finally { adopt(null, false); location.assign('/'); } };
  const P = small ? PanelLeftOpen : PanelLeftClose;
  return <TooltipProvider delayDuration={200}><div className={`transition-[grid-template-columns] duration-300 ease-[var(--ease)] lg:grid print:block ${small ? 'lg:grid-cols-[5rem_minmax(0,1fr)]' : 'lg:grid-cols-[16.5rem_minmax(0,1fr)]'}`}>
    <a href="#content" className="sr-only focus:not-sr-only focus:absolute focus:z-[80] focus:bg-gold focus:px-4 focus:py-2 focus:text-navy">{tx('Skip to content')}</a>
    <aside className="no-print sticky top-0 hidden h-dvh flex-col overflow-hidden bg-navy text-white lg:flex"><Link href="/" className={`flex min-h-24 shrink-0 items-center ${small ? 'justify-center' : 'px-5'}`} aria-label={tx('Go to the website')}>{small ? (site.identity.logo ? <img src={`/api/media/${site.identity.logo.id}/logo`} alt="" className="h-12 w-auto max-w-14 object-contain" /> : <img src="/brand/logo-mark.svg" alt="" className="h-12 w-auto" />) : <Logo onDark />}</Link>
      <div className="flex-1 overflow-y-auto overflow-x-hidden px-3 pb-4 [scrollbar-color:rgb(255_255_255/.3)_transparent]"><Nav small={small} id="side" /></div>
      <button onClick={() => set({ sidebar: small ? 'open' : 'closed' })} aria-expanded={!small} aria-label={small ? tx('Open the sidebar') : tx('Make the sidebar small')} title={small ? tx('Open the sidebar') : undefined} className={`flex min-h-12 shrink-0 items-center gap-3 border-t border-white/15 text-sm text-white/85 transition-colors hover:bg-white/10 ${small ? 'justify-center' : 'px-6'}`}><P size={19} aria-hidden />{!small && tx('Make the sidebar small')}</button></aside>
    <dialog ref={ref} aria-label={tx('Menu')} onClose={() => setOpen(false)} onClick={(e) => e.target === ref.current && setOpen(false)} className="from-left m-0 h-dvh max-h-none w-[min(20rem,86vw)] max-w-none bg-navy p-4 text-white"><div className="mb-4 flex items-center justify-between gap-2"><Logo onDark /><button aria-label={tx('Close')} onClick={() => setOpen(false)} className="grid size-11 shrink-0 place-items-center"><X /></button></div><div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-y border-white/15 py-2"><LangSelect /></div><Nav close={() => setOpen(false)} id="drawer" /></dialog>
    <div className="min-w-0">
      <header className="sticky top-0 z-20 flex min-h-16 flex-wrap items-center gap-2 bg-navy px-3 text-white sm:px-4 lg:border-l lg:border-white/15">
        <button onClick={() => setOpen(true)} aria-label={tx('Open the menu')} className="grid size-11 place-items-center rounded-lg hover:bg-white/10 lg:hidden"><Menu /></button>
        <form role="search" onSubmit={(e) => { e.preventDefault(); const q = String(new FormData(e.currentTarget).get('q')).trim(); if (q) router.push(`/dashboard/search?q=${encodeURIComponent(q)}`); }} className="hidden min-w-0 max-w-sm flex-1 items-center rounded-xl border border-white/35 transition-colors focus-within:border-gold sm:flex"><Search size={18} aria-hidden className="ml-3 shrink-0" /><input name="q" type="search" aria-label={tx('Search in CIMS')} placeholder={tx('Search in CIMS')} className="h-10 w-full min-w-0 bg-transparent px-3 text-[.9375rem] placeholder:text-white/75 focus:outline-none" /></form>
        <div className="ml-auto flex items-center justify-end gap-1 sm:gap-2"><Link href="/dashboard/search" aria-label={tx('Search in CIMS')} className="grid size-11 place-items-center rounded-lg hover:bg-white/10 sm:hidden"><Search size={20} /></Link><span className="hidden items-center md:flex"><LangSelect /></span><Access /><ThemeSelect more />
          <Link href="/dashboard/notifications" aria-label={tx('Notifications, {0} new', unread)} className="relative grid size-11 place-items-center rounded-lg hover:bg-white/10"><Bell size={21} />{unread > 0 && <motion.span key={unread} initial={{ scale: 0.4 }} animate={{ scale: 1 }} transition={{ duration: 0.25 }} className="absolute right-0.5 top-0.5 grid h-5 min-w-5 place-items-center rounded-full bg-gold px-1 text-xs font-bold text-navy">{unread > 99 ? '99+' : unread}</motion.span>}</Link>
          <Person onOut={out} /></div>
      </header>
      {site.maintenance && <p className="no-print bg-gold px-4 py-2 text-center text-[.9375rem] font-semibold text-navy">{tx('Maintenance is on. Only the Admin can use CIMS now.')} <Link href="/dashboard/admin/system" className="underline underline-offset-4">{tx('System settings')}</Link></p>}
      <OfflineBoot />
      {user.info_due && !user.info_due.must && <p className="no-print border-b border-gold bg-gold/20 px-4 py-2.5 text-center text-[.9375rem] font-semibold">{user.info_due.title}. <Link href={`/info/${user.info_due.token}`} className="link">{tx('Open the form')}</Link></p>}
      <main id="content" className="mx-auto min-h-[calc(100dvh-9rem)] max-w-6xl px-4 py-6 sm:px-8 print:max-w-none print:p-0"><Trail />{children}</main>
      <footer className="no-print border-t border-line px-4 py-5 text-sm text-muted sm:px-8"><div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-8 gap-y-2"><p>CIMS, {site.identity.name}</p><p className="font-serif italic">{site.identity.motto}</p><ul className="flex flex-wrap gap-x-5"><li><Link href="/dashboard/help" className="inline-block py-1 hover:text-link hover:underline">{tx('Help')}</Link></li><li><Link href="/privacy" className="inline-block py-1 hover:text-link hover:underline">{tx('Privacy')}</Link></li><li><Link href="/contact" className="inline-block py-1 hover:text-link hover:underline">{tx('Contact us')}</Link></li></ul></div></footer>
    </div></div></TooltipProvider>;
}
export function Shell({ children }: { children: ReactNode }) { return <SessionGate passwordScreen={<FirstPassword />}><First><Frame>{children}</Frame></First></SessionGate>; }
