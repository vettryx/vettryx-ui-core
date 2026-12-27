"""Views do pacote vettryx_ui_core (CSS dinâmico, API de paleta e editor de tema)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseNotModified, JsonResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.templatetags.static import static
from django.urls import reverse, reverse_lazy
from django.utils.cache import patch_vary_headers
from django.utils.translation import gettext_lazy as _
from django.views import View
from django.views.decorators.http import require_safe

from vettryx_ui_core import __version__
from vettryx_ui_core.color_engine import (
    PRESET_PALETTES,
    audit_palette_wcag,
    build_theme_tokens,
    validate_role_map,
)
from vettryx_ui_core.forms import BrandThemeForm
from vettryx_ui_core.models import (
    BrandTheme,
    is_multitenant_resolver_configured,
    resolve_brand_theme,
)
from vettryx_ui_core.pwa import (
    ICON_SIZES,
    STATIC_ROOT,
    build_pwa_manifest,
    pwa_settings,
    render_pwa_icon_png,
)


class StaffRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Restringe acesso de edição de tema a usuários staff/superusuários."""

    def test_func(self) -> bool:
        user = self.request.user
        return bool(user.is_authenticated and (user.is_staff or user.is_superuser))


class ThemeCSSView(View):
    """Serve /theme.css com variáveis dinâmicas, ETag determinístico e Cache-Control."""

    http_method_names = ["get", "head"]

    @staticmethod
    def _etag_matches(if_none_match: str, etag: str) -> bool:
        if not if_none_match:
            return False
        for raw_token in if_none_match.split(","):
            token = raw_token.strip()
            if token == "*":
                return True
            if token.startswith("W/"):
                token = token[2:].strip()
            if token == etag:
                return True
        return False

    def get(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        theme = resolve_brand_theme(request)
        css_content = theme.to_css()

        digest = hashlib.sha256(css_content.encode("utf-8")).hexdigest()
        etag = f'"{digest}"'

        raw_max_age = getattr(settings, "VETTRYX_UI_THEME_CSS_MAX_AGE", 300)
        max_age = max(0, int(raw_max_age))
        scope = "private" if is_multitenant_resolver_configured() else "public"
        cache_control = f"{scope}, max-age={max_age}, must-revalidate"

        if self._etag_matches(request.META.get("HTTP_IF_NONE_MATCH", ""), etag):
            not_modified = HttpResponseNotModified()
            not_modified["ETag"] = etag
            not_modified["Cache-Control"] = cache_control
            return not_modified

        response = HttpResponse(css_content, content_type="text/css; charset=utf-8")
        response["ETag"] = etag
        response["Cache-Control"] = cache_control
        return response


class ThemePaletteAPIView(View):
    """API JSON para consulta da paleta ativa, presets e pré-visualização da matriz Office."""

    http_method_names = ["get", "post"]

    def get(self, request: HttpRequest, *args: Any, **kwargs: Any) -> JsonResponse:
        theme = resolve_brand_theme(request)
        tokens = theme.get_tokens()
        return JsonResponse(
            {
                "name": theme.name,
                "role_map": theme.role_map,
                "wcag_audit": audit_palette_wcag(theme.palette, theme.role_map),
                "tagline": theme.tagline,
                "default_mode": theme.default_mode,
                "palette": tokens["colors"],
                "semantic": tokens["semantic"],
                "matrix": tokens["matrix"],
                "presets": PRESET_PALETTES,
                "assets": {
                    "logo_light": theme.logo_light.url if theme.logo_light else None,
                    "logo_dark": theme.logo_dark.url if theme.logo_dark else None,
                    "favicon": theme.favicon.url if theme.favicon else None,
                },
            }
        )

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> JsonResponse:
        user = request.user
        if not (user.is_authenticated and (user.is_staff or user.is_superuser)):
            return JsonResponse({"ok": False, "error": str(_("Permissão negada."))}, status=403)
        try:
            payload = json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return JsonResponse(
                {"ok": False, "error": str(_("Payload JSON inválido."))},
                status=400,
            )

        raw_palette = payload.get("palette") if isinstance(payload, dict) else None
        if not isinstance(raw_palette, (list, dict)):
            return JsonResponse(
                {"ok": False, "error": "Informe 'palette' como lista de cores hexadecimais."},
                status=400,
            )

        try:
            roles = validate_role_map(payload.get("role_map", {}))
        except ValueError as exc:
            return JsonResponse({"ok": False, "error": str(exc)}, status=400)
        tokens = build_theme_tokens(raw_palette, roles)
        return JsonResponse(
            {
                "ok": True,
                "wcag_audit": audit_palette_wcag(raw_palette, roles),
                "light_vars": tokens["light_vars"],
                "dark_vars": tokens["dark_vars"],
                "palette": tokens["colors"],
                "semantic": tokens["semantic"],
                "matrix": tokens["matrix"],
            }
        )


class BrandThemeUpdateView(StaffRequiredMixin, View):
    """Tela /settings/theme/ estilo Office para personalização White-Label."""

    template_name = "vettryx_ui/theme_settings.html"
    success_url = reverse_lazy("vettryx_ui:theme_settings")

    def _build_context(self, form: BrandThemeForm, theme: BrandTheme) -> dict[str, Any]:
        tokens = theme.get_tokens()
        return {
            "form": form,
            "theme": theme,
            "office_matrix": tokens["matrix"],
            "roles": {
                "primary": _("Primária — Ações e Sidebar"),
                "accent": _("Destaque — CTA Principal"),
                "secondary": _("Secundária — Links e Foco"),
                "surface": _("Fundo da Página — Superfície"),
                "muted": _("Textos Secundários e Bordas — Muted"),
            },
            "preset_list": [
                {"key": key, "label": data["label"]}
                for key, data in PRESET_PALETTES.items()
            ],
            "asset_items": [
                {
                    "field_name": "logo_light",
                    "label": _("Logo (Tema Claro)"),
                    "file": theme.logo_light,
                    "form_field": form["logo_light"],
                },
                {
                    "field_name": "logo_dark",
                    "label": _("Logo (Tema Escuro)"),
                    "file": theme.logo_dark,
                    "form_field": form["logo_dark"],
                },
                {
                    "field_name": "favicon",
                    "label": _("Favicon"),
                    "file": theme.favicon,
                    "form_field": form["favicon"],
                },
            ],
        }

    def get(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        theme = BrandTheme.get_active()
        form = BrandThemeForm(instance=theme)
        return render(request, self.template_name, self._build_context(form, theme))

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        theme = BrandTheme.get_active()
        form = BrandThemeForm(request.POST, request.FILES, instance=theme)
        if form.is_valid():
            form.save()
            messages.success(request, _("Tema de marca atualizado com sucesso."))
            return redirect(self.success_url)
        messages.error(request, _("Verifique os campos destacados antes de salvar o tema."))
        return render(request, self.template_name, self._build_context(form, theme), status=400)


class BrandThemeResetView(StaffRequiredMixin, View):
    """Restaura a paleta e o modo padrão do tema ativo para os padrões VETTRYX."""

    http_method_names = ["post"]

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        theme = BrandTheme.get_active()
        theme.reset_to_defaults(save=True)
        if "application/json" in request.headers.get("Accept", ""):
            return JsonResponse(
                {
                    "ok": True,
                    "message": str(_("Tema restaurado para o padrão VETTRYX Tech.")),
                    "palette": theme.get_palette(),
                    "matrix": theme.get_office_matrix(),
                }
            )
        messages.success(request, _("Tema restaurado para o padrão VETTRYX Tech."))
        return redirect("vettryx_ui:theme_settings")


class BrandThemeAssetDeleteAPIView(StaffRequiredMixin, View):
    """Remove logo_light, logo_dark ou favicon via POST JSON protegido por staff e CSRF."""

    http_method_names = ["post", "delete"]

    def _extract_asset_field(self, request: HttpRequest, asset_field: str | None) -> str | None:
        if asset_field:
            return asset_field
        try:
            payload = json.loads(request.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return None
        if isinstance(payload, dict):
            return payload.get("field") or payload.get("asset")
        return None

    def _delete_asset(self, request: HttpRequest, asset_field: str | None = None) -> JsonResponse:
        field_name = self._extract_asset_field(request, asset_field)
        if not field_name or field_name not in BrandTheme.ALLOWED_ASSET_FIELDS:
            return JsonResponse(
                {"ok": False, "error": f"Asset inválido: '{field_name}'."},
                status=400,
            )
        theme = BrandTheme.get_active()
        removed = theme.clear_asset(field_name, save=True)
        return JsonResponse(
            {
                "ok": True,
                "field": field_name,
                "removed": removed,
                "message": str(
                    _("Asset removido com sucesso.")
                    if removed
                    else _("Nenhum arquivo estava associado a este campo.")
                ),
            }
        )

    def post(
        self, request: HttpRequest, asset_field: str | None = None, *args: Any, **kwargs: Any
    ) -> JsonResponse:
        return self._delete_asset(request, asset_field)

    def delete(
        self, request: HttpRequest, asset_field: str | None = None, *args: Any, **kwargs: Any
    ) -> JsonResponse:
        return self._delete_asset(request, asset_field)


def _pwa_response(request, content, mime):
    etag = '"' + hashlib.sha256(content).hexdigest() + '"'
    if ThemeCSSView._etag_matches(request.headers.get("If-None-Match", ""), etag):
        response = HttpResponseNotModified()
    else:
        response = HttpResponse(content, content_type=mime)
    response["ETag"] = etag
    if is_multitenant_resolver_configured():
        response["Cache-Control"] = "private, no-cache, must-revalidate"
        patch_vary_headers(response, ["Cookie", "Authorization"])
    else:
        age = max(0, int(getattr(settings, "VETTRYX_UI_THEME_CSS_MAX_AGE", 300)))
        response["Cache-Control"] = f"public, max-age={age}, must-revalidate"
    return response


@login_not_required
@require_safe
def pwa_manifest(request):
    if not pwa_settings()["enabled"]:
        raise Http404
    manifest = build_pwa_manifest(request, resolve_brand_theme(request))
    content = json.dumps(manifest, ensure_ascii=False).encode()
    response = _pwa_response(request, content, "application/manifest+json")
    patch_vary_headers(response, ["Accept-Language"])
    return response


@login_not_required
@require_safe
def pwa_icon(request, size, maskable=False):
    if size not in ICON_SIZES or not pwa_settings()["enabled"]:
        raise Http404
    data = render_pwa_icon_png(resolve_brand_theme(request), size, maskable)
    return _pwa_response(request, data, "image/png")


@login_not_required
@require_safe
def pwa_service_worker(request):
    config = pwa_settings()
    if not config["offline_enabled"] and not config["push_enabled"]:
        raise Http404
    worker = (STATIC_ROOT / "js/service-worker.js").read_text(encoding="utf8")
    assets = [
        static("vettryx_ui/" + name)
        for name in ("css/tokens.css", "css/auth.css", "css/components.css", "js/offline.js")
    ]
    options = json.dumps(
        {
            "offlineEnabled": config["offline_enabled"],
            "prefix": config["cache_prefix"],
            "scope": config["scope"],
            "offline": reverse("vettryx_ui:pwa_offline"),
            "assets": assets,
            "version": __version__,
        }
    )
    response = HttpResponse(
        worker.replace("/* PWA_CONFIG */ null", options, 1),
        content_type="application/javascript",
    )
    response["Service-Worker-Allowed"] = config["scope"]
    response["Cache-Control"] = "no-cache"
    return response


@login_not_required
@require_safe
def pwa_offline(request):
    if not pwa_settings()["offline_enabled"]:
        raise Http404
    # Sem RequestContext para não resolver tema, usuário ou mensagens.
    response = HttpResponse(render_to_string("vettryx_ui/offline.html"))
    response["X-Vettryx-Offline"] = "1"
    return response
