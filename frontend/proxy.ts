import { NextResponse, type NextRequest } from 'next/server';

/** A fresh nonce for every page: only our own scripts can run (Content Security Policy). */
export function proxy(req: NextRequest) {
  if (req.nextUrl.pathname.startsWith('/api/')) {
    // Tell FastAPI who the visitor is. Anything a visitor sends under these names is replaced or removed.
    const h = new Headers(req.headers);
    h.delete('x-cims-proxy');
    h.set('x-cims-client-ip', (req.headers.get('x-forwarded-for') ?? '').split(',')[0].trim());
    const secret = process.env.PROXY_SECRET?.trim();
    if (secret) h.set('x-cims-proxy', secret);
    return NextResponse.next({ request: { headers: h } });
  }
  const nonce = btoa(crypto.randomUUID());
  const dev = process.env.NODE_ENV === 'development';
  // Private videos go straight from the bucket to the browser and back. Another provider can be added with STORAGE_ORIGIN.
  const buckets = ['https://*.r2.cloudflarestorage.com', 'https://*.amazonaws.com', 'https://*.supabase.co', 'https://*.backblazeb2.com', process.env.STORAGE_ORIGIN?.trim()].filter((x) => x && /^https?:\/\/[\w.*:-]+$/.test(x)).join(' ');
  const inside = req.nextUrl.pathname.startsWith('/dashboard') ? ` ${buckets}` : '';
  const csp = [
    "default-src 'self'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${dev ? " 'unsafe-eval'" : ''}`,
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob: https://i.ytimg.com",
    "font-src 'self'",
    `connect-src 'self'${dev ? ' ws:' : ''}${inside}`,
    `media-src 'self' blob:${inside}`,
    'frame-src https://www.youtube-nocookie.com https://www.google.com/maps/embed https://www.openstreetmap.org/export/embed.html',
    "worker-src 'self'", "manifest-src 'self'", "object-src 'none'", "base-uri 'self'", "form-action 'self'", "frame-ancestors 'none'",
  ].join('; ');
  const headers = new Headers(req.headers);
  headers.set('x-nonce', nonce);
  headers.set('Content-Security-Policy', csp);
  const res = NextResponse.next({ request: { headers } });
  res.headers.set('Content-Security-Policy', csp);
  return res;
}

export const config = { matcher: ['/api/:path*', '/((?!api|_next/static|_next/image|brand|icons|sw.js|favicon.ico).*)'] };
