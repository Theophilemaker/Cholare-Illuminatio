/* CIMS service worker. It keeps an offline page and the design files.
   It never stores /api answers or dashboard pages, so private data does not stay on a shared phone. */
const CACHE = 'cims-v1';
const CORE = ['/offline', '/brand/logo-mark.svg', '/icons/icon-192.png'];

self.addEventListener('install', (e) => { e.waitUntil(caches.open(CACHE).then((c) => c.addAll(CORE)).then(() => self.skipWaiting())); });
self.addEventListener('activate', (e) => { e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin || url.pathname.startsWith('/api/')) return;
  if (e.request.mode === 'navigate') { e.respondWith(fetch(e.request).catch(() => caches.match('/offline'))); return; }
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
