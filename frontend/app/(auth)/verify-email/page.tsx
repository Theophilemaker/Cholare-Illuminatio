'use client';
import Link from 'next/link';
import { useState } from 'react';
import { AuthShell, AuthTitle } from '@/components/auth';
import { Notice, useSite, useTx } from '@/components/ui';
import { api, ApiError } from '@/lib/api';
/** A button instead of an automatic call: email scanners open links and would use up the single-use token. */
export default function Verify() { const tx = useTx();
  const p = useSite().site.login_page;
  const [s, setS] = useState<'idle' | 'busy' | 'ok' | string>('idle');
  const go = () => { setS('busy'); api('/auth/verify-email', 'POST', { token: location.hash.slice(1) }).then(() => { history.replaceState(null, '', location.pathname); setS('ok'); }).catch((e: ApiError) => setS(e.field ? 'This link is incomplete. Open it again from the email.' : e.message)); };
  return <AuthShell look={p} fallback="/brand/login.webp"><AuthTitle title={tx('Confirm your email')} />
    {s === 'ok' ? <><Notice kind="good">{tx('Your email address is confirmed. Sign in to complete your profile while a leader reviews your request.')}</Notice><Link href="/login" className="btn-gold mt-5 w-full rounded-lg">{tx('Sign in')}</Link></>
      : <>{s !== 'idle' && s !== 'busy' && <div className="mb-4"><Notice kind="bad">{s}</Notice></div>}<button onClick={go} disabled={s === 'busy'} className="btn-gold w-full rounded-lg">{s === 'busy' ? tx('Confirming…') : tx('Confirm my email address')}</button></>}</AuthShell>;
}
