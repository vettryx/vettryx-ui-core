/**
 * VETTRYX UI Core — Modais Declarativos (data-modal-open / data-confirm) e Toasts
 */
(function () {
    "use strict";

    let pendingConfirmCallback = null;

    function getToastContainer() {
        let container = document.querySelector("[data-vtx-toast-container]");
        if (!container) {
            container = document.createElement("div");
            container.className = "vtx-toast-container";
            container.setAttribute("data-vtx-toast-container", "");
            container.setAttribute("aria-live", "polite");
            document.body.appendChild(container);
        }
        return container;
    }

    function showToast(message, level = "info", durationMs = 4500) {
        const container = getToastContainer();
        const toast = document.createElement("div");
        toast.className = `vtx-toast is-${level}`;
        toast.setAttribute("role", "status");

        const textSpan = document.createElement("span");
        textSpan.textContent = message;

        const closeBtn = document.createElement("button");
        closeBtn.type = "button";
        closeBtn.className = "vtx-toast-close";
        closeBtn.setAttribute("aria-label", "Fechar notificação");
        closeBtn.textContent = "×";
        closeBtn.addEventListener("click", () => toast.remove());

        toast.appendChild(textSpan);
        toast.appendChild(closeBtn);
        container.appendChild(toast);

        if (durationMs > 0) {
            window.setTimeout(() => {
                if (toast.isConnected) {
                    toast.remove();
                }
            }, durationMs);
        }
        return toast;
    }

    const returnFocus = new WeakMap();

    function openModal(modalId, trigger = document.activeElement) {
        const modal = document.getElementById(modalId);
        if (!modal) {
            return;
        }
        if (!modal.classList.contains("is-open")) returnFocus.set(modal, trigger);
        document.documentElement.classList.add("has-open-modal");
        modal.classList.add("is-open");
        modal.setAttribute("aria-hidden", "false");
        const dialog = modal.querySelector(".vtx-modal-dialog") || modal;
        dialog.tabIndex = -1;
        (dialog.querySelector("[autofocus], [data-modal-close]:not(:disabled)") || dialog).focus();
    }

    function closeModal(modal) {
        if (!modal) {
            return;
        }
        modal.classList.remove("is-open");
        const trigger = returnFocus.get(modal);
        returnFocus.delete(modal);
        if (!document.querySelector(".vtx-modal-backdrop.is-open")) {
            document.documentElement.classList.remove("has-open-modal");
        }
        if (trigger?.isConnected) trigger.focus();
        modal.setAttribute("aria-hidden", "true");
    }

    function confirmAction(options) {
        const modal = document.getElementById("vtx-confirm-modal");
        if (!modal) {
            if (window.confirm(options.message || "Confirmar ação?")) {
                if (typeof options.onConfirm === "function") {
                    options.onConfirm();
                }
            }
            return;
        }

        const titleEl = modal.querySelector("[data-confirm-modal-title]");
        const messageEl = modal.querySelector("[data-confirm-modal-message]");
        const acceptBtn = modal.querySelector("[data-confirm-modal-accept]");

        if (titleEl) {
            titleEl.textContent = options.title || "Confirmar ação";
        }
        if (messageEl) {
            messageEl.textContent = options.message || "Deseja realmente continuar?";
        }
        if (acceptBtn) {
            acceptBtn.textContent = options.confirmLabel || "Confirmar";
        }

        pendingConfirmCallback = typeof options.onConfirm === "function" ? options.onConfirm : null;
        openModal("vtx-confirm-modal", options.trigger);
    }

    function initModals() {
        document.addEventListener("click", (event) => {
            const openTrigger = event.target.closest("[data-modal-open]");
            if (openTrigger) {
                event.preventDefault();
                openModal(openTrigger.getAttribute("data-modal-open"), openTrigger);
                return;
            }

            const closeTrigger = event.target.closest("[data-modal-close]");
            if (closeTrigger) {
                event.preventDefault();
                pendingConfirmCallback = null;
                closeModal(closeTrigger.closest(".vtx-modal-backdrop"));
                return;
            }

            if (event.target.classList.contains("vtx-modal-backdrop")) {
                pendingConfirmCallback = null;
                closeModal(event.target);
                return;
            }

            const acceptBtn = event.target.closest("[data-confirm-modal-accept]");
            if (acceptBtn) {
                const callback = pendingConfirmCallback;
                pendingConfirmCallback = null;
                closeModal(acceptBtn.closest(".vtx-modal-backdrop"));
                if (callback) {
                    callback();
                }
                return;
            }

            const confirmBtn = event.target.closest("button[data-confirm], a[data-confirm]");
            if (confirmBtn && !confirmBtn.hasAttribute("data-asset-delete-url")) {
                event.preventDefault();
                const message = confirmBtn.getAttribute("data-confirm");
                const title = confirmBtn.getAttribute("data-confirm-title") || "Confirmar ação";
                const confirmLabel = confirmBtn.getAttribute("data-confirm-label") || "Confirmar";
                const form = confirmBtn.closest("form");
                const href = confirmBtn.getAttribute("href");

                confirmAction({
                    trigger: confirmBtn,
                    title,
                    message,
                    confirmLabel,
                    onConfirm: () => {
                        if (form) {
                            form.dataset.vtxConfirmed = "1";
                            form.requestSubmit ? form.requestSubmit() : form.submit();
                        } else if (href) {
                            window.location.assign(href);
                        }
                    },
                });
            }
        });

        document.addEventListener("submit", (event) => {
            const form = event.target;
            if (!(form instanceof HTMLFormElement)) {
                return;
            }
            const message = form.getAttribute("data-confirm");
            if (!message || form.dataset.vtxConfirmed === "1") {
                return;
            }
            event.preventDefault();
            confirmAction({
                trigger: event.submitter || document.activeElement,
                title: form.getAttribute("data-confirm-title") || "Confirmar ação",
                message,
                confirmLabel: form.getAttribute("data-confirm-label") || "Confirmar",
                onConfirm: () => {
                    form.dataset.vtxConfirmed = "1";
                    form.submit();
                },
            });
        });

        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape") {
                pendingConfirmCallback = null;
                document.querySelectorAll(".vtx-modal-backdrop.is-open").forEach(closeModal);
            }
        });
    }

    function initServerToasts() {
        document.querySelectorAll(".vtx-toast").forEach((toast) => {
            const closeBtn = toast.querySelector(".vtx-toast-close");
            if (closeBtn) {
                closeBtn.addEventListener("click", () => toast.remove());
            }
            const delay = parseInt(toast.getAttribute("data-autohide") || "5000", 10);
            if (delay > 0) {
                window.setTimeout(() => {
                    if (toast.isConnected) {
                        toast.remove();
                    }
                }, delay);
            }
        });
    }

    window.VettryxUI = Object.assign(window.VettryxUI || {}, {
        showToast,
        openModal,
        closeModal,
        confirmAction,
    });

    function init() {
        initModals();
        initServerToasts();
        const release = document.querySelector("#vx-release-notes-modal[data-release-unread]");
        if (release) openModal(release.id);
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
