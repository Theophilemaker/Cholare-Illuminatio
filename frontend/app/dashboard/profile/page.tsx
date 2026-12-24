'use client';
import { useState, type FormEvent } from 'react';
import { Title, useData, useUser, Wait } from '@/components/session';
import { Check, Field, Notice, useTx } from '@/components/ui';
import { api, ApiError, shrink } from '@/lib/api';
import { LANGS } from '@/lib/i18n';

export default function Profile() {
  const { data, error } = useData<any>('/profile');
  return data ? <Form start={data} /> : <Wait error={error} />;
}
function Form({ start }: { start: any }) { const tx = useTx();
  const { user, reload } = useUser(); const { photo_id, completion, ...rest } = start;
  const [v, setV] = useState<any>(rest); const [pct, setPct] = useState(completion.percent); const [err, setErr] = useState<ApiError | null>(null); const [ok, setOk] = useState(false); const [busy, setBusy] = useState(false); const [perr, setPerr] = useState('');
  const set = (p: object) => { setV({ ...v, ...p }); setOk(false); }; const on = (f: string) => (err?.field === f ? err.message : undefined);
  const T = (k: string, label: string, p: any = {}, hint?: string) => <Field label={label} error={on(k)} hint={hint} required={p.required}>{(x) => <input {...x} {...p} className="input" value={v[k] ?? ''} onChange={(e) => set({ [k]: p.type === 'number' ? (e.target.value ? +e.target.value : null) : p.type === 'date' ? e.target.value || null : e.target.value })} />}</Field>;
  const save = async (e: FormEvent) => { e.preventDefault(); setBusy(true); setErr(null); try { const r = await api('/profile', 'PUT', v); setPct(r.completion.percent); setOk(true); await reload(); } catch (x) { setErr(x as ApiError); } setBusy(false); };
  const photo = async (f?: File) => { if (!f) return; setPerr(''); try { const d = new FormData(); d.append('file', await shrink(f)); await api('/profile/photo', 'POST', d); await reload(); } catch (x) { setPerr((x as ApiError).message); } };
  const H = ({ children }: { children: string }) => <h2 className="border-t border-line pt-6 text-xl sm:col-span-2">{children}</h2>;
  return <><Title sub={tx('{0}% complete. Leaders use these details to review applications and look after members.', pct)}>{tx('My profile')}</Title><form onSubmit={save} className="card grid gap-5 p-6 sm:grid-cols-2">
    <div className="flex items-center gap-5 sm:col-span-2">{user.photo_id ? <img src={`/api/media/${user.photo_id}/320`} alt={tx('Your photo')} className="size-24 rounded-full object-cover" /> : <span className="grid size-24 place-items-center rounded-full bg-navy font-serif text-4xl text-gold">{user.full_name[0]}</span>}<div><label className="btn-soft btn-sm cursor-pointer focus-within:outline-3 focus-within:outline-navy">{user.photo_id ? tx('Change photo') : tx('Add a photo')}<input type="file" accept="image/jpeg,image/png,image/webp" className="sr-only" onChange={(e) => photo(e.target.files?.[0])} /></label><p className="mt-1.5 text-sm text-muted">{tx('Only signed-in people can see it.')}</p>{perr && <p role="alert" className="text-sm text-bad">{perr}</p>}</div></div>
    {T('full_name', tx('Full name'), { required: true })}{T('preferred_name', tx('Name you like to be called'))}{T('phone', tx('Phone number'), { type: 'tel' })}{T('address', tx('Where you live'))}{T('emergency_contact', tx('Emergency contact'), {}, tx('Name and phone number'))}
    <H>{tx('Birthday')}</H>{T('date_of_birth', tx('Date of birth'), { type: 'date' })}
    <Field label={tx('Who may see my birthday')}>{(x) => <select {...x} className="input" value={v.birthday_visibility} onChange={(e) => set({ birthday_visibility: e.target.value })}><option value="private">{tx('Only me')}</option><option value="leadership">{tx('Only the choir leaders')}</option><option value="choir">{tx('The whole choir')}</option></select>}</Field>
    <div className="sm:col-span-2"><Check label={tx('Show my age too')} checked={v.show_birth_year} onChange={(b) => set({ show_birth_year: b })} /></div>
    <H>{tx('Studies or work')}</H><Field label={tx('I am')}>{(x) => <select {...x} className="input" value={v.applicant_category} onChange={(e) => set({ applicant_category: e.target.value })}><option value="">{tx('Choose…')}</option><option value="student">{tx('A current student')}</option><option value="graduate">{tx('A graduate')}</option><option value="other">{tx('Someone else who loves to sing')}</option></select>}</Field>
    {['student', 'graduate'].includes(v.applicant_category) && <><Field label={tx('Institution')}>{(x) => <><input {...x} list="inst" className="input" value={v.institution} onChange={(e) => set({ institution: e.target.value })} /><datalist id="inst"><option>{tx('University of Rwanda')}</option><option>{tx('Rwanda Polytechnic')}</option></datalist></>}</Field></>}
    {v.applicant_category === 'student' && <>{T('college', tx('College'))}{T('department', tx('Department'))}{T('programme', tx('Programme'))}{T('year_of_study', tx('Year of study'), { type: 'number', min: 1, max: 10 })}{T('student_number', tx('Student number (optional)'))}</>}
    {v.applicant_category === 'graduate' && <>{T('graduation_year', tx('Graduation year'), { type: 'number', min: 1950, max: 2100 })}{T('occupation', tx('Work'))}</>}{v.applicant_category === 'other' && T('occupation', tx('Work'))}
    <H>{tx('Music')}</H>{T('vocal_range', tx('Vocal range'), { placeholder: tx('For example: Alto, or not sure') }, tx('What you think you sing. The Director of Music decides your voice.'))}
    <div className="sm:col-span-2"><Field label={tx('Musical experience and interests')}>{(x) => <textarea {...x} rows={3} className="input" value={v.interests} onChange={(e) => set({ interests: e.target.value })} />}</Field></div><div className="sm:col-span-2"><Field label={tx('About me')}>{(x) => <textarea {...x} rows={3} className="input" value={v.biography} onChange={(e) => set({ biography: e.target.value })} />}</Field></div>
    <Field label={tx('Language of my emails')}>{(x) => <select {...x} className="input" value={v.language} onChange={(e) => set({ language: e.target.value })}>{Object.entries(LANGS).map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>}</Field>
    <div className="sm:col-span-2"><Check label={tx('Send me choir updates by email')} checked={v.email_updates} onChange={(b) => set({ email_updates: b })} /></div>
    {err && <div className="sm:col-span-2"><Notice kind="bad">{err.message}</Notice></div>}<div className="flex items-center gap-4 sm:col-span-2"><button disabled={busy} className="btn-gold">{busy ? tx('Saving…') : tx('Save my profile')}</button>{ok && <span role="status" className="font-semibold text-good">{tx('Saved')}</span>}</div></form></>;
}
