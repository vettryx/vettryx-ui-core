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

    async function toggle(button) {
        if (!routes.key || !navigator.serviceWorker || !window.PushManager) throw new Error();
        const permission = await Notification.requestPermission();
        if (permission !== "granted") throw new Error();
        const registration = await navigator.serviceWorker.getRegistration();
        if (!registration?.active) throw new Error();
        const manager = registration.pushManager;
        const current = await manager.getSubscription();
        const response = await fetch(routes.key, { mode: "same-origin", redirect: "error" });
        const { publicKey, csrfToken } = await response.json();
        if (!current && !publicKey) throw new Error();
        const sub = current || await manager.subscribe({
            userVisibleOnly: true, applicationServerKey: publicKey,
        });
        try {
            const result = await fetch(current ? routes.unsubscribe : routes.subscribe, {
                method: "POST", mode: "same-origin", redirect: "error",
                headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
                body: JSON.stringify(sub),
            });
            if (!result.ok) throw new Error();
        } catch (error) {
            if (!current) await sub.unsubscribe();
            throw error;
        }
        if (current) await current.unsubscribe();
        button.setAttribute("aria-pressed", String(!current));
        button.textContent = current ? "Ativar notificações" : "Desativar notificações";
    }

    document.addEventListener("click", async event => {
        const button = event.target.closest("[data-vx-push-toggle]");
        if (!button) return;
        event.preventDefault();
        button.disabled = true;
        try {
            await toggle(button);
        } catch {
            alert("Verifique a permissão de notificações e a conexão com o aplicativo.");
        } finally {
            button.disabled = false;
        }
    });
})();
