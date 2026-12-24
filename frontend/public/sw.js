/* CIMS service worker. It keeps the design files and the page for work without internet.
   It never stores /api answers or dashboard pages. Private things are kept only by the offline page itself, encrypted, when a member asks for it. */
const CACHE = 'cims-v2';
const CORE = ['/brand/logo-mark.svg', '/icons/icon-192.png'];

/* The offline page needs its own scripts. They are read from the page, so they always fit to the newest version. */
async function refresh() {
  const c = await caches.open(CACHE);
  const r = await fetch('/offline', { cache: 'no-store', credentials: 'same-origin' });
  if (!r.ok || r.redirected) return;
  const html = await r.clone().text();
  const files = [...new Set(html.match(/\/_next\/static\/[^"'\\\s)<>]+/g) || [])];
  await Promise.all(files.map(async (f) => {
    if (await c.match(f)) return;
    const x = await fetch(f); if (!x.ok) return;
    if (f.split('?')[0].endsWith('.css')) { const css = await x.clone().text(); const base = new URL(f, location.origin); await Promise.all([...new Set([...css.matchAll(/url\(["']?([^"')]+\.woff2)/g)].map((m) => new URL(m[1], base).pathname))].filter((u) => /latin/.test(u)).map(async (u) => { if (!(await c.match(u))) { const y = await fetch(u); if (y.ok) await c.put(u, y); } })); }
    await c.put(f, x);
  }));
  await c.put('/offline', r);
}
self.addEventListener('install', (e) => { e.waitUntil(caches.open(CACHE).then((c) => c.addAll(CORE)).then(() => refresh().catch(() => {})).then(() => self.skipWaiting())); });
self.addEventListener('activate', (e) => { e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('message', (e) => { if (e.data === 'offline-page') e.waitUntil(refresh().then(() => e.ports[0]?.postMessage('ok')).catch(() => e.ports[0]?.postMessage('failed'))); });
self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin || url.pathname.startsWith('/api/')) return;
  if (e.request.mode === 'navigate') {
    e.respondWith(fetch(e.request).catch(async () => url.pathname === '/offline' ? (await caches.match('/offline', { ignoreSearch: true })) || Response.error() : Response.redirect('/offline', 302)));
    return;
  }
  if (/^\/(_next\/static|brand|icons)\//.test(url.pathname)) {
    e.respondWith(caches.match(e.request).then((hit) => hit || fetch(e.request).then((r) => {
      if (r.ok) { const copy = r.clone(); caches.open(CACHE).then((c) => c.put(e.request, copy)); }
      return r;
    })));
  }
});

/* Notifications. The text comes encrypted from CIMS and is already in the language of the person. */
self.addEventListener('push', (e) => {
  let d = {};
  try { d = e.data.json(); } catch { /* an empty message still shows something */ }
  e.waitUntil(self.registration.showNotification(d.title || 'CIMS', { body: d.title ? 'CIMS' : '', icon: '/icons/icon-192.png', badge: '/icons/favicon-48.png', data: { url: d.url || '/dashboard/notifications' } }));
});
self.addEventListener('notificationclick', (e) => {
  e.notification.close();
  const url = new URL(e.notification.data?.url || '/dashboard/notifications', location.origin);
  if (url.origin !== location.origin) return;
  e.waitUntil(self.clients.matchAll({ type: 'window' }).then((ws) => { const w = ws.find((x) => new URL(x.url).origin === location.origin); return w ? w.focus().then((x) => x.navigate(url.href)) : self.clients.openWindow(url.href); }));
});
