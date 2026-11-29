/* Snapotail service worker: offline app shell + Android share target. */
const V = 'snapotail-v1';
const SCOPE = self.registration.scope;
const abs = p => new URL(p, SCOPE).href;
const SHELL = ['./', './manifest.webmanifest', './icons/icon-192.png', './icons/icon-512.png',
  ...['hiker.jpg','hiker-cut.webp','beach.jpg','surf.jpg','autumn.jpg','coast.jpg','road.jpg','palms.jpg','plane.jpg',
      'tower.jpg','tower-cut.webp','camera.jpg','camera-cut.webp','balloon.jpg','balloon-cut.webp'].map(f => './photos/' + f)].map(abs);

self.addEventListener('install', e => {
  e.waitUntil(caches.open(V).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k.startsWith('snapotail-v') && !k.startsWith(V)).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

async function receiveShare(req) {
  const form = await req.formData();
  const files = form.getAll('media').filter(f => f && f.size);
  const text = [form.get('title'), form.get('text'), form.get('url')].filter(Boolean).join(' ');
  const c = await caches.open('snapotail-share');
  for (const k of await c.keys()) await c.delete(k);
  let i = 0;
  for (const f of files) {
    await c.put(abs('./__share/' + i++), new Response(f, {
      headers: { 'content-type': f.type || 'application/octet-stream', 'x-name': encodeURIComponent(f.name || 'shared') }
    }));
  }
  await c.put(abs('./__share/meta'), new Response(JSON.stringify({ n: files.length, text, t: Date.now() })));
  return Response.redirect(abs('./?shared=1'), 303);
}

self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  if (r.method === 'POST' && u.href.startsWith(SCOPE) && u.pathname.endsWith('/share-target')) {
    e.respondWith(receiveShare(r)); return;
  }
  if (r.method !== 'GET') return;
  if (r.mode === 'navigate') {
    e.respondWith(fetch(r).then(res => { const cp = res.clone(); caches.open(V).then(c => c.put(abs('./'), cp)); return res; })
      .catch(() => caches.match(abs('./'))));
    return;
  }
  if (u.origin === self.location.origin) {
    e.respondWith(caches.match(r).then(m => m || fetch(r).then(res => {
      if (res.ok) { const cp = res.clone(); caches.open(V).then(c => c.put(r, cp)); }
      return res;
    })));
    return;
  }
  if (/^(fonts\.googleapis\.com|fonts\.gstatic\.com|cdn\.jsdelivr\.net|unpkg\.com)$/.test(u.hostname)) {
    e.respondWith(caches.open(V + '-rt').then(async c => {
      const m = await c.match(r);
      const net = fetch(r).then(res => { if (res.ok || res.type === 'opaque') c.put(r, res.clone()); return res; }).catch(() => m);
      return m || net;
    }));
  }
});
