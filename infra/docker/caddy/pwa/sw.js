// Service worker del portal (scope = carpeta donde se sirve: /portal/ o /QA/). Solo ofrece una pantalla offline para navegaciones.
// No cachea websocket, sesión, datos ni el iframe de Metabase.
const CACHE = "olist-pwa-v1";
const OFFLINE_URL = new URL("offline.html", self.registration.scope).href;
const PRECACHE = [OFFLINE_URL, new URL("pwa-icons/icon-192.png", self.registration.scope).href];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.mode !== "navigate") return; // todo lo demás va directo a la red
  event.respondWith(fetch(req).catch(() => caches.match(OFFLINE_URL)));
});
