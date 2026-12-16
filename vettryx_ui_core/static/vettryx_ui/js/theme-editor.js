/**
 * VETTRYX UI Core — Editor Dinâmico da Grade Tonal estilo Office + Preview ao Vivo CSSOM
 */
(function () {
    "use strict";

    const MAX_COLORS = 20;
    const MIN_COLORS = 1;
    const SLOT_LABELS = ["Primária", "Destaque", "Secundária", "Superfície", "Neutra / Muted"];
    const TONAL_MAP = { 1: "100", 2: "200", 3: "300", 4: "500", 5: "700" };
    const DEFAULT_PALETTE = ["#023047", "#39E74F", "#00C2FF", "#F0F8FF", "#64748B"];

    function getCsrfToken() {
        const input = document.querySelector('input[name="csrfmiddlewaretoken"]');
        if (input && input.value) {
            return input.value;
        }
        const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
        return match ? decodeURIComponent(match[1]) : "";
    }

    function notify(message, level = "info") {
        if (window.VettryxUI && typeof window.VettryxUI.showToast === "function") {
            window.VettryxUI.showToast(message, level);
        }
    }

    function normalizeHex(hex) {
        let raw = String(hex || "").trim().replace(/^#/, "");
        if (raw.length === 3) {
            raw = raw
                .split("")
                .map((c) => c + c)
                .join("");
        }
        if (!/^[0-9a-fA-F]{6}$/.test(raw)) {
            return "#023047";
        }
        return `#${raw.toUpperCase()}`;
    }

    function hexToRgb(hex) {
        const norm = normalizeHex(hex);
        return [
            parseInt(norm.slice(1, 3), 16),
            parseInt(norm.slice(3, 5), 16),
            parseInt(norm.slice(5, 7), 16),
        ];
    }

    function rgbToHex(r, g, b) {
        const clamp = (v) => Math.max(0, Math.min(255, Math.round(v)));
        return (
            "#" +
            [clamp(r), clamp(g), clamp(b)]
                .map((c) => c.toString(16).padStart(2, "0"))
                .join("")
                .toUpperCase()
        );
    }

    function mixColors(hexA, hexB, weight) {
        const w = Math.max(0, Math.min(1, weight));
        const [ra, ga, ba] = hexToRgb(hexA);
        const [rb, gb, bb] = hexToRgb(hexB);
        return rgbToHex(ra + (rb - ra) * w, ga + (gb - ga) * w, ba + (bb - ba) * w);
    }

    function relativeLuminance(hex) {
        const [r, g, b] = hexToRgb(hex).map((c) => {
            const s = c / 255;
            return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
        });
        return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    }

    function pickContrastingFg(bgHex) {
        return relativeLuminance(bgHex) > 0.3 ? "#023047" : "#F8FAFC";
    }

    function computeOfficeVariations(baseHex) {
        const norm = normalizeHex(baseHex);
        if (norm === "#FFFFFF") {
            return [
                ["Mais escuro 5%", 0.05],
                ["Mais escuro 15%", 0.15],
                ["Mais escuro 25%", 0.25],
                ["Mais escuro 35%", 0.35],
                ["Mais escuro 50%", 0.5],
            ].map(([label, factor], i) => {
                const hex = mixColors(norm, "#000000", factor);
                return { level: i + 1, label, hex, contrast_text: pickContrastingFg(hex) };
            });
        }
        if (norm === "#000000") {
            return [
                ["Mais claro 50%", 0.5],
                ["Mais claro 35%", 0.35],
                ["Mais claro 25%", 0.25],
                ["Mais claro 15%", 0.15],
                ["Mais claro 5%", 0.05],
            ].map(([label, factor], i) => {
                const hex = mixColors(norm, "#FFFFFF", factor);
                return { level: i + 1, label, hex, contrast_text: pickContrastingFg(hex) };
            });
        }
        return [
            ["Mais claro 80%", "tint", 0.8],
            ["Mais claro 60%", "tint", 0.6],
            ["Mais claro 40%", "tint", 0.4],
            ["Mais escuro 25%", "shade", 0.25],
            ["Mais escuro 50%", "shade", 0.5],
        ].map(([label, op, factor], i) => {
            const hex =
                op === "tint"
                    ? mixColors(norm, "#FFFFFF", factor)
                    : mixColors(norm, "#000000", factor);
            return { level: i + 1, label, hex, contrast_text: pickContrastingFg(hex) };
        });
    }

    function applyLivePreviewCSS(colors) {
        const list = colors && colors.length ? colors.map(normalizeHex) : DEFAULT_PALETTE;
        const rootStyle = document.documentElement.style;

        const primary = list[0];
        const accent = list[1] || DEFAULT_PALETTE[1];
        const secondary = list[2] || mixColors(primary, "#FFFFFF", 0.25);
        const surface = list[3] || DEFAULT_PALETTE[3];
        const muted = list[4] || DEFAULT_PALETTE[4];

        const primaryFg = pickContrastingFg(primary);
        const accentFg = pickContrastingFg(accent);
        const secondaryFg = pickContrastingFg(secondary);
        const surfaceFg = pickContrastingFg(surface);
        const mutedFg = pickContrastingFg(muted);

        rootStyle.setProperty("--brand-primary", primary);
        rootStyle.setProperty("--brand-primary-fg", primaryFg);
        rootStyle.setProperty("--brand-accent", accent);
        rootStyle.setProperty("--brand-accent-fg", accentFg);
        rootStyle.setProperty("--brand-secondary", secondary);
        rootStyle.setProperty("--brand-secondary-fg", secondaryFg);
        rootStyle.setProperty("--brand-surface", surface);
        rootStyle.setProperty("--brand-surface-fg", surfaceFg);
        rootStyle.setProperty("--brand-muted", muted);
        rootStyle.setProperty("--brand-muted-fg", mutedFg);

        rootStyle.setProperty("--cli-primary", primary);
        rootStyle.setProperty("--cli-primary-hover", mixColors(primary, "#000000", 0.18));
        rootStyle.setProperty("--cli-primary-contrast", primaryFg);
        rootStyle.setProperty("--cli-accent", accent);
        rootStyle.setProperty("--cli-accent-contrast", accentFg);
        rootStyle.setProperty("--cli-secondary", secondary);
        rootStyle.setProperty("--cli-secondary-contrast", secondaryFg);
        rootStyle.setProperty("--cli-bg-sidebar", primary);
        rootStyle.setProperty("--cli-sidebar-text", primaryFg);

        const matrix = [];
        list.forEach((baseHex, i) => {
            const idx = i + 1;
            const baseFg = pickContrastingFg(baseHex);
            const variations = computeOfficeVariations(baseHex);

            rootStyle.setProperty(`--brand-color-${idx}`, baseHex);
            rootStyle.setProperty(`--brand-color-${idx}-fg`, baseFg);

            variations.forEach((v) => {
                const tonal = TONAL_MAP[v.level];
                rootStyle.setProperty(`--brand-color-${idx}-${v.level}`, v.hex);
                rootStyle.setProperty(`--brand-color-${idx}-${v.level}-fg`, v.contrast_text);
                rootStyle.setProperty(`--brand-color-${idx}-${tonal}`, v.hex);
                rootStyle.setProperty(`--brand-color-${idx}-${tonal}-fg`, v.contrast_text);
            });

            matrix.push({
                index: idx,
                label: SLOT_LABELS[i] || `Cor ${idx}`,
                base: baseHex,
                contrast_text: baseFg,
                bg_class: `bg-brand-c${idx}`,
                variations: variations.map((v) => ({
                    ...v,
                    bg_class: `bg-brand-c${idx}-v${v.level}`,
                })),
            });
        });

        return matrix;
    }

    function collectPalette(editorRoot) {
        const colors = [];
        editorRoot.querySelectorAll("[data-palette-color-input]").forEach((input) => {
            if (input.value) {
                colors.push(input.value.toUpperCase());
            }
        });
        return colors;
    }

    function syncHiddenPalette(editorRoot) {
        const hiddenInput = editorRoot.querySelector("[data-palette-json-input]");
        const colors = collectPalette(editorRoot);
        if (hiddenInput) {
            hiddenInput.value = JSON.stringify(colors);
        }
        return colors;
    }

    function buildColorFieldElement(hex, index) {
        const label = SLOT_LABELS[index] || `Cor ${index + 1}`;
        const wrapper = document.createElement("div");
        wrapper.className = "vtx-color-field";
        wrapper.setAttribute("data-palette-item", "");

        const input = document.createElement("input");
        input.type = "color";
        input.className = "vtx-color-input";
        input.value = hex;
        input.setAttribute("data-palette-color-input", "");
        input.setAttribute("aria-label", `Cor ${index + 1} (${label})`);

        const meta = document.createElement("div");
        meta.className = "vtx-color-meta";

        const titleSpan = document.createElement("span");
        titleSpan.className = "vtx-label";
        titleSpan.textContent = label;

        const hexSpan = document.createElement("span");
        hexSpan.className = "vtx-color-hex";
        hexSpan.setAttribute("data-palette-hex-label", "");
        hexSpan.textContent = hex.toUpperCase();

        meta.appendChild(titleSpan);
        meta.appendChild(hexSpan);

        const removeBtn = document.createElement("button");
        removeBtn.type = "button";
        removeBtn.className = "vtx-btn vtx-btn-ghost vtx-btn-icon";
        removeBtn.setAttribute("data-palette-remove-color", "");
        removeBtn.setAttribute("aria-label", `Remover cor ${index + 1}`);
        removeBtn.textContent = "×";

        wrapper.appendChild(input);
        wrapper.appendChild(meta);
        wrapper.appendChild(removeBtn);
        return wrapper;
    }

    function renderInputs(inputsContainer, colors) {
        inputsContainer.innerHTML = "";
        colors.forEach((hex, idx) => {
            inputsContainer.appendChild(buildColorFieldElement(hex, idx));
        });
    }

    function renderMatrix(matrixContainer, matrixData) {
        if (!matrixContainer || !Array.isArray(matrixData)) {
            return;
        }
        matrixContainer.innerHTML = "";

        matrixData.forEach((col) => {
            const colEl = document.createElement("div");
            colEl.className = "vtx-office-column";

            const titleEl = document.createElement("div");
            titleEl.className = "vtx-office-col-title";
            titleEl.textContent = col.label;
            colEl.appendChild(titleEl);

            const baseBtn = document.createElement("button");
            baseBtn.type = "button";
            baseBtn.className = `vtx-office-swatch ${col.bg_class || ""}`.trim();
            baseBtn.setAttribute("data-swatch-hex", col.base);
            baseBtn.setAttribute("title", `${col.label} — Base (${col.base})`);
            baseBtn.style.backgroundColor = col.base;
            baseBtn.style.color = col.contrast_text;
            baseBtn.textContent = col.base;
            colEl.appendChild(baseBtn);

            (col.variations || []).forEach((variation) => {
                const btn = document.createElement("button");
                btn.type = "button";
                btn.className = `vtx-office-swatch ${variation.bg_class || ""}`.trim();
                btn.setAttribute("data-swatch-hex", variation.hex);
                btn.setAttribute("title", `${col.label} — ${variation.label} (${variation.hex})`);
                btn.style.backgroundColor = variation.hex;
                btn.style.color = variation.contrast_text;
                btn.textContent = variation.hex;
                colEl.appendChild(btn);
            });

            matrixContainer.appendChild(colEl);
        });
    }

    function initThemeEditor() {
        const editorRoot = document.querySelector("[data-vtx-theme-editor]");
        if (!editorRoot) {
            return;
        }

        const apiUrl = editorRoot.getAttribute("data-palette-api-url");
        const assetDeleteApiUrl = editorRoot.getAttribute("data-asset-delete-api-url");
        const inputsContainer = editorRoot.querySelector("[data-palette-inputs]");
        const matrixContainer = editorRoot.querySelector("[data-vtx-office-matrix]");
        let presetsCache = null;
        let debounceTimer = null;

        function applyImmediatePreview() {
            const palette = syncHiddenPalette(editorRoot);
            const liveMatrix = applyLivePreviewCSS(palette);
            renderMatrix(matrixContainer, liveMatrix);
            return palette;
        }

        async function refreshMatrixFromAPI() {
            const palette = syncHiddenPalette(editorRoot);
            if (!apiUrl) {
                return;
            }
            try {
                const response = await fetch(apiUrl, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": getCsrfToken(),
                        Accept: "application/json",
                    },
                    body: JSON.stringify({ palette }),
                });
                if (!response.ok) {
                    return;
                }
                const data = await response.json();
                if (data.ok && data.matrix) {
                    renderMatrix(matrixContainer, data.matrix);
                }
            } catch (_err) {
                // Preview local CSSOM já está aplicado em tempo real
            }
        }

        async function loadPresets() {
            if (presetsCache || !apiUrl) {
                return presetsCache;
            }
            try {
                const resp = await fetch(apiUrl, { headers: { Accept: "application/json" } });
                if (resp.ok) {
                    const data = await resp.json();
                    presetsCache = data.presets || {};
                }
            } catch (_err) {
                presetsCache = {};
            }
            return presetsCache;
        }

        editorRoot.addEventListener("input", (event) => {
            const input = event.target.closest("[data-palette-color-input]");
            if (!input) {
                return;
            }
            const item = input.closest("[data-palette-item]");
            const hexLabel = item ? item.querySelector("[data-palette-hex-label]") : null;
            if (hexLabel) {
                hexLabel.textContent = input.value.toUpperCase();
            }
            applyImmediatePreview();
            window.clearTimeout(debounceTimer);
            debounceTimer = window.setTimeout(refreshMatrixFromAPI, 180);
        });

        editorRoot.addEventListener("click", async (event) => {
            const addBtn = event.target.closest("[data-palette-add-color]");
            if (addBtn && inputsContainer) {
                const current = collectPalette(editorRoot);
                if (current.length >= MAX_COLORS) {
                    notify(`O limite máximo é de ${MAX_COLORS} cores por paleta.`, "warning");
                    return;
                }
                current.push("#0284C7");
                renderInputs(inputsContainer, current);
                applyImmediatePreview();
                await refreshMatrixFromAPI();
                return;
            }

            const removeBtn = event.target.closest("[data-palette-remove-color]");
            if (removeBtn && inputsContainer) {
                const current = collectPalette(editorRoot);
                if (current.length <= MIN_COLORS) {
                    notify("A paleta deve conter pelo menos 1 cor.", "warning");
                    return;
                }
                const item = removeBtn.closest("[data-palette-item]");
                if (item) {
                    item.remove();
                    renderInputs(inputsContainer, collectPalette(editorRoot));
                    applyImmediatePreview();
                    await refreshMatrixFromAPI();
                }
                return;
            }

            const presetBtn = event.target.closest("[data-preset-key]");
            if (presetBtn && inputsContainer) {
                const presetKey = presetBtn.getAttribute("data-preset-key");
                const presets = await loadPresets();
                const selected = presets && presets[presetKey];
                if (!selected || !Array.isArray(selected.palette)) {
                    return;
                }
                renderInputs(inputsContainer, selected.palette);
                applyImmediatePreview();
                await refreshMatrixFromAPI();
                notify(`Preset "${selected.label}" aplicado na pré-visualização.`, "info");
                return;
            }

            const swatch = event.target.closest("[data-swatch-hex]");
            if (swatch) {
                const hex = swatch.getAttribute("data-swatch-hex");
                if (hex && navigator.clipboard && navigator.clipboard.writeText) {
                    navigator.clipboard.writeText(hex).then(() => {
                        notify(`Cor ${hex} copiada para a área de transferência.`, "success");
                    });
                }
                return;
            }

            const deleteBtn = event.target.closest(
                "[data-remove-brand-asset], [data-asset-delete-field]"
            );
            if (deleteBtn && assetDeleteApiUrl) {
                event.preventDefault();
                const fieldName =
                    deleteBtn.getAttribute("data-remove-brand-asset") ||
                    deleteBtn.getAttribute("data-asset-delete-field");
                const assetLabel = deleteBtn.getAttribute("data-asset-label") || "este asset";
                const card = deleteBtn.closest("[data-asset-card]");

                const performDelete = async () => {
                    try {
                        const resp = await fetch(assetDeleteApiUrl, {
                            method: "POST",
                            headers: {
                                "Content-Type": "application/json",
                                "X-CSRFToken": getCsrfToken(),
                                Accept: "application/json",
                            },
                            body: JSON.stringify({ field: fieldName }),
                        });
                        const data = await resp.json();
                        if (!resp.ok || !data.ok) {
                            notify(data.error || "Não foi possível remover o asset.", "danger");
                            return;
                        }
                        if (card) {
                            const preview = card.querySelector("[data-asset-preview]");
                            if (preview) {
                                preview.innerHTML =
                                    '<span class="vtx-asset-empty">Nenhum arquivo configurado</span>';
                            }
                            deleteBtn.remove();
                        }
                        notify(data.message || "Asset removido com sucesso.", "success");
                    } catch (_err) {
                        notify("Erro de comunicação ao remover o asset.", "danger");
                    }
                };

                if (window.VettryxUI && typeof window.VettryxUI.confirmAction === "function") {
                    window.VettryxUI.confirmAction({
                        title: "Remover asset de marca",
                        message: `Deseja remover permanentemente ${assetLabel}?`,
                        confirmLabel: "Remover",
                        onConfirm: performDelete,
                    });
                } else {
                    performDelete();
                }
            }
        });

        syncHiddenPalette(editorRoot);
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initThemeEditor);
    } else {
        initThemeEditor();
    }
})();
