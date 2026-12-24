'use client';
import { ArrowLeft, Printer } from 'lucide-react';
import { day } from '@/lib/format';
import { useData, Wait } from '../session';
import { useSite, useTx } from '../ui';

/** A letter on paper. The signatures are written by hand. */
export function Letter({ id, back }: { id: string; back: () => void }) {
  const tx = useTx(); const { identity: i } = useSite().site; const { data: d, error } = useData<any>(`/elections/leadership/${id}`); if (!d) return <Wait error={error} />;
  return <><div className="no-print mb-6 flex flex-wrap items-center justify-between gap-3"><button className="link inline-flex items-center gap-2 py-2" onClick={back}><ArrowLeft size={17} aria-hidden />{tx('Leaders and history')}</button><button className="btn-gold" onClick={() => window.print()}><Printer size={18} aria-hidden />{tx('Print or save as PDF')}</button></div>
    <article className="card mx-auto max-w-3xl space-y-7 p-8 sm:p-14 print:border-0 print:p-0"><div className="border-b-4 border-gold pb-5 text-center"><p className="font-serif text-2xl font-semibold uppercase tracking-wide text-heading">{i.name}</p><p className="font-serif italic text-muted">{i.motto}</p></div><h1 className="text-center text-3xl">{tx('Letter of appointment')}</h1>
      <p className="text-lg leading-relaxed">{tx('By the election “{0}”, with its result of {1}, the members of the choir have chosen', d.election, day(d.decided_on))}</p><p className="text-center font-serif text-3xl font-semibold text-heading">{d.name}</p><p className="text-center text-lg">{tx('for the office')} <strong>{tx(d.role_title)}</strong><br />{tx('from {0} until {1}', day(d.start_date), day(d.end_date))}.</p>
      {d.responsibilities && <div><h2 className="mb-1 text-lg">{tx('Responsibilities')}</h2><p className="whitespace-pre-wrap">{d.responsibilities}</p></div>}<div className="grid grid-cols-2 gap-10 pt-16 text-center text-sm">{['For the election committee', 'For the choir'].map((x) => <p key={x} className="border-t border-ink pt-2">{tx(x)}</p>)}</div></article></>;
}
