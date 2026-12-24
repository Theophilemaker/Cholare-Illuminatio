import type { NextConfig } from 'next';

// These two addresses are public, not secrets. A value set in Vercel is used first; otherwise the live site uses its own defaults.
const onVercel = !!process.env.VERCEL;
const address = (value: string | undefined, live: string, local: string) => {
  const v = (value ?? '').trim().replace(/^["']|["']$/g, '').replace(/\/+$/, '');
  if (onVercel) return /^https:\/\/[^/\s]+$/.test(v) ? v : live; // "localhost" can never be right online
  return v || local;
};
const backend = address(process.env.BACKEND_URL, 'https://cholare-illuminatio.vercel.app', 'http://localhost:8000');
const site = address(process.env.SITE_URL, 'https://chorale-illuminatio.vercel.app', 'http://localhost:3000');

const config: NextConfig = {
  poweredByHeader: false,
  env: { BACKEND_URL: backend, SITE_URL: site },
  // The browser only ever talks to this site. /api is passed on to FastAPI, so the sign-in cookie stays first-party.
  async rewrites() {
    return [{ source: '/api/:path*', destination: `${backend}/api/:path*` }];
  },
  async redirects() {
    return [{ source: '/join', destination: '/register', permanent: false }];
  },
  async headers() {
    return [
      { source: '/:path*', headers: [
        { key: 'X-Content-Type-Options', value: 'nosniff' },
        { key: 'X-Frame-Options', value: 'DENY' },
        { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
        { key: 'Permissions-Policy', value: 'camera=(self), microphone=(self), xr-spatial-tracking=(self), geolocation=()' },
        { key: 'Strict-Transport-Security', value: 'max-age=31536000' },
      ] },
      { source: '/sw.js', headers: [{ key: 'Cache-Control', value: 'no-cache' }] },
    ];
  },
};
export default config;
