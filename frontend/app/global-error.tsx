'use client';
export default function Fatal() {
  return <html lang="en"><body style={{ fontFamily: 'system-ui', display: 'grid', placeItems: 'center', minHeight: '100dvh', background: '#071C46', color: '#fff', textAlign: 'center' }}>
    <div><h1>CIMS is not available right now</h1><p>The server did not answer. Please try again in a moment.</p><button onClick={() => location.reload()} style={{ background: '#F5B51B', color: '#071C46', border: 0, borderRadius: 24, padding: '12px 28px', fontSize: 16, fontWeight: 700 }}>Try again</button></div></body></html>;
}
