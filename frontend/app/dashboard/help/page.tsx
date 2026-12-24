'use client';
import Link from 'next/link';
import { HelpCentre } from '@/components/help';
import { Title, useUser } from '@/components/session';
import { useTx } from '@/components/ui';
export default function Help() { const tx = useTx(); const { can } = useUser();
  return <><Title sub={tx('Short steps for the pages that you can open.')} action={<Link href="/contact" className="btn-soft">{tx('Write to us')}</Link>}>{tx('Help Centre')}</Title><HelpCentre can={can} /></>;
}
