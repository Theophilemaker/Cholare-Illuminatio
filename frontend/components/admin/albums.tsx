'use client';
import { useState, type FormEvent } from 'react';
import { Images, Pencil, Trash2, Upload } from 'lucide-react';
import { api, ApiError, shrink } from '@/lib/api';
import { day } from '@/lib/format';
import type { Album, Media } from '@/lib/types';
import { Wait } from '../session';
import { Field, Modal, Notice, useTx } from '../ui';
import { Confirm } from './fields';

type Props = { list: Album[] | null | undefined; error: any; onChange: () => void; onShow: (id: string) => void };
/** What happened: one title, date and place for all pictures of a Mass, a concert or a journey. */
export function AlbumList({ list, error, onChange, onShow }: Props) {
  const tx = useTx(); const [open, setOpen] = useState<Album | 'new' | null>(null); const [del, setDel] = useState<Album | null>(null);
  return <section className="card p-5"><div className="flex flex-wrap items-center gap-4"><div className="min-w-[min(16rem,100%)] flex-1"><h2 className="text-2xl">{tx('What happened? Pictures in groups')}</h2><p className="mt-1 text-[.9375rem] text-muted">{tx('Write one title, date and place, then choose all pictures of that day. The gallery shows them together.')}</p></div><button className="btn-gold" onClick={() => setOpen('new')}><Upload size={18} aria-hidden />{tx('Upload pictures of an event')}</button></div>
    {!list ? <Wait error={error} /> : list.length > 0 && <ul className="mt-5 grid gap-4 md:grid-cols-2 xl:grid-cols-3">{list.map((a) => <li key={a.id} className="flex gap-3 rounded-xl border border-line p-3">{a.cover ? <img src={`/api/media/${a.cover}/320`} alt="" loading="lazy" className="size-24 shrink-0 rounded-lg object-cover" /> : <span className="grid size-24 shrink-0 place-items-center rounded-lg bg-tint text-muted"><Images aria-hidden /></span>}
      <div className="min-w-0 flex-1"><h3 className="font-sans text-base font-semibold leading-snug [overflow-wrap:anywhere]">{a.title}</h3><p className="text-sm text-muted">{[a.happened_on && day(a.happened_on, tx.lang), a.place].filter(Boolean).join(', ')}</p><button className="link py-1.5 text-sm" onClick={() => onShow(a.id)}>{tx('{0} pictures', a.count ?? 0)}</button>
        <div className="flex justify-between"><button className="link flex min-h-10 items-center gap-1.5 text-sm" onClick={() => setOpen(a)}><Pencil size={15} aria-hidden />{tx('Edit or add pictures')}</button><button aria-label={tx('Delete the group {0}', a.title)} className="grid size-10 place-items-center text-bad" onClick={() => setDel(a)}><Trash2 size={17} /></button></div></div></li>)}</ul>}
    {open && <Edit a={open === 'new' ? null : open} onClose={() => setOpen(null)} onChange={onChange} />}
    {del && <Confirm text={tx('Delete the group “{0}”? The pictures stay, and each one keeps the title, date and place.', del.title)} yes={tx('Delete')} onClose={() => setDel(null)} onYes={async () => { await api(`/admin/albums/${del.id}`, 'DELETE'); onChange(); }} />}</section>;
}
function Edit({ a, onClose, onChange }: { a: Album | null; onClose: () => void; onChange: () => void }) {
  const tx = useTx(); const [me, setMe] = useState(a); const [files, setFiles] = useState<File[]>([]); const [busy, setBusy] = useState(''); const [err, setErr] = useState(''); const [bad, setBad] = useState<string[]>([]); const [done, setDone] = useState(0);
  const save = async (e: FormEvent<HTMLFormElement>) => { e.preventDefault(); const words = Object.fromEntries(new FormData(e.currentTarget)); delete words.files; setErr(''); setBad([]); setBusy(tx('Saving…'));
    let to: Album; try { to = await api<Album>(me ? `/admin/albums/${me.id}` : '/admin/albums', me ? 'PUT' : 'POST', words); setMe(to); } catch (x) { setErr((x as ApiError).message); setBusy(''); return; }
    const left: File[] = [], why: string[] = []; let n = 0;
    for (const [i, file] of files.entries()) { setBusy(tx('Uploading {0} of {1}…', i + 1, files.length)); try { const f = new FormData(); f.append('file', await shrink(file)); f.append('category', 'event'); f.append('album_id', to.id); await api<Media>('/admin/media', 'POST', f); n++; } catch (x) { left.push(file); why.push(`${file.name}: ${(x as ApiError).message}`); } }
    setBusy(''); setDone((d) => d + n); onChange(); if (!left.length) onClose(); else { setFiles(left); setBad(why); } };
  return <Modal open wide title={a ? tx('Edit or add pictures') : tx('Upload pictures of an event')} onClose={() => { if (!busy) onClose(); }}><form onSubmit={save} className="space-y-4">
    <Field label={tx('What happened?')} required hint={tx('This is the title above the pictures. For example: Easter Mass at Saint Dominique')}>{(p) => <input {...p} name="title" defaultValue={a?.title} maxLength={160} className="input" />}</Field>
    <div className="grid gap-4 sm:grid-cols-3"><Field label={tx('Date')}>{(p) => <input {...p} type="date" name="happened_on" defaultValue={a?.happened_on ?? ''} className="input" />}</Field><Field label={tx('Place')}>{(p) => <input {...p} name="place" defaultValue={a?.place} maxLength={160} className="input" />}</Field><Field label={tx('Photographer')}>{(p) => <input {...p} name="credit" defaultValue={a?.credit} maxLength={120} className="input" />}</Field></div>
    <Field label={tx('Description')} hint={tx('Two or three sentences are enough: who came, what the choir did, and why the day was special.')}>{(p) => <textarea {...p} name="description" rows={3} defaultValue={a?.description} maxLength={3000} className="input" />}</Field>
    <div><span className="label">{tx('Pictures')}</span><label className="btn-soft cursor-pointer focus-within:outline-3 focus-within:outline-offset-2"><Images size={18} aria-hidden />{tx('Choose pictures')}<input type="file" name="files" multiple accept="image/jpeg,image/png,image/webp" disabled={!!busy} className="sr-only" onChange={(e) => setFiles([...(e.target.files ?? [])])} /></label><p className="mt-1.5 text-sm text-muted">{files.length ? tx('{0} pictures chosen', files.length) : tx('You can choose many pictures at once.')}</p></div>
    {done > 0 && bad.length > 0 && <Notice kind="good">{tx('{0} pictures were uploaded.', done)}</Notice>}{bad.length > 0 && <Notice kind="bad"><span className="block font-semibold">{tx('These pictures were not uploaded. Press the button to try them again.')}</span>{bad.map((b) => <span key={b} className="block">{b}</span>)}</Notice>}{err && <Notice kind="bad">{err}</Notice>}
    <button className="btn-gold" disabled={!!busy}>{busy || (files.length ? tx('Save and upload') : tx('Save'))}</button></form></Modal>;
}
