/* Minimal offline shell.
 *
 * Two strategies, because the two kinds of asset fail differently:
 *
 *   navigations (index.html)  network-first. index.html is the manifest naming
 *                             which hashed bundle to load, so a stale copy pins
 *                             the whole app to an old build — every rebuild
 *                             invisible, forever. Falls back to cache offline.
 *   /assets/*                 cache-first. Vite content-hashes these filenames,
 *                             so a given URL's bytes never change and a hit is
 *                             always correct.
 *   /api/*                    never touched. Study data must be live (FSRS).
 *
 * The version in CACHE is load-bearing: `activate` purges every cache whose key
 * differs, so bumping it is what evicts a poisoned shell. v1 was cache-first for
 * navigations and pinned installs to whatever build they first saw.
 */
const CACHE = "studyengine-shell-v2";
const SHELL = ["/", "/manifest.webmanifest", "/icon.svg"];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)));
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET" || url.pathname.startsWith("/api")) return;
  if (url.pathname === "/sw.js") return;

  // A navigation must reflect the deployed build, so the network wins whenever
  // it answers; the cache is the offline fallback, not the source of truth.
  if (event.request.mode === "navigate") {
    event.respondWith(
      fetch(event.request)
        .then((res) => {
          if (res.ok && url.origin === location.origin) {
            const copy = res.clone();
            caches.open(CACHE).then((c) => c.put(event.request, copy));
          }
          return res;
        })
        .catch(() => caches.match(event.request).then((hit) => hit || caches.match("/"))),
    );
    return;
  }

  event.respondWith(
    caches.match(event.request).then(
      (hit) =>
        hit ||
        fetch(event.request).then((res) => {
          if (res.ok && url.origin === location.origin) {
            const copy = res.clone();
            caches.open(CACHE).then((c) => c.put(event.request, copy));
          }
          return res;
        }),
    ),
  );
});
