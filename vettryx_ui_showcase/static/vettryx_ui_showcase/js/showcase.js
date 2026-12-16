/**
 * VETTRYX UI Showcase — Gatilhos interativos de demonstração (Toasts)
 */
(function () {
    "use strict";

    function initShowcase() {
        document.addEventListener("click", (event) => {
            const trigger = event.target.closest("[data-showcase-toast]");
            if (!trigger) {
                return;
            }
            const level = trigger.getAttribute("data-showcase-toast") || "info";
            const message =
                trigger.getAttribute("data-showcase-toast-message") ||
                "Notificação de demonstração do VETTRYX UI Core.";
            if (window.VettryxUI && typeof window.VettryxUI.showToast === "function") {
                window.VettryxUI.showToast(message, level);
            }
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initShowcase);
    } else {
        initShowcase();
    }
})();
