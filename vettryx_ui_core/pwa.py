"""Configuração optativa, identidade e ícones da aplicação instalável."""

import hashlib
import re
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.urls import reverse
from django.utils.text import slugify
from django.utils.translation import get_language
from PIL import Image, ImageOps

from .color_engine import contrast_ratio

STATIC_ROOT = Path(__file__).parent / "static/vettryx_ui"
ICON_SIZES = (180, 192, 512)


def _setting(key, default):
    return getattr(settings, f"VETTRYX_UI_PWA_{key}", default)


def _local_path(key):
    value = _setting(key, "/")
    if (
        not isinstance(value, str)
        or not re.fullmatch(r"/(?!/)[\w./~-]*", value, re.ASCII)
        or {"..", "."}.intersection(value.split("/"))
    ):
        raise ImproperlyConfigured(f"VETTRYX_UI_PWA_{key} deve ser um caminho local.")
    return value


def pwa_settings():
    enabled = _setting("ENABLED", False) is True
    app_id = _local_path("APP_ID")
    scope = _local_path("SCOPE")
    prefix = slugify(_setting("CACHE_PREFIX", "") or app_id)[:48] or "vettryx"
    digest = hashlib.sha256(f"{app_id}|{scope}".encode()).hexdigest()[:16]
    return {
        "enabled": enabled,
        "push_enabled": enabled
        and bool((getattr(settings, "VETTRYX_PWA_VAPID_PUBLIC_KEY", "") or "").strip()),
        "offline_enabled": enabled and _setting("OFFLINE_ENABLED", False) is True,
        "app_id": app_id,
        "start_url": _local_path("START_URL"),
        "scope": scope,
        "cache_prefix": f"{prefix}-{digest}",
    }


def pwa_context(theme):
    config = pwa_settings()
    tokens = theme.get_tokens()
    config.update(
        short_name=(_setting("SHORT_NAME", "") or "").strip() or theme.name[:24],
        theme_color=tokens["semantic"]["primary"],
        dark_color=tokens["dark_vars"]["--brand-primary"],
        background_color=tokens["semantic"]["surface"],
        sw_url=reverse("vettryx_ui:pwa_service_worker"),
    )
    return config


def build_pwa_manifest(request, theme):
    config = pwa_context(theme)
    icons = []
    for size, maskable in ((192, False), (512, False), (512, True)):
        url = (
            reverse("vettryx_ui:pwa_icon_maskable")
            if maskable
            else reverse("vettryx_ui:pwa_icon", args=[size])
        )
        icons.append(
            {
                "src": url,
                "sizes": f"{size}x{size}",
                "type": "image/png",
                "purpose": "maskable" if maskable else "any",
            }
        )
    manifest = {
        "id": config["app_id"],
        "name": theme.name,
        "short_name": config["short_name"],
        "description": theme.tagline or "",
        "theme_color": config["theme_color"],
        "background_color": config["background_color"],
        "display": "standalone",
        "start_url": config["start_url"],
        "scope": config["scope"],
        "lang": getattr(request, "LANGUAGE_CODE", None) or get_language() or settings.LANGUAGE_CODE,
        "icons": icons,
    }


    shortcuts = getattr(settings, "VETTRYX_UI_PWA_SHORTCUTS", None)
    target = getattr(settings, "VETTRYX_UI_PWA_SHARE_TARGET", None)
    if shortcuts:
        manifest["shortcuts"] = shortcuts
    if target:
        manifest["share_target"] = target
    return manifest


def render_pwa_icon_png(theme, size, maskable=False):
    """Gera um PNG quadrado sem gravar arquivos de mídia."""
    if size not in ICON_SIZES or (maskable and size != 512):
        raise ValueError("Dimensão de ícone inválida.")
    for field in (theme.favicon, theme.logo_light, theme.logo_dark):
        if not field:
            continue
        try:
            with field.storage.open(field.name, "rb") as stream, Image.open(stream) as image:
                if image.width * image.height > 16_000_000:
                    continue
                source = ImageOps.exif_transpose(image).convert("RGBA")
                if not source.getbbox():
                    continue
                edge = int(size * (0.55 if maskable else 0.88))
                logo = ImageOps.contain(source, (edge, edge), Image.Resampling.LANCZOS)
        except (OSError, ValueError, SyntaxError, EOFError, Image.DecompressionBombError):
            continue
        # A redução RGBA pondera as cores pela opacidade das margens transparentes.
        r, g, b, _ = logo.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
        foreground = f"#{r:02X}{g:02X}{b:02X}"
        background = pwa_context(theme)["background_color"]
        if contrast_ratio(foreground, background) < 3:
            background = max(
                ("#0A1014", "#F0F8FF"), key=lambda color: contrast_ratio(foreground, color)
            )
        canvas = Image.new("RGBA", (size, size), background)
        canvas.alpha_composite(logo, ((size - logo.width) // 2, (size - logo.height) // 2))
        output = BytesIO()
        canvas.convert("RGB").save(output, format="PNG")
        return output.getvalue()
    name = "icon-maskable-512.png" if maskable else f"icon-{size}.png"
    return (STATIC_ROOT / "img/pwa" / name).read_bytes()
