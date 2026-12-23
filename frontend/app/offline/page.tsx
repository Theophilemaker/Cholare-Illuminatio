export const metadata = { title: 'Offline' };
export default function Offline() {
  return (
    <main className="grid min-h-dvh place-items-center bg-navy p-6 text-center text-white"><div>
      <img src="/brand/logo-mark.svg" alt="" className="mx-auto h-28" />
      <h1 className="mt-6 text-3xl text-white">You are offline</h1><p className="mt-2 text-white/85">CIMS needs an internet connection for this page.</p>
      <a href="/" className="btn-gold mt-6">Try again</a></div></main>
  );
}
