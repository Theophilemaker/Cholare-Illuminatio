'use client';
import { useState } from 'react';
import { Eye, Pencil, Plus, Trash2 } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { weekday, when } from '@/lib/format';
import { useData, Wait } from '../session';
import { Badge, Check, Empty, Notice, useSite, useTx } from '../ui';
import { FormModal, Select } from '../work';
import { Confirm } from './fields';

/** Ready sentences: what must happen, in plain words. */
const WHY: Record<string, [string, string, string]> = {
  absences: ['A member is often absent', '{name} was absent {count} times', 'In the last {days} days. Please call and ask how the person is.'],
  no_practice: ['A member has not practised', 'We miss your practice', 'You have not written any practice for {days} days. Start with ten minutes today.'],
  no_signin: ['A member has not opened CIMS', '{name} has not opened CIMS', 'It is more than {days} days ago.'],
  task_late: ['A task is late', 'Can we help you with {task}?', 'It is {days} days late.'],
  joined: ['Some days after somebody joined', 'How are you, {name}?', 'You have been with us for {days} days. Tell us how it goes.'],
  event_before: ['Some days before an activity', '{activity} in {days} days', '{date}. {place}'],
  weekly: ['Every week on one day', 'Message of the week', ''], monthly: ['Every month on one day', 'Message of the month', ''],
};
const NUM: Record<string, string> = { count: 'How many times', days: 'Number of days', day: 'Day of the month' };
const KIND: [string, string][] = [['', 'Every activity'], ['rehearsal', 'Rehearsal'], ['concert', 'Concert'], ['mass', 'Holy Mass or service'], ['prayer', 'Prayer meeting'], ['workshop', 'Workshop or class'], ['meeting', 'Meeting'], ['outreach', 'Community outreach'], ['retreat', 'Retreat'], ['competition', 'Competition'], ['celebration', 'Celebration'], ['reunion', 'Alumni reunion'], ['event', 'Other event']];

export function OwnRules() {
  const tx = useTx(); const tz = useSite().site.timezone; const { data: d, error, load } = useData<any>('/admin/rules'); const [edit, setEdit] = useState<any>(null); const [del, setDel] = useState<any>(null); const [err, setErr] = useState('');
  if (!d) return <Wait error={error} />;
  const who = (t: string) => t === 'person' ? tx('The person') : t === 'voice_leader' ? tx('The leader of the voice') : t === 'family_leader' ? tx('The leader of the family') : t === 'choir' ? tx('The choir, or the group of the activity') : tx(d.roles.find((r: any) => 'role:' + r.code === t)?.name ?? t);
  const start = (code: string) => { const t = d.triggers.find((x: any) => x.code === code); return { trigger: code, params: Object.fromEntries(Object.entries<any>(t.numbers).map(([k, n]) => [k, n.start])), target: t.about ? 'person' : 'choir', title: tx(WHY[code][1]), message: WHY[code][2] ? tx(WHY[code][2]) : '' }; };
  const body = (r: any) => Object.fromEntries(['name', 'trigger', 'params', 'target', 'title', 'message', 'is_enabled'].map((k) => [k, r[k]]));
  const flip = async (r: any) => { setErr(''); try { await api(`/admin/rules/${r.id}`, 'PUT', { ...body(r), is_enabled: !r.is_enabled }); await load(); } catch (e) { setErr((e as ApiError).message); } };
  return <><div className="mb-5 flex flex-wrap items-center justify-between gap-3"><p className="max-w-[65ch] text-muted">{tx('Choose when CIMS must act, who hears about it, and the words. It checks once a day and never sends the same thing twice.')}</p><button className="btn-gold" onClick={() => setEdit({ name: '', is_enabled: true, ...start(d.triggers[0].code) })}><Plus size={18} aria-hidden />{tx('New automation')}</button></div>
    {err && <div className="mb-4"><Notice kind="bad">{err}</Notice></div>}
    {d.items.length ? <ul className="card divide-y divide-line">{d.items.map((r: any) => <li key={r.id} className="flex flex-wrap items-center gap-x-4 gap-y-3 p-4"><button role="switch" aria-checked={r.is_enabled} aria-label={r.name} onClick={() => flip(r)} className={`relative h-7 w-12 shrink-0 rounded-full border-2 ${r.is_enabled ? 'border-good bg-good' : 'border-muted bg-card'}`}><span className={`absolute top-1/2 size-4.5 -translate-y-1/2 rounded-full ${r.is_enabled ? 'right-0.5 bg-card' : 'left-0.5 bg-muted'}`} /></button>
      <div className="min-w-[min(15rem,100%)] flex-1"><p className="font-semibold">{r.name}</p><p className="text-[.9375rem] text-muted">{tx(WHY[r.trigger][0])}. {tx('To: {0}', who(r.target))}</p><p className="text-sm text-muted">{r.by}{r.last_run_at && <>. {tx('Last: {0}', when(r.last_run_at, tz))}, {tx('Notices sent: {0}', r.last_count)}</>}</p></div>{!r.works && <Badge kind="bad">{tx('Stopped: its maker lost the permission')}</Badge>}
      <button className="btn-soft btn-sm" onClick={() => setEdit(r)}><Pencil size={15} aria-hidden />{tx('Edit')}<span className="sr-only"> {r.name}</span></button><button className="grid size-11 place-items-center text-bad" aria-label={tx('Delete {0}', r.name)} onClick={() => setDel(r)}><Trash2 size={18} /></button></li>)}</ul> : <Empty>{tx('There is no own automation yet.')}</Empty>}
    {edit && <FormModal title={edit.id ? tx('Edit {0}', edit.name) : tx('New automation')} fields={['name', 'title', 'message']} start={body(edit)} onClose={() => setEdit(null)} save={async (v) => { await api(`/admin/rules${edit.id ? '/' + edit.id : ''}`, edit.id ? 'PUT' : 'POST', v); await load(); }}>{({ v, set, T }) => { const t = d.triggers.find((x: any) => x.code === v.trigger); return <>{T('name', tx('Name of the automation'), { required: true, maxLength: 100 })}
      <Select label={tx('When')} value={v.trigger} onChange={(x) => set(start(x!))} options={d.triggers.map((x: any) => [x.code, WHY[x.code][0]])} />
      {t && <div className="grid gap-5 sm:grid-cols-2">{Object.entries<any>(t.numbers).map(([k, n]) => k === 'weekday' ? <Select key={k} label={tx('Day of the week')} value={String(v.params[k])} onChange={(x) => set({ params: { ...v.params, [k]: Number(x) } })} options={[0, 1, 2, 3, 4, 5, 6].map((i): [string, string] => [String(i), weekday(i, 'en')])} /> : <label key={k} className="block"><span className="label">{tx(NUM[k])}</span><input type="number" min={n.low} max={n.high} required className="input" value={v.params[k]} onChange={(e) => set({ params: { ...v.params, [k]: Number(e.target.value) } })} /></label>)}{v.trigger === 'event_before' && <Select label={tx('Activity')} value={v.params.kind ?? ''} onChange={(x) => set({ params: { ...v.params, kind: x ?? '' } })} options={KIND} />}</div>}
      <Select label={tx('Who hears about it')} value={v.target} onChange={(x) => set({ target: x })} options={[...(t?.about ? [['person', 'The person'], ['voice_leader', 'The leader of the voice'], ['family_leader', 'The leader of the family']] : [['choir', 'The choir, or the group of the activity']]) as [string, string][], ...d.roles.map((r: any): [string, string] => ['role:' + r.code, r.name])]} />
      {T('title', tx('Title of the notification'), { required: true, maxLength: 120 }, t?.words.length ? tx('CIMS fills in: {0}', t.words.map((w: string) => `{${w}}`).join(', ')) : undefined)}{T('message', tx('Text'), { rows: 3, maxLength: 600 })}<Check label={tx('Switch it on')} checked={v.is_enabled} onChange={(x) => set({ is_enabled: x })} /><Try v={v} /></>; }}</FormModal>}
    {del && <Confirm text={tx('Delete “{0}”?', del.name)} yes={tx('Delete')} onClose={() => setDel(null)} onYes={async () => { await api(`/admin/rules/${del.id}`, 'DELETE'); await load(); }} />}</>;
}
function Try({ v }: { v: any }) {
  const tx = useTx(); const [r, setR] = useState<any>(null); const [err, setErr] = useState('');
  const go = async () => { setErr(''); setR(null); try { setR(await api('/admin/rules/preview', 'POST', { ...v, name: v.name.length < 3 ? 'Test' : v.name })); } catch (e) { setErr((e as ApiError).message); } };
  return <div className="rounded-xl border border-line p-4"><button type="button" className="btn-soft btn-sm" onClick={go}><Eye size={16} aria-hidden />{tx('What would happen today?')}</button><div aria-live="polite">{err && <p className="mt-3 text-bad">{err}</p>}{r && <div className="mt-3"><p className="font-semibold">{r.notices ? tx('Notices: {0}. Nothing was sent now.', r.notices) : tx('Nobody would get a notice today.')}</p><ul className="mt-2 space-y-2 text-[.9375rem]">{r.examples.map((e: any, i: number) => <li key={i} className="border-l-2 border-gold pl-3"><strong className="font-semibold">{e.title}</strong>{e.text && <span className="block">{e.text}</span>}<span className="block text-muted">{tx('To: {0}', e.to.join(', ') + (e.more ? ` +${e.more}` : ''))}</span></li>)}</ul></div>}</div></div>;
}
