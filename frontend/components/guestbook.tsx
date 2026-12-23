'use client';
import { useState } from 'react';
import { Send } from 'lucide-react';
import { api } from '@/lib/api';
import { day } from '@/lib/format';
import { Confirm } from './admin/fields';
import { useForm } from './forms';
import { useData, Title, Wait } from './session';
import { Check, Empty, Field, Notice, useTx } from './ui';

export function GuestForm({ events }: { events: { id: string; title_of_event: string }[] }) { const tx = useTx();
  const [consent, setConsent] = useState(false); const f = useForm('/forms/guestbook', () => ({ consent }));
  if (f.done) return <Notice kind="good">{tx('Thank you for your message. It appears here after a leader has read it.')}</Notice>;
  return <form onSubmit={(e) => { const s = e.currentTarget.elements.namedItem('event_id') as HTMLSelectElement | null; if (s) s.disabled = !s.value; f.submit(e); if (s) s.disabled = false; }} className="relative space-y-4"><input name="website" tabIndex={-1} autoComplete="off" aria-hidden className="absolute left-[-9999px]" />
    <Field label={tx('Your name')} required error={f.on('name')}>{(p) => <input {...p} name="name" autoComplete="name" className="input" maxLength={120} />}</Field><Field label={tx('Where you come from')} error={f.on('place')}>{(p) => <input {...p} name="place" className="input" maxLength={120} />}</Field>
    {events.length > 0 && <Field label={tx('Which event did you attend?')}>{(p) => <select {...p} name="event_id" className="input" defaultValue=""><option value="">{tx('None of these')}</option>{events.map((e) => <option key={e.id} value={e.id}>{e.title_of_event}</option>)}</select>}</Field>}
    <Field label={tx('Your message')} required error={f.on('note')}>{(p) => <textarea {...p} name="note" rows={4} className="input" maxLength={1500} />}</Field><Check label={tx('The choir may show my name and message on this website')} checked={consent} onChange={setConsent} required error={f.on('consent')} />
    {f.err && !['name', 'place', 'note', 'consent'].includes(f.err.field) && <Notice kind="bad">{f.general}</Notice>}<button disabled={f.busy} className="btn-gold"><Send size={18} aria-hidden />{f.busy ? tx('Sending…') : tx('Send message')}</button></form>;
}
export function GuestbookAdmin() { const tx = useTx();
  const [st, setSt] = useState('pending'); const { data, error, load } = useData<any[]>(`/admin/guestbook?status=${st}`); const [del, setDel] = useState<any>(null); const set = async (id: string, status: string) => { await api(`/admin/guestbook/${id}`, 'POST', { status }); load(); };
  return <><Title sub={tx('Messages from visitors appear on the website only after you approve them.')}>{tx('Guestbook')}</Title><select aria-label={tx('Status')} className="input mb-4 w-auto" value={st} onChange={(e) => setSt(e.target.value)}><option value="pending">{tx('Waiting for approval')}</option><option value="approved">{tx('On the website')}</option><option value="hidden">{tx('Not accepted')}</option></select>
    {!data ? <Wait error={error} /> : data.length ? <ul className="space-y-4">{data.map((g) => <li key={g.id} className="card p-5"><p className="font-semibold">{g.name}{g.place && `, ${g.place}`}</p><p className="text-sm text-muted">{day(g.created_at)}{g.event && `, ${g.event}`}</p><p className="my-3 whitespace-pre-wrap">{g.note}</p><div className="flex flex-wrap gap-2">{st !== 'approved' && <button className="btn-gold btn-sm" onClick={() => set(g.id, 'approved')}>{tx('Show on the website')}</button>}{st !== 'hidden' && <button className="btn-soft btn-sm" onClick={() => set(g.id, 'hidden')}>{tx('Do not show')}</button>}<button className="btn-bad btn-sm" onClick={() => setDel(g)}>{tx('Delete')}<span className="sr-only">: {g.name}</span></button></div></li>)}</ul> : <Empty>{tx('No messages here.')}</Empty>}
    {del && <Confirm text={tx('Delete this message? This cannot be undone.')} yes={tx('Delete')} onClose={() => setDel(null)} onYes={async () => { await set(del.id, 'deleted'); setDel(null); }} />}</>;
}
