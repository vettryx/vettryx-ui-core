/**
 * VETTRYX UI Core — Theme Switcher & Sidebar Toggle
 * Alternância Claro/Escuro com localStorage + data-default-mode no <html>.
 */
(function () {
    "use strict";

    const THEME_STORAGE_KEY = "vettryx_ui_theme";
    const SIDEBAR_STORAGE_KEY = "vettryx_ui_sidebar_collapsed";

    function resolveInitialTheme() {
        const cookie = document.cookie.match(/(?:^|;\s*)vx_theme=(dark|light)(?:;|$)/);
        if (cookie) return cookie[1];
        const stored = window.localStorage.getItem(THEME_STORAGE_KEY);
        if (stored === "light" || stored === "dark") {
            saveThemeCookie(stored);
            return stored;
        }
        const defaultMode = document.documentElement.getAttribute("data-default-mode") || "light";
        if (defaultMode === "dark") {
            return "dark";
        }
        if (defaultMode === "system" && window.matchMedia) {
            return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
        }
        return "light";
    }

    function applyTheme(theme) {
        document.documentElement.setAttribute("data-theme", theme);
        const meta = document.querySelector('meta[name="theme-color"]');
        if (meta?.dataset[theme]) meta.content = meta.dataset[theme];
        const toggleButtons = document.querySelectorAll("[data-theme-toggle]");
        toggleButtons.forEach((btn) => {
            const nextLabel = theme === "dark" ? btn.dataset.lightLabel || "Ativar tema claro"
                : btn.dataset.darkLabel || "Ativar tema escuro";
            btn.setAttribute("aria-label", nextLabel);
            btn.setAttribute("title", nextLabel);
            btn.setAttribute("aria-pressed", theme === "dark" ? "true" : "false");
            const labelEl = btn.querySelector("[data-theme-toggle-label]");
            if (labelEl) {
                labelEl.textContent = theme === "dark" ? "Claro" : "Escuro";
            }
        });
    }

    function saveThemeCookie(theme) {
        document.cookie = `vx_theme=${theme}; path=/; max-age=31536000; SameSite=Lax`;
    }

    function toggleTheme() {
        const current = document.documentElement.getAttribute("data-theme") || "light";
        const next = current === "dark" ? "light" : "dark";
        window.localStorage.setItem(THEME_STORAGE_KEY, next);
        saveThemeCookie(next);
        applyTheme(next);
    }

    function initSidebar() {
        const shell = document.querySelector("[data-vtx-shell]");
        if (!shell) {
            return;
        }
        const sidebar = shell.querySelector(".vtx-sidebar");
        if (!sidebar) return;
        const mobile = window.matchMedia("(max-width: 960px)");
        const buttons = document.querySelectorAll("[data-sidebar-toggle]");
        let trigger = null;
        shell.classList.toggle("is-sidebar-collapsed",
            window.localStorage.getItem(SIDEBAR_STORAGE_KEY) === "1");

        function sync(open = false) {
            const visible = mobile.matches && open;
            const expanded = mobile.matches ? visible : !shell.classList.contains("is-sidebar-collapsed");
            shell.classList.toggle("is-mobile-sidebar-open", visible);
            document.documentElement.classList.toggle("has-mobile-drawer", visible);
            sidebar.inert = mobile.matches && !visible;
            buttons.forEach(btn => btn.setAttribute("aria-expanded", String(expanded)));
            if (visible) {
                (sidebar.querySelector("a[href], button:not(:disabled)") || sidebar).focus();
            } else if (trigger) {
                trigger.focus();
                trigger = null;
            }
        }

        buttons.forEach(btn => btn.addEventListener("click", () => {
            if (mobile.matches) {
                trigger = btn;
                sync(!shell.classList.contains("is-mobile-sidebar-open"));
            } else {
                const collapsed = shell.classList.toggle("is-sidebar-collapsed");
                window.localStorage.setItem(SIDEBAR_STORAGE_KEY, collapsed ? "1" : "0");
                sync();
            }
        }));
        shell.querySelectorAll("[data-sidebar-backdrop]").forEach(backdrop => {
            backdrop.addEventListener("click", () => sync());
        });
        document.addEventListener("keydown", event => {
            if (event.key === "Escape" && trigger && !document.querySelector(".vtx-modal-backdrop.is-open")) {
                sync();
            }
        });
        mobile.addEventListener("change", () => sync());
        sync();
    }

    function init() {
        applyTheme(resolveInitialTheme());
        document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
            btn.addEventListener("click", toggleTheme);
        });
        initSidebar();
        const actions = document.getElementById("vtx-actions");
        const trigger = document.querySelector(".vtx-actions-toggle");
        if (actions && trigger && "popover" in actions) {
            const small = window.matchMedia("(width < 768px)");
            function syncActions() {
                const empty = !actions.textContent.trim() && !actions.childElementCount;
                trigger.hidden = !small.matches || empty;
                actions.toggleAttribute("popover", !trigger.hidden);
            }
            small.addEventListener("change", syncActions);
            syncActions();
        }
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
