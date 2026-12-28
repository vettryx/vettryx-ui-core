(() => {
    "use strict";
    const routes = document.currentScript.dataset;

    async function shareOrWhatsApp({ title, text, fileUrl, fileName, phone, fallbackUrl }) {
        const link = fallbackUrl || fileUrl;
        const url = link ? new URL(link, location.href).href : "";
        const message = [title, text, url].filter(Boolean).join("\n");
        const fallback = "https://wa.me/" + String(phone || "").replace(/\D/g, "") +
            "?text=" + encodeURIComponent(message);
        try {
            if (navigator.share && fileUrl && navigator.canShare) {
                const response = await fetch(fileUrl, { redirect: "error" });
                if (!response.ok) throw new Error();
                const blob = await response.blob();
                const files = [new File([blob], fileName || "arquivo", { type: blob.type })];
                if (navigator.canShare({ files })) return await navigator.share({ title, text, files });
            } else if (navigator.share && !fileUrl) {
                return await navigator.share({ title, text, ...(url && { url }) });
            }
        } catch (error) {
            if (error.name === "AbortError") return;
        }
        location.assign(fallback);
    }

    window.VettryxPWA = {
        setBadge: count => navigator.setAppBadge?.(count),
        clearBadge: () => navigator.clearAppBadge?.(),
        shareOrWhatsApp,
    };

    const buttons = () => document.querySelectorAll("[data-vx-push-toggle]");
    const banner = document.querySelector("[data-vx-push-banner]");
    const dismissal = "vx:push:dismissed:" + routes.swScope + ":" + routes.user;
    const supported = window.isSecureContext && navigator.serviceWorker &&
        window.PushManager && window.Notification;
    let busy = false;

    function render(active) {
        for (const button of buttons()) {
            button.setAttribute("aria-pressed", String(active));
            const label = button.querySelector("[data-vx-push-label]") || button;
            label.textContent = active ? "Notificações ativas" : "Ativar notificações";
        }
    }

    function urlBase64ToUint8Array(value) {
        const key = typeof value === "string" ? value.replace(/\s/g, "") : "";
        const invalid = new Error("Chave pública VAPID inválida. Confira a configuração do aplicativo.");
        if (!/^[A-Za-z0-9_-]{87}=?$/.test(key)) throw invalid;
        const raw = atob(key.replace(/-/g, "+").replace(/_/g, "/").padEnd(88, "="));
        const bytes = Uint8Array.from(raw, char => char.charCodeAt(0));
        if (bytes.length !== 65 || bytes[0] !== 4) throw invalid;
        return bytes;
    }

    async function managerReady() {
        const workers = navigator.serviceWorker;
        const scope = new URL(routes.swScope || "/", location.origin).href;
        const existing = await workers.getRegistration();
        if (routes.swUrl && existing?.scope !== scope) {
            await workers.register(routes.swUrl, { scope: routes.swScope });
        } else if (!existing) {
            throw new Error("Service Worker indisponível. Confira a configuração da PWA.");
        }
        const registration = await workers.ready;
        if (routes.swUrl && registration.scope !== scope) {
            throw new Error("O escopo do Service Worker não corresponde ao aplicativo.");
        }
        return registration.pushManager;
    }

    async function api(url, options) {
        const response = await fetch(url, { mode: "same-origin", redirect: "error", ...options });
        if (!response.ok) {
            let message = "Erro HTTP " + response.status + " no servidor de notificações.";
            if (response.status >= 400 && response.status < 500) {
                const body = await response.json().catch(() => null);
                const reason = [body?.detail, body?.error].find(
                    value => typeof value === "string" && value.trim()
                );
                if (reason) message = reason;
            }
            throw Object.assign(new Error(message), {
                status: response.status,
            });
        }
        return response;
    }

    function report(err, stage) {
        console.error("Web Push", stage, err.name, err.message, err.status ?? null);
        if (!stage) return;
        if (window.Notification?.permission === "denied") {
            alert("Notificações bloqueadas. Permita notificações nas configurações do site e do Android.");
        } else if (err.name === "InvalidAccessError" || err.name === "InvalidCharacterError") {
            alert("Chave pública VAPID inválida. Confira a configuração do aplicativo.");
        } else {
            alert(stage + " — " + err.message);
        }
    }

    async function toggle(activateOnly) {
        let stage = "Não foi possível solicitar permissão";
        try {
            if (!supported) throw new Error("Use HTTPS e um navegador com suporte a Web Push.");
            if (!routes.key || !routes.subscribe || !routes.unsubscribe) {
                throw new Error("Rotas de notificações indisponíveis.");
            }
            if (Notification.permission === "denied") throw new Error("Permissão bloqueada.");
            if (Notification.permission === "default" &&
                await Notification.requestPermission() !== "granted") {
                throw new Error("Permissão não concedida.");
            }
            stage = "Falha ao registrar ou ativar o Service Worker";
            let timer;
            const manager = await Promise.race([
                managerReady(),
                new Promise((_, reject) => {
                    timer = setTimeout(() => reject(new Error("Tempo de ativação esgotado.")), 15000);
                }),
            ]).finally(() => clearTimeout(timer));
            const current = await manager.getSubscription();
            const remove = current && !activateOnly;
            stage = "Falha ao consultar a chave VAPID";
            const response = await api(routes.key);
            const data = await response.json().catch(err => {
                throw Object.assign(err, { status: response.status });
            });
            stage = "Falha ao ativar notificações no navegador";
            const sub = current || await manager.subscribe({
                userVisibleOnly: true,
                applicationServerKey: urlBase64ToUint8Array(data.publicKey ?? data.public_key),
            });
            stage = "Falha ao salvar a preferência de notificações";
            try {
                await api(remove ? routes.unsubscribe : routes.subscribe, {
                    method: "POST",
                    headers: { "Content-Type": "application/json", "X-CSRFToken": data.csrfToken },
                    body: JSON.stringify(sub),
                });
            } catch (err) {
                if (!current) await sub.unsubscribe().catch(error => report(error));
                throw err;
            }
            if (remove) await current.unsubscribe();
            render(!remove);
        } catch (err) {
            report(err, stage);
        } finally {
            if (banner && window.Notification?.permission !== "default") banner.hidden = true;
        }
    }

    render(false);
    if (supported && Notification.permission === "granted" && buttons().length) {
        navigator.serviceWorker.getRegistration()
            .then(reg => reg?.pushManager.getSubscription())
            .then(sub => { if (!busy && sub) render(true); })
            .catch(err => report(err));
    }
    if (banner && supported && Notification.permission === "default") {
        try {
            banner.hidden = localStorage.getItem(dismissal) === "1";
        } catch {
            banner.hidden = false;
        }
        banner.querySelector("[data-vx-push-dismiss]").addEventListener("click", () => {
            banner.hidden = true;
            try { localStorage.setItem(dismissal, "1"); } catch { /* Armazenamento restrito. */ }
        });
    }

    document.addEventListener("click", async event => {
        const button = event.target.closest("[data-vx-push-toggle], [data-vx-push-enable]");
        if (!button) return;
        event.preventDefault();
        if (busy) return;
        busy = true;
        button.disabled = true;
        try {
            await toggle(button.hasAttribute("data-vx-push-enable"));
        } finally {
            button.disabled = false;
            busy = false;
        }
    });
})();
