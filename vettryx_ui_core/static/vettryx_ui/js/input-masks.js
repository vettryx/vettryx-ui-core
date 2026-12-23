/**
 * VETTRYX UI Core — Máscaras Automáticas Declarativas (data-mask)
 * Suporta: cpf, cnpj, cpf-cnpj, cep, phone, uf
 */
(function () {
    "use strict";

    function onlyDigits(value) {
        return String(value || "").replace(/\D/g, "");
    }

    function maskCPF(value) {
        const d = onlyDigits(value).slice(0, 11);
        return d
            .replace(/(\d{3})(\d)/, "$1.$2")
            .replace(/(\d{3})(\d)/, "$1.$2")
            .replace(/(\d{3})(\d{1,2})$/, "$1-$2");
    }

    function maskCNPJ(value) {
        const d = onlyDigits(value).slice(0, 14);
        return d
            .replace(/^(\d{2})(\d)/, "$1.$2")
            .replace(/^(\d{2})\.(\d{3})(\d)/, "$1.$2.$3")
            .replace(/\.(\d{3})(\d)/, ".$1/$2")
            .replace(/(\d{4})(\d)/, "$1-$2");
    }

    function maskCpfCnpj(value) {
        const d = onlyDigits(value);
        return d.length <= 11 ? maskCPF(d) : maskCNPJ(d);
    }

    function maskCEP(value) {
        const d = onlyDigits(value).slice(0, 8);
        return d.replace(/^(\d{5})(\d)/, "$1-$2");
    }

    function maskPhone(value) {
        const digits = onlyDigits(value);
        const d = digits.replace(/^55(?=\d{10,11}$)/, "").slice(0, 11);
        if (d.length <= 10) {
            return d
                .replace(/^(\d{2})(\d)/, "($1) $2")
                .replace(/(\d{4})(\d)/, "$1-$2");
        }
        return d
            .replace(/^(\d{2})(\d)/, "($1) $2")
            .replace(/(\d{5})(\d)/, "$1-$2");
    }

    function maskUF(value) {
        return String(value || "")
            .replace(/[^a-zA-Z]/g, "")
            .toUpperCase()
            .slice(0, 2);
    }

    const MASKS = {
        cpf: maskCPF,
        cnpj: maskCNPJ,
        "cpf-cnpj": maskCpfCnpj,
        cep: maskCEP,
        phone: maskPhone,
        uf: maskUF,
        date: value => String(value).replace(/\D/g, "").slice(0, 8)
            .replace(/^(\d{2})(\d)/, "$1/$2")
            .replace(/^(\d{2}\/\d{2})(\d)/, "$1/$2"),
    };

    function applyMask(input) {
        const maskName = (input.getAttribute("data-mask") || "").toLowerCase();
        const formatter = MASKS[maskName];
        if (!formatter) {
            return;
        }
        if (maskName === "date") {
            input.placeholder = "DD/MM/AAAA";
            if (input.type === "date") return;
        }
        const formatted = formatter(input.value);
        if (input.value !== formatted) {
            input.value = formatted;
        }
    }

    // O controle nativo ignora placeholder. Mantenha o tipo e o valor ISO no formulário.
    function showDateHint(input) {
        input.placeholder = "DD/MM/AAAA";
        const hint = document.createElement("span");
        hint.className = "vx-date-hint";
        hint.setAttribute("aria-hidden", "true");
        hint.textContent = input.placeholder;
        const wrapper = document.createElement("span");
        wrapper.className = "vx-native-date";
        input.before(wrapper);
        wrapper.append(input, hint);
        const sync = () => { hint.hidden = Boolean(input.value); };
        input.addEventListener("input", sync);
        input.addEventListener("change", sync);
        input.form?.addEventListener("reset", () => queueMicrotask(sync));
        sync();
    }

    function init() {
        document.querySelectorAll('input[type="date"]').forEach(showDateHint);
        document.querySelectorAll("input[data-mask]").forEach(applyMask);
        document.addEventListener("input", (event) => {
            const target = event.target;
            if (target instanceof HTMLInputElement && target.hasAttribute("data-mask")) {
                applyMask(target);
            }
        });
    }

    window.VettryxMasks = MASKS;

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
