/**
 * VETTRYX UI Core — Theme Switcher & Sidebar Toggle
 * Alternância Claro/Escuro com localStorage + data-default-mode no <html>.
 */
(function () {
    "use strict";

    const THEME_STORAGE_KEY = "vettryx_ui_theme";
    const SIDEBAR_STORAGE_KEY = "vettryx_ui_sidebar_collapsed";

    function resolveInitialTheme() {
        const stored = window.localStorage.getItem(THEME_STORAGE_KEY);
        if (stored === "light" || stored === "dark") {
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
        const toggleButtons = document.querySelectorAll("[data-theme-toggle]");
        toggleButtons.forEach((btn) => {
            const nextLabel = theme === "dark" ? "Ativar tema claro" : "Ativar tema escuro";
            btn.setAttribute("aria-label", nextLabel);
            btn.setAttribute("title", nextLabel);
            btn.setAttribute("aria-pressed", theme === "dark" ? "true" : "false");
            const labelEl = btn.querySelector("[data-theme-toggle-label]");
            if (labelEl) {
                labelEl.textContent = theme === "dark" ? "Claro" : "Escuro";
            }
        });
    }

    function toggleTheme() {
        const current = document.documentElement.getAttribute("data-theme") || "light";
        const next = current === "dark" ? "light" : "dark";
        window.localStorage.setItem(THEME_STORAGE_KEY, next);
        applyTheme(next);
    }

    function initSidebar() {
        const shell = document.querySelector("[data-vtx-shell]");
        if (!shell) {
            return;
        }
        if (window.localStorage.getItem(SIDEBAR_STORAGE_KEY) === "1") {
            shell.classList.add("is-sidebar-collapsed");
        }

        document.querySelectorAll("[data-sidebar-toggle]").forEach((btn) => {
            btn.setAttribute(
                "aria-expanded",
                shell.classList.contains("is-sidebar-collapsed") ? "false" : "true"
            );
            btn.addEventListener("click", () => {
                if (window.innerWidth <= 960) {
                    const opened = shell.classList.toggle("is-mobile-sidebar-open");
                    btn.setAttribute("aria-expanded", opened ? "true" : "false");
                    return;
                }
                const collapsed = shell.classList.toggle("is-sidebar-collapsed");
                btn.setAttribute("aria-expanded", collapsed ? "false" : "true");
                window.localStorage.setItem(SIDEBAR_STORAGE_KEY, collapsed ? "1" : "0");
            });
        });

        document.querySelectorAll("[data-sidebar-backdrop]").forEach((backdrop) => {
            backdrop.addEventListener("click", () => {
                shell.classList.remove("is-mobile-sidebar-open");
            });
        });
    }

    function init() {
        applyTheme(resolveInitialTheme());
        document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
            btn.addEventListener("click", toggleTheme);
        });
        initSidebar();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
