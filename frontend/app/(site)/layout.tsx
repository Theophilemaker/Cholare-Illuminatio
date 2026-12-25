import type { ReactNode } from 'react';
import { Chat } from '@/components/chat';
import { Footer } from '@/components/footer';
import { NoticeBar } from '@/components/notice';
import { Header } from '@/components/header';
import { getSite, getTx } from '@/lib/server';
import Link from 'next/link';

export default async function SiteLayout({ children }: { children: ReactNode }) {
  const { custom, maintenance, identity } = await getSite(); const tx = await getTx();
  if (maintenance) return <main id="main" className="grid min-h-dvh place-items-center bg-navy p-6 text-center text-white"><div className="max-w-lg"><img src={identity.logo ? `/api/media/${identity.logo.id}/logo` : '/brand/logo-mark.svg'} alt="" className="mx-auto h-28 w-auto" /><p className="mt-4 font-serif text-2xl">{identity.name}</p><h1 className="mt-6 text-4xl text-white">{tx('We will be back soon')}</h1><p className="mt-3 text-lg">{tx(maintenance)}</p><p className="mt-8"><Link href="/login" className="underline underline-offset-4 hover:text-gold">{tx('Sign in as Admin')}</Link></p></div></main>;
  return <>
    {custom.css && <style dangerouslySetInnerHTML={{ __html: custom.css }} />}
    <NoticeBar />
    <Header /><main id="main">{children}</main><Footer /><Chat />
  </>;
}
