import { Live } from '@/components/live';
import { getMine, getTx } from '@/lib/server';
import type { Stream } from '@/lib/types';
export async function generateMetadata() { return { title: (await getTx())('Livestream') }; }
export default async function LivePage() { const tx = await getTx();
  return <div className="wrap py-12"><h1 className="text-4xl">{tx('Livestream')}</h1><p className="mb-9 mt-2 text-lg text-muted">{tx('Pray and sing with us, wherever you are.')}</p><Live items={(await getMine<Stream[]>('/site/streams'))!} /></div>;
}
