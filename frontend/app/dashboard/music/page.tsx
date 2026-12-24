'use client';
import { useTx } from '@/components/ui';
import { useState } from 'react';
import { Learning, Library, Practice, Progress, Quizzes, Rehearsals } from '@/components/music';
import { Title, useData, useUser, Wait } from '@/components/session';
export default function MusicPage() { const tx = useTx();
  const { data, error, load } = useData<any>('/music/overview'); const { can, user } = useUser(); const [tab, setTab] = useState('learn');
  if (!data) return <Wait error={error} />;
  const tabs = [['learn', 'My learning'], ['library', 'Library'], ['practice', 'Practice planner'], ['quizzes', 'Quizzes'], ['plans', 'Rehearsal plans'], ...(can('music.teach') || user.leads?.section.length ? [['progress', 'Progress of members']] : [])];
  return <><Title sub={data.section ? tx('Your voice: {0}', data.section.name) : undefined}>{tx('Music learning')}</Title><div role="tablist" className="mb-6 flex gap-6 overflow-x-auto border-b border-line">{tabs.map(([k, l]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)} className={`min-h-11 whitespace-nowrap border-b-[3px] font-semibold ${tab === k ? 'border-gold' : 'border-transparent text-muted'}`}>{tx(l)}</button>)}</div>
    {tab === 'learn' ? <Learning d={data} reload={load} /> : tab === 'library' ? <Library section={data.section} /> : tab === 'practice' ? <Practice d={data} reload={load} /> : tab === 'quizzes' ? <Quizzes reload={load} /> : tab === 'plans' ? <Rehearsals /> : <Progress />}</>;
}
