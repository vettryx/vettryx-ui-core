"""Context processors oficiais do vettryx_ui_core."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.http import HttpRequest
from django.urls import NoReverseMatch, reverse
from django.utils.translation import gettext_lazy as _

from vettryx_ui_core.models import resolve_brand_theme
from vettryx_ui_core.pwa import pwa_context


def brand_theme(request: HttpRequest) -> dict[str, Any]:
    """Injeta o tema ativo (BrandTheme) e sua paleta em todos os templates."""
    active_theme = resolve_brand_theme(request)
    preference = request.COOKIES.get("vx_theme")
    return {
        "vx_initial_theme": preference if preference in ("light", "dark") else "light",
        "brand_theme": active_theme,
        "pwa_config": pwa_context(active_theme)
        if getattr(settings, "VETTRYX_UI_PWA_ENABLED", False)
        else {
            "enabled": False,
            "offline_enabled": False,
            "scope": "/",
            "short_name": "",
            "theme_color": "",
            "sw_url": "",
        },
        "brand_palette": active_theme.get_palette(),
        "brand_default_mode": active_theme.default_mode,
        "vettryx_ui_base_template": getattr(
            settings, "VETTRYX_UI_BASE_TEMPLATE", "vettryx_ui/base.html"
        ),
    }


def _resolve_nav_url(item: dict[str, Any]) -> str:
    if item.get("url"):
        return str(item["url"])
    url_name = item.get("url_name")
    if url_name:
        try:
            return reverse(url_name)
        except NoReverseMatch:
            return "#"
    return "#"


def ui_navigation(request: HttpRequest) -> dict[str, Any]:
    """Injeta a navegação da sidebar configurável via settings.VETTRYX_UI_NAVIGATION."""
    configured = getattr(settings, "VETTRYX_UI_NAVIGATION", None)
    if configured is None:
        raw_items: list[dict[str, Any]] = [
            {
                "label": _("Personalização"),
                "url_name": "vettryx_ui:theme_settings",
                "icon": "palette",
                "staff_only": True,
            },
        ]
    else:
        raw_items = list(configured)

    user = getattr(request, "user", None)
    is_staff = bool(user and user.is_authenticated and (user.is_staff or user.is_superuser))
    current_path = getattr(request, "path", "")

    nav_items: list[dict[str, Any]] = []
    for item in raw_items:
        if item.get("staff_only") and not is_staff:
            continue
        href = _resolve_nav_url(item)
        is_active = bool(href and href != "#" and current_path.startswith(href))
        nav_items.append(
            {
                "label": item.get("label", ""),
                "url": href,
                "icon": item.get("icon", "circle"),
                "badge": item.get("badge"),
                "active": is_active,
            }
        )

    return {
        "ui_navigation": nav_items,
        "ui_app_title": getattr(settings, "VETTRYX_UI_APP_TITLE", "VETTRYX Tech"),
    }
