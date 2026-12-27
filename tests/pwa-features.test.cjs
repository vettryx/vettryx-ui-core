const { test } = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const source = require("node:fs").readFileSync(
    "vettryx_ui_core/static/vettryx_ui/js/pwa-features.js", "utf8"
);
const bytes = Buffer.alloc(65, 255);
bytes[0] = 4;

function browser({ key = bytes.toString("base64url"), status = 200, permission = "default" } = {}) {
    const calls = [];
    const errors = [];
    const storage = new Map();
    const button = {
        closest: () => button, hasAttribute: () => false,
        querySelector: () => null, setAttribute() {},
    };
    const banner = {
        hidden: true, querySelector: () => banner,
        addEventListener: (_, fn) => { banner.dismiss = fn; },
    };
    const document = {
        currentScript: { dataset: {
            key: "/key", subscribe: "/add", unsubscribe: "/remove", swUrl: "/sw.js", swScope: "/",
        } },
        querySelector: () => banner, querySelectorAll: () => [button],
        addEventListener: (_, fn) => { document.click = fn; },
    };
    const serviceWorker = {
        getRegistration: async () => undefined,
        register: async () => calls.push("register"),
        get ready() {
            calls.push("ready");
            return Promise.resolve({ scope: "https://example.org/", pushManager: {
                getSubscription: async () => null,
                subscribe: async options => {
                    calls.push(Buffer.from(options.applicationServerKey));
                    return { unsubscribe: async () => calls.push("rollback") };
                },
            } });
        },
    };
    const context = {
        document, navigator: { serviceWorker }, location: { origin: "https://example.org" },
        URL, atob, clearTimeout, setTimeout, isSecureContext: true, PushManager: {},
        Notification: { permission, requestPermission: async () => {
            calls.push("permission");
            return "granted";
        } },
        localStorage: { getItem: k => storage.get(k), setItem: (k, v) => storage.set(k, v) },
        console: { error: (...args) => errors.push(args) }, alert: msg => calls.push(msg),
        fetch: async url => url === "/key"
            ? { ok: true, json: async () => ({ public_key: key }) }
            : { ok: status === 200, status },
    };
    context.window = context;
    const load = () => vm.runInNewContext(source, context);
    load();
    const click = () => document.click({ target: button, preventDefault() {} });
    return { calls, errors, click, button, banner, load };
}

test("convite dispensa sem solicitar permissão", () => {
    const page = browser();
    assert.equal(page.banner.hidden, false);
    page.banner.dismiss();
    page.load();
    assert.equal(page.banner.hidden, true);
    assert.deepEqual(page.calls, []);
});

test("registro antes da inscrição e chave com ou sem padding", async () => {
    for (const suffix of ["", "="]) {
        const page = browser({ key: " \n" + bytes.toString("base64url") + suffix });
        await page.click();
        assert.deepEqual(page.calls, ["permission", "register", "ready", bytes]);
        assert.equal(page.button.textContent, "Notificações ativas");
    }
});

test("diagnóstico de permissão, chave inválida e falha HTTP com reversão", async () => {
    const blocked = browser({ permission: "denied" });
    await blocked.click();
    assert.match(blocked.calls[0], /bloqueadas/);
    const invalid = browser({ key: "bad" });
    await invalid.click();
    assert.match(invalid.errors[0][3], /VAPID/);
    const failed = browser({ status: 403 });
    await failed.click();
    assert.equal(failed.errors[0][4], 403);
    assert.ok(failed.calls.includes("rollback"));
    assert.equal(failed.button.textContent, "Ativar notificações");
});
