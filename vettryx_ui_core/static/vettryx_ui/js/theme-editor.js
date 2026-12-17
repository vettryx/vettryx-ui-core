/**
 * VETTRYX UI Core — Editor Dinâmico da Grade Tonal estilo Office + Preview ao Vivo CSSOM
 */
(function () {
    "use strict";

    const MAX_COLORS = 20;
    const MIN_COLORS = 1;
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
        // Mesmo arredondamento de empates para o par usado em Python.
        const clamp = v => {
            const low = Math.floor(v);
            const rounded = v - low === 0.5 && low % 2 === 0 ? low : Math.round(v);
            return Math.max(0, Math.min(255, rounded));
        };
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
            baseBtn.textContent = col.base;
            colEl.appendChild(baseBtn);

            (col.variations || []).forEach((variation) => {
                const btn = document.createElement("button");
                btn.type = "button";
                btn.className = `vtx-office-swatch ${variation.bg_class || ""}`.trim();
                btn.setAttribute("data-swatch-hex", variation.hex);
                btn.setAttribute("title", `${col.label} — ${variation.label} (${variation.hex})`);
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

        const paletteInput = editorRoot.querySelector("[data-palette-json-input]");
        const mapInput = editorRoot.querySelector("[data-role-map]");
        const controls = [...editorRoot.querySelectorAll("[data-ui-role]")];
        const audit = editorRoot.querySelector("[data-audit]");
        const template = inputsContainer.firstElementChild.cloneNode(true);
        const sheet = new CSSStyleSheet();
        document.adoptedStyleSheets = [...document.adoptedStyleSheets, sheet];
        const roles = controls.map(control => control.dataset.uiRole);
        const levels = ["base", ...Object.values(TONAL_MAP)];
        let palette, mapping;
        try {
            palette = JSON.parse(paletteInput.value);
            mapping = JSON.parse(mapInput.value || "{}");
            if (!Array.isArray(palette) || !palette.length || palette.length > MAX_COLORS ||
                !palette.every(item => /^#[\da-f]{6}$/i.test(item?.hex) && item.id) ||
                !mapping || typeof mapping !== "object" || Array.isArray(mapping)) return;
        } catch {
            return;
        }

        function mapInitialColors() {
            mapping = {};
            roles.forEach((role, i) => {
                mapping[role] = i < 3 && palette[i]
                    ? { color_id: palette[i].id, level: "base" } : "default";
            });
        }

        function drawFields() {
            inputsContainer.replaceChildren();
            palette.forEach((item, i) => {
                const field = template.cloneNode(true);
                field.dataset.index = i;
                field.querySelector("[data-color-name]").value = item.name;
                field.querySelector("[data-color-hex]").value = item.hex;
                const picker = field.querySelector("[data-palette-color-input]");
                picker.value = item.hex;
                picker.setAttribute("aria-label", "Escolher cor " + (i + 1));
                const remove = field.querySelector("[data-palette-remove-color]");
                remove.disabled = palette.length === MIN_COLORS;
                remove.setAttribute("aria-label", "Remover cor " + (i + 1));
                inputsContainer.append(field);
            });
            editorRoot.querySelector("[data-palette-add-color]").disabled = palette.length >= MAX_COLORS;
            preview();
        }

        function applySheet(light, dark, matrix) {
            const declarations = vars => Object.entries(vars)
                .map(([key, value]) => key + ":" + value + ";").join("");
            const rules = [":root{" + declarations(light) + "}",
                ':root[data-theme="dark"]{' + declarations(dark) + "}"];
            matrix.forEach(col => {
                [col, ...col.variations].forEach(v => {
                    rules.push("." + v.bg_class + "{background-color:" + (v.hex || col.base)
                        + ";color:" + v.contrast_text + "}");
                });
            });
            sheet.replaceSync(rules.join("\n"));
        }

        let optionLabels = [];
        let revision = 0;
        function preview() {
            const current = ++revision;
            const matrix = palette.map((item, i) => ({
                label: item.name || "Cor " + (i + 1),
                base: item.hex,
                contrast_text: pickContrastingFg(item.hex),
                bg_class: "bg-brand-c" + (i + 1),
                variations: computeOfficeVariations(item.hex).map(v => ({
                    ...v, bg_class: "bg-brand-c" + (i + 1) + "-v" + v.level,
                })),
            }));
            const light = {}, dark = {};
            const legacy = !Object.keys(mapping).length;
            controls.forEach((control, i) => {
                const role = roles[i];
                const ref = mapping[role];
                const index = legacy && i < 3 && palette[i] ? i :
                    palette.findIndex(item => item.id === ref?.color_id);
                const tone = Math.max(0, levels.indexOf(ref?.level));
                if (matrix.length !== optionLabels.length) control.options.length = 1;
                matrix.forEach((col, n) => {
                    if (matrix.length === optionLabels.length && col.label === optionLabels[n]) return;
                    levels.forEach((level, t) => {
                        const label = col.label + " · " + (t ? level : "Base");
                        const option = control.options[1 + n * levels.length + t];
                        if (option) option.text = label;
                        else control.add(new Option(label, n + "-" + t));
                    });
                });
                control.value = index < 0 ? "default" : index + "-" + tone;
                const color = index < 0 ? DEFAULT_PALETTE[i] :
                    tone ? matrix[index].variations[tone - 1].hex : matrix[index].base;
                const night = index < 0 && i >= 3 ? ["#0A1014", "#94A3B8"][i - 3] : color;
                const alias = ["primary", "accent", "secondary", "bg-body", "text-muted"][i];
                for (const [vars, hex, prefix] of [[light, color, "--cli-"], [dark, night, "--cli-dark-"]]) {
                    vars["--brand-" + role] = vars[prefix + alias] = hex;
                    vars["--brand-" + role + "-fg"] = vars[prefix + alias + "-contrast"] = pickContrastingFg(hex);
                }
            });
            optionLabels = matrix.map(col => col.label);
            light["--cli-bg-sidebar"] = light["--brand-primary"];
            light["--cli-sidebar-text"] = light["--brand-primary-fg"];
            applySheet(light, dark, matrix);
            renderMatrix(matrixContainer, matrix);
            paletteInput.value = JSON.stringify(palette);
            mapInput.value = JSON.stringify(mapping);
            clearTimeout(debounceTimer);
            audit.textContent = "WCAG 2.2 AA · Verificando contraste…";
            audit.dataset.state = "pending";
            debounceTimer = setTimeout(async () => {
                try {
                    const response = await fetch(apiUrl, {
                        method: "POST",
                        headers: {"Content-Type": "application/json", "X-CSRFToken": getCsrfToken()},
                        body: JSON.stringify({palette, role_map: mapping}),
                    });
                    if (!response.ok) throw new Error();
                    const data = await response.json();
                    if (current !== revision) return;
                    applySheet(data.light_vars, data.dark_vars, data.matrix);
                    renderMatrix(matrixContainer, data.matrix);
                    const result = data.wcag_audit;
                    audit.dataset.state = result.passed ? "ok" : "warning";
                    audit.textContent = result.passed ? "WCAG 2.2 AA · Contraste aprovado" :
                        result.warnings.join("\n");
                } catch {
                    if (current !== revision) return;
                    audit.dataset.state = "warning";
                    audit.textContent = "Não foi possível verificar o contraste WCAG 2.2 AA.";
                }
            }, 150);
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

        controls.forEach(control => control.addEventListener("change", () => {
            if (!Object.keys(mapping).length) mapInitialColors();
            const [index, tone] = control.value.split("-");
            mapping[control.dataset.uiRole] = control.value === "default" ? "default" :
                {color_id: palette[index].id, level: levels[tone]};
            preview();
        }));

        inputsContainer.addEventListener("input", ({target}) => {
            const field = target.closest("[data-palette-item]");
            const item = palette[field.dataset.index];
            const hex = field.querySelector("[data-color-hex]");
            const picker = field.querySelector("[data-palette-color-input]");
            if (target.matches("[data-color-name]")) {
                item.name = target.value;
            } else {
                if (target === hex && !/^#?[a-f\d]{6}$/i.test(hex.value)) {
                    hex.setCustomValidity("Informe seis dígitos hexadecimais.");
                    return;
                }
                hex.setCustomValidity("");
                item.hex = normalizeHex(target.value);
                hex.value = picker.value = item.hex;
            }
            preview();
        });
        paletteInput.form.addEventListener("submit", event => {
            if (!paletteInput.form.reportValidity()) event.preventDefault();
        });

        editorRoot.addEventListener("click", async event => {
            const add = event.target.closest("[data-palette-add-color]");
            const remove = event.target.closest("[data-palette-remove-color]");
            if (add || remove) {
                if (!Object.keys(mapping).length) mapInitialColors();
                if (add && palette.length < MAX_COLORS) {
                    const id = crypto.getRandomValues(new Uint32Array(4)).join("-");
                    palette.push({id, name: "Cor " + (palette.length + 1), hex: "#64748B"});
                } else if (remove && palette.length > MIN_COLORS) {
                    const [item] = palette.splice(remove.closest("[data-palette-item]").dataset.index, 1);
                    roles.forEach(role => {
                        if (mapping[role]?.color_id === item.id) mapping[role] = "default";
                    });
                }
                drawFields();
                return;
            }
            const preset = event.target.closest("[data-preset-key]");
            if (preset) {
                const selected = (await loadPresets())?.[preset.dataset.presetKey];
                if (!selected) return notify("Preset indisponível.", "warning");
                palette = selected.palette.map((hex, i) => ({
                    hex, id: "c-" + hex.slice(1), name: "Cor " + (i + 1),
                }));
                mapping = {...selected.role_map};
                drawFields();
                notify(selected.label + " aplicado na pré-visualização.", "info");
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
                        trigger: deleteBtn,
                        onConfirm: performDelete,
                    });
                } else {
                    performDelete();
                }
            }
        });

        drawFields();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initThemeEditor);
    } else {
        initThemeEditor();
    }
})();
