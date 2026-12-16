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

    function initAll() {
        document.querySelectorAll("[data-datatable]").forEach(initDataTable);
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initAll);
    } else {
        initAll();
    }
})();
