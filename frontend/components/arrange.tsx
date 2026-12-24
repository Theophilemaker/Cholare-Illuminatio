'use client';
import { useState } from 'react';
import { ArrowDown, ArrowUp } from 'lucide-react';
import { api, ApiError } from '@/lib/api';
import { Check, Modal, Notice, useTx } from './ui';

/** Each person puts the parts of the dashboard in an own order. What waits for you always stays. */
export function Arrange({ layout, parts, onClose, onSaved }: { layout: { order: string[]; hidden: string[] }; parts: [string, string][]; onClose: () => void; onSaved: () => Promise<void> }) {
  const tx = useTx(); const at = (k: string) => { const i = layout.order.indexOf(k); return i < 0 ? 100 + parts.findIndex(([x]) => x === k) : i; };
  const [a, setA] = useState(() => [...parts].sort((x, y) => at(x[0]) - at(y[0]))); const [hidden, setHidden] = useState(layout.hidden); const [err, setErr] = useState('');
  const go = (i: number, j: number) => { const b = [...a]; [b[i], b[j]] = [b[j], b[i]]; setA(b); };
  const save = async (v: object) => { setErr(''); try { await api('/me/dashboard', 'PUT', v); await onSaved(); onClose(); } catch (e) { setErr((e as ApiError).message); } };
  return <Modal open onClose={onClose} title={tx('Arrange my dashboard')}><p className="mb-4 text-muted">{tx('Choose what you want to see and what comes first. Large parts stay above the two columns.')}</p><ul className="mb-5 divide-y divide-line rounded-xl border border-line">{a.map(([k, l], i) => <li key={k} className="flex items-center gap-1 pl-3"><div className="flex-1"><Check label={tx(l)} checked={!hidden.includes(k)} disabled={k === 'waiting'} onChange={(on) => setHidden(on ? hidden.filter((x) => x !== k) : [...hidden, k])} /></div><button aria-label={tx('Move {0} up', tx(l))} disabled={!i} onClick={() => go(i, i - 1)} className="grid size-11 place-items-center disabled:opacity-30"><ArrowUp size={18} /></button><button aria-label={tx('Move {0} down', tx(l))} disabled={i === a.length - 1} onClick={() => go(i, i + 1)} className="grid size-11 place-items-center disabled:opacity-30"><ArrowDown size={18} /></button></li>)}</ul>
    {err && <div className="mb-4"><Notice kind="bad">{err}</Notice></div>}<div className="flex flex-wrap gap-3"><button className="btn-gold" onClick={() => save({ order: a.map(([k]) => k), hidden })}>{tx('Save')}</button><button className="btn-soft" onClick={() => save({ order: [], hidden: [] })}>{tx('Back to the standard')}</button></div></Modal>;
}
