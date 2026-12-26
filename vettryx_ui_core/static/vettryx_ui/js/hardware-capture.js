(() => {
    "use strict";
    const previews = new WeakMap();
    document.addEventListener("click", event => {
        const button = event.target.closest("[data-vx-geolocate], [data-vx-camera]");
        if (!button) return;
        event.preventDefault();
        const data = button.dataset;
        if (button.hasAttribute("data-vx-geolocate")) {
            const lat = document.querySelector(data.latTarget);
            const lng = document.querySelector(data.lngTarget);
            const fail = () => alert("Não foi possível obter a localização. Confira a permissão de GPS.");
            if (!lat || !lng || !navigator.geolocation) return fail();
            navigator.geolocation.getCurrentPosition(({ coords }) => {
                lat.value = coords.latitude;
                lng.value = coords.longitude;
                for (const field of [lat, lng]) field.dispatchEvent(new Event("input", { bubbles: true }));
            }, fail, { timeout: 15000 });
            return;
        }
        const preview = document.querySelector(data.previewTarget || data.vxCamera);
        if (!preview) return alert("Prévia indisponível.");
        const input = document.createElement("input");
        input.type = "file";
        input.accept = "image/*";
        input.setAttribute("capture", "environment");
        input.name = data.fileName || "photo";
        input.hidden = true;
        input.onchange = () => {
            const file = input.files[0];
            if (!file) return;
            const old = previews.get(preview);
            if (old) {
                URL.revokeObjectURL(old.url);
                old.input.remove();
            }
            button.after(input);
            const url = URL.createObjectURL(file);
            preview.src = url;
            preview.hidden = false;
            previews.set(preview, { input, url });
        };
        input.click();
    });
})();
