import { LockedDownload } from '@/components/locked';
import { limits } from '@/components/members-only';
import { Download } from 'lucide-react';
import { Empty } from '@/components/ui';
import { day } from '@/lib/format';
import { getMine, getTx } from '@/lib/server';
export const metadata = { title: 'Documents' };
export default async function PublicDocuments() { const tx = await getTx();
  const d = (await getMine<{ items: any[] }>('/documents'))!;
  const l = await limits();
  return <div className="wrap max-w-4xl py-12"><h1 className="text-4xl">{tx('Documents')}</h1><p className="mt-2 text-lg text-muted">{tx('Documents that the choir shares with everyone.')}</p>
    <div className="mt-8">{d.items.length ? <ul className="divide-y divide-line border-y border-line">{d.items.map((x) => <li key={x.id} className="flex flex-wrap items-center gap-4 py-5"><div className="min-w-[min(14rem,100%)] flex-1"><h2 className="text-xl">{x.title}</h2>{x.description && <p>{x.description}</p>}<p className="text-sm text-muted">{day(x.current.date, tx.lang)}</p></div>{l.can_download ? <a className="icon-btn" title={tx('Open file')} href={`/api/documents/files/${x.current.id}`} target="_blank" rel="noopener"><Download size={19} aria-hidden /><span className="sr-only">{tx('Open file')}: {x.title}</span></a> : <LockedDownload icon className="icon-btn" label="Open file" name={x.title} text="Approved members can open and download these documents." />}</li>)}</ul> : <Empty>{tx('No documents are published yet.')}</Empty>}</div></div>;
}
