/* BOMB ARENA: Math Battle — service worker
 *
 * Scope: the folder this file sits in (https://abamprompt.github.io/Bomb-Arena/).
 *
 * Strategy
 *   - Game page (index.html): network first, so a new version is used as soon as it is online.
 *     The saved copy is only used when the network fails (offline).
 *   - Icons, logo, manifest: cached at install, refreshed in the background.
 *   - Libraries from CDNs (Phaser, Supabase JS, Google Fonts): cached on first use. Their URLs
 *     carry a version number, so a cached copy never goes stale.
 *   - Supabase API, login, realtime and anything that is not a GET: never cached.
 *
 * Updating: change VERSION below whenever this file's list of files changes. Old caches are
 * deleted when the new worker activates. The page is never reloaded during a match.
 */
const VERSION = 'v4-2026-12-15-lan-reconnect';
const APP_CACHE = `ba-app-${VERSION}`;
const CDN_CACHE = 'ba-cdn-v1';

const APP_FILES = [
  './',
  './manifest.webmanifest',
  './assets/brand/logo.webp',
  './assets/icons/icon-32.png',
  './assets/icons/icon-48.png',
  './assets/icons/icon-96.png',
  './assets/icons/icon-180.png',
  './assets/icons/icon-192.png',
  './assets/icons/icon-512.png',
  './assets/icons/icon-maskable-192.png',
  './assets/icons/icon-maskable-512.png',
];

// Game libraries, saved at install so the game also opens offline after the very first visit.
const CDN_FILES = [
  'https://cdnjs.cloudflare.com/ajax/libs/phaser/3.80.1/phaser.min.js',
  'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.45.4/dist/umd/supabase.min.js',
];

// Only these outside hosts are cached, and only their versioned library files.
const CDN_RULES = [
  (u) => u.hostname === 'cdnjs.cloudflare.com' && u.pathname.startsWith('/ajax/libs/phaser/'),
  (u) => u.hostname === 'cdn.jsdelivr.net' && u.pathname.startsWith('/npm/@supabase/supabase-js@'),
  (u) => u.hostname === 'fonts.googleapis.com' && u.pathname === '/css2',
  (u) => u.hostname === 'fonts.gstatic.com',
];

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(APP_CACHE);
    // cache: 'reload' skips the browser's HTTP cache so the newest files are stored.
    await cache.addAll(APP_FILES.map((url) => new Request(url, { cache: 'reload' })));
    // Best effort: a CDN hiccup must not stop the worker from installing.
    const cdn = await caches.open(CDN_CACHE);
    await Promise.all(CDN_FILES.map(async (url) => {
      try {
        if (await cdn.match(url)) return;
        const res = await fetch(url, { mode: 'cors', credentials: 'omit' });
        if (res.ok) await cdn.put(url, res);
      } catch (e) { /* cached later on first use */ }
    }));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const keep = new Set([APP_CACHE, CDN_CACHE]);
    for (const key of await caches.keys()) {
      if (key.startsWith('ba-') && !keep.has(key)) await caches.delete(key);
    }
    if (self.registration.navigationPreload) await self.registration.navigationPreload.enable();
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);

  if (url.origin === self.location.origin) {
    if (!url.pathname.startsWith(new URL(self.registration.scope).pathname)) return;
    if (req.mode === 'navigate') { event.respondWith(pageNetworkFirst(event)); return; }
    event.respondWith(staleWhileRevalidate(req));
    return;
  }
  if (CDN_RULES.some((rule) => rule(url))) event.respondWith(cdnCacheFirst(req));
  // Everything else (Supabase API, auth, realtime, other sites) goes straight to the network.
});

async function pageNetworkFirst(event) {
  const cache = await caches.open(APP_CACHE);
  try {
    const preload = await event.preloadResponse;
    // no-cache: ask the server if the page changed (cheap 304 when it did not).
    const res = preload || await fetch(event.request, { cache: 'no-cache' });
    if (res.ok) await cache.put('./', res.clone());
    return res;
  } catch (err) {
    const saved = await cache.match('./');
    if (saved) return saved;
    return new Response('<h1>BOMB ARENA</h1><p>You are offline and the game has not been saved on this device yet. Connect to the internet and open it once.</p>',
      { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } });
  }
}

async function staleWhileRevalidate(req) {
  const cache = await caches.open(APP_CACHE);
  const saved = await cache.match(req, { ignoreSearch: true });
  const fresh = fetch(req).then((res) => {
    if (res.ok) cache.put(req, res.clone());
    return res;
  }).catch(() => null);
  return saved || (await fresh) || new Response('', { status: 504 });
}

async function cdnCacheFirst(req) {
  const cache = await caches.open(CDN_CACHE);
  const saved = await cache.match(req);
  if (saved) return saved;
  const res = await fetch(req);
  // ok = CORS response; type opaque = the Google Fonts stylesheet (no CORS header on <link>).
  if (res.ok || res.type === 'opaque') cache.put(req, res.clone());
  return res;
}
