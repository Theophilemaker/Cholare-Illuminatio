import Link from 'next/link';
export default function NotFound() {
  return <main className="grid min-h-[70dvh] place-items-center p-6 text-center"><div><h1 className="text-3xl">This page does not exist</h1><p className="mt-2 text-muted">It may have been moved or removed.</p><Link href="/" className="btn-gold mt-6">Go to the homepage</Link></div></main>;
}
