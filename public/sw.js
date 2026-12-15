/* Only immutable, explicitly public application assets are stored. API and navigation responses are never cached. */
const CACHE='sike-static-v2';
const ASSETS=['/assets/offline.html','/assets/sike-icon-192.png','/assets/sike-icon-512.png'];
self.addEventListener('install', event => event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(ASSETS))));
self.addEventListener('activate', event => event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith('sike-static-') && key !== CACHE).map(key => caches.delete(key)))).then(() => self.clients.claim())));
self.addEventListener('fetch', event => {
 const req=event.request, url=new URL(req.url);
 if(req.method!=='GET' || url.origin!==self.location.origin) return;
 if(req.mode==='navigate') { event.respondWith(fetch(req, {cache:'no-store'}).catch(() => caches.match('/assets/offline.html'))); return; }
 if(ASSETS.includes(url.pathname)) event.respondWith(caches.match(req).then(hit => hit || fetch(req)));
});
