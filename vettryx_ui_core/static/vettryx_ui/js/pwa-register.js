(() => {
    "use strict";
    const { swUrl, swScope } = document.currentScript.dataset;
    if (!window.isSecureContext || !("serviceWorker" in navigator) || !swUrl) return;
    navigator.serviceWorker.register(swUrl, { scope: swScope }).catch(error => {
        console.warn("Não foi possível ativar o modo offline.", error);
    });
})();
