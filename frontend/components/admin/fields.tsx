'use client';
import { Goto } from './goto';
import { Write } from './write';
import { useEffect, useRef, useState, type FormEvent } from 'react';
import {ArrowDown, ArrowLeft, ArrowRight, ArrowUp, ImagePlus, Plus, Trash2, Upload} from 'lucide-react';
import { api, ApiError, shrink } from '@/lib/api';
import { fromLocalInput, toLocalInput } from '@/lib/format';
import { SEASONS } from '@/lib/themes';
import type { Media } from '@/lib/types';
import { useData, Wait } from '../session';
import { Check, Empty, Field, Modal, Notice, Pic, useSite, useTx } from '../ui';

export type F = { k: string; label: string; type?: 'text' | 'area' | 'markdown' | 'number' | 'bool' | 'select' | 'date' | 'datetime' | 'image' | 'color' | 'range' | 'list' | 'highlights' | 'links' | 'images' | 'remote' | 'season' | 'code' | 'goto' | 'button'; more?: boolean; hint?: string; req?: boolean; options?: [string, string][]; max?: number; half?: boolean; dyn?: 'video_groups'; cat?: string; focal?: boolean; remote?: string; fallback?: string };
type V = Record<string, any>;

/* ---------- upload and choose ---------- */
export function UploadButton({ cat, onDone, label = 'Upload a picture', many }: { cat: string; onDone: (m: Media) => void; label?: string; many?: boolean }) { const tx = useTx();
  const [busy, setBusy] = useState(''); const [err, setErr] = useState('');
  const pick = async (files: FileList | null) => { setErr('');
    for (const [i, file] of [...(files ?? [])].entries()) { setBusy(tx('Uploading {0} of {1}…', i + 1, files!.length));
      try { const f = new FormData(); f.append('file', await shrink(file)); f.append('category', cat); f.append('title', file.name.replace(/\.\w+$/, '').slice(0, 150)); onDone(await api('/admin/media', 'POST', f)); } catch (e) { setErr(`${file.name}: ${(e as ApiError).message}`); } }
    setBusy(''); };
  return <div><label className={`btn-gold cursor-pointer focus-within:outline-3 focus-within:outline-offset-2 focus-within:outline-navy ${busy ? 'opacity-60' : ''}`}><Upload size={18} aria-hidden />{busy || tx(label)}<input type="file" accept="image/jpeg,image/png,image/webp" multiple={many} disabled={!!busy} className="sr-only" onChange={(e) => { pick(e.target.files); e.target.value = ''; }} /></label>{err && <p role="alert" className="mt-1.5 text-sm font-medium text-bad">{err}</p>}</div>;
}
function Picker({ cat, onPick, onClose }: { cat: string; onPick: (m: Media) => void; onClose: () => void }) { const tx = useTx();
  const { data, error } = useData<{ items: Media[] }>('/admin/media');
  return <Modal open onClose={onClose} title={tx('Choose a picture')} wide><div className="mb-4"><UploadButton cat={cat} onDone={onPick} label={tx('Upload a new picture')} /></div>
    {!data ? <Wait error={error} /> : data.items.length ? <ul className="grid grid-cols-2 gap-3 sm:grid-cols-4">{data.items.map((m) => <li key={m.id}><button type="button" onClick={() => onPick(m)} className="w-full rounded-lg border border-line p-1.5 text-left hover:border-gold"><Pic media={m} sizes="180px" className="aspect-[4/3] w-full rounded bg-tint object-contain" /><span className="mt-1 block truncate text-sm">{m.title}</span></button></li>)}</ul> : <Empty>{tx('There are no pictures yet. Upload the first one.')}</Empty>}</Modal>;
}
/** Several pictures: upload many at once, put them in order, take one away. */
export function ImagesField({ f, v, set, images }: { f: F; v: V; set: (p: V) => void; images: Record<string, Media> }) { const tx = useTx();
  const [open, setOpen] = useState(false); const [mine, setMine] = useState<Record<string, Media>>(images); const ids: string[] = v[f.k] ?? []; const now = useRef(ids); now.current = ids; const most = f.max ?? 12;
  const add = (m: Media) => { setMine((o) => ({ ...o, [m.id]: m })); if (!now.current.includes(m.id) && now.current.length < most) { now.current = [...now.current, m.id]; set({ [f.k]: now.current }); } };
  const swap = (i: number, j: number) => { const b = [...ids]; [b[i], b[j]] = [b[j], b[i]]; set({ [f.k]: b }); };
  return <fieldset><legend className="label">{tx(f.label)}</legend>{f.hint && <p className="mb-2.5 text-sm text-muted">{tx(f.hint)}</p>}
    {ids.length > 0 && <ol className="mb-3 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">{ids.map((id, i) => <li key={id} className="overflow-hidden rounded-xl border border-line"><div className="relative">{mine[id] ? <Pic media={mine[id]} sizes="220px" className="aspect-[16/10] w-full object-cover" /> : <div className="grid aspect-[16/10] place-items-center bg-tint px-2 text-center text-sm text-muted">{tx('This picture was deleted')}</div>}<span className="absolute left-2 top-2 grid size-7 place-items-center rounded-full bg-navy text-sm font-bold text-gold">{i + 1}</span></div>
      <div className="flex justify-between"><button type="button" aria-label={tx('Move picture {0} forward', i + 1)} disabled={!i} onClick={() => swap(i, i - 1)} className="grid size-11 place-items-center disabled:opacity-30"><ArrowLeft size={18} /></button><button type="button" aria-label={tx('Move picture {0} back', i + 1)} disabled={i === ids.length - 1} onClick={() => swap(i, i + 1)} className="grid size-11 place-items-center disabled:opacity-30"><ArrowRight size={18} /></button><button type="button" aria-label={tx('Remove picture {0}', i + 1)} onClick={() => set({ [f.k]: ids.filter((x) => x !== id) })} className="grid size-11 place-items-center text-bad"><Trash2 size={18} /></button></div></li>)}</ol>}
    {ids.length < most ? <div className="flex flex-wrap items-start gap-2.5"><UploadButton cat={f.cat ?? 'general'} many label="Upload pictures" onDone={add} /><button type="button" className="btn-soft" onClick={() => setOpen(true)}>{tx('Choose from the library')}</button></div> : <p className="text-sm text-muted">{tx('There can be up to {0} pictures here.', most)}</p>}
    {open && <Picker cat={f.cat ?? 'general'} onClose={() => setOpen(false)} onPick={(m) => { add(m); setOpen(false); }} />}</fieldset>;
}
export function ImageField({ f, v, set, image }: { f: F; v: V; set: (p: V) => void; image: Media | null }) { const tx = useTx();
  const [open, setOpen] = useState(false); const [m, setM] = useState(image);
  useEffect(() => { if (!v[f.k]) setM(null); else if (image && image.id === v[f.k]) setM(image); }, [v[f.k], image]); // eslint-disable-line
  const fb = v.fallback_image || f.fallback;
  return <div><span className="label">{tx(f.label)}</span>
    {(m || fb) ? <div className={`relative max-w-xl overflow-hidden rounded-lg border border-line ${f.cat === 'logo' ? 'bg-navy p-4' : ''}`} onClick={f.focal ? (e) => { const r = e.currentTarget.getBoundingClientRect(); set({ focal_x: Math.round(((e.clientX - r.left) / r.width) * 100), focal_y: Math.round(((e.clientY - r.top) / r.height) * 100) }); } : undefined} style={f.focal ? { cursor: 'crosshair' } : undefined}>
      <Pic media={m} fallback={fb} sizes="576px" className={f.cat === 'logo' ? 'mx-auto h-28 object-contain' : 'h-auto w-full'} />{f.focal && <span aria-hidden className="pointer-events-none absolute size-7 -translate-x-1/2 -translate-y-1/2 rounded-full border-4 border-gold bg-navy/50" style={{ left: `${v.focal_x}%`, top: `${v.focal_y}%` }} />}</div>
      : <div className="grid h-32 max-w-xl place-items-center rounded-lg border border-dashed border-line text-muted"><ImagePlus aria-hidden /></div>}
    <div className="mt-2.5 flex flex-wrap gap-2"><button type="button" className="btn-soft btn-sm" onClick={() => setOpen(true)}>{m ? tx('Change picture') : tx('Choose picture')}</button>{m && <button type="button" className="btn-bad btn-sm" onClick={() => { setM(null); set({ [f.k]: null }); }}>{tx('Remove')}{fb ? tx(', use the built-in one') : ''}</button>}</div>
    {f.focal && <p className="mt-1.5 text-sm text-muted">{tx('Click the most important point of the picture, such as a face. It stays visible on every screen size.')}</p>}{f.hint && <p className="mt-1.5 text-sm text-muted">{tx(f.hint)}</p>}
    {open && <Picker cat={f.cat ?? 'general'} onClose={() => setOpen(false)} onPick={(x) => { setM(x); set({ [f.k]: x.id }); setOpen(false); }} />}</div>;
}

const ICONS = ['music', 'users', 'heart', 'trophy', 'book', 'calendar', 'star', 'mic', 'church', 'sparkles', 'globe'];
function Items({ f, v, set }: { f: F; v: V; set: (p: V) => void }) { const tx = useTx();
  const a: any[] = v[f.k] ?? []; const hi = f.type === 'highlights'; const li = f.type === 'links';
  const up = (x: any[]) => set({ [f.k]: x }); const swap = (i: number, j: number) => { const b = [...a]; [b[i], b[j]] = [b[j], b[i]]; up(b); };
  return <fieldset><legend className="label">{tx(f.label)}</legend><ul className="space-y-2">{a.map((x, i) => <li key={i} className="flex flex-wrap items-center gap-2">
    {li ? <><input aria-label={`${tx('Name of the network')} ${i + 1}`} placeholder={tx('Name of the network')} value={x.title} maxLength={30} onChange={(e) => up(a.map((y, j) => j === i ? { ...y, title: e.target.value } : y))} className="input w-44 grow sm:grow-0" /><input aria-label={`${tx('Link')} ${i + 1}`} placeholder={tx('Paste the link here')} value={x.url} maxLength={1500} onChange={(e) => up(a.map((y, j) => j === i ? { ...y, url: e.target.value } : y))} className="input min-w-44 flex-1" /></> : hi ? <><select aria-label={tx('Icon')} value={x.icon} onChange={(e) => up(a.map((y, j) => j === i ? { ...y, icon: e.target.value } : y))} className="input w-32">{ICONS.map((o) => <option key={o}>{o}</option>)}</select>
      {(['title', 'text'] as const).map((k) => <input key={k} aria-label={k === 'title' ? tx('Title') : tx('Text')} placeholder={k === 'title' ? tx('Title') : tx('Text')} value={x[k]} onChange={(e) => up(a.map((y, j) => j === i ? { ...y, [k]: e.target.value } : y))} className="input min-w-32 flex-1" />)}<Goto label={tx('Opens the page')} value={x.url} set={(url) => up(a.map((y, j) => j === i ? { ...y, url } : y))} /></>
      : <input aria-label={`${f.label} ${i + 1}`} value={x} maxLength={80} onChange={(e) => up(a.map((y, j) => j === i ? e.target.value : y))} className="input flex-1" />}
    <button type="button" aria-label={tx('Move up')} disabled={!i} onClick={() => swap(i, i - 1)} className="grid size-11 place-items-center"><ArrowUp size={18} /></button><button type="button" aria-label={tx('Move down')} disabled={i === a.length - 1} onClick={() => swap(i, i + 1)} className="grid size-11 place-items-center"><ArrowDown size={18} /></button><button type="button" aria-label={tx('Remove')} onClick={() => up(a.filter((_, j) => j !== i))} className="grid size-11 place-items-center text-bad"><Trash2 size={18} /></button></li>)}</ul>
    {a.length < (f.max ?? 8) && <button type="button" onClick={() => up([...a, li ? { title: '', url: '' } : hi ? { icon: 'music', title: '', text: '', url: '' } : ''])} className="btn-soft btn-sm mt-2.5"><Plus size={16} aria-hidden />{tx('Add')}</button>}{f.hint && <p className="mt-1.5 text-sm text-muted">{tx(f.hint)}</p>}</fieldset>;
}
function Remote({ f, p, v, set }: { f: F; p: any; v: V; set: (x: V) => void }) { const tx = useTx();
  const { data } = useData<any>(f.remote!); const list: any[] = data?.items ?? data?.people ?? data ?? [];
  return <select {...p} value={v[f.k] ?? ''} onChange={(e) => set({ [f.k]: e.target.value || null })} className="input"><option value="">{tx(f.options?.[0]?.[1] ?? 'None')}</option>{list.map((x) => <option key={x.id} value={x.id}>{x.full_name ?? x.name}</option>)}</select>;
}

/* ---------- one form for every kind of content ---------- */
export function Editor({ fields, value, onSave, saveLabel = 'Save', images = {}, onDirty }: { fields: F[]; value: V; onSave: (v: V) => Promise<unknown>; saveLabel?: string; images?: Record<string, Media>; onDirty?: () => void }) { const tx = useTx();
  const { timezone: tz, video_groups: { items: groups } } = useSite().site;
  const [v, setV] = useState<V>(value); const [busy, setBusy] = useState(false); const [err, setErr] = useState<ApiError | null>(null); const [ok, setOk] = useState(false); const [dirty, setDirty] = useState(false);
  useEffect(() => { if (!dirty) return; const w = (e: BeforeUnloadEvent) => e.preventDefault(); addEventListener('beforeunload', w); return () => removeEventListener('beforeunload', w); }, [dirty]);
  const set = (p: V) => { setV((o) => ({ ...o, ...p })); setOk(false); setDirty(true); onDirty?.(); };
  const submit = async (e: FormEvent) => { e.preventDefault(); setBusy(true); setErr(null); try { await onSave(v); setOk(true); setDirty(false); } catch (x) { setErr(x as ApiError); } setBusy(false); };
  const known = fields.some((f) => f.k === err?.field);
  const draw = (f: F) => { const wide = f.half ? '' : 'sm:col-span-2'; const e = err?.field === f.k ? err.message : undefined;
    if (f.type === 'image') return <div key={f.k} className={wide}><ImageField f={f} v={v} set={set} image={images[f.k] ?? null} />{e && <p className="text-sm text-bad">{e}</p>}</div>;
    if (f.type === 'button') return v[f.k] ? <div key={f.k} className="flex flex-wrap items-center gap-3 rounded-lg bg-tint p-3 sm:col-span-2"><p>{tx('This article has a button: {0}', v.link_label ? tx(v.link_label) : tx('Open the form'))}</p><button type="button" className="btn-soft btn-sm" onClick={() => set({ [f.k]: '', link_label: '' })}>{tx('Remove the button')}</button></div> : null;
    if (f.type === 'images') return <div key={f.k} className={wide}><ImagesField f={f} v={v} set={set} images={images} />{e && <p role="alert" className="mt-1 text-sm font-medium text-bad">{e}</p>}</div>;
    if (f.type === 'list' || f.type === 'highlights' || f.type === 'links') return <div key={f.k} className={wide}><Items f={f} v={v} set={set} />{e && <p role="alert" className="mt-1 text-sm font-medium text-bad">{e}</p>}</div>;
    if (f.type === 'season') return <div key={f.k} className={wide}><span className="label">{tx(f.label)}</span><div className="flex flex-wrap gap-2.5">{SEASONS.map(([n, a, b]) => <button key={n} type="button" aria-pressed={v.navy === a && v.gold === b} onClick={() => set({ navy: a, gold: b })} className="flex min-h-11 items-center gap-2.5 rounded-full border-2 border-line py-1 pl-1.5 pr-4 font-semibold aria-pressed:border-ink"><span className="flex"><span className="size-8 rounded-l-full" style={{ background: a }} /><span className="size-8 rounded-r-full" style={{ background: b }} /></span>{tx(n)}</button>)}</div></div>;
    if (f.type === 'bool') return <div key={f.k} className={wide}><Check label={<>{tx(f.label)}{f.hint && <span className="block text-sm text-muted">{tx(f.hint)}</span>}</>} checked={!!v[f.k]} onChange={(x) => set({ [f.k]: x })} /></div>;
    return <div key={f.k} className={wide}><Field label={f.type === 'range' ? `${tx(f.label)}: ${v[f.k]}%` : f.label} hint={f.hint} required={f.req} error={e}>{(p) => {
      const c = { ...p, value: v[f.k] ?? '', onChange: (x: any) => set({ [f.k]: x.target.value }), className: 'input', maxLength: f.max };
      switch (f.type) {
        case 'area': return <textarea {...c} rows={3} />;
        case 'code': return <textarea {...c} rows={14} spellCheck={false} className={`${c.className} font-mono text-sm`} />;
        case 'markdown': return <Write {...p} maxLength={f.max} value={v[f.k] ?? ''} set={(x) => set({ [f.k]: x })} />;
        case 'goto': return <Goto id={p.id} value={v[f.k] ?? ''} set={(x) => set({ [f.k]: x })} />;
        case 'select': return <select {...c}>{(f.dyn ? groups.map((g): [string, string] => [g.key, g.name]) : f.options!).map(([k, l]) => <option key={k} value={k}>{tx(l)}</option>)}</select>;
        case 'remote': return <Remote f={f} p={p} v={v} set={set} />;
        case 'number': return <input {...c} type="number" onChange={(x) => set({ [f.k]: x.target.value === '' ? (f.req ? 0 : null) : Number(x.target.value) })} />;
        case 'range': return <input {...p} type="range" min={0} max={100} value={v[f.k]} onChange={(x) => set({ [f.k]: Number(x.target.value) })} className="h-11 w-full accent-[var(--gold)]" />;
        case 'date': return <input {...c} type="date" onChange={(x) => set({ [f.k]: x.target.value || null })} />;
        case 'datetime': return <input {...c} type="datetime-local" value={toLocalInput(v[f.k], tz)} onChange={(x) => set({ [f.k]: fromLocalInput(x.target.value, tz) })} />;
        case 'color': return <div className="flex gap-2"><input type="color" aria-label={tx(f.label)} value={v[f.k]} onChange={c.onChange} className="h-11 w-14 rounded border border-line" /><input {...c} /></div>;
        default: return <input {...c} />;
      } }}</Field></div>; 
  };
  return <form onSubmit={submit} className="grid gap-5 sm:grid-cols-2">{fields.filter((f) => !f.more).map((f) => draw(f))}{fields.some((f) => f.more) && <details className="rounded-xl border border-line sm:col-span-2" open={fields.some((f) => f.more && f.k === err?.field) || undefined}><summary className="min-h-11 px-4 py-3 font-semibold">{tx('More choices (not needed)')}</summary><div className="grid gap-5 px-4 pb-5 pt-2 sm:grid-cols-2">{fields.filter((f) => f.more).map((f) => draw(f))}</div></details>}
    <div className="flex flex-wrap items-center gap-4 sm:col-span-2"><button disabled={busy} className="btn-gold">{busy ? tx('Saving…') : tx(saveLabel)}</button>{ok && <span role="status" className="font-semibold text-good">{tx('Saved. It is live now.')}</span>}{dirty && !busy && <span className="text-sm text-muted">{tx('You have unsaved changes.')}</span>}</div>
    {err && !known && <div className="sm:col-span-2"><Notice kind="bad">{err.message}</Notice></div>}</form>;
}

export function Confirm({ text, yes, onYes, onClose }: { text: string; yes: string; onYes: () => Promise<unknown>; onClose: () => void }) { const tx = useTx();
  const [busy, setBusy] = useState(false); const [err, setErr] = useState('');
  return <Modal open onClose={onClose} title={tx('Please confirm')}><p>{tx(text)}</p>{err && <div className="mt-3"><Notice kind="bad">{err}</Notice></div>}<div className="mt-5 flex justify-end gap-3"><button className="btn-soft" onClick={onClose}>{tx('Keep it')}</button><button disabled={busy} className="btn-bad" onClick={async () => { setBusy(true); try { await onYes(); onClose(); } catch (e) { setErr((e as ApiError).message); setBusy(false); } }}>{tx(yes)}</button></div></Modal>;
}
export function Settings({ group, fields }: { group: string; fields: F[] }) {
  const { data, error } = useData<V>(`/admin/settings/${group}`);
  if (!data) return <Wait error={error} />;
  const { _images, _pictures, ...v } = data; const images = { ..._pictures, ...Object.fromEntries(fields.filter((f) => f.type === 'image' && v[f.k]).map((f) => [f.k, _images[v[f.k]]]).filter(([, m]) => m)) };
  return <Editor key={group} fields={fields} value={v} images={images} onSave={(x) => api(`/admin/settings/${group}`, 'PUT', x)} />;
}
