import Link from 'next/link';
import { Lock } from 'lucide-react';
import { getMine, getTx } from '@/lib/server';
import type { Limits } from '@/lib/types';

export const limits = async () => (await getMine<Limits>('/site/limits'))!;
/** Says kindly that more is inside, and how to come in. */
export async function Members({ text }: { text: string }) { const tx = await getTx();
  return <aside className="mt-10 flex flex-wrap items-center gap-x-6 gap-y-4 rounded-xl border-l-4 border-gold bg-navy p-6 text-white"><Lock size={26} className="shrink-0 text-gold" aria-hidden /><p className="min-w-[min(18rem,100%)] flex-1 text-lg">{text}</p><div className="flex flex-wrap gap-3"><Link href="/login" className="btn-gold">{tx('Sign in')}</Link><Link href="/register" className="btn-line">{tx('Join Our Choir')}</Link></div></aside>;
}
export async function More({ kind }: { kind: 'gallery' | 'videos' | 'songs' }) { const tx = await getTx(); const l = await limits(); const { shown, total } = l[kind];
  if (l.member) return null; const what = { gallery: 'You see {0} of {1} pictures. Approved members see all of them and can download them.', videos: 'You see {0} of {1} videos. Approved members see all of them.', songs: 'You see {0} of {1} songs. Approved members see the whole list and learn them.' }[kind];
  return shown < total ? <Members text={tx(what, shown, total)} /> : kind === 'gallery' && !l.can_download ? <Members text={tx('Approved members can download the pictures.')} /> : null;
}
