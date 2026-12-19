// Service worker: makes the app open instantly and lets workers read cards without signal.
//  - App files (HTML/JS/CSS/fonts): served from the saved copy, refreshed in the background.
//  - Card and machine data: network first (always fresh when online), saved copy when offline.
//  - Everything else (uploads, voice clips, photos, anything that changes data): never touched.
const VERSION = "v1";
const APP = `anubhav-app-${VERSION}`;
const DATA = `anubhav-data-${VERSION}`;
const READ_API = [/\/machines$/, /\/machines\/[^/]+\/cards$/, /\/cards\/[0-9a-f-]{36}$/, /\/users$/];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(APP).then((c) => c.addAll(["/", "/favicon.svg", "/manifest.webmanifest"])));
  self.skipWaiting();
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((k) => ![APP, DATA].includes(k)).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("message", (e) => {
  // sent on sign-out so the next person on a shared phone does not see saved data
  if (e.data === "clear-data") caches.delete(DATA);
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.search.includes("X-Amz-")) return; // signed S3 links: leave alone

  if (READ_API.some((re) => re.test(url.pathname))) {
    e.respondWith(
      fetch(req)
        .then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(DATA).then((c) => c.put(req, copy));
          }
          return res;
        })
        .catch(() => caches.match(req).then((hit) => hit ?? Response.error())),
    );
    return;
  }

  if (url.origin === self.location.origin && !url.pathname.startsWith("/api")) {
    if (req.mode === "navigate") {
      // single-page app: every address opens the same page
      e.respondWith(fetch(req).catch(() => caches.match("/")));
      return;
    }
    e.respondWith(
      caches.match(req).then((hit) => {
        const fresh = fetch(req).then((res) => {
          if (res.ok) {
            const copy = res.clone(); // clone before the page starts reading the body
            caches.open(APP).then((c) => c.put(req, copy));
          }
          return res;
        });
        return hit ?? fresh;
      }),
    );
  }
});
