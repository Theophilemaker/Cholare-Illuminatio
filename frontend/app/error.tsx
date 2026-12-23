'use client';
export default function Oops({ retry, reset }: { retry?: () => void; reset?: () => void }) {
  return (
    <main className="grid min-h-dvh place-items-center p-6 text-center"><div><h1 className="text-3xl">We cannot load this page right now</h1>
      <p className="mt-2 text-muted">The CIMS server did not answer. Please wait a moment and try again.</p>
      <button className="btn-gold mt-6" onClick={() => (retry ?? reset ?? (() => location.reload()))()}>Try again</button></div></main>
  );
}
