'use client';
import { useTx } from '@/components/ui';
import { useState } from 'react';
import { Play } from 'lucide-react';
import type { VideoItem } from '@/lib/types';

/** Nothing loads from YouTube's player until the visitor presses play. */
export function VideoCard({ v }: { v: VideoItem }) { const tx = useTx();
  const [on, setOn] = useState(false);
  const [gone, setGone] = useState(false);
  return (
    <article>
      <div className="relative aspect-video overflow-hidden rounded-xl bg-navy">
        {on ? <iframe src={`https://www.youtube-nocookie.com/embed/${v.youtube_id}?autoplay=1`} title={v.title} allow="autoplay; encrypted-media; picture-in-picture; fullscreen" className="size-full" />
          : <button type="button" onClick={() => setOn(true)} aria-label={tx('Play {0}', v.title)} className="group size-full">
            {!gone && <img src={`https://i.ytimg.com/vi/${v.youtube_id}/hqdefault.jpg`} alt="" loading="lazy" onError={() => setGone(true)} className="size-full object-cover" />}
            <span className="absolute left-1/2 top-1/2 grid size-16 -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full bg-gold text-navy"><Play size={28} fill="currentColor" /></span></button>}
      </div>
      <h3 className="mt-3 font-serif text-lg font-semibold">{v.title}</h3>{v.description && <p className="mt-1 line-clamp-3 text-[.9375rem] text-muted">{v.description}</p>}
    </article>
  );
}
