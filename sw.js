const CACHE = 'ctfkit-pages-1fd836cede74';
const root = new URL(self.registration.scope);
const app = new URL('index.html', root);
const assets = ['manifest.webmanifest', 'icons/ctfkit-180.png', 'icons/ctfkit-192.png', 'icons/ctfkit-512.png']
  .map(name => new URL(name, root).href);

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(cache =>
    cache.addAll([app, ...assets].map(url => new Request(url, {cache: 'reload'}))))
    .then(() => self.skipWaiting()));
});

self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith('ctfkit-pages-') && key !== CACHE)
    .map(key => caches.delete(key)))).then(() => self.clients.claim()));
});

self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if (url.origin !== root.origin || event.request.method !== 'GET') return;
  const home = event.request.mode === 'navigate' && (url.pathname === root.pathname || url.pathname === app.pathname);
  if (!home && !assets.includes(url.href)) return;

  event.respondWith((async () => {
    const cached = await (await caches.open(CACHE)).match(home ? app : url);
    if (!home && cached) return cached;
    try {
      const response = await fetch(event.request);
      return response.ok || !cached ? response : cached;
    } catch (error) {
      if (!cached) throw error;
      return cached;
    }
  })());
});
