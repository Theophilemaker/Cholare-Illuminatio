'use client';
import { Printer } from 'lucide-react';
import { Title, useData, Wait } from '@/components/session';
import { Empty, Logo, useSite, useTx } from '@/components/ui';
import { day } from '@/lib/format';
export default function Birthdays() { const tx = useTx();
  const { data: d, error } = useData<any>('/birthdays'); const { identity } = useSite().site;
  if (!d) return <Wait error={error} />;
  const today = d.items.filter((b: any) => b.days === 0), later = d.items.filter((b: any) => b.days > 0);
  const List = ({ title, items }: { title: string; items: any[] }) => items.length > 0 && <section className="mt-8"><h2 className="mb-3 text-xl">{title}</h2><ul className="card divide-y divide-line">{items.map((b) => <li key={b.name + b.date} className="flex items-center gap-4 p-4">{b.photo_id ? <img src={`/api/media/${b.photo_id}/320`} alt="" className="size-11 rounded-full object-cover" /> : <span className="grid size-11 place-items-center rounded-full bg-navy font-bold text-gold">{b.name[0]}</span>}<div className="flex-1"><p className="font-semibold">{b.me ? tx('You') : b.name}{b.turns && tx(', turns {0}', b.turns)}</p><p className="text-sm text-muted">{day(b.date, undefined, false)}{b.visibility === 'leadership' && !b.me && tx(' (leaders only, please keep it private)')}</p></div><span className="text-muted">{b.days === 0 ? tx('Today') : b.days === 1 ? tx('Tomorrow') : tx('In {0} days', b.days)}</span></li>)}</ul></section>;
  return <><Title sub={tx('You see only birthdays that members chose to share. Change your own choice in your profile.')}>{tx('Birthdays')}</Title>
    {d.my_card && <section aria-label={tx('Your birthday card')} className="relative mx-auto max-w-2xl overflow-hidden rounded-2xl border-4 border-gold bg-navy p-8 text-center text-white sm:p-12"><div className="flex justify-center"><Logo onDark /></div><p className="mt-8 font-serif text-5xl text-gold">{tx('Happy Birthday')}</p><p className="mt-2 font-serif text-3xl">{d.my_card.name}</p><p className="mx-auto mt-6 max-w-[44ch] text-lg leading-relaxed">{d.my_card.greeting}</p><p className="mt-6 font-serif italic text-gold">{identity.motto}</p><button onClick={() => print()} className="btn-line no-print mt-6"><Printer size={18} aria-hidden />{tx('Print or save')}</button></section>}
    <List title={tx('Today')} items={today} /><List title={tx('Next 30 days')} items={later.filter((b: any) => b.days <= 30)} /><List title={tx('Later this year')} items={later.filter((b: any) => b.days > 30)} />{!d.items.length && <Empty>{tx('No one has shared a birthday yet. Be the first, in your profile.')}</Empty>}</>;
}
