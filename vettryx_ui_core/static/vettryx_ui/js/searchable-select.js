(() => {
    "use strict";

    const selector = "select[data-searchable-select], select.vx-select--search";
    const instances = new WeakMap();
    const normalize = text => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
    let sequence = 0;

    function enhance(select) {
        if (instances.has(select)) {
            instances.get(select)();
            return;
        }
        // cloneNode copia a interface, mas não os listeners.
        if (select.nextElementSibling?.matches(".vx-searchable-select")) {
            select.nextElementSibling.remove();
        }
        const wrapper = document.createElement("div");
        wrapper.className = "vx-searchable-select";
        const input = document.createElement("input");
        const list = document.createElement("div");
        list.className = "vx-searchable-list";
        list.id = "vx-search-list-" + ++sequence;
        list.setAttribute("role", "listbox");
        if (select.multiple) list.setAttribute("aria-multiselectable", "true");
        input.type = "text";
        input.autocomplete = "off";
        input.setAttribute("role", "combobox");
        input.setAttribute("aria-autocomplete", "list");
        input.setAttribute("aria-controls", list.id);
        input.setAttribute("aria-label", select.getAttribute("aria-label") ||
            select.labels?.[0]?.textContent.trim() || "Pesquisar opções");
        if (select.hasAttribute("aria-labelledby")) {
            input.setAttribute("aria-labelledby", select.getAttribute("aria-labelledby"));
        }
        wrapper.append(input, list);
        select.after(wrapper);
        select.classList.add("vx-searchable-native");
        select.tabIndex = -1;

        let matches = [];
        let active = -1;

        function sync() {
            list.hidden = true;
            input.setAttribute("aria-expanded", "false");
            input.removeAttribute("aria-activedescendant");
            input.disabled = select.matches(":disabled");
            input.value = Array.from(select.selectedOptions, option => option.label).join(", ");
        }

        function highlight(index) {
            list.children[active]?.classList.remove("is-active");
            active = index;
            const row = list.children[index];
            if (!row) {
                input.removeAttribute("aria-activedescendant");
                return;
            }
            row.classList.add("is-active");
            input.setAttribute("aria-activedescendant", row.id);
            row.scrollIntoView({ block: "nearest" });
        }

        function show(query = "") {
            const term = normalize(query);
            matches = Array.from(select.options).filter(option =>
                !option.matches(":disabled") && !option.closest("[hidden]") &&
                normalize(option.label).includes(term)
            );
            list.replaceChildren(...matches.map((option, index) => {
                const row = document.createElement("div");
                row.id = list.id + "-" + index;
                row.setAttribute("role", "option");
                row.setAttribute("aria-selected", String(option.selected));
                row.textContent = option.label;
                row.addEventListener("click", () => choose(option));
                return row;
            }));
            if (!matches.length) list.textContent = "Nenhuma opção encontrada";
            list.hidden = false;
            input.setAttribute("aria-expanded", "true");
            highlight(matches.length ? Math.max(0, matches.findIndex(o => o.selected)) : -1);
        }

        function choose(option) {
            if (!option || option.matches(":disabled") || select.matches(":disabled")) return;
            const changed = select.multiple || !option.selected;
            option.selected = select.multiple ? !option.selected : true;
            sync();
            if (changed) {
                select.dispatchEvent(new Event("input", { bubbles: true }));
                select.dispatchEvent(new Event("change", { bubbles: true }));
            }
            input.select();
        }

        input.addEventListener("focus", () => input.select());
        input.addEventListener("click", () => {
            if (list.hidden) {
                input.select();
                show();
            }
        });
        input.addEventListener("input", () => show(input.value));
        input.addEventListener("blur", sync);
        list.addEventListener("mousedown", event => event.preventDefault());
        input.addEventListener("keydown", event => {
            if (event.isComposing) return;
            if (event.key === "ArrowDown" || event.key === "ArrowUp") {
                event.preventDefault();
                if (list.hidden) show();
                else if (matches.length) {
                    const step = event.key === "ArrowDown" ? 1 : -1;
                    highlight((active + step + matches.length) % matches.length);
                }
            } else if (!list.hidden && event.key === "Enter") {
                event.preventDefault();
                choose(matches[active]);
            } else if (!list.hidden && event.key === "Escape") {
                event.preventDefault();
                event.stopPropagation();
                sync();
                input.select();
            }
        });
        select.addEventListener("focus", () => input.focus());
        select.addEventListener("change", sync);
        new MutationObserver(sync).observe(select, {
            childList: true, subtree: true, characterData: true,
            attributes: true, attributeFilter: ["disabled", "selected", "label", "hidden"]
        });
        instances.set(select, sync);
        sync();
    }

    function initSearchableSelects(container = document) {
        if (container.matches?.(selector)) enhance(container);
        container.querySelectorAll(selector).forEach(enhance);
    }

    document.addEventListener("reset", event => {
        setTimeout(() => {
            for (const control of event.target.elements) instances.get(control)?.();
        }, 0);
    });
    window.VettryxUI = window.VettryxUI || {};
    window.VettryxUI.initSearchableSelects = initSearchableSelects;
    initSearchableSelects();
})();
