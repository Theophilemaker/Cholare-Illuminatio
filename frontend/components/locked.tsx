'use client';
import { useState } from 'react';
import Link from 'next/link';
import { Download, Lock } from 'lucide-react';
import { Modal, useTx } from './ui';

/** The download button of a visitor. The message about members shows only after a click. */
export function LockedDownload({ text, label, name, className, icon }: { text: string; label: string; name: string; className: string; icon?: boolean }) {
  const tx = useTx(); const [open, setOpen] = useState(false);
  return <><button type="button" className={className} title={icon ? tx(label) : undefined} onClick={() => setOpen(true)}><Download size={icon ? 19 : 16} aria-hidden />{icon ? <span className="sr-only">{tx(label)}: {name}</span> : <>{tx(label)}<span className="sr-only"> {name}</span></>}</button>
    <Modal open={open} onClose={() => setOpen(false)} title="For members"><p className="flex items-start gap-3 text-lg"><Lock size={24} className="mt-0.5 shrink-0 text-warn" aria-hidden />{tx(text)}</p>
      <div className="mt-6 flex flex-wrap gap-3"><Link href="/login" className="btn-gold">{tx('Sign in')}</Link><Link href="/register" className="btn-soft">{tx('Join Our Choir')}</Link></div></Modal></>;
}
