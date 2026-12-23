'use client';
import { Printer } from 'lucide-react';
import { Title, useData, Wait } from '@/components/session';
import { Empty, Logo, useSite } from '@/components/ui';
import { day } from '@/lib/format';
export default function Birthdays() {
  const { data: d, error } = useData<any>('/birthdays'); const { identity } = useSite().site;
  if (!d) return <Wait error={error} />;
  const today = d.items.filter((b: any) => b.days === 0), later = d.items.filter((b: any) => b.days > 0);
  const List = ({ title, items }: { title: string; items: any[] }) => items.length > 0 && <section className="mt-8"><h2 className="mb-3 text-xl">{title}</h2><ul className="card divide-y divide-line">{items.map((b) => <li key={b.name + b.date} className="flex items-center gap-4 p-4">{b.photo_id ? <img src={`/api/media/${b.photo_id}/320`} alt="" className="size-11 rounded-full object-cover" /> : <span className="grid size-11 place-items-center rounded-full bg-navy font-bold text-gold">{b.name[0]}</span>}<div className="flex-1"><p className="font-semibold">{b.me ? 'You' : b.name}{b.turns && `, turns ${b.turns}`}</p><p className="text-sm text-muted">{day(b.date).replace(/ \d{4}$/, '')}{b.visibility === 'leadership' && !b.me && ' (leaders only, please keep it private)'}</p></div><span className="text-muted">{b.days === 0 ? 'Today' : b.days === 1 ? 'Tomorrow' : `In ${b.days} days`}</span></li>)}</ul></section>;
  return <><Title sub="You see only birthdays that members chose to share. Change your own choice in your profile.">Birthdays</Title>
    {d.my_card && <section aria-label="Your birthday card" className="relative mx-auto max-w-2xl overflow-hidden rounded-2xl border-4 border-gold bg-navy p-8 text-center text-white sm:p-12"><div className="flex justify-center"><Logo onDark /></div><p className="mt-8 font-serif text-5xl text-gold">Happy Birthday</p><p className="mt-2 font-serif text-3xl">{d.my_card.name}</p><p className="mx-auto mt-6 max-w-[44ch] text-lg leading-relaxed">{d.my_card.greeting}</p><p className="mt-6 font-serif italic text-gold">{identity.motto}</p><button onClick={() => print()} className="btn-line no-print mt-6"><Printer size={18} aria-hidden />Print or save</button></section>}
    <List title="Today" items={today} /><List title="Next 30 days" items={later.filter((b: any) => b.days <= 30)} /><List title="Later this year" items={later.filter((b: any) => b.days > 30)} />{!d.items.length && <Empty>No one has shared a birthday yet. Be the first, in your profile.</Empty>}</>;
}
