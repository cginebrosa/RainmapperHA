// Only a generic field form. Never cache authenticated pages, API calls or tiles.
const scope = self.registration.scope;
const prefix = 'rainmapper-field-' + scope;
const cacheName = prefix + '7';
const assets = ['capture-offline.html', 'capture.js', 'capture-queue.js', 'capture-labels.js', 'capture-photo.js', 'capture.css']
  .map(name => scope + name);
self.addEventListener('install', event => event.waitUntil((async () => {
  await (await caches.open(cacheName)).addAll(assets);
  await self.skipWaiting();
})()));
self.addEventListener('activate', event => event.waitUntil((async () => {
  for (const key of await caches.keys()) if (key.startsWith(prefix) && key !== cacheName) await caches.delete(key);
  await self.clients.claim();
})()));
self.addEventListener('fetch', event => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = req.url.split('?')[0];
  const navigation = req.mode === 'navigate' && (url === scope || url === scope + 'index.html');
  if (!navigation && !assets.includes(url)) return;
  event.respondWith(fetch(req).catch(async () => {
    const cache = await caches.open(cacheName);
    return await cache.match(navigation ? assets[0] : url) || Response.error();
  }));
});
