'use client';
import { useState } from 'react';
import { NAV } from '@/lib/nav';
import { useT, useTx } from '../ui';

/** Where does it go? People choose a page by its name. Only for another website do they paste a link. */
export function Goto({ value, set, label, id, none = true }: { value: string; set: (v: string) => void; label?: string; id?: string; none?: boolean }) {
  const tx = useTx(); const t = useT(); const extra: [string, string][] = [['/register', tx('Registration page')], ['/login', tx('Sign-in page')], ['/documents', tx('Documents')], ['/guestbook', tx('Guestbook')], ['/#install', tx('Install the app')]];
  const seen = new Set(extra.map(([u]) => u)); const groups = NAV.map((n) => ({ key: n.key, items: (n.children ?? [n]).filter((c) => !seen.has(c.href) && seen.add(c.href)) })).filter((g) => g.items.length);
  const own = !!value && !seen.has(value); const [other, setOther] = useState(own); const free = other || own;
  return <span className="flex min-w-44 flex-1 flex-col gap-2"><select id={id} aria-label={label} className="input" value={free ? '*' : value} onChange={(e) => { setOther(e.target.value === '*'); set(e.target.value === '*' ? '' : e.target.value); }}>{(none || !value) && <option value="">{none ? tx('Nowhere, only words') : tx('Choose a page')}</option>}{groups.map((g) => <optgroup key={g.key} label={t(g.key)}>{g.items.map((c) => <option key={c.href} value={c.href}>{t(c.key)}</option>)}</optgroup>)}<optgroup label={tx('More')}>{extra.map(([u, l]) => <option key={u} value={u}>{l}</option>)}<option value="*">{tx('Another website')}</option></optgroup></select>
    {free && <input className="input" aria-label={tx('Paste the link here')} placeholder={tx('Paste the link here')} maxLength={300} value={value} onChange={(e) => set(e.target.value.trim())} />}</span>;
}
