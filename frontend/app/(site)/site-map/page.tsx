import Link from 'next/link';
import { get, getTx } from '@/lib/server';
export const metadata = { title: 'Sitemap' };
export default async function SiteMap() { const tx = await getTx();
  const p = (await get<{ slug: string; title: string }[]>('/site/page-list'))!;
  return <div className="wrap py-12"><h1 className="mb-6 text-4xl">{tx('Sitemap')}</h1><ul className="columns-1 sm:columns-2 lg:columns-3"><li><Link href="/" className="link inline-block py-2">{tx('Home')}</Link></li>{[...p, { slug: 'documents', title: tx('Documents') }, { slug: 'guestbook', title: tx('Guestbook') }, { slug: 'forms', title: tx('Forms') }, { slug: 'certificate', title: tx('Check a certificate') }].map((x) => <li key={x.slug}><Link href={'/' + x.slug} className="link inline-block py-2">{x.title}</Link></li>)}</ul></div>;
}
