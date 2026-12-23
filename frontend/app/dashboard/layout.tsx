import type { Metadata } from 'next';
import type { ReactNode } from 'react';
import { Shell } from '@/components/admin/shell';
export const metadata: Metadata = { title: 'Dashboard', robots: { index: false } };
export default function Layout({ children }: { children: ReactNode }) { return <Shell>{children}</Shell>; }
