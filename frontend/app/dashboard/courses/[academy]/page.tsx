'use client';
import { Suspense, use } from 'react';
import { notFound } from 'next/navigation';
import { Academy } from '@/components/courses';
export default function Page({ params }: { params: Promise<{ academy: string }> }) { const { academy } = use(params); if (!['vocal', 'leadership'].includes(academy)) notFound(); return <Suspense><Academy key={academy} code={academy as 'vocal' | 'leadership'} /></Suspense>; }
