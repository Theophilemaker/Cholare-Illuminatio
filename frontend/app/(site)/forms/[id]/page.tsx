import { notFound } from 'next/navigation';
import { PublicForm } from '@/components/custom-forms';
import { get } from '@/lib/server';
export const metadata = { title: 'Form', robots: { index: false } };
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params; const f = /^[0-9a-f-]{36}$/.test(id) ? await get<any>(`/site/forms/${id}`) : null; if (!f) notFound();
  return <div className="wrap py-12"><h1 className="mb-3 text-4xl">{f.title}</h1>{f.description && <p className="mb-8 max-w-[65ch] whitespace-pre-wrap text-lg text-muted">{f.description}</p>}<PublicForm f={f} /></div>;
}
