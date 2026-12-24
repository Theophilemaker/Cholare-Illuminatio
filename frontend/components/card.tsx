'use client';
import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Camera, CameraOff, Printer, RefreshCw } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { day } from '@/lib/format';
import { Confirm } from './admin/fields';
import { Face } from './groups';
import { Title, useData, Wait } from './session';
import { keep } from './checkin';
import { Badge, Logo, Modal, Notice, useTx } from './ui';

export function MemberCard() {
  const tx = useTx(); const { data: d, error, setData } = useData<any>('/card'); const [ask, setAsk] = useState(false);
  if (!d) return <Wait error={error} />;
  return <><Title sub={tx('Show the code at a rehearsal. A leader scans it, and your attendance is recorded.')}>{tx('My member card')}</Title>
    <section aria-label={tx('My member card')} className="max-w-md overflow-hidden rounded-2xl border-2 border-gold bg-navy text-white shadow-[0_18px_44px_rgb(3_10_26/.25)] [print-color-adjust:exact]"><div className="flex items-center justify-between gap-4 border-b border-gold/50 px-5 py-3"><Logo onDark /></div>
      <div className="flex flex-wrap items-center gap-5 p-5"><img src={d.qr} alt={tx('QR code of my card')} className="size-40 rounded-lg bg-white p-1" /><div className="min-w-[9rem] flex-1">{d.photo_id && <Face p={d} size="size-16" />}<p className="mt-3 font-serif text-2xl font-semibold leading-tight">{d.name}</p>{d.number && <p className="mt-1 font-semibold text-gold">{d.number}</p>}<p className="mt-1 text-[.9375rem]">{[d.section && tx(d.section), d.family].filter(Boolean).join(', ')}</p>{d.joined_on && <p className="text-sm text-white/85">{tx('Member since {0}', day(d.joined_on))}</p>}</div></div></section>
    <div className="no-print mt-5 flex flex-wrap gap-3"><button className="btn-soft" onClick={() => print()}><Printer size={17} aria-hidden />{tx('Print or save')}</button><button className="btn-soft" onClick={() => setAsk(true)}><RefreshCw size={17} aria-hidden />{tx('Make a new code')}</button></div>{d.check_qr && <details className="no-print mt-6 max-w-md"><summary className="min-h-10 cursor-pointer py-2 font-semibold text-link">{tx('Show that my card is real')}</summary><div className="card mt-2 flex flex-wrap items-center gap-5 p-5"><img src={d.check_qr} alt={tx('QR code that proves the card')} className="size-36 rounded bg-white" /><p className="min-w-[12rem] flex-1 text-[.9375rem]">{tx('Anybody can scan this second code with a phone. It shows only your name, number, voice and that you are a member.')}</p></div></details>}<p className="no-print mt-3 max-w-[60ch] text-sm text-muted">{tx('Do not share a picture of this code. If you lost your phone or a printed card, make a new code: the old one stops working at once.')}</p>
    {d.history?.length > 0 && <details className="no-print mt-4 max-w-md"><summary className="min-h-10 cursor-pointer py-2 font-semibold text-link">{tx('History of my card')}</summary><ul className="card mt-2 divide-y divide-line px-5">{d.history.map((h: any, i: number) => <li key={i} className="flex flex-wrap justify-between gap-3 py-2.5"><span>{h.kind === 'issued' ? tx('First code') : h.by_me ? tx('New code, made by you') : tx('New code, made by a leader')}</span><span className="text-sm text-muted">{day(h.at)}</span></li>)}</ul></details>}
    {ask && <Confirm text={tx('Make a new code? Printed cards with the old code will no longer work.')} yes={tx('Make a new code')} onClose={() => setAsk(false)} onYes={async () => { setData(await api('/card/renew', 'POST')); }} />}</>;
}

/** The camera reads the cards one after the other. A member number can be typed when there is no camera. */
export function CheckIn({ event, onClose }: { event: { id: string; title: string }; onClose: () => void }) {
  const tx = useTx(); const video = useRef<HTMLVideoElement>(null); const [on, setOn] = useState(false); const [err, setErr] = useState(''); const [got, setGot] = useState<any>(null); const [text, setText] = useState(''); const last = useRef({ code: '', at: 0 }); const busy = useRef(false); const [saved, setSaved] = useState(0);
  const send = async (code: string) => { if (busy.current) return; busy.current = true; try { const r = await api(`/checkin/${event.id}`, 'POST', { code }); setGot(r); setErr(''); setText(''); navigator.vibrate?.(80); } catch (e) { if (!(e as ApiError).status) { keep({ event: event.id, code, at: new Date().toISOString() }); setSaved((n) => n + 1); setText(''); setErr(''); navigator.vibrate?.(80); } else setErr((e as ApiError).message); setGot(null); } busy.current = false; };
  useEffect(() => { if (!on) return; let live = true, stream: MediaStream | undefined, timer: ReturnType<typeof setTimeout>;
    (async () => { try { const [{ default: jsQR }, s] = await Promise.all([import('jsqr'), navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } })]); stream = s; if (!live) return s.getTracks().forEach((t) => t.stop());
        const v = video.current!; v.srcObject = s; await v.play(); const c = document.createElement('canvas'); const g = c.getContext('2d', { willReadFrequently: true })!;
        const look = () => { if (!live) return; if (v.videoWidth) { const k = Math.min(1, 640 / v.videoWidth); c.width = v.videoWidth * k; c.height = v.videoHeight * k; g.drawImage(v, 0, 0, c.width, c.height); const q = jsQR(g.getImageData(0, 0, c.width, c.height).data, c.width, c.height, { inversionAttempts: 'dontInvert' });
            if (q?.data.startsWith('CIMS:') && !(q.data === last.current.code && Date.now() - last.current.at < 4000)) { last.current = { code: q.data, at: Date.now() }; send(q.data); } } timer = setTimeout(look, 220); }; look(); }
      catch { if (live) { setErr(tx('The camera cannot be used. Allow it in the browser, or type the member number.')); setOn(false); } } })();
    return () => { live = false; clearTimeout(timer); stream?.getTracks().forEach((t) => t.stop()); }; }, [on]); // eslint-disable-line
  return <Modal open onClose={onClose} title={tx('Check-in: {0}', event.title)}><div className="space-y-4">
    {on ? <video ref={video} muted playsInline aria-label={tx('Camera')} className="aspect-square w-full rounded-xl bg-navy object-cover" /> : <div className="grid aspect-[2/1] place-items-center rounded-xl bg-tint text-muted"><Camera size={40} aria-hidden /></div>}
    <button className={on ? 'btn-soft w-full' : 'btn-gold w-full'} onClick={() => { setErr(''); setOn(!on); }}>{on ? <CameraOff size={18} aria-hidden /> : <Camera size={18} aria-hidden />}{on ? tx('Stop the camera') : tx('Scan cards with the camera')}</button>
    <form className="flex flex-wrap items-end gap-2" onSubmit={(e: FormEvent) => { e.preventDefault(); if (text.trim()) send(text.trim()); }}><label className="min-w-[10rem] flex-1"><span className="label">{tx('Or type the member number')}</span><input className="input" placeholder="CI-2026-0001" value={text} onChange={(e) => setText(e.target.value)} /></label><button className="btn-soft">{tx('Record')}</button></form>
    <div aria-live="assertive">{saved > 0 && !got && !err ? <Notice kind="warn">{tx('No internet. {0} scans are kept on this phone. Send them later from the page Attendance.', saved)}</Notice> : err ? <Notice kind="bad">{err}</Notice> : got && <div className="card flex items-center gap-3 p-4"><Face p={got} /><div className="flex-1"><p className="font-semibold">{got.name}</p><p className="text-sm text-muted">{[got.section && tx(got.section), got.again && tx('Already recorded')].filter(Boolean).join(', ')}</p></div><Badge kind={got.status === 'late' ? 'warn' : 'good'}>{got.status === 'late' ? 'Late' : 'Present'}</Badge></div>}</div>{got && <p className="text-center text-muted">{tx('{0} here now', got.came)}</p>}</div></Modal>;
}
