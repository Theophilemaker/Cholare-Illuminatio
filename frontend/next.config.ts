import type { NextConfig } from 'next';

const backend = (process.env.BACKEND_URL || 'http://localhost:8000').replace(/\/$/, '');

const config: NextConfig = {
  poweredByHeader: false,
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
        { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=()' },
        { key: 'Strict-Transport-Security', value: 'max-age=31536000' },
      ] },
      { source: '/sw.js', headers: [{ key: 'Cache-Control', value: 'no-cache' }] },
    ];
  },
};
export default config;
