"use strict";

// O arquivo estático isolado não registra manipuladores.
const config = /* PWA_CONFIG */ null;
if (config && self.registration.scope === new URL(config.scope, self.location.origin).href) {
    const prefix = config.prefix + ":";
    const cacheName = prefix + config.version;
    const offline = new URL(config.offline, self.location.origin);
    const assets = new Set();
    for (const path of config.assets) {
        const url = new URL(path, self.location.origin);
        if (url.origin === self.location.origin &&
            url.pathname.startsWith("/static/vettryx_ui/") &&
            /\.(css|js)$/.test(url.pathname)) {
            assets.add(url.href);
        }
    }

    async function preload(cache, url, page) {
        const response = await fetch(url, {
            credentials: "omit", redirect: "error", cache: "no-store",
        });
        const type = (response.headers.get("Content-Type") || "").split(";")[0].trim();
        const expected = page
            ? type === "text/html" && response.headers.get("X-Vettryx-Offline") === "1"
            : new URL(url).pathname.endsWith(".css")
                ? type === "text/css"
                : ["text/javascript", "application/javascript"].includes(type);
        if (response.status !== 200 || response.redirected || !expected ||
            /private|no-store/i.test(response.headers.get("Cache-Control") || "")) {
            throw new Error("Resposta incompatível com o cache público.");
        }
        await cache.put(url, response);
    }

    if (config.offlineEnabled) self.addEventListener("install", event => {
        event.waitUntil((async () => {
            const cache = await caches.open(cacheName);
            await preload(cache, offline.href, true);
            await Promise.all([...assets].map(url => preload(cache, url, false)));
        })());
    });

    self.addEventListener("activate", event => {
        event.waitUntil((async () => {
            const keys = await caches.keys();
            await Promise.all(keys.filter(key => key.startsWith(prefix) && key !== cacheName)
                .map(key => caches.delete(key)));
            await self.clients.claim();
        })());
    });

    self.addEventListener("push", event => {
        const data = event.data?.json() || {};
        const tasks = [self.registration.showNotification(data.title || "Notificação", {
            body: data.body, data: { url: data.url || "/" },
        })];
        if (Number.isSafeInteger(data.badge_count) && data.badge_count >= 0) {
            tasks.push(self.navigator.setAppBadge?.(data.badge_count));
        }
        event.waitUntil(Promise.all(tasks));
    });

    self.addEventListener("notificationclick", event => {
        event.notification.close();
        event.waitUntil((async () => {
            const target = new URL(event.notification.data?.url || "/", self.location.origin);
            if (target.origin !== self.location.origin || target.protocol !== self.location.protocol) return;
            const windows = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
            const existing = windows.find(client => client.url === target.href);
            return existing ? existing.focus() : self.clients.openWindow(target.href);
        })());
    });

    async function cached(url) {
        const cache = await caches.open(cacheName);
        return cache.match(url);
    }

    if (config.offlineEnabled) self.addEventListener("fetch", event => {
        const request = event.request;
        if (request.method !== "GET") return;
        const url = new URL(request.url);
        if (url.origin !== self.location.origin) return;
        if (request.mode === "navigate") {
            event.respondWith(fetch(request).catch(async error => {
                const fallback = await cached(offline.href);
                if (!fallback) throw error;
                return fallback;
            }));
        } else if (assets.has(url.href)) {
            event.respondWith(cached(url.href).then(response => response || fetch(request)));
        }
    });
}
