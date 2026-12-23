"""Mixin reutilizável para DataTables Django com ordenação segura e exportação CSV."""

from __future__ import annotations

import csv
import io
import re
from collections.abc import Iterable
from typing import Any

from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponse

SAFE_FILENAME_RE = re.compile(r"[^a-zA-Z0-9._-]+")


class VettryxDataTableMixin:
    """Mixin opcional para views Django servirem exportação CSV (?export=csv) e ordenação segura."""

    csv_filename: str = "dados.csv"
    csv_columns: list[tuple[str, str]] = []
    allowed_ordering: tuple[str, ...] | list[str] = ()
    ordering_param: str = "order_by"
    export_param: str = "export"

    def get_paginate_by(self, queryset: QuerySet) -> int | None:
        """Aceita tamanhos conhecidos em listagens paginadas."""
        default = super().get_paginate_by(queryset)
        size = self.request.GET.get("records_per_page")
        if default and size in {"10", "20", "50", "100"}:
            return int(size)
        return default

    def get_allowed_ordering(self) -> set[str]:
        """Retorna o conjunto de campos permitidos na whitelist de ordenação."""
        return {str(field).strip() for field in self.allowed_ordering if str(field).strip()}

    def get_safe_ordering(self, request: HttpRequest | None = None) -> str | None:
        """Valida o parâmetro de ordenação contra `allowed_ordering` (suporta prefixo '-')."""
        req = request or getattr(self, "request", None)
        if req is None:
            return None
        raw_order = req.GET.get(self.ordering_param, "").strip()
        if not raw_order:
            return None

        allowed = self.get_allowed_ordering()
        if raw_order in allowed:
            return raw_order

        bare_field = raw_order.lstrip("-")
        if raw_order.startswith("-") and bare_field in allowed:
            return raw_order
        return None

    def apply_safe_ordering(
        self,
        queryset: QuerySet[Any],
        request: HttpRequest | None = None,
    ) -> QuerySet[Any]:
        """Aplica `order_by` no QuerySet apenas se o campo estiver na whitelist."""
        safe_order = self.get_safe_ordering(request)
        if safe_order:
            return queryset.order_by(safe_order)
        return queryset

    def get_ordering(self) -> str | tuple[str, ...] | list[str] | None:
        """Integração automática com Django ListView / MultipleObjectMixin."""
        safe_order = self.get_safe_ordering()
        if safe_order:
            return safe_order
        parent_get_ordering = getattr(super(), "get_ordering", None)
        if callable(parent_get_ordering):
            return parent_get_ordering()
        return None

    def get_csv_filename(self) -> str:
        name = SAFE_FILENAME_RE.sub("_", str(self.csv_filename or "dados.csv")).strip("_")
        if not name.lower().endswith(".csv"):
            name = f"{name}.csv"
        return name

    def get_csv_columns(self) -> list[tuple[str, str]]:
        return list(self.csv_columns)

    def _resolve_value(self, obj: Any, attr_path: str) -> Any:
        if isinstance(obj, dict):
            return obj.get(attr_path, "")
        current = obj
        for part in attr_path.split("__"):
            if current is None:
                return ""
            if isinstance(current, dict):
                current = current.get(part)
            else:
                current = getattr(current, part, "")
            if callable(current):
                current = current()
        return "" if current is None else current

    def get_csv_row(self, obj: Any) -> list[str]:
        return [str(self._resolve_value(obj, key)) for key, _label in self.get_csv_columns()]

    def render_csv_response(self, objects: Iterable[Any]) -> HttpResponse:
        """Gera resposta HTTP CSV com UTF-8 BOM (utf-8-sig) e delimitador ';' para Excel PT-BR."""
        buffer = io.StringIO()
        writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
        columns = self.get_csv_columns()
        writer.writerow([label for _key, label in columns])
        for obj in objects:
            writer.writerow(self.get_csv_row(obj))

        csv_bytes = buffer.getvalue().encode("utf-8-sig")
        response = HttpResponse(csv_bytes, content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{self.get_csv_filename()}"'
        return response

    def get(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        if request.GET.get(self.export_param, "").strip().lower() == "csv":
            queryset = self.get_queryset()  # type: ignore[attr-defined]
            if isinstance(queryset, QuerySet):
                queryset = self.apply_safe_ordering(queryset, request)
            return self.render_csv_response(queryset)
        return super().get(request, *args, **kwargs)  # type: ignore[misc]
