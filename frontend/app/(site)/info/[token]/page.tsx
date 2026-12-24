import { notFound } from 'next/navigation';
import { InfoForm } from '@/components/info';
import { getMine, getTx } from '@/lib/server';
export const metadata = { title: 'Member information', robots: { index: false } };
export default async function Page({ params }: { params: Promise<{ token: string }> }) {
  const { token } = await params; const d = /^[\w-]{8,60}$/.test(token) ? await getMine<any>(`/info/${token}`) : null; if (!d) notFound(); const tx = await getTx();
  return <div className="bg-tint"><div className="wrap py-10 sm:py-14"><header className="mx-auto mb-8 max-w-3xl"><h1 className="text-4xl">{d.title}</h1>{d.note && <p className="mt-3 whitespace-pre-wrap text-lg text-muted">{tx(d.note)}</p>}</header><InfoForm token={token} d={d} /></div></div>;
}
