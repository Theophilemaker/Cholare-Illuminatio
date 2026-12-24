'use client';
import { useEffect, useRef, useState } from 'react';
import { CircleCheck, Maximize, X } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { Notice, useTx } from './ui';

/** For a screen in the hall. The code changes by itself. */
export function DoorScreen({ event, meeting, onClose }: { event: { id: string; title: string }; meeting?: boolean; onClose: () => void }) {
  const tx = useTx(); const ref = useRef<HTMLDialogElement>(null); const [d, setD] = useState<any>(null); const [err, setErr] = useState('');
  useEffect(() => { ref.current?.showModal(); let t: ReturnType<typeof setTimeout>, live = true; const load = async () => { try { const x = await api(`${meeting ? '/meetings' : '/checkin'}/${event.id}/screen`); if (!live) return; setD(x); setErr(''); t = setTimeout(load, Math.min(10000, x.seconds * 1000 + 300)); } catch (e) { if (live) { setErr((e as ApiError).message); t = setTimeout(load, 8000); } } }; load(); return () => { live = false; clearTimeout(t); }; }, [event.id, meeting]);
  return <dialog ref={ref} aria-label={tx('Check-in with the phone')} onClose={onClose} className="m-0 h-dvh max-h-none w-screen max-w-none bg-navy p-5 text-white"><div className="flex h-full flex-col items-center justify-center gap-5 text-center"><div className="absolute right-4 top-4 flex gap-2"><button aria-label={tx('Full screen')} className="grid size-12 place-items-center rounded-full hover:bg-white/15" onClick={() => ref.current?.requestFullscreen?.().catch(() => {})}><Maximize /></button><button aria-label={tx('Close')} className="grid size-12 place-items-center rounded-full hover:bg-white/15" onClick={() => ref.current?.close()}><X /></button></div><h2 className="text-3xl text-white sm:text-5xl">{event.title}</h2>{err ? <Notice kind="bad">{err}</Notice> : d && <><img src={d.qr} alt={tx('QR code for the check-in')} className="size-[min(62vh,86vw)] rounded-2xl bg-white p-2" /><p className="text-xl">{tx('Open the camera of your phone and scan this code.')}</p><p className="text-lg text-gold" aria-live="polite">{tx('{0} here now', d.came)}</p></>}</div></dialog>;
}
/** The page behind the code. */
export function PhoneCheckIn() {
  const tx = useTx(); const [r, setR] = useState<any>(null); const [err, setErr] = useState(''); const sent = useRef(false);
  useEffect(() => { if (sent.current) return; sent.current = true; const q = new URLSearchParams(location.search); const e = q.get('e'), m = q.get('m'), c = q.get('c'); history.replaceState(null, '', location.pathname); if (!(e || m) || !c) { setErr('Scan the code on the screen in the hall with the camera of your phone.'); return; } (m ? api(`/meetings/${encodeURIComponent(m)}/checkin`, 'POST', { code: c }) : api('/checkin', 'POST', { event_id: e, code: c })).then(setR).catch((x: ApiError) => setErr(x.message)); }, []);
  return <div className="mx-auto max-w-xl py-10 text-center">{r ? <div className="card space-y-4 p-8"><CircleCheck size={80} className="mx-auto text-good" aria-hidden /><h1 className="text-3xl">{r.again ? tx('You are already checked in.') : r.status === 'late' ? tx('Checked in, late') : tx('Welcome! You are checked in.')}</h1><p className="text-lg">{r.title}</p><a className="btn-soft" href="/dashboard">{tx('Dashboard')}</a></div> : err ? <div className="space-y-5"><h1 className="text-3xl">{tx('Check-in')}</h1><Notice kind="bad">{err}</Notice></div> : <p role="status">{tx('Please wait…')}</p>}</div>;
}
/* Scans without internet wait on this phone and are sent later. */
const KEY = 'cims_scans'; type Scan = { event: string; code: string; at: string; meeting?: boolean };
export const kept = (): Scan[] => { try { return JSON.parse(localStorage.getItem(KEY) ?? '[]'); } catch { return []; } };
const write = (a: Scan[]) => { try { localStorage.setItem(KEY, JSON.stringify(a)); } catch { /* full or private window */ } };
export const keep = (s: Scan) => { const a = kept(); if (!a.some((x) => x.event === s.event && x.code === s.code)) write([...a, s]); };
export async function sendKept(): Promise<{ sent: number; bad: number }> { let sent = 0, bad = 0; for (const s of kept()) { try { await api(s.meeting ? `/meetings/${s.event}/scan` : `/checkin/${s.event}`, 'POST', { code: s.code, at: s.at }); sent++; } catch (e) { if (!(e as ApiError).status) break; bad++; } write(kept().filter((x) => !(x.event === s.event && x.code === s.code))); } return { sent, bad }; }
