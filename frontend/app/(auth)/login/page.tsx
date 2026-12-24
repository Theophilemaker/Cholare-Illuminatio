'use client';
import Link from 'next/link';
import { useSearchParams } from 'next/navigation';
import { Suspense, useState, type FormEvent } from 'react';
import { LockKeyhole, LogIn, Mail } from 'lucide-react';
import { AuthShell, AuthTitle, SocialButtons } from '@/components/auth';
import { Check, Field, Notice, PasswordInput, useSite, useT, useTx, WithIcon } from '@/components/ui';
import { api, ApiError } from '@/lib/api';

const ERRORS: Record<string, string> = {
  closed: 'New registrations are closed at the moment.',
  oauth: 'That sign-in did not finish. Please try again.', no_email: 'Your Google or Microsoft account did not share an email address.', blocked: 'This account is not active. Please contact the choir administrator.',
  unverified: 'We sent you a link. Confirm your email address, then sign in.', link_first: 'This email already has a CIMS account. Sign in with your password, then connect Microsoft on the Security page.',
};
function Login() { const tx = useTx();
  const { login_page: p } = useSite().site;
  const t = useT();
  const q = useSearchParams();
  const [step, setStep] = useState<'login' | 'code'>(q.get('step') === 'code' ? 'code' : 'login');
  const [remember, setRemember] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<ApiError | null>(q.get('error') ? new ApiError(ERRORS[q.get('error')!] ?? ERRORS.oauth, 0) : null);
  const [email, setEmail] = useState('');
  const [sent, setSent] = useState(false);
  const next = () => { const n = q.get('next') ?? ''; location.assign(/^\/dashboard(\/[\w/-]*)?(\?[\w=&-]*)?$/.test(n) ? n : '/dashboard'); };
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault(); const f = new FormData(e.currentTarget); setBusy(true); setErr(null); setSent(false);
    try {
      if (step === 'code') { await api('/auth/mfa', 'POST', { code: f.get('code') }); return next(); }
      const r = await api('/auth/login', 'POST', { email, password: f.get('password'), remember });
      if (r.mfa_required) setStep('code'); else return next();
    } catch (x) { setErr(x as ApiError); }
    setBusy(false);
  };
  return (
    <AuthShell look={p} fallback="/brand/login.webp" left={<p className="font-serif text-3xl italic leading-snug">{p.caption}<br /><span className="text-gold">{p.caption_highlight}</span></p>}>
      {step === 'code' ? <><AuthTitle title={tx('One more step')} sub={tx('Enter the 6-digit code from your authenticator app')} />
        <form onSubmit={submit} className="space-y-3.5"><Field label={tx('Code')} required error={err?.message}>{(x) => <input {...x} name="code" inputMode="numeric" autoComplete="one-time-code" pattern="\d{6}" maxLength={6} autoFocus className="input text-center text-2xl tracking-[.4em]" />}</Field>
          <button disabled={busy} className="btn-gold w-full rounded-lg text-lg">{busy ? tx('Checking…') : tx('Continue')}</button><button type="button" className="link mx-auto block py-2" onClick={() => { setStep('login'); setErr(null); }}>{tx('Back to sign in')}</button></form></>
        : <><AuthTitle title={p.title} sub={p.subtitle} />
          <form onSubmit={submit} className="space-y-3.5">
            {err && <Notice kind="bad">{err.message}{err.code === 'email_unverified' && <button type="button" className="link mt-1 block" onClick={() => api('/auth/resend-verification', 'POST', { email }).then(() => { setSent(true); setErr(null); }).catch(setErr)}>{tx('Send the link again')}</button>}</Notice>}
            {sent && <Notice kind="good">{tx('If this account needs it, a new link is on its way.')}</Notice>}
            <Field label={t('email')} required>{(x) => <WithIcon icon={Mail}><input {...x} type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} className="input" /></WithIcon>}</Field>
            <Field label={t('password')} required>{(x) => <WithIcon icon={LockKeyhole}><PasswordInput {...x} name="password" autoComplete="current-password" /></WithIcon>}</Field>
            <div className="flex flex-wrap items-center justify-between gap-x-4"><Check label={t('remember')} checked={remember} onChange={setRemember} /><Link href="/forgot-password" className="link py-2">{t('forgot')}</Link></div>
            <button disabled={busy} className="btn-gold w-full rounded-lg text-lg"><LogIn size={20} aria-hidden />{busy ? tx('Signing in…') : t('signIn')}</button></form>
          <SocialButtons /><p className="mt-4 text-center">{t('noAccount')} <Link href="/register" className="link inline-block py-1">{t('registerNow')}</Link></p></>}
    </AuthShell>
  );
}
export default function Page() { return <Suspense><Login /></Suspense>; }
