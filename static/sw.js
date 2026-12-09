// ECWA Glory Concert — Service Worker
// Handles push notifications and offline static caching

const CACHE_NAME = 'glory-static-v5';
const STATIC_ASSETS = [
  '/',
  '/static/style.css',
  '/static/script.js',
  '/static/mature.css',
  '/static/admin-mature.css',
  '/static/images/admin-icon-192.png',
  '/static/images/admin-icon-512.png',
  '/static/images/ECWA LOGO-modified.png',
];

// ── Install: pre-cache static shell ──────────────────────────────────────
self.addEventListener('install', event => {
  self.skipWaiting();
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => cache.addAll(STATIC_ASSETS)).catch(() => {})
  );
});

// ── Activate: clean up old caches ────────────────────────────────────────
self.addEventListener('activate', event => {
  self.clients.claim();
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k)))
    )
  );
});

// ── Fetch: network-first, cache fallback for GET ─────────────────────────
self.addEventListener('fetch', event => {
  if (event.request.method !== 'GET') return;
  const url = new URL(event.request.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith('/admin') || url.pathname.startsWith('/api/') ||
      url.pathname === '/login' || url.pathname === '/logout' ||
      url.pathname === '/health' || url.pathname === '/csrf-token') return;
  event.respondWith(
    fetch(event.request)
      .then(response => {
        if (response.ok && (url.pathname.startsWith('/static/') ||
            event.request.mode === 'navigate')) {
          const clone = response.clone();
          caches.open(CACHE_NAME).then(cache => cache.put(event.request, clone));
        }
        return response;
      })
      .catch(() => caches.match(event.request).then(cached => cached || caches.match('/')))
  );
});

// ── Push Notification ─────────────────────────────────────────────────────
self.addEventListener('push', event => {
  let data = {};
  try {
    data = event.data ? event.data.json() : {};
  } catch {
    data = { body: 'There is a new Glory Concert update.' };
  }

  const options = {
    body: data.body || 'There is a new Glory Concert update.',
    icon: '/static/images/ECWA LOGO-modified.png',
    badge: '/static/images/ECWA LOGO-modified.png',
    vibrate: [200, 100, 200],
    tag: data.tag || 'glory-update',
    renotify: true,
    data: { url: data.url || '/' },
    actions: [
      { action: 'open', title: 'View Update' },
      { action: 'close', title: 'Dismiss' },
    ],
  };

  event.waitUntil(
    self.registration.showNotification(data.title || 'ECWA Glory Update', options)
  );
});

// ── Notification Click ────────────────────────────────────────────────────
self.addEventListener('notificationclick', event => {
  event.notification.close();

  if (event.action === 'close') return;

  const targetUrl = new URL(event.notification.data.url || '/', self.location.origin).href;

  event.waitUntil(
    clients.matchAll({ type: 'window', includeUncontrolled: true }).then(windowClients => {
      for (const client of windowClients) {
        if (client.url === targetUrl && 'focus' in client) return client.focus();
      }
      if (clients.openWindow) return clients.openWindow(targetUrl);
    })
  );
});
