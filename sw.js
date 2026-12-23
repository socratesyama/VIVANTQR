// The build should replace the build identifier on every release.
// Keep every VIVANTQR cache under one namespace so other apps on the same
// origin are neither read from nor removed during activation.
const CACHE_PREFIX = 'vivantqr-';
const V = 'vivantqr-kg-bc919941';
const LEGACY_CACHE_NAMES = ['kg-bc919941'];
const A = [
  'assets/index-c6bc1b01.css',
  'assets/index-bc919941.js',
  'icon.svg',
  'icon-180.png',
  'icon-192.png',
  'icon-512.png',
  'index.html',
  'manifest.webmanifest'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(V).then(cache => cache.addAll(['./', ...A]))
  );
});

// skipWaiting is intentionally opt-in: the app asks for it only after the
// user chooses to apply an available update.
self.addEventListener('message', event => {
  if (event.data === 'skip') event.waitUntil(self.skipWaiting());
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    const cacheNames = await caches.keys();
    const obsoleteVivantQrCaches = cacheNames.filter(name =>
      (name.startsWith(CACHE_PREFIX) && name !== V) ||
      LEGACY_CACHE_NAMES.includes(name)
    );
    await Promise.all(obsoleteVivantQrCaches.map(name => caches.delete(name)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET' || new URL(request.url).origin !== location.origin) return;

  event.respondWith((async () => {
    // Search only this app's cache. caches.match() searches every cache on
    // the origin and can accidentally return another app's response.
    const cache = await caches.open(V);
    const cachedResponse = await cache.match(request, { ignoreSearch: true });
    if (cachedResponse) return cachedResponse;

    if (request.mode === 'navigate') {
      const appShell = await cache.match('./');
      if (appShell) return appShell;
    }

    return fetch(request);
  })());
});
