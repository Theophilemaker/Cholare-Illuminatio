'use client';
import { Suspense, use } from 'react';
import { Centre } from '@/components/centre';
export default function Page({ params }: { params: Promise<{ code: string }> }) { const { code } = use(params); return <Suspense><Centre key={code} code={code} /></Suspense>; }
