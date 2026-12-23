const CACHE_NAME = 'dental-public-assets-v2';
self.addEventListener('install', event => {
    event.waitUntil(self.skipWaiting());
});
self.addEventListener('activate', event => {
    event.waitUntil((async () => {
        for (const name of await caches.keys()) {
            if (name.startsWith('dental-management-') || name.startsWith('dental-public-assets-') && name !== CACHE_NAME) {
                await caches.delete(name);
            }
        }
        await self.clients.claim();
    })());
});
self.addEventListener('fetch', event => {
    const url = new URL(event.request.url);
    if (event.request.method !== 'GET' || url.origin !== self.location.origin || !url.pathname.startsWith('/static/')) return;
    event.respondWith((async () => {
        const cache = await caches.open(CACHE_NAME);
        const cached = await cache.match(event.request);
        if (cached) return cached;
        const response = await fetch(event.request);
        if (response.ok && !response.headers.get('Cache-Control')?.includes('private')) {
            await cache.put(event.request, response.clone());
        }
        return response;
    })());
});
