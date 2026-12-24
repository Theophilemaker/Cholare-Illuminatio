'use client';
import { useState } from 'react';
import { FileText, Paperclip, Trash2 } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { Confirm } from './admin/fields';
import { size } from './documents';
import { useData } from './session';
import { Modal, useTx } from './ui';

/** The files of one activity, meeting or task. It shows nothing when there is no file and the person may not add one. */
export function Files({ kind, id, plain }: { kind: 'event' | 'meeting' | 'task' | 'travel'; id: string; plain?: boolean }) {
  const tx = useTx(); const { data: d, setData } = useData<{ can_add: boolean; items: any[] }>(`/files/${kind}/${id}`); const [busy, setBusy] = useState(false); const [err, setErr] = useState(''); const [del, setDel] = useState<any>(null);
  if (!d || (!d.can_add && !d.items.length)) return null;
  const add = async (f?: File) => { if (!f) return; setBusy(true); setErr(''); try { const b = new FormData(); b.append('file', f); setData(await api(`/files/${kind}/${id}`, 'POST', b)); } catch (e) { setErr((e as ApiError).message); } setBusy(false); };
  return <section className={plain ? 'mt-3' : ''}><div className="mb-1 flex flex-wrap items-center gap-3"><h3 className={plain ? 'font-sans text-[.9375rem] font-semibold' : 'text-xl'}>{tx('Files')}</h3>{d.can_add && <label className="btn-soft btn-sm no-print cursor-pointer focus-within:outline-3 focus-within:outline-offset-2 focus-within:outline-link"><Paperclip size={15} aria-hidden />{busy ? tx('Saving…') : tx('Add a file')}<input type="file" className="sr-only" disabled={busy} accept=".pdf,.docx,.xlsx,.pptx,.jpg,.jpeg,.png" onChange={(e) => { add(e.target.files?.[0]); e.target.value = ''; }} /></label>}</div>
    {err && <p role="alert" className="text-sm font-medium text-bad">{err}</p>}
    {d.items.length ? <ul className="divide-y divide-line">{d.items.map((a) => <li key={a.id} className="flex items-center gap-3 py-1.5"><FileText size={18} className="shrink-0 text-link" aria-hidden /><span className="min-w-0 flex-1"><a href={`/api/attachments/${a.id}`} target="_blank" rel="noopener" className="link break-words">{a.name}</a><span className="text-sm text-muted"> {size(a.size)}{a.by && `, ${a.by}`}</span></span>{a.can_delete && <button aria-label={tx('Delete {0}', a.name)} onClick={() => setDel(a)} className="no-print grid size-10 place-items-center rounded-lg text-bad hover:bg-tint"><Trash2 size={17} /></button>}</li>)}</ul> : <p className="text-sm text-muted">{tx('PDF, Word, Excel, PowerPoint or a picture, up to 4 MB.')}</p>}
    {del && <Confirm text={tx('Delete “{0}”?', del.name)} yes={tx('Delete')} onClose={() => setDel(null)} onYes={async () => { setData(await api(`/attachments/${del.id}`, 'DELETE')); }} />}</section>;
}
export const FilesModal = ({ kind, id, title, onClose }: { kind: 'event' | 'meeting' | 'task'; id: string; title: string; onClose: () => void }) => <Modal open wide onClose={onClose} title={title}><Files kind={kind} id={id} plain /></Modal>;
