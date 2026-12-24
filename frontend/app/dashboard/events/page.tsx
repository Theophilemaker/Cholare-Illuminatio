'use client';
import { useState } from 'react';
import { Title, useData, Wait } from '@/components/session';
import { Badge, Empty, useSite, useTx } from '@/components/ui';
import { when as fmt } from '@/lib/format';
import { FormModal, Select } from '@/components/work';
import { Files } from '@/components/files';
import { MyPoints } from '@/components/checklist';
import { api, ApiError } from '@/lib/api';
const MARK: Record<string, string> = { present: 'Present', late: 'Late', excused: 'Excused', absent: 'Absent' };
export default function Events() { const tx = useTx();
  const [w, setW] = useState('upcoming'); const { data, error, load } = useData<any[]>(`/member/events?when=${w}`); const tz = useSite().site.timezone;
  return <><Title action={<select aria-label={tx('Period')} value={w} onChange={(e) => setW(e.target.value)} className="input w-auto"><option value="upcoming">{tx('Coming up')}</option><option value="past">{tx('Past')}</option></select>}>{tx('Events and rehearsals')}</Title>
    {!data ? <Wait error={error} /> : data.length ? <ul className="card divide-y divide-line">{data.map((e) => <li key={e.id} className="p-5"><div className="flex flex-wrap items-center gap-2"><h2 className="text-xl">{e.title}</h2>{e.status === 'cancelled' && <Badge kind="bad">{tx('Cancelled')}</Badge>}{e.my_attendance && <Badge kind={e.my_attendance === 'absent' ? 'bad' : 'good'}>{MARK[e.my_attendance]}</Badge>}</div><p className="text-muted">{fmt(e.starts_at, tz)}{e.venue && `, ${e.venue}`}</p>{(e.description || e.summary) && <p className="mt-2 whitespace-pre-wrap">{e.description || e.summary}</p>}{e.checklist?.length > 0 && <MyPoints id={e.id} rows={e.checklist} onDone={load} />}<Files kind="event" id={e.id} plain />{w === 'upcoming' && e.status === 'published' && <Reply e={e} onDone={load} />}{w === 'past' && e.my_attendance && e.my_attendance !== 'present' && <Wrong e={e} onDone={load} />}{w === 'past' && ['present', 'late'].includes(e.my_attendance) && <Rate e={e} onDone={load} />}</li>)}</ul> : <Empty>{w === 'past' ? tx('No past activities.') : tx('No activities are planned yet.')}</Empty>}</>;
}

function Reply({ e, onDone }: { e: any; onDone: () => void }) { const tx = useTx();
  const [err, setErr] = useState(''); const tz = useSite().site.timezone; const open = !e.reply_until || new Date(e.reply_until) > new Date();
  return <div className="mt-3">{e.reply_until && <p className="mb-1 text-[.9375rem] text-muted">{open ? tx('Please answer until {0}', fmt(e.reply_until, tz)) : tx('The last day to answer was {0}', fmt(e.reply_until, tz))}</p>}<div role="group" aria-label={tx('Can you come to {0}?', e.title)} className="flex flex-wrap items-center gap-2"><span className="mr-1 text-[.9375rem] font-semibold">{tx('Can you come?')}</span>{[['yes', 'Yes'], ['maybe', 'Not sure'], ['no', 'No']].map(([k, l]) => <button key={k} disabled={!open} aria-pressed={e.my_reply === k} className={`btn btn-sm border ${e.my_reply === k ? 'border-link bg-navy text-white' : 'border-line bg-card hover:bg-tint'}`} onClick={() => api(`/member/events/${e.id}/reply`, 'PUT', { answer: k }).then(() => { setErr(''); onDone(); }).catch((x: ApiError) => setErr(x.message))}>{tx(l)}</button>)}</div>{err && <p role="alert" className="mt-1.5 text-sm font-medium text-bad">{err}</p>}</div>;
}

/** A member explains an absence. A leader decides, and the record changes only then. */
function Wrong({ e, onDone }: { e: any; onDone: () => void }) { const tx = useTx(); const [open, setOpen] = useState(false);
  if (e.asked) return <p className="mt-3 text-[.9375rem] text-muted">{e.asked === 'waiting' ? tx('Your request for a correction is waiting for a leader.') : e.asked === 'accepted' ? tx('A leader accepted your correction.') : tx('A leader kept the record as it is.')}</p>;
  if (Date.now() - new Date(e.starts_at).getTime() > 60 * 86400000) return null;
  return <div className="mt-3"><button className="btn-soft btn-sm" onClick={() => setOpen(true)}>{tx('Explain or correct my attendance')}<span className="sr-only"> {e.title}</span></button>{open && <FormModal title={e.title} saveLabel={tx('Send')} fields={['wanted', 'note']} start={{ wanted: e.my_attendance === 'absent' ? 'excused' : 'present', note: '' }} onClose={() => setOpen(false)} save={async (v) => { await api(`/member/events/${e.id}/correct`, 'POST', v); onDone(); }}>{({ v, set, on, T }) => <><Select label={tx('What is right?')} value={v.wanted} error={on('wanted')} onChange={(x) => set({ wanted: x })} options={([['present', 'I was there'], ['late', 'I came late'], ['excused', 'I was absent with a reason']] as [string, string][]).filter(([k]) => k !== e.my_attendance)} />{T('note', tx('Explain in a few words'), { rows: 3, maxLength: 300, required: true })}</>}</FormModal>}</div>;
}

/** The leaders see the average and the words, never the name. */
function Rate({ e, onDone }: { e: any; onDone: () => void }) { const tx = useTx(); const [open, setOpen] = useState(false);
  if (Date.now() - new Date(e.starts_at).getTime() > 30 * 86400000) return null;
  return <div className="mt-3 flex flex-wrap items-center gap-3">{e.my_rating && <span className="text-[.9375rem] text-muted">{tx('Your evaluation: {0} of 5', e.my_rating.stars)}</span>}<button className="btn-soft btn-sm" onClick={() => setOpen(true)}>{e.my_rating ? tx('Change my evaluation') : tx('How was it?')}<span className="sr-only"> {e.title}</span></button>
    {open && <FormModal title={tx('How was it?')} saveLabel={tx('Send')} fields={['stars', 'comment']} start={e.my_rating ?? { stars: 0, comment: '' }} onClose={() => setOpen(false)} save={async (v) => { if (!v.stars) throw new ApiError('Choose a number from 1 to 5.', 0, 'stars'); await api(`/member/events/${e.id}/rating`, 'PUT', v); onDone(); }}>{({ v, set, on, T }) => <><p className="font-semibold">{e.title}</p>
      <fieldset aria-invalid={!!on('stars')}><legend className="label">{tx('From 1 (not good) to 5 (very good)')}</legend><div className="flex flex-wrap gap-2">{[1, 2, 3, 4, 5].map((n) => <label key={n} className={`relative grid size-12 cursor-pointer place-items-center rounded-lg border text-lg font-semibold focus-within:outline-3 focus-within:outline-offset-2 focus-within:outline-link ${v.stars === n ? 'border-link bg-navy text-white' : 'border-line bg-card'}`}><input type="radio" name="stars" className="sr-only" checked={v.stars === n} onChange={() => set({ stars: n })} />{n}</label>)}</div>{on('stars') && <p role="alert" className="mt-1 text-sm font-medium text-bad">{on('stars')}</p>}</fieldset>
      {T('comment', tx('What should the leaders know? (optional)'), { rows: 3, maxLength: 600 })}<p className="text-sm text-muted">{tx('The leaders see your words without your name, and only when at least three people have answered.')}</p></>}</FormModal>}</div>;
}
