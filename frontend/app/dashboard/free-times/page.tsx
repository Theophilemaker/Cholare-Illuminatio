'use client';
import { FreeOverview } from '@/components/free-times';
import { useUser } from '@/components/session';
import { Notice, useTx } from '@/components/ui';
export default function Page() { const tx = useTx(); return useUser().can('events.manage') ? <FreeOverview /> : <Notice kind="bad">{tx('Your role does not allow this page. Ask the President or the Admin.')}</Notice>; }
