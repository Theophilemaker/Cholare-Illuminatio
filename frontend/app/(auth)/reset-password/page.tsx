'use client';
import Link from 'next/link';
import { useState, type FormEvent } from 'react';
import { AuthShell, AuthTitle } from '@/components/auth';
import { Field, Notice, PasswordInput, useSite, useTx } from '@/components/ui';
import { api, ApiError } from '@/lib/api';
export default function Reset() { const tx = useTx();
  const p = useSite().site.login_page;
  const [err, setErr] = useState<ApiError | null>(null); const [ok, setOk] = useState(false); const [busy, setBusy] = useState(false);
  const submit = async (e: FormEvent<HTMLFormElement>) => { e.preventDefault(); const f = new FormData(e.currentTarget); setErr(null);
    if (f.get('password') !== f.get('confirm')) return setErr(new ApiError('The two passwords are different.', 0, 'confirm'));
    setBusy(true); try { await api('/auth/reset-password', 'POST', { token: location.hash.slice(1), password: f.get('password') }); history.replaceState(null, '', location.pathname); setOk(true); } catch (x) { setErr(x as ApiError); } setBusy(false); };
  return <AuthShell look={p} fallback="/brand/login.webp"><AuthTitle title={tx('Choose a new password')} />
    {ok ? <><Notice kind="good">{tx('Your password is changed.')}</Notice><Link href="/login" className="btn-gold mt-5 w-full rounded-lg">{tx('Sign in')}</Link></>
      : <form onSubmit={submit} className="space-y-4"><Field label={tx('New password')} required hint={tx('At least 10 characters, with a number or symbol')} error={err?.field === 'password' ? err.message : undefined}>{(x) => <PasswordInput {...x} name="password" autoComplete="new-password" />}</Field>
        <Field label={tx('Repeat the new password')} required error={err?.field === 'confirm' ? err.message : undefined}>{(x) => <PasswordInput {...x} name="confirm" autoComplete="new-password" />}</Field>
        {err && !['password', 'confirm'].includes(err.field) && <Notice kind="bad">{err.field === 'token' ? tx('This link is incomplete. Open it again from the email.') : err.message}</Notice>}<button disabled={busy} className="btn-gold w-full rounded-lg">{busy ? tx('Saving…') : tx('Save password')}</button></form>}</AuthShell>;
}
