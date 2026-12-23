import type { ReactNode } from 'react';
import { Chat } from '@/components/chat';
import { Footer } from '@/components/footer';
import { Header } from '@/components/header';
import { getSite } from '@/lib/server';
import Link from 'next/link';

export default async function SiteLayout({ children }: { children: ReactNode }) {
  const { home } = await getSite();
  return <>
    {home.notice && <p className="bg-gold px-4 py-2 text-center text-[15px] font-semibold text-navy">{home.notice_url ? <Link href={home.notice_url} className="underline underline-offset-4">{home.notice}</Link> : home.notice}</p>}
    <Header /><main id="main">{children}</main><Footer /><Chat />
  </>;
}
