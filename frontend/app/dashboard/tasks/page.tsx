'use client';
import { useState } from 'react';
import { Plus } from 'lucide-react';
import { Title, useData, Wait } from '@/components/session';
import { AREA, TaskDetail, TaskForm, TaskRow } from '@/components/tasks';
import { Empty, useTx } from '@/components/ui';
import { useOptions } from '@/components/work';
export default function Tasks() { const tx = useTx();
  const [view, setView] = useState('mine'); const [status, setStatus] = useState('open'); const [cat, setCat] = useState(''); const [q, setQ] = useState(''); const [page, setPage] = useState(1); const [open, setOpen] = useState<string | null>(null); const [add, setAdd] = useState(false); const opts = useOptions();
  const { data, error, load } = useData<any>(`/tasks?view=${view}&status=${status}&category=${cat}&q=${encodeURIComponent(q)}&page=${page}`); const go = (f: () => void) => { f(); setPage(1); };
  return <><Title action={opts?.tasks && <button className="btn-gold" onClick={() => setAdd(true)}><Plus size={18} aria-hidden />{tx('New task')}</button>}>{tx('Tasks')}</Title>
    <div className="mb-4 flex flex-wrap gap-3"><select aria-label={tx('Whose tasks')} value={view} onChange={(e) => go(() => setView(e.target.value))} className="input w-auto"><option value="mine">{tx('My tasks')}</option><option value="all">{opts?.tasks_all ? tx('All tasks') : tx('My committees too')}</option></select><select aria-label={tx('Status')} value={status} onChange={(e) => go(() => setStatus(e.target.value))} className="input w-auto"><option value="open">{tx('Open')}</option><option value="overdue">{tx('Overdue')}</option><option value="under_review">{tx('Ready to check')}</option><option value="completed">{tx('Completed')}</option><option value="cancelled">{tx('Cancelled')}</option></select><select aria-label={tx('Category')} value={cat} onChange={(e) => go(() => setCat(e.target.value))} className="input w-auto"><option value="">{tx('All categories')}</option>{AREA.slice(1).map(([k, l]) => <option key={k} value={k}>{tx(l)}</option>)}</select><input type="search" aria-label={tx('Search tasks')} placeholder={tx('Search')} value={q} onChange={(e) => go(() => setQ(e.target.value))} className="input max-w-xs" /></div>
    {!data ? <Wait error={error} /> : data.items.length ? <ul className="card divide-y divide-line">{data.items.map((t: any) => <TaskRow key={t.id} t={t} open={() => setOpen(t.id)} />)}</ul> : <Empty>{status === 'open' && !q && !cat ? tx('No open tasks. Well done!') : tx('No tasks match.')}</Empty>}
    {data?.total > 50 && <div className="mt-4 flex items-center gap-3"><button className="btn-soft btn-sm" disabled={page < 2} onClick={() => setPage(page - 1)}>{tx('Previous')}</button>{tx('Page')}{' '}{page}<button className="btn-soft btn-sm" disabled={page * 50 >= data.total} onClick={() => setPage(page + 1)}>{tx('Next')}</button></div>}
    {add && opts && <TaskForm opts={opts} onClose={() => setAdd(false)} onSaved={load} />}{open && <TaskDetail id={open} opts={opts} onClose={() => setOpen(null)} onChange={load} />}</>;
}
