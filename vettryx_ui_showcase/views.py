"""Views do catálogo visual interativo vettryx_ui_showcase."""

from __future__ import annotations

from typing import Any

from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views import View

from vettryx_ui_core.color_engine import audit_palette_wcag
from vettryx_ui_core.models import resolve_brand_theme
from vettryx_ui_showcase.forms import ShowcaseDemoForm


class ShowcaseIndexView(View):
    """Exibe todos os tokens, componentes, auditoria WCAG 2.2 AA e interações em tempo real."""

    template_name = "vettryx_ui_showcase/index.html"

    def _build_context(self, request: HttpRequest, form: ShowcaseDemoForm) -> dict[str, Any]:
        theme = resolve_brand_theme(request)
        tokens = theme.get_tokens()
        wcag_audit = audit_palette_wcag(theme.get_palette())

        datatable_columns = [
            {"key": "code", "label": "Código", "sortable": True},
            {"key": "module", "label": "Módulo", "sortable": True},
            {"key": "status", "label": "Status", "sortable": True, "filterable": True},
            {"key": "version", "label": "Versão", "sortable": True},
        ]
        datatable_rows = [
            {
                "code": "UI-001",
                "module": "Color Engine & Office Matrix",
                "status": "Estável",
                "version": "0.1.0",
            },
            {
                "code": "UI-002",
                "module": "Multi-Tenant Theme Resolver",
                "status": "Estável",
                "version": "0.2.0",
            },
            {
                "code": "UI-003",
                "module": "DataTable & Exportação CSV",
                "status": "Estável",
                "version": "0.2.0",
            },
            {
                "code": "UI-004",
                "module": "Auditoria WCAG 2.2 AA",
                "status": "Novo",
                "version": "0.3.0",
            },
            {
                "code": "UI-005",
                "module": "Internacionalização (pt-BR/en/es)",
                "status": "Novo",
                "version": "0.3.0",
            },
            {
                "code": "UI-006",
                "module": "Catálogo Visual Showcase",
                "status": "Novo",
                "version": "0.3.0",
            },
        ]

        paginator = Paginator(list(range(1, 26)), 5)
        page_obj = paginator.get_page(request.GET.get("page", 1))

        return {
            "showcase_theme": theme,
            "semantic_tokens": tokens["semantic"],
            "office_matrix": tokens["matrix"],
            "wcag_audit": wcag_audit,
            "demo_form": form,
            "datatable_columns": datatable_columns,
            "datatable_rows": datatable_rows,
            "page_obj": page_obj,
        }

    def get(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        form = ShowcaseDemoForm()
        return render(request, self.template_name, self._build_context(request, form))

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        form = ShowcaseDemoForm(request.POST)
        form.is_valid()
        return render(request, self.template_name, self._build_context(request, form))
