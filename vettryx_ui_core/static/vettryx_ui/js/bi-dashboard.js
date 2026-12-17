(function () {
    "use strict";

    function endpoint(path, params = {}) {
        const url = new URL(path, document.baseURI);
        if (url.origin !== location.origin) throw new Error("Origem inválida");
        for (const [key, value] of Object.entries(params)) url.searchParams.set(key, value);
        return url;
    }

    async function read(path, params, signal) {
        const response = await fetch(endpoint(path, params), { signal });
        if (!response.ok) throw new Error("Falha na consulta");
        return response.json();
    }

    function csvCell(value) {
        let text = String(value ?? "");
        if (typeof value === "string" && /^\s*[=+@-]/.test(text)) text = "'" + text;
        return '"' + text.replace(/"/g, '""') + '"';
    }

    function exportCsv(rows) {
        const csv = rows.map(row => row.map(csvCell).join(";")).join("\r\n");
        const blob = new Blob(["\uFEFF", csv], { type: "text/csv;charset=utf-8" });
        const link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        link.download = "registros.csv";
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }

    function setupDetails(board) {
        const dialog = board.querySelector("[data-bi-drilldown]");
        const status = dialog.querySelector("[role=status]");
        const download = dialog.querySelector("[data-bi-export]");
        const table = dialog.querySelector("table");
        let request;
        let csvRows = [];
        download.addEventListener("click", () => exportCsv(csvRows));
        dialog.addEventListener("close", () => request?.abort());

        return async function show(card, label = "") {
            request?.abort();
            request = new AbortController();
            const { signal } = request;
            const { biMetric: metric, days } = card.dataset;
            dialog.querySelector("h3").textContent = [card.querySelector("h3").textContent,
                days + " dias", label].filter(Boolean).join(" · ");
            table.tHead.replaceChildren();
            table.tBodies[0].replaceChildren();
            download.disabled = true;
            csvRows = [];
            status.textContent = "Carregando registros…";
            dialog.showModal();
            try {
                const { columns, rows } = await read(board.dataset.drilldownUrl,
                    { metric, days, label }, signal);
                if (signal.aborted) return;
                const header = table.tHead.insertRow();
                const titles = columns.map(column => column.label);
                for (const title of titles) {
                    const th = document.createElement("th");
                    th.scope = "col";
                    th.textContent = title;
                    header.append(th);
                }
                const values = rows.map(record => columns.map(column => record[column.key]));
                for (const row of values) {
                    const tr = table.tBodies[0].insertRow();
                    for (const cell of row) tr.insertCell().textContent = cell ?? "";
                }
                status.textContent = rows.length === 1 ? "1 registro" : rows.length + " registros";
                download.disabled = !rows.length;
                csvRows = [titles, ...values];
            } catch {
                if (!signal.aborted) status.textContent = "Não foi possível consultar os registros.";
            }
        };
    }

    function setupPreferences(board) {
        const dialog = board.querySelector("[data-bi-customizer]");
        const form = dialog.querySelector("form");
        const list = form.querySelector("[data-bi-list]");
        const original = Array.from(list.children);
        const status = form.querySelector("[role=status]");
        const reset = form.querySelector("[data-bi-reset]");
        const save = form.querySelector("[type=submit]");
        board.querySelector("[data-bi-open]").addEventListener("click", () => {
            list.replaceChildren(...original);
            form.reset();
            status.textContent = "";
            dialog.showModal();
        });
        list.addEventListener("click", event => {
            const button = event.target.closest("[data-bi-move]");
            if (!button) return;
            const item = button.closest("fieldset");
            if (button.dataset.biMove === "up") item.previousElementSibling?.before(item);
            else item.nextElementSibling?.after(item);
            button.focus();
        });

        async function post(path, payload) {
            if (save.disabled) return;
            save.disabled = reset.disabled = true;
            status.textContent = "Salvando…";
            try {
                const token = document.querySelector('meta[name="csrf-token"],meta[name="csrfmiddlewaretoken"]')?.content
                    || document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/)?.[1];
                if (!token) throw new Error("CSRF ausente");
                const response = await fetch(endpoint(path), {
                    method: "POST",
                    mode: "same-origin",
                    headers: { "Content-Type": "application/json", "X-CSRFToken": token },
                    body: JSON.stringify({ board_id: board.dataset.biBoard, ...payload })
                });
                if (!response.ok || response.redirected) throw new Error("Falha ao salvar");
                location.reload();
            } catch {
                status.textContent = "Não foi possível salvar. Tente novamente.";
                save.disabled = reset.disabled = false;
            }
        }
        reset.addEventListener("click", () => post(board.dataset.resetUrl, {}));
        form.addEventListener("submit", event => {
            event.preventDefault();
            const widgets = Array.from(list.querySelectorAll("fieldset"), item => ({
                id: item.dataset.biItem,
                enabled: item.querySelector("input").checked,
                type: item.querySelector('[name="type"]').value,
                days: Number(item.querySelector('[name="days"]').value),
                width: item.querySelector('[name="width"]').value
            }));
            post(board.dataset.preferencesUrl, { widgets });
        });
    }

    function palette(card) {
        const style = getComputedStyle(card);
        return ["--brand-primary", "--brand-accent", "--brand-secondary"].map((key, i) =>
            style.getPropertyValue(key).trim() || ["#12618a", "#e58027", "#228579"][i]);
    }

    async function setupChart(board, card, show) {
        const { biMetric: metric, days, chart } = card.dataset;
        const status = card.querySelector("[role=status]");
        const canvas = card.querySelector("canvas");
        card.querySelector("[data-bi-view]").addEventListener("click", () => show(card));
        try {
            const { labels, values } = await read(board.dataset.metricsUrl, { metric, days });
            if (!values.some(value => Number(value) !== 0)) {
                status.textContent = "Sem dados para este período.";
                return;
            }
            if (!window.Chart) {
                status.textContent = "Gráfico indisponível. Use Ver dados para consultar os registros.";
                return;
            }
            const horizontal = chart === "horizontalBar";
            const dataset = { label: card.querySelector("h3").textContent, data: values };
            function paint() {
                const colors = palette(card);
                dataset.borderColor = colors[0];
                dataset.backgroundColor = chart === "line" ? colors[0] : colors;
            }
            paint();
            canvas.parentElement.hidden = false;
            const instance = new window.Chart(canvas, {
                type: horizontal ? "bar" : chart,
                data: { labels, datasets: [dataset] },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    indexAxis: horizontal ? "y" : "x",
                    plugins: { legend: { display: ["doughnut", "pie"].includes(chart) } },
                    onClick(event, hits) {
                        if (hits.length) show(card, labels[hits[0].index]);
                    }
                }
            });
            status.hidden = true;
            new MutationObserver(() => {
                paint();
                instance.update("none");
            }).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
        } catch {
            canvas.parentElement.hidden = true;
            status.textContent = "Não foi possível carregar o gráfico.";
        }
    }

    function init() {
        document.querySelectorAll("[data-bi-board]").forEach(board => {
            board.querySelectorAll("[data-bi-close]").forEach(button =>
                button.addEventListener("click", () => button.closest("dialog").close()));
            setupPreferences(board);
            const show = setupDetails(board);
            board.querySelectorAll("[data-bi-metric]").forEach(card => setupChart(board, card, show));
        });
    }

    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
    else init();
})();
