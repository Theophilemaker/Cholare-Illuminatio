'use client';
import { useRef, useState } from 'react';
import { api, ApiError } from '@/lib/api';
import type { Effect, Media } from '@/lib/types';
import { Layers, Turns, useTurns, type Shot } from '../pictures';
import { useData, Wait } from '../session';
import { Field, Notice, useTx } from '../ui';
import { ImagesField } from './fields';

type Place = { items: Media[]; seconds: number; effect: Effect };
const PLACES = [['home', 'Homepage', 'hero', ['/brand/login.webp', '/brand/hero-cross.webp', '/brand/register.webp']], ['login_page', 'Sign-in page', 'login', ['/brand/login.webp', '/brand/hero-cross.webp']], ['register_page', 'Registration page', 'register', ['/brand/register.webp', '/brand/hero-cross.webp']]] as const;

/** Only pictures. The words of these pages stay as they are. */
export function Backgrounds() {
  const tx = useTx(); const { data, error } = useData<Record<string, Place>>('/admin/backgrounds'); if (!data) return <Wait error={error} />;
  return <div className="space-y-7"><p className="max-w-[70ch] text-muted">{tx('Upload many pictures at once. They change by themselves, and the words on the page stay the same. Every change is saved at once.')}</p>{PLACES.map(([k, title, cat, own]) => <One key={k} code={k} title={title} cat={cat} own={[...own]} start={data[k]} />)}</div>;
}
function One({ code, title, cat, own, start }: { code: string; title: string; cat: string; own: string[]; start: Place }) {
  const tx = useTx(); const [v, setV] = useState({ ids: start.items.map((m) => m.id), seconds: start.seconds, effect: start.effect }); const now = useRef(v); const line = useRef(Promise.resolve()); const [items, setItems] = useState(start.items); const [st, setSt] = useState<'' | 'busy' | 'ok'>(''); const [err, setErr] = useState('');
  const set = (p: Partial<typeof v>) => { now.current = { ...now.current, ...p }; setV(now.current); setSt('busy'); setErr(''); line.current = line.current.then(async () => { const send = now.current; try { const r = await api<Place>(`/admin/backgrounds/${code}`, 'PUT', send); setItems(r.items); if (send === now.current) setSt('ok'); } catch (e) { setErr((e as ApiError).message); setSt(''); } }); };
  const pics: Shot[] = items.length ? items : own; const turns = useTurns(pics.length, v.seconds);
  return <section className="card p-5 sm:p-6"><div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-2xl">{tx(title)}</h2><p role="status" className={`text-[.9375rem] font-semibold ${st === 'ok' ? 'text-good' : 'text-muted'}`}>{st === 'busy' ? tx('Saving…') : st === 'ok' ? tx('Saved. It is live now.') : ''}</p></div>
    <div className="mt-4 grid items-start gap-6 lg:grid-cols-[1fr_22rem]"><div><ImagesField f={{ k: 'ids', label: 'Pictures', type: 'images', cat, max: 20 }} v={v} set={set} images={Object.fromEntries(start.items.map((m) => [m.id, m]))} />{!v.ids.length && <p className="mt-3 text-[.9375rem] text-muted">{tx('Without own pictures, the built-in pictures of CIMS show here.')}</p>}</div>
      <div className="space-y-4"><div className="relative isolate aspect-video overflow-hidden rounded-xl bg-navy text-white"><Layers images={pics} fallback={own[0]} at={turns.at} asked={turns.asked} play={turns.play} seconds={v.seconds} effect={v.effect} x={50} y={40} sizes="360px" /><div className="absolute bottom-2 left-2 z-[3]"><Turns n={pics.length} {...turns} /></div></div>
        <div className="grid grid-cols-2 gap-3"><Field label="Each picture shows">{(p) => <select {...p} className="input" value={v.seconds} onChange={(e) => set({ seconds: +e.target.value })}>{[3, 4, 5].map((n) => <option key={n} value={n}>{tx('{0} seconds', n)}</option>)}</select>}</Field><Field label="Change of pictures">{(p) => <select {...p} className="input" value={v.effect} onChange={(e) => set({ effect: e.target.value as Effect })}><option value="mix">{tx('Fade and ripple')}</option><option value="fade">{tx('Fade')}</option><option value="ripple">{tx('Ripple')}</option></select>}</Field></div>{err && <Notice kind="bad">{err}</Notice>}</div></div></section>;
}
