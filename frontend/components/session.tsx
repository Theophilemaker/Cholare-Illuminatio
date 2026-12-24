'use client';
import { createContext, useCallback, useContext, useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react';
import { usePathname } from 'next/navigation';
import { api, ApiError } from '@/lib/api';
import type { User } from '@/lib/types';
import { useLook } from './theme';
import { Field, Notice, PasswordInput, useSite, useTx } from './ui';

type S = { user: User; reload: () => Promise<void>; can: (p: string) => boolean };
const Ctx = createContext<S | null>(null);
export const useUser = () => useContext(Ctx)!;

export function SessionGate({ children, passwordScreen }: { children: ReactNode; passwordScreen: ReactNode }) { const tx = useTx();
  const path = usePathname(); const { site } = useSite(); const { adopt } = useLook();
  const [user, setUser] = useState<User | null>(null);
  const [err, setErr] = useState(''); const first = useRef(true);
  const reload = useCallback(async () => {
    try { const d = await api('/auth/me'); if (d.user) { if (first.current) { first.current = false; adopt(d.look, true); } setUser(d.user); setErr(''); } else { adopt(null, false); location.assign('/login?next=' + encodeURIComponent(path + location.search)); } }
    catch (e) { setErr((e as ApiError).message); }
  }, []); // eslint-disable-line
  useEffect(() => { reload(); }, [reload]);
  if (err && !user) return <main className="mx-auto max-w-lg p-8"><Notice kind="bad">{err}</Notice><button className="btn-gold mt-4" onClick={reload}>{tx('Try again')}</button></main>;
  if (!user) return <main className="grid min-h-dvh place-items-center text-muted" role="status">{tx('Loading…')}</main>;
  if (site.maintenance && !user.is_full_access) return <main className="grid min-h-dvh place-items-center p-6 text-center"><div className="max-w-md"><img src="/brand/logo-mark.svg" alt="" className="mx-auto h-24" /><h1 className="mt-6 text-3xl">{tx('We will be back soon')}</h1><p className="mt-3 text-lg">{tx(site.maintenance)}</p><button className="btn-gold mt-6" onClick={() => location.reload()}>{tx('Try again')}</button></div></main>;
  return <Ctx.Provider value={{ user, reload, can: (p) => user.permissions.includes(p) }}>{user.must_change_password ? passwordScreen : children}</Ctx.Provider>;
}

/** Load data from the API with clear loading and error states. */
export function useData<T = any>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState('');
  const load = useCallback(async () => {
    if (!path) return;
    try { setData(await api<T>(path)); setError(''); } catch (e) { setError((e as ApiError).message); }
  }, [path]);
  useEffect(() => { let live = true; if (path) api<T>(path).then((d) => live && (setData(d), setError(''))).catch((e) => live && setError(e.message)); return () => { live = false; }; }, [path]);
  return { data, error, load, setData };
}
export const Wait = ({ error }: { error?: string }) => { const tx = useTx(); return error ? <Notice kind="bad">{error}</Notice> : <p role="status" className="py-8 text-muted">{tx('Loading…')}</p>; };
export const Title = ({ children, sub, action }: { children: ReactNode; sub?: ReactNode; action?: ReactNode }) => { const tx = useTx(); return <div className="mb-6 flex flex-wrap items-end justify-between gap-4"><div><h1 className="text-3xl">{typeof children === 'string' ? tx(children) : children}</h1>{sub && <p className="mt-1 max-w-[70ch] text-muted">{typeof sub === 'string' ? tx(sub) : sub}</p>}</div>{action}</div>; };

export function PasswordForm({ first, onDone }: { first?: boolean; onDone: () => void }) { const tx = useTx();
  const [err, setErr] = useState<ApiError | null>(null); const [busy, setBusy] = useState(false); const { user } = useUser();
  const on = (f: string) => (err?.field === f ? err.message : undefined);
  const submit = async (e: FormEvent<HTMLFormElement>) => { e.preventDefault(); const form = e.currentTarget; const f = new FormData(form); setErr(null);
    if (f.get('password') !== f.get('confirm')) return setErr(new ApiError('The two passwords are different.', 0, 'confirm'));
    setBusy(true); try { await api('/auth/change-password', 'POST', { current: f.get('current') ?? '', password: f.get('password') }); form.reset(); onDone(); } catch (x) { setErr(x as ApiError); } setBusy(false); };
  return <form onSubmit={submit} className="space-y-4">
    {user.has_password && <Field label={first ? tx('Temporary password') : tx('Current password')} required error={on('current')}>{(x) => <PasswordInput {...x} name="current" autoComplete="current-password" />}</Field>}
    <Field label={tx('New password')} required hint={tx('At least 10 characters, with a number or symbol')} error={on('password')}>{(x) => <PasswordInput {...x} name="password" autoComplete="new-password" />}</Field>
    <Field label={tx('Repeat the new password')} required error={on('confirm')}>{(x) => <PasswordInput {...x} name="confirm" autoComplete="new-password" />}</Field>
    {err && !err.field && <Notice kind="bad">{err.message}</Notice>}<button disabled={busy} className="btn-gold">{busy ? tx('Saving…') : tx('Save new password')}</button></form>;
}
