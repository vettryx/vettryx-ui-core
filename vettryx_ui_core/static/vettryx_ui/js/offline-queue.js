(() => {
    "use strict";
    const selector = "form[data-vx-offline-form]";
    if (!document.querySelector(selector)) return;
    const { user, key } = document.currentScript.dataset;
    const banner = document.createElement("aside");
    banner.className = "vx-offline-banner";
    banner.setAttribute("role", "status");
    const retry = document.createElement("button");
    retry.type = "button";
    retry.textContent = "Sincronizar pendentes";
    document.body.prepend(banner);

    const database = new Promise((resolve, reject) => {
        if (!user || !key) return reject(new Error());
        const open = indexedDB.open("vettryx-drafts-" + user, 1);
        open.onupgradeneeded = () => open.result.createObjectStore("drafts", {
            keyPath: "id", autoIncrement: true,
        });
        open.onsuccess = () => resolve(open.result);
        open.onerror = () => reject(open.error);
    });

    async function transaction(operation) {
        const db = await database;
        return new Promise((resolve, reject) => {
            const tx = db.transaction("drafts", "readwrite");
            const request = operation(tx.objectStore("drafts"));
            tx.oncomplete = () => resolve(request.result);
            tx.onabort = () => reject(tx.error);
        });
    }

    async function refresh() {
        try {
            const count = await transaction(store => store.count());
            banner.hidden = navigator.onLine && !count;
            banner.textContent = (navigator.onLine ? "" : "Modo offline · ") +
                "Rascunhos pendentes: " + count + " ";
            if (navigator.onLine && count) banner.append(retry);
        } catch {
            banner.textContent = "Armazenamento offline indisponível.";
        }
    }

    async function send(draft) {
        const session = await fetch(key, { mode: "same-origin", redirect: "error", cache: "no-store" });
        const { csrfToken, user: active } = await session.json();
        if (user !== active || !csrfToken) throw new Error();
        const body = new FormData();
        for (const [name, value] of draft.entries) body.append(name, value);
        body.set("csrfmiddlewaretoken", csrfToken);
        const response = await fetch(draft.url, {
            method: "POST", mode: "same-origin", redirect: "error", body,
            headers: { "X-CSRFToken": csrfToken, "Idempotency-Key": draft.uuid },
        });
        if (!response.ok || (response.status !== 204 && (await response.json()).ok !== true)) {
            throw new Error();
        }
        await transaction(store => store.delete(draft.id));
    }

    async function drain() {
        for (const draft of await transaction(store => store.getAll())) await send(draft);
    }

    async function sync() {
        if (!navigator.onLine || retry.disabled) return refresh();
        retry.disabled = true;
        try {
            if (navigator.locks) await navigator.locks.request("vettryx-sync-" + user, drain);
            else await drain();
        } catch {
            // Mantém os dados até o servidor confirmar o recebimento.
        } finally {
            retry.disabled = false;
            await refresh();
        }
    }

    document.addEventListener("submit", async event => {
        const form = event.target;
        if (navigator.onLine || event.defaultPrevented || !form.matches(selector)) return;
        event.preventDefault();
        try {
            const submit = event.submitter;
            const url = submit?.hasAttribute("formaction") ? submit.formAction : form.action;
            if ((submit?.formMethod || form.method) !== "post" ||
                new URL(url).origin !== location.origin || form.querySelector('input[type="password"]')) {
                throw new Error();
            }
            const fields = new FormData(form, submit);
            fields.delete("csrfmiddlewaretoken");
            const entries = Array.from(fields.entries());
            await transaction(store => store.add({ url, entries, uuid: crypto.randomUUID() }));
            await sync();
        } catch {
            alert("Não foi possível salvar o rascunho neste dispositivo. Mantenha a página aberta.");
        }
    }, true);
    retry.addEventListener("click", sync);
    window.addEventListener("online", sync);
    window.addEventListener("offline", refresh);
    sync();
})();
