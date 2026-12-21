// Service worker: opens the interface instantly and without a connection.
const VERSION = 'dw-shell-__VERSION__';
const SHELL = '__SHELL__';

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(VERSION)
    .then((cache) => cache.addAll(SHELL.map((url) => new Request(url, { cache: 'no-cache' }))))
    .then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil(caches.keys()
    .then((names) => Promise.all(names.filter((n) => n.startsWith('dw-shell-') && n !== VERSION).map((n) => caches.delete(n))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', (event) => {
  const { request } = event;
  const url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== location.origin) return;

  if (url.pathname === '/' || url.pathname.startsWith('/static/')) {
    event.respondWith(caches.open(VERSION)
      .then((cache) => cache.match(url.pathname, { ignoreVary: true }))
      .then((hit) => hit || fetch(request)));
  } else if (url.pathname.startsWith('/api/v1/files/')) {
    // Network first, so permission is always checked while online.
    event.respondWith(fetch(request).catch(async () => {
      const kept = await caches.open('dw-files').then((c) => c.match(url.pathname, { ignoreVary: true }));
      return kept || new Response('لا يوجد اتصال، والملف غير محفوظ على الجهاز. Offline: this file is not saved.',
        { status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
    }));
  }
});
