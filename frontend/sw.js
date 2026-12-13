const SHELL_CACHE = 'verbum-shell-v2';
const RUNTIME_CACHE = 'verbum-runtime-v2';
const SHELL_ASSETS = ['/', '/index.html', '/manifest.webmanifest', '/privacy.html', '/terms.html'];

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(SHELL_CACHE).then((cache) => cache.addAll(SHELL_ASSETS)));
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(
      keys.filter((k) => k !== SHELL_CACHE && k !== RUNTIME_CACHE).map((k) => caches.delete(k))
    ))
  );
  self.clients.claim();
});

function isRuntimeCacheable(url) {
  return url.hostname === 'liturgia.up.railway.app'
    || url.hostname === 'oraetlabora.com.br'
    || (url.hostname === 'cdn.jsdelivr.net' && url.pathname.includes('biblia-db'));
}

self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET' || event.request.url.includes('/api/')) return;
  const url = new URL(event.request.url);
  if (isRuntimeCacheable(url)) {
    // Stale-while-revalidate: serve cache instantly (offline week), refresh in background.
    event.respondWith(
      caches.open(RUNTIME_CACHE).then(async (cache) => {
        const cached = await cache.match(event.request);
        const network = fetch(event.request).then((resp) => {
          if (resp && resp.ok) cache.put(event.request, resp.clone());
          return resp;
        }).catch(() => cached);
        return cached || network;
      })
    );
    return;
  }
  event.respondWith(
    fetch(event.request).then((resp) => {
      if (resp && resp.ok && url.origin === self.location.origin) {
        const copy = resp.clone();
        caches.open(SHELL_CACHE).then((cache) => cache.put(event.request, copy));
      }
      return resp;
    }).catch(() => caches.match(event.request).then((r) => r || caches.match('/index.html')))
  );
});
