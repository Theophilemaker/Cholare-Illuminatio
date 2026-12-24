'use client';
import Link from 'next/link';
import { useEffect, useState, type CSSProperties } from 'react';
import { Megaphone, Pause, Play } from 'lucide-react';
import { useSite, useTx } from './ui';

/** The gold line at the top. The words run through it. They stand still under the pointer, by the button, and for people who stop movement. */
export function NoticeBar() {
  const tx = useTx(); const { notice, notice_url } = useSite().site.home; const [run, setRun] = useState(true); const [here, setHere] = useState('');
  useEffect(() => setHere(location.origin), []);
  if (!notice) return null; const text = notice.replace(/\s+/g, ' ').trim();
  // A link to our own home page would do nothing. It goes to the button "Install App" instead.
  const own = here && notice_url.replace(/\/$/, '') === here; const url = own ? '/#install' : here && notice_url.startsWith(here + '/') ? notice_url.slice(here.length) : notice_url; const c = 'notice-link';
  const Words = ({ copy }: { copy?: boolean }) => <span aria-hidden={copy || undefined} className="flex shrink-0 items-center gap-3 pr-16"><Megaphone size={16} aria-hidden />{url && !copy ? url.startsWith('/') ? <Link href={url} className={c}>{text}</Link> : <a href={url} className={c}>{text}</a> : url ? <a href={url} tabIndex={-1} className={c}>{text}</a> : text}</span>;
  return <div className="notice relative bg-gold text-[.9375rem] font-semibold text-navy" data-run={run} role="region" aria-label={tx('Notice')}><div className="mr-11 overflow-hidden"><div className="notice-run flex w-max min-h-10 items-center" style={{ '--time': `${Math.max(16, Math.round(text.length / 4))}s` } as CSSProperties}><Words /><Words copy /><Words copy /><Words copy /></div></div>
    <button type="button" onClick={() => setRun(!run)} aria-label={run ? tx('Stop the running text') : tx('Let the text run')} className="notice-stop absolute inset-y-0 right-0 grid w-11 place-items-center bg-gold">{run ? <Pause size={16} /> : <Play size={16} />}</button></div>;
}
