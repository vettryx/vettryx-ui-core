(() => {
    "use strict";

    const initialized = new WeakSet();
    const months = new Intl.DateTimeFormat("pt-BR", { month: "long", year: "numeric" });
    const pad = number => String(number).padStart(2, "0");
    const format = date => [pad(date.getDate()), pad(date.getMonth() + 1),
        String(date.getFullYear()).padStart(4, "0")].join("/");

    function parse(value) {
        if (!/^\d{2}\/\d{2}\/\d{4}$/.test(value)) return null;
        const [day, month, year] = value.split("/").map(Number);
        const date = new Date();
        date.setHours(12, 0, 0, 0);
        date.setFullYear(year, month - 1, day);
        return year && format(date) === value ? date : null;
    }

    function button(text, label, action) {
        const node = document.createElement("button");
        node.type = "button";
        node.textContent = text;
        node.setAttribute("aria-label", label);
        node.addEventListener("click", action);
        return node;
    }

    function enhance(input) {
        if (input.type === "date") {
            input.removeAttribute("placeholder");
            return;
        }
        if (initialized.has(input) || input.type !== "text" || input.dataset.datePicker === "false") return;
        initialized.add(input);
        input.dataset.mask = "date";
        input.inputMode = "numeric";
        input.placeholder = "DD/MM/AAAA";
        input.value = window.VettryxMasks.date(input.value);

        // Reaproveita o contêiner de linhas clonadas em formsets.
        const wrapper = input.parentElement.matches(".vx-date-picker")
            ? input.parentElement : document.createElement("div");
        if (!wrapper.parentNode) input.before(wrapper);
        wrapper.className = "vx-date-picker";
        const panel = document.createElement("div");
        panel.className = "vx-calendar";
        panel.popover = "auto";
        panel.setAttribute("role", "dialog");
        panel.setAttribute("aria-label", "Escolher data");
        const trigger = button("", "Abrir calendário", event => {
            event.preventDefault();
            if (input.matches(":disabled") || input.readOnly) return;
            if (panel.matches(":popover-open")) return panel.hidePopover();
            cursor = parse(input.value) || new Date();
            cursor.setDate(1);
            render();
            panel.showPopover();
            position();
            trigger.setAttribute("aria-expanded", "true");
            days.querySelector('[aria-pressed="true"], [aria-current]')?.focus();
        });
        trigger.popoverTargetElement = panel;
        trigger.className = "vx-calendar-trigger";
        trigger.setAttribute("aria-haspopup", "dialog");
        trigger.setAttribute("aria-expanded", "false");
        wrapper.replaceChildren(input, trigger, panel);

        let cursor;
        const title = document.createElement("strong");
        title.setAttribute("aria-live", "polite");
        const header = document.createElement("div");
        const days = document.createElement("div");
        function move(delta, label) {
            return button(delta < 0 ? "‹" : "›", label, () => {
                const next = new Date(cursor);
                next.setMonth(next.getMonth() + delta);
                if (next.getFullYear() < 1 || next.getFullYear() > 9999) return;
                cursor = next;
                render();
                position();
            });
        }
        header.append(move(-12, "Ano anterior"), move(-1, "Mês anterior"), title,
            move(1, "Próximo mês"), move(12, "Próximo ano"));
        header.firstChild.textContent = "«";
        header.lastChild.textContent = "»";
        panel.append(header, days);

        function render() {
            title.textContent = months.format(cursor);
            days.replaceChildren();
            for (const label of ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"]) {
                const day = document.createElement("span");
                day.textContent = label;
                days.append(day);
            }
            for (let i = 0; i < cursor.getDay(); i++) days.append(document.createElement("span"));
            const today = format(new Date());
            const date = new Date(cursor);
            while (date.getMonth() === cursor.getMonth()) {
                const value = format(date);
                const day = button(date.getDate(), value, () => {
                    panel.hidePopover();
                    if (input.matches(":disabled") || input.readOnly) return;
                    input.value = value;
                    input.focus();
                    for (const type of ["input", "change"]) {
                        input.dispatchEvent(new Event(type, { bubbles: true }));
                    }
                });
                day.setAttribute("aria-pressed", String(input.value === value));
                if (today === value) day.setAttribute("aria-current", "date");
                days.append(day);
                date.setDate(date.getDate() + 1);
            }
        }

        function position() {
            const rect = wrapper.getBoundingClientRect();
            const left = Math.max(8, Math.min(rect.left, innerWidth - panel.offsetWidth - 8));
            const below = rect.bottom + 4;
            const top = below + panel.offsetHeight <= innerHeight - 8
                ? below : Math.max(8, rect.top - panel.offsetHeight - 4);
            panel.style.left = left + "px";
            panel.style.top = top + "px";
        }

        // O popover nativo trata Escape e clique externo.
        panel.addEventListener("toggle", event => {
            const open = event.newState === "open";
            trigger.setAttribute("aria-expanded", String(open));
            const method = open ? "addEventListener" : "removeEventListener";
            window[method]("resize", position);
            window[method]("scroll", position, true);
        });
    }

    function initDatePickers(container = document) {
        const selector = 'input[data-date-picker], input[data-mask="date"]';
        if (container.matches?.(selector)) enhance(container);
        container.querySelectorAll(selector).forEach(enhance);
    }

    window.VettryxUI = window.VettryxUI || {};
    window.VettryxUI.initDatePickers = initDatePickers;
    function start() {
        initDatePickers();
        new MutationObserver(records => {
            for (const record of records) {
                for (const node of record.addedNodes) {
                    if (node.nodeType === 1 && node.isConnected) initDatePickers(node);
                }
            }
        }).observe(document.body, { childList: true, subtree: true });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", start);
    } else {
        start();
    }
})();
