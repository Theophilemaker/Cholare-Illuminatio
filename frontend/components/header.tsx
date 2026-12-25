'use client';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { useEffect, useRef, useState, type FormEvent } from 'react';
import { ChevronDown, Mail, MapPin, Menu, Phone, Radio, Search, UserRound, Users, X } from 'lucide-react';
import { api } from '@/lib/api';
import { menuOf, type NavItem } from '@/lib/nav';
import { Access } from './access';
import { LangSelect, ThemeSelect } from './controls';
import { Logo, useSite, useT, useTx } from './ui';

const isIn = (item: NavItem, path: string) => item.href === path || (item.href !== '/' && path.startsWith('/' + item.href.split('/')[1])) && !(item.key === 'media' && path.startsWith('/activities'));

function SearchBox({ className = '' }: { className?: string }) {
  const t = useT();
  const router = useRouter();
  const go = (e: FormEvent<HTMLFormElement>) => { e.preventDefault(); const q = String(new FormData(e.currentTarget).get('q')).trim(); if (q) router.push('/search?q=' + encodeURIComponent(q)); };
  return (
    <form role="search" onSubmit={go} className={`flex items-center rounded-full border border-white/50 text-white ${className}`}>
      <input name="q" aria-label={t('search')} placeholder={t('search') + '…'} className="h-9 w-full min-w-0 bg-transparent pl-4 text-sm placeholder:text-white/75" />
      <button aria-label={t('search')} className="grid size-9 shrink-0 place-items-center rounded-full"><Search size={17} /></button>
    </form>
  );
}

function Drop({ item, active }: { item: NavItem; active: boolean }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLLIElement>(null);
  const path = usePathname();
  useEffect(() => setOpen(false), [path]);
  const alumni = item.key === 'alumni'; const last = alumni || item.key === 'contact';
  return (
    <li ref={box} className="relative" onPointerEnter={(e) => e.pointerType === 'mouse' && setOpen(true)} onPointerLeave={(e) => e.pointerType === 'mouse' && setOpen(false)}
      onBlur={(e) => !box.current?.contains(e.relatedTarget as Node) && setOpen(false)} onKeyDown={(e) => { if (e.key === 'Escape') { setOpen(false); box.current?.querySelector('button')?.focus(); } }}>
      <button type="button" aria-expanded={open} onClick={(e) => setOpen(e.detail ? true : !open)}
        className={`flex h-11 items-center gap-1 whitespace-nowrap px-2 text-[.90625rem] font-semibold ${alumni ? 'rounded-lg border border-line bg-navy text-gold' : `border-b-[3px] ${active ? 'border-gold' : 'border-transparent'} text-heading`}`}>
        {item.label ?? t(item.key)}<ChevronDown size={14} aria-hidden className={`transition-transform ${open ? 'rotate-180' : ''}`} /></button>
      {open && <ul className={`absolute top-full z-50 pop min-w-64 rounded-xl border border-white/25 bg-navy p-2 text-white shadow-[0_12px_32px_rgb(3_10_26/.35)] ${last ? 'right-0' : 'left-0'}`}>
        {item.children!.map((c) => <li key={c.href + c.key}><Link href={c.href} aria-current={path === c.href ? 'page' : undefined} className="block rounded-lg px-3.5 py-2.5 text-[.9375rem] hover:bg-white/12 aria-[current]:text-gold">{c.label ?? t(c.key)}</Link></li>)}
      </ul>}
    </li>
  );
}

function Drawer({ open, onClose, signedIn }: { open: boolean; onClose: () => void; signedIn: boolean }) { const tx = useTx();
  const t = useT(); const nav = menuOf(useSite().site.menu);
  const path = usePathname();
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { const d = ref.current!; if (open && !d.open) d.showModal(); if (!open && d.open) d.close(); }, [open]);
  useEffect(onClose, [path]); // eslint-disable-line
  return (
    <dialog ref={ref} aria-label={t('menu')} onClose={onClose} onClick={(e) => e.target === ref.current && onClose()} className="from-right m-0 ml-auto h-dvh max-h-none w-[min(22rem,88vw)] max-w-none bg-navy p-0 text-white">
      <div className="flex min-h-full flex-col gap-4 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2"><LangSelect /><ThemeSelect /><Access /><button type="button" onClick={onClose} aria-label={tx('Close')} className="grid size-11 place-items-center rounded-full hover:bg-white/12"><X /></button></div>
        <SearchBox />
        <nav aria-label={t('menu')}><ul>
          {nav.map((n) => <li key={n.key + n.href} className="border-b border-white/15">{n.children ? (
            <details open={isIn(n, path)}><summary className="flex min-h-12 items-center justify-between font-semibold">{n.label ?? t(n.key)}<ChevronDown size={18} aria-hidden /></summary>
              <ul className="pb-3 pl-3">{n.children.map((c) => <li key={c.href + c.key}><Link href={c.href} onClick={onClose} className={`block py-2.5 text-[.9375rem] ${path === c.href ? 'text-gold' : ''}`}>{c.label ?? t(c.key)}</Link></li>)}</ul></details>
          ) : <Link href={n.href} onClick={onClose} className={`flex min-h-12 items-center font-semibold ${path === n.href ? 'text-gold' : ''}`}>{n.label ?? t(n.key)}</Link>}</li>)}
        </ul></nav>
        <Link href="/register" onClick={onClose} className="btn-gold"><Users size={19} aria-hidden />{t('join')}</Link>
        <Link href={signedIn ? '/dashboard' : '/login'} className="btn-line"><UserRound size={19} aria-hidden />{t(signedIn ? 'dashboard' : 'login')}</Link>
      </div>
    </dialog>
  );
}

export function Header() { const tx = useTx();
  const { site, lang } = useSite();
  const t = useT();
  const path = usePathname();
  const [menu, setMenu] = useState(false);
  const [signedIn, setSignedIn] = useState(false);
  useEffect(() => { api('/auth/me').then((d) => setSignedIn(!!d.user)).catch(() => {}); }, []);
  const c = site.contact; const nav = menuOf(site.menu);
  const long = lang !== 'en'; // longer words need a wider screen before the full menu fits
  return (
    <>
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:z-[60] focus:bg-gold focus:px-4 focus:py-2 focus:text-navy">{tx('Skip to content')}</a>
      <div className="hidden bg-navy text-white xl:block">
        <div className="wrap flex min-h-12 items-center gap-5 whitespace-nowrap text-sm">
          {c.email && <a href={`mailto:${c.email}`} className="flex items-center gap-2 hover:underline"><Mail size={17} className="text-gold" aria-hidden />{c.email}</a>}
          {c.phone && <a href={`tel:${c.phone.replace(/[^+\d]/g, '')}`} className="flex items-center gap-2 hover:underline big:hidden"><Phone size={17} className="text-gold" aria-hidden />{c.phone}</a>}
          {c.location && <span className="hidden min-w-0 items-center gap-2 min-[1480px]:flex big:hidden"><MapPin size={17} className="shrink-0 text-gold" aria-hidden /><span className="truncate" title={c.location}>{c.location}</span></span>}
          <div className="ml-auto flex shrink-0 items-center gap-5">{site.live_now && <Link href="/live" className="flex items-center gap-2 rounded-full bg-[#b3261e] px-3 py-1 font-bold"><Radio size={15} aria-hidden />{tx('Live now')}</Link>}<LangSelect /><ThemeSelect /><Access /><SearchBox className="w-40 big:hidden min-[1400px]:w-48" />
            <Link href={signedIn ? '/dashboard' : '/login'} className="btn-gold btn-sm"><UserRound size={17} aria-hidden />{t(signedIn ? 'dashboard' : 'login')}</Link></div>
        </div>
      </div>
      <header className="sticky top-0 z-40 border-b border-line bg-card">
        <div className="mx-auto flex min-h-[88px] w-full max-w-[1640px] items-center justify-between gap-3 px-4 sm:px-6">
          <Link href="/" aria-label={`${site.identity.name}, ${t('home')}`} className="top-logo shrink-0"><Logo /></Link>
          <nav aria-label={t('menu')} className={`hidden big:hidden! ${long ? 'min-[1640px]:block' : 'xl:block'}`}><ul className="flex items-center">
            {nav.map((n) => n.children ? <Drop key={n.key} item={n} active={isIn(n, path)} /> : <li key={n.key + n.href}><Link href={n.href} aria-current={path === n.href ? 'page' : undefined} className="flex h-11 items-center whitespace-nowrap border-b-[3px] border-transparent px-2 text-[.90625rem] font-semibold text-heading aria-[current]:border-gold">{n.label ?? t(n.key)}</Link></li>)}
          </ul></nav>
          <Link href="/register" className={`btn-gold hidden big:ml-auto whitespace-nowrap px-4 text-[.9375rem] ${long ? 'min-[1840px]:inline-flex' : 'min-[1500px]:inline-flex'}`}><Users size={19} aria-hidden />{t('join')}</Link>
          <span className={`ml-auto big:block! ${long ? 'min-[1640px]:hidden' : 'xl:hidden'}`}><Access dark={false} /></span>
          <button type="button" onClick={() => setMenu(true)} aria-label={t('menu')} aria-haspopup="dialog" className={`grid size-12 place-items-center rounded-full text-heading hover:bg-tint big:grid! ${long ? 'min-[1640px]:hidden' : 'xl:hidden'}`}><Menu size={28} /></button>
        </div>
      </header>
      <Drawer open={menu} onClose={() => setMenu(false)} signedIn={signedIn} />
    </>
  );
}
