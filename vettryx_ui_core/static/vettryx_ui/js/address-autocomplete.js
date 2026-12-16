/**
 * VETTRYX UI Core — Busca Bidirecional CEP <-> Logradouro (ViaCEP / BrasilAPI)
 *
 * Ativação declarativa via atributos `data-address-cep` e `data-address-street`.
 * Suporta tanto campos simples (`name="cep"`, `name="street"`) quanto formsets
 * Django com prefixo (`addresses-0-cep`, `addresses-0-street`, etc.).
 * Nunca preenche ou consulta CEP zerado (`00000-000` / `00000000`).
 */
(function () {
    "use strict";

    const FIELD_ALIASES = {
        cep: ["cep", "postal_code", "zip_code"],
        street: ["street", "logradouro", "address", "endereco"],
        neighborhood: ["neighborhood", "bairro", "district"],
        city: ["city", "cidade", "localidade"],
        state: ["state", "uf", "estado"],
    };

    function onlyDigits(value) {
        return String(value || "").replace(/\D/g, "");
    }

    function isValidNonZeroCep(rawCep) {
        const digits = onlyDigits(rawCep);
        return digits.length === 8 && digits !== "00000000";
    }

    function extractFormsetPrefix(fieldName) {
        if (!fieldName) {
            return "";
        }
        const match = fieldName.match(/^(.*-\d+-)[^-]+$/);
        return match ? match[1] : "";
    }

    function findRelatedField(triggerInput, role) {
        const container =
            triggerInput.closest("[data-address-group]") ||
            triggerInput.closest("form") ||
            document;

        const attrSelector = `[data-address-${role}], [data-address-field="${role}"]`;
        const prefix = extractFormsetPrefix(triggerInput.getAttribute("name") || "");

        // 1. Se houver prefixo de formset (ex.: addresses-0-), prioriza campos com o mesmo prefixo
        if (prefix) {
            for (const alias of FIELD_ALIASES[role] || [role]) {
                const byName = container.querySelector(`[name="${prefix}${alias}"]`);
                if (byName) {
                    return byName;
                }
            }
        }

        // 2. Busca declarativa dentro do mesmo grupo de endereço
        const group = triggerInput.closest("[data-address-group]");
        if (group) {
            const byAttr = group.querySelector(attrSelector);
            if (byAttr) {
                return byAttr;
            }
        }

        // 3. Fallback por nome simples no formulário
        for (const alias of FIELD_ALIASES[role] || [role]) {
            const byName = container.querySelector(`[name="${alias}"]`);
            if (byName) {
                return byName;
            }
        }

        return container.querySelector(attrSelector);
    }

    async function fetchByCepViaCEP(cep) {
        const response = await fetch(`https://viacep.com.br/ws/${cep}/json/`);
        if (!response.ok) {
            throw new Error("ViaCEP indisponível");
        }
        const data = await response.json();
        if (data.erro) {
            throw new Error("CEP não encontrado no ViaCEP");
        }
        return {
            cep: data.cep || cep,
            street: data.logradouro || "",
            neighborhood: data.bairro || "",
            city: data.localidade || "",
            state: data.uf || "",
        };
    }

    async function fetchByCepBrasilAPI(cep) {
        const response = await fetch(`https://brasilapi.com.br/api/cep/v2/${cep}`);
        if (!response.ok) {
            throw new Error("BrasilAPI indisponível");
        }
        const data = await response.json();
        return {
            cep: data.cep || cep,
            street: data.street || "",
            neighborhood: data.neighborhood || "",
            city: data.city || "",
            state: data.state || "",
        };
    }

    async function lookupByCep(rawCep) {
        if (!isValidNonZeroCep(rawCep)) {
            return null;
        }
        const cep = onlyDigits(rawCep);
        try {
            return await fetchByCepViaCEP(cep);
        } catch (_viacepErr) {
            return await fetchByCepBrasilAPI(cep);
        }
    }

    async function lookupByAddress(state, city, street) {
        const uf = String(state || "").trim().toUpperCase();
        const cityClean = String(city || "").trim();
        const streetClean = String(street || "").trim();
        if (uf.length !== 2 || cityClean.length < 3 || streetClean.length < 3) {
            return [];
        }
        const url = `https://viacep.com.br/ws/${encodeURIComponent(uf)}/${encodeURIComponent(
            cityClean
        )}/${encodeURIComponent(streetClean)}/json/`;
        const response = await fetch(url);
        if (!response.ok) {
            return [];
        }
        const results = await response.json();
        if (!Array.isArray(results)) {
            return [];
        }
        return results
            .map((item) => ({
                cep: item.cep || "",
                street: item.logradouro || "",
                neighborhood: item.bairro || "",
                city: item.localidade || "",
                state: item.uf || "",
            }))
            .filter((item) => isValidNonZeroCep(item.cep));
    }

    function applyAddressData(triggerInput, data) {
        if (!data) {
            return;
        }
        const roles = ["cep", "street", "neighborhood", "city", "state"];
        roles.forEach((role) => {
            const val = data[role];
            if (!val) {
                return;
            }
            if (role === "cep" && !isValidNonZeroCep(val)) {
                return;
            }
            const field = findRelatedField(triggerInput, role);
            if (field && field !== triggerInput) {
                field.value = val;
                field.dispatchEvent(new Event("input", { bubbles: true }));
            }
        });
    }

    async function handleCepBlur(cepInput) {
        if (!isValidNonZeroCep(cepInput.value)) {
            return;
        }
        try {
            const address = await lookupByCep(cepInput.value);
            if (address) {
                applyAddressData(cepInput, address);
            }
        } catch (_err) {
            if (window.VettryxUI && typeof window.VettryxUI.showToast === "function") {
                window.VettryxUI.showToast("Não foi possível consultar o CEP informado.", "warning");
            }
        }
    }

    async function handleStreetBlur(streetInput) {
        const cepInput = findRelatedField(streetInput, "cep");
        if (cepInput && isValidNonZeroCep(cepInput.value)) {
            return;
        }
        const stateInput = findRelatedField(streetInput, "state");
        const cityInput = findRelatedField(streetInput, "city");
        if (!stateInput || !cityInput) {
            return;
        }
        try {
            const matches = await lookupByAddress(
                stateInput.value,
                cityInput.value,
                streetInput.value
            );
            if (matches.length > 0 && isValidNonZeroCep(matches[0].cep)) {
                applyAddressData(streetInput, matches[0]);
            }
        } catch (_err) {
            // Busca reversa é assistiva; falhas silenciosas
        }
    }

    function init() {
        document.addEventListener(
            "blur",
            (event) => {
                const target = event.target;
                if (!(target instanceof HTMLInputElement)) {
                    return;
                }
                if (
                    target.hasAttribute("data-address-cep") ||
                    target.getAttribute("data-address-field") === "cep"
                ) {
                    handleCepBlur(target);
                } else if (
                    target.hasAttribute("data-address-street") ||
                    target.getAttribute("data-address-field") === "street"
                ) {
                    handleStreetBlur(target);
                }
            },
            true
        );
    }

    window.VettryxAddress = {
        isValidNonZeroCep,
        extractFormsetPrefix,
        lookupByCep,
        lookupByAddress,
    };

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
