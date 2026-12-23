import Link from 'next/link';
import { getTx } from '@/lib/server';
export default async function NotFound() {
  const tx = await getTx();
  return <main className="grid min-h-[70dvh] place-items-center p-6 text-center"><div><h1 className="text-3xl">{tx('This page does not exist.')}</h1><p className="mt-2 text-muted">{tx('It may have been moved or removed.')}</p><Link href="/" className="btn-gold mt-6">{tx('Go to the homepage')}</Link></div></main>;
}
