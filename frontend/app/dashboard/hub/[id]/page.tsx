'use client';
import Link from 'next/link';
import { useParams } from 'next/navigation';
import { useHubs } from '@/components/admin/shell';
import { Rise, Stagger } from '@/components/motion';
import { Title } from '@/components/session';
import { Notice, useTx } from '@/components/ui';

export default function HubPage() { const tx = useTx();
  const { id } = useParams<{ id: string }>(); const hub = useHubs().find((h) => h.id === id);
  if (!hub) return <Notice kind="bad">{tx('This page does not exist.')}</Notice>;
  return <><Title sub={tx(hub.about)}>{tx(hub.label)}</Title><Stagger className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{hub.pages.map((x) => <Rise key={x.href}><Link href={x.href} className="card lift flex h-full items-start gap-4 p-5"><span className="grid size-11 shrink-0 place-items-center rounded-xl bg-navy text-gold"><x.icon size={21} aria-hidden /></span><span className="min-w-0"><span className="block text-lg font-semibold text-heading">{tx(x.label)}</span><span className="mt-0.5 block text-[.9375rem] text-muted">{tx(x.about)}</span></span></Link></Rise>)}</Stagger></>;
}
