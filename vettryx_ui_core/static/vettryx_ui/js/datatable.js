/**
 * VETTRYX UI Core — Controlador Declarativo de DataTable (data-datatable*)
 * Recursos: busca instantânea, filtros por coluna, ordenação clicável,
 * botão limpar filtros e exportação CSV (UTF-8 BOM + ';') das linhas visíveis.
 */
(function () {
    "use strict";

    function normalizeText(value) {
        return String(value || "")
            .normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "")
            .trim()
            .toLowerCase();
    }

    function escapeCsvCell(value) {
        const text = String(value || "").replace(/\r?\n/g, " ").trim();
        if (text.includes(";") || text.includes('"')) {
            return `"${text.replace(/"/g, '""')}"`;
        }
        return text;
    }

    function compareValues(a, b, direction) {
        const numA = Number(String(a).replace(/\./g, "").replace(",", "."));
        const numB = Number(String(b).replace(/\./g, "").replace(",", "."));
        let result;
        if (!Number.isNaN(numA) && !Number.isNaN(numB) && String(a).trim() !== "" && String(b).trim() !== "") {
            result = numA - numB;
        } else {
            result = String(a).localeCompare(String(b), "pt-BR", { numeric: true, sensitivity: "base" });
        }
        return direction === "desc" ? -result : result;
    }

    function initDataTable(root) {
        const table = root.querySelector("[data-datatable-table]") || root.querySelector("table");
        const tbody = root.querySelector("[data-datatable-body]") || (table && table.tBodies[0]);
        if (!table || !tbody) {
            return;
        }

        const searchInput = root.querySelector("[data-datatable-search]");
        const filterSelects = Array.from(root.querySelectorAll("[data-datatable-filter]"));
        const resetBtn = root.querySelector("[data-datatable-reset]");
        const exportBtn = root.querySelector('[data-datatable-export="csv"]');
        const sortButtons = Array.from(root.querySelectorAll("[data-datatable-sort]"));
        const countEl = root.querySelector("[data-datatable-count]");
        const emptyEl = root.querySelector("[data-datatable-empty]");

        const initialRows = Array.from(tbody.querySelectorAll("tr[data-datatable-row], tr"));
        let currentSortCol = null;
        let currentSortDir = "asc";

        function getRows() {
            return Array.from(tbody.querySelectorAll("tr[data-datatable-row], tr"));
        }

        function applyFilters() {
            const query = searchInput ? normalizeText(searchInput.value) : "";
            const activeFilters = filterSelects
                .map((sel) => ({
                    colIndex: parseInt(sel.getAttribute("data-datatable-filter"), 10),
                    value: normalizeText(sel.value),
                }))
                .filter((item) => !Number.isNaN(item.colIndex) && item.value !== "");

            let visibleCount = 0;
            getRows().forEach((row) => {
                const cells = Array.from(row.cells);
                const fullText = normalizeText(row.textContent);
                const matchesSearch = !query || fullText.includes(query);

                const matchesFilters = activeFilters.every((flt) => {
                    const cell = cells[flt.colIndex];
                    return cell && normalizeText(cell.textContent) === flt.value;
                });

                const isVisible = matchesSearch && matchesFilters;
                row.classList.toggle("vtx-hidden", !isVisible);
                if (isVisible) {
                    visibleCount += 1;
                }
            });

            if (countEl) {
                const label = visibleCount === 1 ? "registro" : "registros";
                countEl.textContent = `${visibleCount} ${label}`;
            }
            if (emptyEl) {
                emptyEl.classList.toggle("vtx-hidden", visibleCount > 0);
            }
        }

        function sortByColumn(colIndex) {
            if (currentSortCol === colIndex) {
                currentSortDir = currentSortDir === "asc" ? "desc" : "asc";
            } else {
                currentSortCol = colIndex;
                currentSortDir = "asc";
            }

            const rows = getRows();
            rows.sort((rowA, rowB) => {
                const cellA = rowA.cells[colIndex] ? rowA.cells[colIndex].textContent : "";
                const cellB = rowB.cells[colIndex] ? rowB.cells[colIndex].textContent : "";
                return compareValues(cellA, cellB, currentSortDir);
            });
            rows.forEach((row) => tbody.appendChild(row));

            sortButtons.forEach((btn) => {
                const idx = parseInt(btn.getAttribute("data-datatable-sort"), 10);
                const indicator = btn.querySelector(".vx-datatable-sort-indicator");
                if (idx === currentSortCol) {
                    btn.setAttribute("aria-sort", currentSortDir === "asc" ? "ascending" : "descending");
                    if (indicator) {
                        indicator.textContent = currentSortDir === "asc" ? "↑" : "↓";
                    }
                } else {
                    btn.setAttribute("aria-sort", "none");
                    if (indicator) {
                        indicator.textContent = "↕";
                    }
                }
            });
        }

        function exportVisibleCsv() {
            const headerCells = Array.from(table.querySelectorAll("thead th")).map((th) => {
                const clone = th.cloneNode(true);
                clone.querySelectorAll(".vx-datatable-sort-indicator").forEach((el) => el.remove());
                return escapeCsvCell(clone.textContent);
            });

            const visibleRows = getRows().filter((row) => !row.classList.contains("vtx-hidden"));
            const lines = [headerCells.join(";")];
            visibleRows.forEach((row) => {
                const values = Array.from(row.cells).map((td) => escapeCsvCell(td.textContent));
                lines.push(values.join(";"));
            });

            const csvContent = `\uFEFF${lines.join("\r\n")}`;
            const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
            const url = URL.createObjectURL(blob);
            const filename = root.getAttribute("data-datatable-csv-filename") || "dados.csv";

            const link = document.createElement("a");
            link.href = url;
            link.download = filename.endsWith(".csv") ? filename : `${filename}.csv`;
            document.body.appendChild(link);
            link.click();
            link.remove();
            URL.revokeObjectURL(url);
        }

        if (searchInput) {
            searchInput.addEventListener("input", applyFilters);
        }

        filterSelects.forEach((sel) => {
            sel.addEventListener("change", applyFilters);
        });

        sortButtons.forEach((btn) => {
            btn.addEventListener("click", () => {
                const colIndex = parseInt(btn.getAttribute("data-datatable-sort"), 10);
                if (!Number.isNaN(colIndex)) {
                    sortByColumn(colIndex);
                }
            });
        });

        if (resetBtn) {
            resetBtn.addEventListener("click", () => {
                if (searchInput) {
                    searchInput.value = "";
                }
                filterSelects.forEach((sel) => {
                    sel.value = "";
                });
                currentSortCol = null;
                currentSortDir = "asc";
                initialRows.forEach((row) => tbody.appendChild(row));
                sortButtons.forEach((btn) => {
                    btn.setAttribute("aria-sort", "none");
                    const indicator = btn.querySelector(".vx-datatable-sort-indicator");
                    if (indicator) {
                        indicator.textContent = "↕";
                    }
                });
                applyFilters();
            });
        }

        if (exportBtn) {
            exportBtn.addEventListener("click", exportVisibleCsv);
        }

        applyFilters();
    }

    function initControls(container) {
        window.VettryxUI?.initDatePickers?.(container);
        window.VettryxUI?.initSearchableSelects?.(container);
    }

    function initAjax(root) {
        initControls(root);
        const form = root.querySelector("form.vx-filter-bar, form.vx-datatable-toolbar");
        const results = root.querySelector("[data-datatable-results]");
        if (!results) return;
        let timer;
        let pending;

        function showOrder(url) {
            const order = url.searchParams.get("order_by");
            results.querySelectorAll("th a[data-sort], th a.sort-link").forEach(link => {
                const key = link.dataset.sort || new URL(link.href).searchParams.get("order_by")?.replace(/^-/, "");
                if (!key) return;
                const header = link.closest("th");
                if (order === key || order === "-" + key) {
                    header.setAttribute("aria-sort", order === key ? "ascending" : "descending");
                } else {
                    header.removeAttribute("aria-sort");
                }
                const next = new URL(url);
                next.searchParams.delete("page");
                next.searchParams.set("order_by", order === key ? "-" + key : key);
                link.href = next;
            });
        }

        function cancel() {
            clearTimeout(timer);
            pending?.abort();
            results.removeAttribute("aria-busy");
        }

        async function load(url, push = true) {
            cancel();
            pending = new AbortController();
            const { signal } = pending;
            results.setAttribute("aria-busy", "true");
            try {
                const response = await fetch(url, {
                    signal, headers: { "X-Requested-With": "XMLHttpRequest" }
                });
                if (!response.ok || response.redirected) throw new Error("Resposta inválida");
                const doc = new DOMParser().parseFromString(await response.text(), "text/html");
                const section = root.id && doc.getElementById(root.id);
                const updated = (section || doc).querySelector("[data-datatable-results]");
                if (!updated) throw new Error("Listagem ausente");
                if (signal.aborted) return;
                results.replaceChildren(...updated.childNodes);
                initControls(root);
                showOrder(url);
                if (push && url.href !== location.href) history.pushState(null, "", url);
            } catch (error) {
                if (!signal.aborted) location.assign(url);
            } finally {
                if (!signal.aborted) results.removeAttribute("aria-busy");
            }
        }

        function filterUrl() {
            const url = new URL(location.href);
            if (form) {
                for (const field of form.elements) {
                    if (field.name) url.searchParams.delete(field.name);
                }
                for (const [key, value] of new FormData(form)) {
                    if (value) url.searchParams.append(key, value);
                }
            }
            url.searchParams.delete("page");
            return url;
        }

        form?.addEventListener("submit", event => {
            event.preventDefault();
            load(filterUrl());
        });
        form?.addEventListener("input", ({ target }) => {
            if (!target.matches('input:not([type]), input[type="text"], input[type="search"]')) return;
            cancel();
            if (target.dataset.mask === "date") {
                if (!target.value || target.value.length === 10) load(filterUrl());
                return;
            }
            timer = setTimeout(() => load(filterUrl()), 500);
        });
        form?.addEventListener("change", ({ target }) => {
            if (target.matches('select, input[type="date"]')) load(filterUrl());
        });
        form?.classList.add("is-ajax-ready");
        root.addEventListener("click", event => {
            const link = event.target.closest("th a[data-sort], th a.sort-link, .vtx-pagination a");
            if (!link || !link.href || event.button || event.ctrlKey || event.metaKey ||
                event.shiftKey || event.altKey || link.origin !== location.origin) return;
            event.preventDefault();
            const url = filterUrl();
            const target = new URL(link.href);
            if (link.closest(".vtx-pagination")) {
                url.searchParams.set("page", target.searchParams.get("page") || "1");
            } else if (target.searchParams.has("order_by")) {
                url.searchParams.set("order_by", target.searchParams.get("order_by"));
            } else {
                return load(target);
            }
            load(url);
        });
        root.addEventListener("change", ({ target }) => {
            if (!target.matches(".vtx-pagination select[name=records_per_page]")) return;
            const url = filterUrl();
            url.searchParams.set("records_per_page", target.value);
            load(url);
        });
        window.addEventListener("popstate", () => {
            const url = new URL(location.href);
            for (const field of form?.elements || []) {
                if (!field.name) continue;
                const values = url.searchParams.getAll(field.name);
                if (field.matches("select")) {
                    for (const option of field.options) option.selected = values.includes(option.value);
                    if (!values.length && !field.multiple) field.selectedIndex = 0;
                } else if (field.matches("[type=checkbox], [type=radio]")) {
                    field.checked = values.includes(field.value);
                } else {
                    field.value = values[0] || "";
                }
            }
            load(url, false);
        });
        showOrder(new URL(location.href));
    }

    function initAll() {
        document.querySelectorAll("[data-datatable]:not([data-datatable-ajax])").forEach(initDataTable);
        document.querySelectorAll("[data-datatable-ajax]").forEach(initAjax);
        document.addEventListener("change", ({ target }) => {
            if (!target.matches(".vtx-pagination select[name=records_per_page]") ||
                target.closest("[data-datatable-ajax]")) return;
            const url = new URL(location.href);
            url.searchParams.delete("page");
            url.searchParams.set("records_per_page", target.value);
            location.assign(url);
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initAll);
    } else {
        initAll();
    }
})();
