"""Template tags utilitárias do vettryx_ui_core ({% load vettryx_ui %})."""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

from django import template
from django.utils.translation import gettext_lazy as _

from vettryx_ui_core.markdown import render_release_inline, render_release_notes

register = template.Library()
register.filter(render_release_inline)
register.filter(render_release_notes)


@register.filter
def phone_br(value: Any) -> str:
    raw = "" if value is None else str(value)
    digits = re.sub(r"[()\s.-]", "", raw)
    match = re.fullmatch(r"(?:\+?55)?([0-9]{2})([0-9]{4,5})([0-9]{4})", digits)
    if not match:
        return raw
    area, prefix, suffix = match.groups()
    return f"({area}) {prefix}-{suffix}"


@register.filter
def cep_br(value: Any) -> str:
    raw = "" if value is None else str(value)
    return re.sub(r"^([0-9]{5})([0-9]{3})$", r"\1-\2", raw)


@register.filter
def currency_br(value: Any) -> str:
    raw = "" if value is None else str(value)
    try:
        number = Decimal(raw)
        if not number.is_finite():
            return ""
        amount = number.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        return raw
    return "R$ " + f"{amount:,.2f}".translate(str.maketrans(",.", ".,"))


VARIANT_ALIASES: dict[str, str] = {
    "ok": "ok",
    "success": "ok",
    "warn": "warn",
    "warning": "warn",
    "danger": "danger",
    "error": "danger",
    "info": "info",
    "neutral": "neutral",
}


def _normalize_variant(variant: str | None) -> str:
    if not variant:
        return "neutral"
    return VARIANT_ALIASES.get(str(variant).strip().lower(), "neutral")


@register.inclusion_tag("vettryx_ui/components/badge.html")
def vettryx_badge(label: Any, variant: str = "neutral") -> dict[str, Any]:
    """Renderiza badge semântico (<span class='vx-badge vx-badge--...'>)."""
    return {
        "label": label,
        "variant": _normalize_variant(variant),
    }


@register.inclusion_tag("vettryx_ui/components/kpi.html")
def vettryx_kpi(
    title: str,
    value: Any,
    subtitle: str = "",
    trend: str = "",
    trend_variant: str = "neutral",
) -> dict[str, Any]:
    """Renderiza card padronizado de KPI com título, valor, subtítulo e tendência."""
    return {
        "title": title,
        "value": value,
        "subtitle": subtitle,
        "trend": trend,
        "trend_variant": _normalize_variant(trend_variant),
    }


@register.inclusion_tag("vettryx_ui/components/field.html")
def vettryx_field(
    bound_field: Any,
    help_text: str = "",
    show_label: bool = True,
) -> dict[str, Any]:
    """Renderiza campo de formulário Django acessível sem atributos inline."""
    resolved_help = help_text if help_text else getattr(bound_field, "help_text", "")
    field_obj = getattr(bound_field, "field", None)
    is_required = bool(getattr(field_obj, "required", False))
    return {
        "field": bound_field,
        "help_text": resolved_help,
        "show_label": bool(show_label),
        "is_required": is_required,
    }


def _normalize_columns(columns: list[Any]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for idx, col in enumerate(columns or []):
        if isinstance(col, dict):
            key = str(col.get("key", idx))
            label = str(col.get("label", key.title()))
            normalized.append(
                {
                    "index": idx,
                    "key": key,
                    "label": label,
                    "sortable": bool(col.get("sortable", True)),
                    "filterable": bool(col.get("filterable", False)),
                }
            )
        else:
            label = str(col)
            normalized.append(
                {
                    "index": idx,
                    "key": str(idx),
                    "label": label,
                    "sortable": True,
                    "filterable": False,
                }
            )
    return normalized


def _normalize_rows(
    rows: list[Any],
    columns: list[dict[str, Any]],
) -> list[list[dict[str, Any]]]:
    normalized_rows: list[list[dict[str, Any]]] = []
    for row in rows or []:
        cells: list[dict[str, Any]] = []
        if isinstance(row, dict):
            for col in columns:
                val = row.get(col["key"], "")
                cells.append({"key": col["key"], "value": "" if val is None else val})
        elif isinstance(row, (list, tuple)):
            for col in columns:
                idx = col["index"]
                val = row[idx] if idx < len(row) else ""
                cells.append({"key": col["key"], "value": "" if val is None else val})
        else:
            for col in columns:
                val = getattr(row, col["key"], "")
                if callable(val):
                    val = val()
                cells.append({"key": col["key"], "value": "" if val is None else val})
        normalized_rows.append(cells)
    return normalized_rows


@register.inclusion_tag("vettryx_ui/components/datatable.html")
def vettryx_datatable(
    table_id: str,
    columns: list[Any],
    rows: list[Any],
    empty_message: Any = None,
    searchable: bool = True,
    exportable: bool = True,
    csv_filename: str = "dados.csv",
    filters: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Renderiza DataTable declarativa com busca, filtros, ordenação e exportação CSV."""
    resolved_empty = (
        empty_message if empty_message is not None else _("Nenhum registro encontrado.")
    )
    norm_columns = _normalize_columns(columns)
    norm_rows = _normalize_rows(rows, norm_columns)

    column_filters: list[dict[str, Any]] = []
    if filters:
        column_filters = list(filters)
    else:
        for col in norm_columns:
            if not col["filterable"]:
                continue
            col_idx = col["index"]
            distinct_vals = sorted(
                {str(row[col_idx]["value"]).strip() for row in norm_rows if row[col_idx]["value"]}
            )
            column_filters.append(
                {
                    "column_index": col_idx,
                    "key": col["key"],
                    "label": col["label"],
                    "options": distinct_vals,
                }
            )

    return {
        "table_id": table_id,
        "columns": norm_columns,
        "rows": norm_rows,
        "total_rows": len(norm_rows),
        "empty_message": resolved_empty,
        "searchable": bool(searchable),
        "exportable": bool(exportable),
        "csv_filename": csv_filename,
        "column_filters": column_filters,
    }


@register.inclusion_tag("vettryx_ui/components/bi_board.html")
def vettryx_bi_board(
    board_id: str,
    metrics_url: str,
    drilldown_url: str,
    preferences_url: str,
    reset_url: str,
    widgets: list[dict[str, Any]],
    title: str = "Painel BI",
) -> dict[str, Any]:
    """Renderiza o catálogo na ordem das preferências atuais."""
    charts = {
        "bar": "Barras",
        "horizontalBar": "Barras horizontais",
        "line": "Linha",
        "doughnut": "Rosca",
        "pie": "Pizza",
    }
    periods = (7, 30, 90, 365)
    items = []
    for widget in widgets:
        chart = widget.get("type", "bar")
        days = widget.get("days", 30)
        items.append(
            {
                "id": widget["id"],
                "title": widget.get("title", widget["id"]),
                "enabled": widget.get("enabled", True),
                "type": chart if chart in charts else "bar",
                "days": next((n for n in periods if str(n) == str(days)), 30),
                "width": "full" if widget.get("width") == "full" else "half",
            }
        )
    return {
        "board_id": board_id,
        "title": title,
        "metrics_url": metrics_url,
        "drilldown_url": drilldown_url,
        "preferences_url": preferences_url,
        "reset_url": reset_url,
        "widgets": items,
        "charts": charts,
        "periods": periods,
        "has_active": any(item["enabled"] for item in items),
    }
