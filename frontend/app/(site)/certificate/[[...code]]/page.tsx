import { CheckCertificate } from '@/components/certificates';
import { getTx } from '@/lib/server';
export const metadata = { title: 'Check a certificate', robots: { index: false } };
export default async function Page({ params }: { params: Promise<{ code?: string[] }> }) { const tx = await getTx();
  return <div className="wrap py-12"><h1 className="mb-3 text-4xl">{tx('Check a certificate')}</h1><p className="mb-8 max-w-[65ch] text-lg text-muted">{tx('Here you can see if a certificate was really issued by the choir.')}</p><CheckCertificate start={(await params).code?.[0] ?? ''} /></div>;
}
