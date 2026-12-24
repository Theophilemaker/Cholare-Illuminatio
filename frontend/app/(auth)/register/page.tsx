'use client';
import Link from 'next/link';
import { useEffect, useState, type FormEvent } from 'react';
import { BookOpenText, CalendarDays, HeartHandshake, LockKeyhole, Mail, Mic, Phone, Sprout, UserPlus, UserRound } from 'lucide-react';
import { AuthShell, AuthTitle, SocialButtons } from '@/components/auth';
import { Check, Field, Notice, PasswordInput, useSite, useT, useTx, WithIcon } from '@/components/ui';
import { api, ApiError } from '@/lib/api';

/** Only somebody who may change the settings sees this. */
function Reopen() {
  const tx = useTx(); const [boss, setBoss] = useState(false); const [err, setErr] = useState(''); useEffect(() => { api('/auth/me').then((d) => { if (d.user) api('/admin/settings/system').then(() => setBoss(true)).catch(() => {}); }).catch(() => {}); }, []);
  if (!boss) return <p className="mt-4 text-center text-[.9375rem] text-muted">{tx('Are you the Admin?')} <Link href="/login" className="link">{tx('Sign in to open the registration')}</Link></p>;
  return <div className="mt-6 rounded-xl bg-tint p-4 text-center"><p>{tx('You may change this. New people can register again when you open the registration.')}</p><button type="button" className="btn-gold mt-3" onClick={async () => { try { const s = await api('/admin/settings/system'); await api('/admin/settings/system', 'PUT', { ...s, registration_open: true }); location.reload(); } catch (e) { setErr((e as ApiError).message); } }}>{tx('Open the registration')}</button>{err && <div className="mt-3"><Notice kind="bad">{err}</Notice></div>}</div>;
}
const ICONS = [Mic, Sprout, BookOpenText, CalendarDays, HeartHandshake];
export default function Register() { const tx = useTx();
  const { site, lang } = useSite();
  const p = site.register_page;
  const t = useT();
  const [terms, setTerms] = useState(false);
  const [updates, setUpdates] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<ApiError | null>(null);
  const [done, setDone] = useState<string | null>(null);
  const on = (f: string) => (err?.field === f ? err.message : undefined);
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault(); const form = e.currentTarget; const f = Object.fromEntries(new FormData(form)); setErr(null);
    const fail = (x: ApiError) => { setErr(x); (form.elements.namedItem(x.field) as HTMLElement | null)?.focus?.(); };
    if (f.password !== f.confirm) return fail(new ApiError('The two passwords are different.', 0, 'confirm'));
    setBusy(true);
    try { const r = await api('/auth/register', 'POST', { full_name: f.full_name, email: f.email, phone: f.phone, password: f.password, accept_terms: terms, email_updates: updates, language: lang }); setDone(r.email_status); }
    catch (x) { fail(x as ApiError); }
    setBusy(false);
  };
  const left = <div><h2 className="text-3xl text-white">{p.headline}</h2><p className="mt-2 max-w-md leading-relaxed">{p.text}</p><ul className="mt-3 space-y-1.5">{p.benefits.map((b, i) => { const I = ICONS[i % ICONS.length]; return <li key={b} className="flex items-center gap-3"><I size={20} className="shrink-0 text-gold" aria-hidden />{b}</li>; })}</ul></div>;
  return (
    <AuthShell look={p} fallback="/brand/register.webp" left={left} wide>
      {!site.registration_open ? <><AuthTitle title={tx('Registration is closed')} /><p className="text-center">{tx('We are not taking new requests at the moment. Please')}{' '}<Link href="/contact" className="link">{tx('contact us')}</Link> {tx('for more information.')}</p><Reopen /></>
        : done !== null ? <><AuthTitle title={tx('Your account is created')} />{done === 'accepted' ? <Notice kind="good">{tx('We sent a link to your email address. Open it to confirm your account.')}</Notice> : <Notice kind="warn">{tx('Your account is saved, but our email service could not send the link. Please contact the choir so a leader can confirm your address.')}</Notice>}
          <ol className="prose mt-5 list-decimal pl-6"><li>{tx('Confirm your email address.')}</li><li>{tx('Sign in and complete your profile.')}</li><li>{tx('A choir leader reviews your request and you receive the decision.')}</li></ol><Link href="/login" className="btn-gold mt-4 w-full rounded-lg">{t('signIn')}</Link></>
          : <><AuthTitle title={p.title} sub={p.subtitle} />
            <form onSubmit={submit} className="grid gap-x-4 gap-y-3 sm:grid-cols-2">
              <div className="sm:col-span-2"><Field label={t('fullName')} required error={on('full_name')}>{(x) => <WithIcon icon={UserRound}><input {...x} name="full_name" autoComplete="name" maxLength={120} className="input" /></WithIcon>}</Field></div>
              <Field label={t('email')} required error={on('email')}>{(x) => <WithIcon icon={Mail}><input {...x} name="email" type="email" autoComplete="email" placeholder="you@example.com" className="input" /></WithIcon>}</Field>
              <Field label={t('phone')} required error={on('phone')}>{(x) => <WithIcon icon={Phone}><input {...x} name="phone" type="tel" autoComplete="tel" placeholder="+250 78X XXX XXX" className="input" /></WithIcon>}</Field>
              <Field label={t('password')} required error={on('password')} hint={tx('At least 10 characters, with a number or symbol')}>{(x) => <WithIcon icon={LockKeyhole}><PasswordInput {...x} name="password" autoComplete="new-password" /></WithIcon>}</Field>
              <Field label={t('confirm')} required error={on('confirm')}>{(x) => <WithIcon icon={LockKeyhole}><PasswordInput {...x} name="confirm" autoComplete="new-password" /></WithIcon>}</Field>
              <div className="sm:col-span-2"><Check checked={terms} onChange={setTerms} required error={on('accept_terms')} label={<>{tx('I agree to the')}{' '}<Link href="/terms" target="_blank" className="link">{tx('Terms and Conditions')}</Link>{' '}{tx('and')}{' '}<Link href="/privacy" target="_blank" className="link">{tx('Privacy Policy')}</Link>. <span className="text-bad">*</span></>} />
                <Check checked={updates} onChange={setUpdates} label={tx('I would like to receive choir updates and event notices by email.')} /></div>
              {err && !err.field && <div className="sm:col-span-2"><Notice kind="bad">{err.message}</Notice></div>}
              <button disabled={busy} className="btn-gold rounded-lg text-lg sm:col-span-2"><UserPlus size={21} aria-hidden />{busy ? tx('Creating…') : t('createAccount')}</button></form>
            <SocialButtons /><p className="mt-4 text-center">{t('haveAccount')} <Link href="/login" className="link inline-block py-1">{t('signIn')}</Link></p></>}
    </AuthShell>
  );
}
