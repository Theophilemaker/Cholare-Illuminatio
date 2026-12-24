'use client';
import { useState } from 'react';
import { api } from '@/lib/api';
import { when } from '@/lib/format';
import { useData, Title, Wait } from './session';
import { Badge, Empty, Modal, useSite, useTx } from './ui';
import { FormModal } from './work';

/** After each activity: what members thought, and what the leaders write down for the next time. */
export function Evaluations() {
  const tx = useTx(); const tz = useSite().site.timezone; const { data, error, load } = useData<any[]>('/events/evaluations'); const [open, setOpen] = useState<string | null>(null);
  return <><Title sub={tx('Write down what went well and what to improve. Members who were present can answer for 30 days, without their name.')}>{tx('Evaluation of activities')}</Title>
    {!data ? <Wait error={error} /> : data.length ? <ul className="card divide-y divide-line">{data.map((e) => <li key={e.id} className="flex flex-wrap items-center gap-x-4 gap-y-2 p-4"><div className="min-w-[min(13rem,100%)] flex-1"><p className="font-semibold">{e.title}</p><p className="text-sm text-muted">{when(e.starts_at, tz)}. {tx('Answers: {0}', e.answers)}</p></div><Badge kind={e.reviewed ? 'good' : 'warn'}>{e.reviewed ? 'Evaluated' : 'Not evaluated'}</Badge><button className="btn-soft btn-sm" onClick={() => setOpen(e.id)}>{tx('Open')}<span className="sr-only"> {e.title}</span></button></li>)}</ul> : <Empty>{tx('No past activities.')}</Empty>}
    {open && <One id={open} onClose={() => setOpen(null)} onSaved={load} />}</>;
}
function One({ id, onClose, onSaved }: { id: string; onClose: () => void; onSaved: () => void }) {
  const tx = useTx(); const { data: d, error } = useData<any>(`/events/${id}/evaluation`);
  if (!d) return <Modal open onClose={onClose} title={tx('Evaluation')}><Wait error={error} /></Modal>;
  return <FormModal title={d.title} fields={[]} start={d.review} onClose={onClose} save={async (v) => { await api(`/events/${id}/evaluation`, 'PUT', v); onSaved(); }}>{({ T }) => <><section className="rounded-xl bg-tint p-4"><h3 className="font-semibold">{tx('What members thought')}</h3>{d.average === null ? <p className="text-[.9375rem]">{tx('Answers: {0}', d.answers)}. {tx('The result appears when at least three people have answered.')}</p> : <><p>{tx('{0} of 5, from {1} answers', d.average, d.answers)}</p><ul className="mt-2 list-disc space-y-1 pl-5">{d.comments.map((c: string, i: number) => <li key={i} className="whitespace-pre-wrap">{c}</li>)}</ul></>}</section>
    {T('went_well', tx('What went well'), { rows: 3, maxLength: 4000 })}{T('to_improve', tx('What to improve'), { rows: 3, maxLength: 4000 })}{T('next_steps', tx('Next steps'), { rows: 3, maxLength: 4000 })}</>}</FormModal>;
}
