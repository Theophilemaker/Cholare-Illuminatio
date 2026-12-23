'use client';
import Link from 'next/link';
import { AuthShell, AuthTitle } from '@/components/auth';
import { useForm } from '@/components/forms';
import { Field, Notice, useSite, useT, useTx } from '@/components/ui';
export default function Forgot() { const tx = useTx();
  const f = useForm('/auth/forgot-password'); const t = useT(); const p = useSite().site.login_page;
  return <AuthShell look={p} fallback="/brand/login.webp"><AuthTitle title={tx('Reset your password')} sub={tx('We will email you a link')} />
    {f.done ? <Notice kind="good">{tx('If this email has an account, a link is on its way. It works for one hour. If nothing arrives, ask a choir administrator to reset your password.')}</Notice>
      : <form onSubmit={f.submit} className="space-y-4"><Field label={t('email')} required error={f.err?.message}>{(x) => <input {...x} name="email" type="email" autoComplete="email" className="input" />}</Field><button disabled={f.busy} className="btn-gold w-full rounded-lg">{f.busy ? tx('Sending…') : tx('Send me the link')}</button></form>}
    <p className="mt-6 text-center"><Link href="/login" className="link inline-block py-1">{tx('Back to sign in')}</Link></p></AuthShell>;
}
