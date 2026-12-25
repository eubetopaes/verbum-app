const SHELL_CACHE = 'verbum-shell-v5';
const RUNTIME_CACHE = 'verbum-runtime-v5';
const SHELL_ASSETS = ['/', '/index.html', '/manifest.webmanifest', '/privacy.html', '/terms.html', '/robots.txt', '/sitemap.xml'];
const LITURGY_API = 'https://liturgia.up.railway.app/v2/';

function liturgyUrlsNext7Days() {
  const urls = [];
  const today = new Date();
  for (let i = 0; i < 7; i++) {
    const d = new Date(today.getFullYear(), today.getMonth(), today.getDate() + i);
    const dia = String(d.getDate()).padStart(2, '0');
    const mes = String(d.getMonth() + 1).padStart(2, '0');
    urls.push(LITURGY_API + '?dia=' + dia + '&mes=' + mes + '&ano=' + d.getFullYear());
  }
  return urls;
}

// Pré-download garantido da liturgia dos próximos 7 dias (offline da semana).
// Falha de um dia não derruba os outros nem a instalação.
function precacheWeekLiturgy() {
  return caches.open(RUNTIME_CACHE).then((cache) =>
    Promise.all(liturgyUrlsNext7Days().map((url) =>
      cache.match(url).then((hit) => hit || fetch(url).then((resp) => {
        if (resp && resp.ok) return cache.put(url, resp.clone());
      }).catch(() => {}))
    ))
  ).catch(() => {});
}

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE)
      .then((cache) => Promise.all(SHELL_ASSETS.map((a) => cache.add(a).catch(() => {}))))
      .then(() => precacheWeekLiturgy())
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(
      keys.filter((k) => k !== SHELL_CACHE && k !== RUNTIME_CACHE).map((k) => caches.delete(k))
    )).then(() => precacheWeekLiturgy())
  );
  self.clients.claim();
});

function isRuntimeCacheable(url) {
  return url.hostname === 'liturgia.up.railway.app'
    || url.hostname === 'oraetlabora.com.br'
    || (url.hostname === 'cdn.jsdelivr.net' && url.pathname.includes('biblia-db'));
}

self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;
  const url = new URL(event.request.url);
  // Só ignora a API de conta (mesma origem); APIs externas de conteúdo
  // (liturgia, Ora et Labora) entram no runtime cache abaixo.
  if (url.origin === self.location.origin && url.pathname.startsWith('/api/')) return;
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
