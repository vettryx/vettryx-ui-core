"""VETTRYX Tech official UI, Design System & White-Label core package for Django."""

from __future__ import annotations

from typing import Any

__version__ = "1.10.10"

__all__ = [
    "__version__",
    "BrandTheme",
    "resolve_brand_theme",
    "audit_palette_wcag",
    "VettryxDataTableMixin",
]


def __getattr__(name: str) -> Any:
    """Lazy PEP 562 exports to avoid AppRegistryNotReady on early Django imports."""
    if name in ("BrandTheme", "resolve_brand_theme"):
        from vettryx_ui_core import models

        return getattr(models, name)
    if name == "audit_palette_wcag":
        from vettryx_ui_core.color_engine import audit_palette_wcag

        return audit_palette_wcag
    if name == "VettryxDataTableMixin":
        from vettryx_ui_core.datatables import VettryxDataTableMixin

        return VettryxDataTableMixin
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
