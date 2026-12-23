'use client';
import { useTx } from '@/components/ui';
export default function Oops({ retry, reset }: { retry?: () => void; reset?: () => void }) {
  const tx = useTx();
  return (
    <main className="grid min-h-dvh place-items-center p-6 text-center"><div><h1 className="text-3xl">{tx('We cannot load this page right now')}</h1>
      <p className="mt-2 text-muted">{tx('The CIMS server did not answer. Please wait a moment and try again.')}</p>
      <button className="btn-gold mt-6" onClick={() => (retry ?? reset ?? (() => location.reload()))()}>{tx('Try again')}</button></div></main>
  );
}
