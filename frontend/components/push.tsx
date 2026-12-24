'use client';
import { useEffect, useState } from 'react';
import { BellRing, Smartphone } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { wipe } from '@/lib/offline';
import { Notice, useTx } from './ui';

type State = 'wait' | 'none' | 'install' | 'blocked' | 'off' | 'on';
const bytes = (s: string) => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0));
const able = () => 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window;
const current = async () => (await navigator.serviceWorker.getRegistration())?.pushManager.getSubscription() ?? null;

/** Before signing out: this phone must not show the messages of the person who left. */
export async function leavePhone() { await forgetPhone(); await wipe().catch(() => {}); }
export async function forgetPhone() {
  try { const s = able() && (await current()); if (s) { await api('/push/off', 'POST', { endpoint: s.endpoint }); await s.unsubscribe(); } } catch { /* signing out goes on */ }
}

export function PhoneSwitch() {
  const tx = useTx(); const [st, setSt] = useState<State>('wait'); const [busy, setBusy] = useState(false); const [msg, setMsg] = useState<{ ok: boolean; t: string } | null>(null);
  useEffect(() => { (async () => {
    const ios = /iPad|iPhone|iPod/.test(navigator.userAgent) && !matchMedia('(display-mode: standalone)').matches;
    if (!able()) return setSt(ios ? 'install' : 'none');
    if (Notification.permission === 'denied') return setSt('blocked');
    setSt((await current().catch(() => null)) && Notification.permission === 'granted' ? 'on' : 'off');
  })(); }, []);
  const act = async (f: () => Promise<void>) => { setBusy(true); setMsg(null); try { await f(); } catch (e) { setMsg({ ok: false, t: e instanceof ApiError ? e.message : tx('This browser cannot receive notifications from CIMS.') }); } setBusy(false); };
  const on = () => act(async () => {
    if ((await Notification.requestPermission()) !== 'granted') return setSt(Notification.permission === 'denied' ? 'blocked' : 'off');
    const { key } = await api<{ key: string }>('/push/key'); const reg = await navigator.serviceWorker.ready;
    const old = await reg.pushManager.getSubscription(); if (old) await old.unsubscribe(); // the key of the website may have changed
    const { endpoint, keys } = (await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: bytes(key) })).toJSON();
    await api('/push', 'POST', { endpoint, keys }); setSt('on'); setMsg({ ok: true, t: tx('This device now receives your notifications.') });
  });
  const off = () => act(async () => { await forgetPhone(); setSt('off'); });
  const test = () => act(async () => { await api('/push/test', 'POST'); setMsg({ ok: true, t: tx('Sent. It arrives in a few seconds.') }); });
  return <section className="card max-w-xl p-5"><h2 className="flex items-center gap-2.5 text-xl"><Smartphone size={20} aria-hidden />{tx('Notifications on this phone or computer')}</h2>
    <p className="mb-4 mt-1 text-[.9375rem] text-muted">{tx('They arrive also when CIMS is closed. Only a short title is shown, because others can see your screen.')}</p>
    {st === 'none' && <Notice>{tx('This browser cannot receive notifications. Try Chrome, Edge or Firefox.')}</Notice>}
    {st === 'install' && <Notice>{tx('On an iPhone, install CIMS first: Share, then Add to Home Screen. Then open CIMS from the home screen and come back here.')}</Notice>}
    {st === 'blocked' && <Notice kind="warn">{tx('Notifications are blocked for this website. Allow them in the settings of your browser, then open this page again.')}</Notice>}
    {st === 'off' && <button className="btn-gold" disabled={busy} onClick={on}><BellRing size={18} aria-hidden />{busy ? tx('Please wait…') : tx('Turn on notifications')}</button>}
    {st === 'on' && <div className="flex flex-wrap gap-3"><button className="btn-soft" disabled={busy} onClick={test}>{tx('Send me a test')}</button><button className="btn-soft" disabled={busy} onClick={off}>{tx('Turn off on this device')}</button></div>}
    <div aria-live="polite">{msg && <div className="mt-4"><Notice kind={msg.ok ? 'good' : 'bad'}>{msg.t}</Notice></div>}</div></section>;
}
