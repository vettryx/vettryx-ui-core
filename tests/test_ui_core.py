"""Suíte de testes do vettryx_ui_core: color_engine, BrandTheme, views e auditoria anti-inline."""

from __future__ import annotations

import io
import json
import re
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.template.loader import render_to_string
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils.safestring import SafeString
from PIL import Image

from vettryx_ui_core import color_engine
from vettryx_ui_core.markdown import render_release_inline, render_release_notes
from vettryx_ui_core.models import BrandTheme

User = get_user_model()


def _make_test_png(filename: str = "logo.png") -> SimpleUploadedFile:
    buffer = io.BytesIO()
    Image.new("RGB", (16, 16), color=(2, 48, 71)).save(buffer, format="PNG")
    return SimpleUploadedFile(filename, buffer.getvalue(), content_type="image/png")


class ColorEngineTests(TestCase):
    """Testes unitários do motor matemático de cores estilo Office."""

    def test_default_palette_and_normalize_hex(self) -> None:
        self.assertEqual(
            color_engine.DEFAULT_VETTRYX_PALETTE,
            ["#023047", "#39E74F", "#00C2FF", "#F0F8FF", "#64748B"],
        )
        self.assertEqual(color_engine.normalize_hex("#abc"), "#AABBCC")
        self.assertEqual(color_engine.normalize_hex("023047"), "#023047")
        self.assertTrue(color_engine.is_valid_hex("#39E74F"))
        self.assertFalse(color_engine.is_valid_hex("not-a-color"))
        with self.assertRaises(ValueError):
            color_engine.normalize_hex("#ZZZZZZ")

    def test_generate_office_variations_normal_white_and_black(self) -> None:
        normal = color_engine.generate_office_variations("#023047")
        self.assertEqual(len(normal), 5)
        self.assertEqual([v["level"] for v in normal], [1, 2, 3, 4, 5])

        # Branco puro deve gerar 5 tons progressivamente mais escuros (nunca #FFFFFF)
        white_vars = color_engine.generate_office_variations("#FFFFFF")
        self.assertEqual(len(white_vars), 5)
        self.assertTrue(all(v["hex"] != "#FFFFFF" for v in white_vars))
        self.assertEqual(len({v["hex"] for v in white_vars}), 5)

        # Preto puro deve gerar 5 tons progressivamente mais claros (nunca #000000)
        black_vars = color_engine.generate_office_variations("#000000")
        self.assertEqual(len(black_vars), 5)
        self.assertTrue(all(v["hex"] != "#000000" for v in black_vars))
        self.assertEqual(len({v["hex"] for v in black_vars}), 5)

    def test_build_theme_tokens_from_1_to_20_colors_with_fallbacks(self) -> None:
        # 1 cor deve aplicar fallbacks semânticos para accent, secondary, surface e muted
        single = color_engine.build_theme_tokens(["#1E3A8A"])
        self.assertEqual(single["semantic"]["primary"], "#1E3A8A")
        self.assertEqual(single["semantic"]["accent"], "#39E74F")
        self.assertEqual(single["semantic"]["surface"], "#F0F8FF")
        self.assertEqual(single["semantic"]["muted"], "#64748B")
        self.assertEqual(len(single["matrix"]), 1)

        # 25 cores enviadas devem ser limitadas a 20
        many = color_engine.build_theme_tokens([f"#{i:02X}4080" for i in range(1, 26)])
        self.assertEqual(len(many["colors"]), 20)
        self.assertIn("--brand-color-20", many["light_vars"])
        self.assertIn("--brand-color-20-5", many["light_vars"])
        self.assertNotIn("--brand-color-21", many["light_vars"])

    def test_render_theme_css_tokens_and_utility_classes(self) -> None:
        css = color_engine.render_theme_css(["#112233", "#39E74F"])
        self.assertIn(":root {", css)
        self.assertIn('[data-theme="dark"] {', css)
        self.assertIn("--brand-primary: #112233;", css)
        self.assertIn("--brand-accent: #39E74F;", css)
        self.assertIn("--brand-secondary:", css)
        self.assertIn("--brand-surface:", css)
        self.assertIn("--brand-muted:", css)
        self.assertIn("--brand-color-1: #112233;", css)
        self.assertIn("--brand-color-1-5:", css)
        self.assertIn(".bg-brand-c1 {", css)
        self.assertIn(".bg-brand-c1-v5 {", css)
        self.assertIn(".bg-brand-c2-v1 {", css)


class BrandThemeModelTests(TestCase):
    """Testes do modelo White-Label BrandTheme."""

    def test_get_active_creates_default_theme(self) -> None:
        theme = BrandTheme.get_active()
        self.assertTrue(theme.is_active)
        self.assertEqual(theme.get_palette(), color_engine.DEFAULT_VETTRYX_PALETTE)

    def test_only_one_active_theme_at_a_time(self) -> None:
        first = BrandTheme.objects.create(name="Tema 1", is_active=True)
        second = BrandTheme.objects.create(name="Tema 2", is_active=True)
        first.refresh_from_db()
        self.assertFalse(first.is_active)
        self.assertTrue(second.is_active)

    def test_clean_rejects_invalid_palette_hex(self) -> None:
        theme = BrandTheme(name="Inválido", palette=["azul"])
        with self.assertRaises(ValidationError):
            theme.clean()

    def test_reset_and_clear_asset(self) -> None:
        theme = BrandTheme.objects.create(
            name="Cliente X",
            default_mode=BrandTheme.MODE_DARK,
            palette=["#123456"],
            logo_light=_make_test_png("cliente.png"),
        )
        theme.reset_to_defaults()
        theme.refresh_from_db()
        self.assertEqual(theme.default_mode, BrandTheme.MODE_LIGHT)
        self.assertEqual(theme.get_palette(), color_engine.DEFAULT_VETTRYX_PALETTE)

        removed = theme.clear_asset("logo_light")
        self.assertTrue(removed)
        theme.refresh_from_db()
        self.assertFalse(bool(theme.logo_light))

        with self.assertRaises(ValueError):
            theme.clear_asset("campo_invalido")


class ViewsAndTemplatesTests(TestCase):
    """Testes das views /theme.css, API de paleta, editor, remoção JSON com CSRF e templates."""

    def setUp(self) -> None:
        self.staff_user = User.objects.create_user(
            username="admin_vtx",
            email="admin@vettryx.com.br",
            password="strong-password-123",
            is_staff=True,
        )
        self.regular_user = User.objects.create_user(
            username="user_vtx",
            email="user@vettryx.com.br",
            password="strong-password-123",
            is_staff=False,
        )

    def test_theme_css_endpoint(self) -> None:
        theme = BrandTheme.get_active()
        theme.palette = ["#0A2540", "#00D4FF"]
        theme.save()

        response = self.client.get(reverse("vettryx_ui:theme_css"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/css", response["Content-Type"])
        body = response.content.decode("utf-8")
        self.assertIn("--brand-primary: #0A2540;", body)
        self.assertIn("--brand-accent: #00D4FF;", body)
        self.assertIn(".bg-brand-c1-v3", body)
        self.assertIn('[data-theme="dark"]', body)

    def test_palette_api_get_and_post(self) -> None:
        url = reverse("vettryx_ui:theme_palette_api")
        get_resp = self.client.get(url)
        self.assertEqual(get_resp.status_code, 200)
        payload = get_resp.json()
        self.assertIn("palette", payload)
        self.assertIn("matrix", payload)
        self.assertIn("presets", payload)

        unauth_post = self.client.post(
            url,
            data=json.dumps({"palette": ["#114477"]}),
            content_type="application/json",
        )
        self.assertEqual(unauth_post.status_code, 403)

        self.client.force_login(self.staff_user)
        staff_post = self.client.post(
            url,
            data=json.dumps({"palette": ["#114477", "#22CC88"]}),
            content_type="application/json",
        )
        self.assertEqual(staff_post.status_code, 200)
        data = staff_post.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["palette"], ["#114477", "#22CC88"])

    def test_theme_settings_permissions_and_update(self) -> None:
        url = reverse("vettryx_ui:theme_settings")

        self.assertEqual(self.client.get(url).status_code, 302)

        self.client.force_login(self.regular_user)
        self.assertEqual(self.client.get(url).status_code, 403)

        self.client.force_login(self.staff_user)
        get_resp = self.client.get(url)
        self.assertEqual(get_resp.status_code, 200)
        self.assertContains(get_resp, "Personalização White-Label")
        self.assertContains(get_resp, "bg-brand-c1-v1")

        post_data = {
            "name": "Acme Corp",
            "tagline": "Plataforma Corporativa",
            "default_mode": BrandTheme.MODE_DARK,
            "palette_json": json.dumps(["#1E3A8A", "#10B981", "#38BDF8"]),
        }
        post_resp = self.client.post(url, data=post_data)
        self.assertRedirects(post_resp, url)

        theme = BrandTheme.get_active()
        self.assertEqual(theme.name, "Acme Corp")
        self.assertEqual(theme.default_mode, BrandTheme.MODE_DARK)
        self.assertEqual(theme.get_palette(), ["#1E3A8A", "#10B981", "#38BDF8"])

    def test_asset_delete_post_json_requires_csrf_and_staff(self) -> None:
        theme = BrandTheme.get_active()
        theme.logo_light = _make_test_png("delete_me.png")
        theme.save()

        delete_url = reverse("vettryx_ui:theme_asset_delete_json")

        # Sem token CSRF deve retornar 403
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.staff_user)
        no_csrf_resp = csrf_client.post(
            delete_url,
            data=json.dumps({"field": "logo_light"}),
            content_type="application/json",
        )
        self.assertEqual(no_csrf_resp.status_code, 403)

        # Usuário comum autenticado recebe 403
        self.client.force_login(self.regular_user)
        regular_resp = self.client.post(
            delete_url,
            data=json.dumps({"field": "logo_light"}),
            content_type="application/json",
        )
        self.assertEqual(regular_resp.status_code, 403)

        # Staff remove via POST JSON
        self.client.force_login(self.staff_user)
        ok_resp = self.client.post(
            delete_url,
            data=json.dumps({"field": "logo_light"}),
            content_type="application/json",
        )
        self.assertEqual(ok_resp.status_code, 200)
        self.assertTrue(ok_resp.json()["ok"])
        self.assertTrue(ok_resp.json()["removed"])

        theme.refresh_from_db()
        self.assertFalse(bool(theme.logo_light))

        # Campo inválido retorna 400
        bad_resp = self.client.post(
            delete_url,
            data=json.dumps({"field": "invalid_field"}),
            content_type="application/json",
        )
        self.assertEqual(bad_resp.status_code, 400)

    def test_theme_reset(self) -> None:
        theme = BrandTheme.get_active()
        theme.palette = ["#990000"]
        theme.save()

        self.client.force_login(self.staff_user)
        reset_resp = self.client.post(
            reverse("vettryx_ui:theme_reset"),
            HTTP_ACCEPT="application/json",
        )
        self.assertEqual(reset_resp.status_code, 200)
        self.assertEqual(reset_resp.json()["palette"], color_engine.DEFAULT_VETTRYX_PALETTE)

    def test_sidebar_dark_logo_with_and_without_light_variant(self) -> None:
        theme = BrandTheme.get_active()
        for mode in ("light", "dark"):
            for light, dark in (("light.png", "dark.png"), ("", "dark.png"), ("light.png", "")):
                with self.subTest(mode=mode, light=light, dark=dark):
                    theme.logo_light, theme.logo_dark = light, dark
                    context = {
                        "brand_theme": theme,
                        "brand_default_mode": mode,
                        "ui_navigation": [],
                    }
                    html = render_to_string("vettryx_ui/base.html", context)
                    self.assertEqual(html.count("vx-logo-"), 1)
                    self.assertIn("vx-logo-dark" if dark else "vx-logo-light", html)
                    self.assertEqual(html.count((theme.logo_dark or theme.logo_light).url), 1)
                    if dark and light:
                        self.assertNotIn(theme.logo_light.url, html)

    def test_custom_logo_does_not_duplicate_brand_name_in_sidebar_or_auth(self) -> None:
        theme = BrandTheme.get_active()
        theme.name = "Marca Exclusiva"
        theme.logo_light = _make_test_png("brand_logo.png")
        theme.save()

        base_html = render_to_string(
            "vettryx_ui/base.html",
            {"brand_theme": theme, "brand_default_mode": "light", "ui_navigation": []},
        )
        self.assertEqual(base_html.count(theme.logo_light.url), 1)
        self.assertNotIn("vtx-brand-name", base_html)

        auth_html = render_to_string(
            "vettryx_ui/auth_base.html",
            {"brand_theme": theme, "brand_default_mode": "light"},
        )
        self.assertIn(theme.logo_light.url, auth_html)
        self.assertNotIn("vtx-auth-title", auth_html)


class AntiInlineTemplateAuditTests(TestCase):
    """Auditoria estática obrigatória: zero <style>, <script> inline ou atributos inline."""

    REPO_ROOT = Path(__file__).resolve().parent.parent
    TEMPLATE_DIRS = tuple(REPO_ROOT.glob("*/templates"))

    STYLE_TAG_RE = re.compile(r"<\s*style\b", re.IGNORECASE)
    INLINE_STYLE_ATTR_RE = re.compile(r"\bstyle\s*=", re.IGNORECASE)
    INLINE_EVENT_ATTR_RE = re.compile(r"\bon[a-z]+\s*=", re.IGNORECASE)
    SCRIPT_TAG_RE = re.compile(
        r"<\s*script\b([^>]*)>(.*?)</\s*script\s*>",
        re.IGNORECASE | re.DOTALL,
    )

    def test_sticky_bar_and_searchable_select(self) -> None:
        core = self.REPO_ROOT / "vettryx_ui_core"
        static = core / "static/vettryx_ui"
        css = (static / "css/components.css").read_text(encoding="utf8")
        for selector in (".vx-sticky-bar", ".vx-sticky-bar--bottom", ".vx-searchable-select"):
            self.assertIn(selector + " {", css)
        js = (static / "js/searchable-select.js").read_text(encoding="utf8")
        for marker in ("data-searchable-select", ".vx-select--search", "initSearchableSelects"):
            self.assertIn(marker, js)
        includes = (core / "templates/vettryx_ui/js_includes.html").read_text(encoding="utf8")
        self.assertEqual(includes.count("vettryx_ui/js/searchable-select.js"), 1)
        self.assertRegex(includes, r'<script src="[^"]*searchable-select\.js[^"]*" defer></script>')

    def test_date_picker_and_quick_add(self) -> None:
        core = self.REPO_ROOT / "vettryx_ui_core"
        static = core / "static/vettryx_ui"
        css = (static / "css/components.css").read_text(encoding="utf8")
        for selector in (".vx-select-with-action", ".vx-calendar", ".vx-calendar-trigger"):
            self.assertIn(selector, css)
        js = (static / "js/date-picker.js").read_text(encoding="utf8")
        for marker in ("data-date-picker", 'data-mask="date"', "VettryxUI.initDatePickers"):
            self.assertIn(marker, js)
        includes = (core / "templates/vettryx_ui/js_includes.html").read_text(encoding="utf8")
        self.assertEqual(includes.count("vettryx_ui/js/date-picker.js"), 1)
        self.assertLess(includes.index("input-masks.js"), includes.index("date-picker.js"))
        self.assertRegex(includes, r'<script src="[^"]*date-picker\.js[^"]*" defer></script>')

    def test_all_templates_have_zero_inline_code(self) -> None:
        html_files = sorted(
            html_file
            for tpl_dir in self.TEMPLATE_DIRS
            for html_file in tpl_dir.rglob("*.html")
        )
        self.assertEqual(set(html_files), set(self.REPO_ROOT.glob("vettryx_*/**/*.html")))
        self.assertGreater(len(html_files), 0, "Nenhum template HTML encontrado para auditoria.")

        for html_file in html_files:
            content = html_file.read_text(encoding="utf-8")
            rel = html_file.relative_to(self.REPO_ROOT)

            self.assertIsNone(
                self.STYLE_TAG_RE.search(content),
                f"Tag <style> proibida encontrada em {rel}",
            )
            self.assertIsNone(
                self.INLINE_STYLE_ATTR_RE.search(content),
                f"Atributo inline style= proibido encontrado em {rel}",
            )
            self.assertIsNone(
                self.INLINE_EVENT_ATTR_RE.search(content),
                f"Atributo de evento inline (on*=) proibido encontrado em {rel}",
            )

            self.assertEqual(
                len(re.findall(r"<\s*script\b", content, re.IGNORECASE)),
                len(self.SCRIPT_TAG_RE.findall(content)),
                f"Tag script incompleta em {rel}",
            )
            for match in self.SCRIPT_TAG_RE.finditer(content):
                attrs, body = match.group(1), match.group(2)
                self.assertIn(
                    "src=",
                    attrs.lower(),
                    f"Tag <script> sem src= proibida encontrada em {rel}",
                )
                self.assertEqual(
                    body.strip(),
                    "",
                    f"Código JS inline dentro de <script> proibido em {rel}",
                )


def _sample_dotted_tenant_resolver(request):
    """Resolvedor multi-tenant de teste referenciado via caminho pontilhado."""
    tenant_name = request.headers.get("X-Tenant-Name") or request.GET.get("tenant")
    if not tenant_name:
        return None
    return BrandTheme.objects.filter(name=tenant_name).first()


class MultiTenantAndCacheTests(TestCase):
    """Testes de VETTRYX_UI_THEME_RESOLVER e cache ETag/Cache-Control em /theme.css."""

    def setUp(self) -> None:
        self.default_theme = BrandTheme.objects.create(
            name="Padrao VETTRYX",
            is_active=True,
            palette=["#023047", "#39E74F"],
        )
        self.tenant_theme = BrandTheme.objects.create(
            name="Tenant Alpha",
            is_active=False,
            palette=["#7F1D1D", "#F59E0B"],
        )

    def test_multitenant_resolver_via_dotted_path_and_fallback(self) -> None:
        dotted = "tests.test_ui_core._sample_dotted_tenant_resolver"
        with self.settings(VETTRYX_UI_THEME_RESOLVER=dotted):
            # Com header X-Tenant-Name resolve o tema do tenant em /theme.css e /api/v1/theme/
            css_resp = self.client.get(
                reverse("vettryx_ui:theme_css"),
                HTTP_X_TENANT_NAME="Tenant Alpha",
            )
            self.assertEqual(css_resp.status_code, 200)
            self.assertIn("--brand-primary: #7F1D1D;", css_resp.content.decode("utf-8"))
            self.assertIn("private", css_resp["Cache-Control"])

            api_resp = self.client.get(
                reverse("vettryx_ui:theme_api"),
                HTTP_X_TENANT_NAME="Tenant Alpha",
            )
            self.assertEqual(api_resp.status_code, 200)
            self.assertEqual(api_resp.json()["name"], "Tenant Alpha")

            # Quando o resolver retorna None, cai no fallback (tema ativo padrão)
            fallback_resp = self.client.get(reverse("vettryx_ui:theme_api"))
            self.assertEqual(fallback_resp.status_code, 200)
            self.assertEqual(fallback_resp.json()["name"], "Padrao VETTRYX")

    def test_multitenant_resolver_via_callable_in_context_processor(self) -> None:
        from django.test import RequestFactory

        from vettryx_ui_core.context_processors import brand_theme as brand_theme_cp

        def callable_resolver(request):
            return self.tenant_theme if request.GET.get("t") == "alpha" else None

        factory = RequestFactory()
        with self.settings(VETTRYX_UI_THEME_RESOLVER=callable_resolver):
            ctx_tenant = brand_theme_cp(factory.get("/?t=alpha"))
            self.assertEqual(ctx_tenant["brand_theme"].pk, self.tenant_theme.pk)

            ctx_fallback = brand_theme_cp(factory.get("/"))
            self.assertEqual(ctx_fallback["brand_theme"].pk, self.default_theme.pk)

    def test_theme_css_etag_cache_control_and_304(self) -> None:
        url = reverse("vettryx_ui:theme_css")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("ETag", resp)
        self.assertEqual(resp["Cache-Control"], "public, max-age=300, must-revalidate")

        etag = resp["ETag"]
        not_mod = self.client.get(url, HTTP_IF_NONE_MATCH=etag)
        self.assertEqual(not_mod.status_code, 304)
        self.assertEqual(not_mod["ETag"], etag)
        self.assertEqual(not_mod["Cache-Control"], "public, max-age=300, must-revalidate")

        with self.settings(VETTRYX_UI_THEME_CSS_MAX_AGE=0):
            zero_resp = self.client.get(url)
            self.assertEqual(zero_resp["Cache-Control"], "public, max-age=0, must-revalidate")


class TemplateTagsAndDataTableTests(TestCase):
    """Testes das template tags vettryx_badge, vettryx_kpi, vettryx_field e DataTable."""

    def test_badge_kpi_and_field_template_tags(self) -> None:
        from django import forms
        from django.template import Context, Template

        class SampleForm(forms.Form):
            email = forms.EmailField(label="E-mail", required=True, help_text="Ajuda padrão")

        form = SampleForm(data={"email": "invalido"})
        form.is_valid()

        tpl = Template(
            "{% load vettryx_ui %}"
            "{% vettryx_badge 'Ativo' variant='success' %}"
            "{% vettryx_badge 'Atenção' variant='warn' %}"
            "{% vettryx_kpi 'Faturamento' 'R$ 120k' subtitle='Mês atual' "
            "trend='+12%' trend_variant='ok' %}"
            "{% vettryx_field form.email help_text='Informe um e-mail corporativo' %}"
        )
        html = tpl.render(Context({"form": form}))

        self.assertIn("vx-badge vx-badge--ok", html)
        self.assertIn("vx-badge vx-badge--warn", html)
        self.assertIn("vx-kpi-value", html)
        self.assertIn("R$ 120k", html)
        self.assertIn("+12%", html)
        self.assertIn("vx-field-error", html)
        self.assertIn("Informe um e-mail corporativo", html)
        self.assertIn("vx-field-required", html)
        self.assertNotIn("style=", html)

    def test_datatable_template_tag_rendering(self) -> None:
        from django.template import Context, Template

        columns = [
            {"key": "name", "label": "Nome", "sortable": True},
            {"key": "status", "label": "Status", "sortable": True, "filterable": True},
        ]
        rows = [
            {"name": "Alpha", "status": "Ativo"},
            {"name": "Beta", "status": "Inativo"},
        ]

        tpl = Template(
            "{% load vettryx_ui %}"
            "{% vettryx_datatable 'clientes-tbl' columns rows csv_filename='clientes.csv' %}"
        )
        html = tpl.render(Context({"columns": columns, "rows": rows}))

        self.assertIn('id="clientes-tbl"', html)
        self.assertIn("data-datatable", html)
        self.assertIn("data-datatable-search", html)
        self.assertIn("data-datatable-filter", html)
        self.assertIn('data-datatable-export="csv"', html)
        self.assertIn('data-datatable-csv-filename="clientes.csv"', html)
        self.assertIn("Alpha", html)
        self.assertNotIn("style=", html)

    def test_datatable_mixin_csv_export_and_safe_ordering(self) -> None:
        from django.test import RequestFactory
        from django.views.generic import ListView

        from vettryx_ui_core.datatables import VettryxDataTableMixin

        BrandTheme.objects.create(name="Beta Theme", is_active=False)
        BrandTheme.objects.create(name="Alpha Theme", is_active=True)

        class ThemeListView(VettryxDataTableMixin, ListView):
            model = BrandTheme
            csv_filename = "temas.csv"
            csv_columns = [("name", "Nome"), ("default_mode", "Modo")]
            allowed_ordering = ("name", "created_at")

        factory = RequestFactory()

        # Exportação CSV com ordenação segura (whitelist)
        req_csv = factory.get("/temas/?export=csv&order_by=name")
        resp = ThemeListView.as_view()(req_csv)
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/csv", resp["Content-Type"])
        self.assertTrue(resp.content.startswith(b"\xef\xbb\xbf"))
        decoded = resp.content.decode("utf-8-sig")
        lines = [line for line in decoded.splitlines() if line]
        self.assertEqual(lines[0], "Nome;Modo")
        self.assertTrue(lines[1].startswith("Alpha Theme;"))
        self.assertTrue(lines[2].startswith("Beta Theme;"))

        # Ordenação fora da whitelist deve ser ignorada com segurança
        view = ThemeListView()
        self.assertIsNone(view.get_safe_ordering(factory.get("/?order_by=palette")))
        self.assertEqual(view.get_safe_ordering(factory.get("/?order_by=-name")), "-name")


class AccessibilityI18nAndShowcaseTests(TestCase):
    """Testes de auditoria WCAG 2.2 AA, internacionalização (pt-BR/en/es) e showcase."""

    def test_wcag_contrast_and_official_presets_pass_aa(self) -> None:
        self.assertEqual(color_engine.contrast_ratio("#000000", "#FFFFFF"), 21.0)
        self.assertGreaterEqual(color_engine.contrast_ratio("#023047", "#FFFFFF"), 12.0)

        default_audit = color_engine.audit_palette_wcag(color_engine.DEFAULT_VETTRYX_PALETTE)
        self.assertTrue(default_audit["passed"], default_audit["warnings"])
        self.assertEqual(default_audit["warnings"], [])

        for preset_key, preset_data in color_engine.PRESET_PALETTES.items():
            audit = color_engine.audit_palette_wcag(preset_data["palette"])
            self.assertTrue(
                audit["passed"],
                f"Preset '{preset_key}' falhou WCAG 2.2 AA: {audit['warnings']}",
            )

        # Paleta propositalmente sem contraste deve falhar com avisos claros
        bad_palette = ["#E2E8F0", "#CBD5E1", "#F1F5F9", "#FFFFFF", "#CBD5E1"]
        bad_audit = color_engine.audit_palette_wcag(bad_palette)
        self.assertFalse(bad_audit["passed"])
        self.assertGreater(len(bad_audit["warnings"]), 0)

    def test_i18n_translations_active_in_pt_br_en_and_es(self) -> None:
        from django.utils import translation
        from django.utils.translation import gettext

        with translation.override("pt-br"):
            self.assertEqual(str(BrandTheme._meta.verbose_name), "Tema de Marca")
            self.assertEqual(gettext("Exportar CSV"), "Exportar CSV")
            modal_pt = render_to_string("vettryx_ui/includes/confirm_modal.html")
            self.assertIn("Confirmar ação", modal_pt)

        with translation.override("en"):
            self.assertEqual(str(BrandTheme._meta.verbose_name), "Brand Theme")
            self.assertEqual(gettext("Exportar CSV"), "Export CSV")
            modal_en = render_to_string("vettryx_ui/includes/confirm_modal.html")
            self.assertIn("Confirm action", modal_en)
            self.assertIn("Cancel", modal_en)

        with translation.override("es"):
            self.assertEqual(str(BrandTheme._meta.verbose_name), "Tema de Marca")
            self.assertEqual(gettext("Limpar filtros"), "Limpiar filtros")
            modal_es = render_to_string("vettryx_ui/includes/confirm_modal.html")
            self.assertIn("Confirmar acción", modal_es)
            self.assertIn("Cancelar", modal_es)

    def test_showcase_index_renders_components_and_validates_form(self) -> None:
        url = reverse("vettryx_ui_showcase:index")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        body = resp.content.decode("utf-8")

        self.assertIn("Catálogo Visual", body)
        self.assertIn("WCAG 2.2 AA", body)
        self.assertIn("vx-skip-link", body)
        self.assertIn("vx-kpi-value", body)
        self.assertIn("vx-badge", body)
        self.assertIn("data-datatable", body)
        self.assertIn('data-mask="cpf-cnpj"', body)
        self.assertIn("data-address-cep", body)
        self.assertIn("data-modal-open", body)

        # POST com campos obrigatórios vazios renderiza erros acessíveis via vettryx_field
        post_resp = self.client.post(url, data={"full_name": "", "document": ""})
        self.assertEqual(post_resp.status_code, 200)
        self.assertIn("vx-field-error", post_resp.content.decode("utf-8"))


class V1ContractFreezeTests(TestCase):
    """Testes de congelamento dos contratos públicos da série v1.x (API_CONTRACT.md)."""

    REPO_ROOT = Path(__file__).resolve().parent.parent

    def test_public_python_exports_and_version_1_0_0(self) -> None:
        import vettryx_ui_core
        from vettryx_ui_core import (
            BrandTheme as PublicBrandTheme,
        )
        from vettryx_ui_core import (
            VettryxDataTableMixin,
            __version__,
            audit_palette_wcag,
            resolve_brand_theme,
        )

        self.assertEqual(__version__, "1.10.12")
        self.assertEqual(vettryx_ui_core.__version__, "1.10.12")
        self.assertIs(PublicBrandTheme, BrandTheme)
        self.assertTrue(callable(resolve_brand_theme))
        self.assertTrue(callable(audit_palette_wcag))
        self.assertTrue(isinstance(VettryxDataTableMixin, type))

    def test_frozen_css_tokens_and_utility_classes_in_theme_css(self) -> None:
        resp = self.client.get(reverse("vettryx_ui:theme_css"))
        self.assertEqual(resp.status_code, 200)
        css = resp.content.decode("utf-8")

        for token in (
            "--brand-primary",
            "--brand-accent",
            "--brand-secondary",
            "--brand-surface",
            "--brand-muted",
            "--brand-color-1",
            "--brand-color-1-100",
            "--brand-color-1-200",
            "--brand-color-1-300",
            "--brand-color-1-500",
            "--brand-color-1-700",
            ".bg-brand-c1",
            ".bg-brand-c1-v1",
            ".bg-brand-c1-v5",
        ):
            self.assertIn(token, css, f"Token/classe congelada ausente em /theme.css: {token}")

    def test_frozen_data_attributes_present_in_js_and_templates(self) -> None:
        js_dir = self.REPO_ROOT / "vettryx_ui_core" / "static" / "vettryx_ui" / "js"
        tpl_dirs = (
            self.REPO_ROOT / "vettryx_ui_core" / "templates",
            self.REPO_ROOT / "vettryx_ui_showcase" / "templates",
        )

        js_corpus = "\n".join(p.read_text(encoding="utf-8") for p in sorted(js_dir.glob("*.js")))
        showcase_html = self.client.get(reverse("vettryx_ui_showcase:index")).content.decode(
            "utf-8"
        )
        tpl_corpus = (
            showcase_html
            + "\n"
            + "\n".join(
                p.read_text(encoding="utf-8")
                for d in tpl_dirs
                for p in sorted(d.rglob("*.html"))
            )
        )

        for attr in (
            "data-mask",
            "data-address-cep",
            "data-address-street",
            "data-datatable",
            "data-confirm",
            "data-modal-open",
            "data-remove-brand-asset",
        ):
            self.assertIn(attr, js_corpus, f"Atributo contratual {attr} ausente nos arquivos JS.")
            self.assertIn(
                attr,
                tpl_corpus,
                f"Atributo contratual {attr} ausente nos templates/HTML renderizados.",
            )

    def test_pick_contrasting_fg_and_fg_tokens_in_theme_css(self) -> None:
        self.assertEqual(color_engine.pick_contrasting_fg("#39E74F"), "#023047")
        self.assertEqual(color_engine.pick_contrasting_fg("#00C2FF"), "#023047")
        self.assertEqual(color_engine.pick_contrasting_fg("#F59E0B"), "#023047")
        self.assertEqual(color_engine.pick_contrasting_fg("#023047"), "#F8FAFC")

        resp = self.client.get(reverse("vettryx_ui:theme_css"))
        self.assertEqual(resp.status_code, 200)
        css = resp.content.decode("utf-8")
        for token in (
            "--brand-primary-fg:",
            "--brand-accent-fg: #023047;",
            "--brand-secondary-fg:",
            "--brand-surface-fg:",
            "--brand-muted-fg:",
            "--brand-color-1-fg:",
            "--brand-color-1-100-fg:",
            "--brand-color-1-700-fg:",
            "color: var(--brand-color-1-fg);",
            "color: var(--brand-color-1-1-fg);",
        ):
            self.assertIn(token, css)

    def test_theme_css_cache_busting_and_load_order(self) -> None:
        html = self.client.get(reverse("vettryx_ui_showcase:index")).content.decode("utf-8")
        self.assertRegex(html, r"/theme\.css\?v=\d+")
        self.assertLess(html.index("components.css"), html.index("/theme.css?v="))

    def test_vettryx_ui_base_template_context_and_override(self) -> None:
        from django.test import RequestFactory

        from vettryx_ui_core.context_processors import brand_theme as brand_theme_cp

        factory = RequestFactory()
        default_ctx = brand_theme_cp(factory.get("/"))
        self.assertEqual(default_ctx["vettryx_ui_base_template"], "vettryx_ui/base.html")

        with self.settings(VETTRYX_UI_BASE_TEMPLATE="vettryx_ui/auth_base.html"):
            custom_ctx = brand_theme_cp(factory.get("/"))
            self.assertEqual(custom_ctx["vettryx_ui_base_template"], "vettryx_ui/auth_base.html")


class ReleaseMarkdownTests(SimpleTestCase):
    def test_blocks_and_links(self):
        html = render_release_notes(
            "### Novidades\n#### API\n- **Busca**\n* `GET`\n> Atenção\n"
            "Veja [docs](https://example.org) e http://example.org/a?x=1&y=2."
        )
        for fragment in (
            '<h3 class="ui-md-h3">Novidades</h3>',
            '<h4 class="ui-md-h4">API</h4>',
            '<ul class="ui-md-list"><li><strong>Busca</strong></li>'
            '<li><code class="ui-md-code">GET</code></li></ul>',
            '<blockquote class="ui-md-quote">Atenção</blockquote>',
            '<p class="ui-md-p">Veja ',
            'href="https://example.org"',
            'href="http://example.org/a?x=1&amp;y=2"',
        ):
            self.assertIn(fragment, html)
        self.assertEqual(html.count('target="_blank" rel="noopener noreferrer"'), 2)

    def test_untrusted_input(self):
        raw = SafeString(
            '<script>x</script><img onerror="x"> [a](JaVaScript:alert(1)) '
            '[b](data:text/html,x) [c](vbscript:x) [d](https://example.org/" style="x)'
        )
        for render in (render_release_notes, render_release_inline):
            html = render(raw)
            self.assertIn("&lt;script&gt;", html)
            self.assertIn("&lt;img onerror=", html)
            self.assertNotRegex(html, r"<(?:script|img|a\b)|style=|javascript:|data:|vbscript:")

    def test_template_filters(self):
        from django.template import Context, Template

        template = Template(
            "{% load vettryx_ui %}{{ text|render_release_notes }}{{ text|render_release_inline }}"
        )
        self.assertEqual(
            template.render(Context({"text": "**API**"})),
            '<div class="ui-md-content"><p class="ui-md-p"><strong>API</strong></p></div>'
            "<strong>API</strong>",
        )

    def test_empty(self):
        for render in (render_release_notes, render_release_inline):
            for value in (None, ""):
                result = render(value)
                self.assertIsInstance(result, SafeString)
                self.assertEqual(result, "")


class PaletteRoleTests(TestCase):
    colors = ["#03989E", "#0F2026", "#FFEB3B", "#F44336", "#4CAF50"]

    def test_legacy_neutrals(self):
        for palette in (self.colors, [{"hex": c, "role": "surface"} for c in self.colors]):
            tokens = color_engine.build_theme_tokens(palette)
            self.assertEqual(tokens["semantic"]["primary"], self.colors[0])
            for mode, surface, muted in (
                ("light_vars", "#F0F8FF", "#64748B"),
                ("dark_vars", "#0A1014", "#94A3B8"),
            ):
                self.assertEqual(tokens[mode]["--brand-surface"], surface)
                self.assertEqual(tokens[mode]["--brand-muted"], muted)

    def test_mapping_roundtrip_and_removal(self):
        items = color_engine.palette_items(self.colors)
        items[2]["name"] = "Sol"
        roles = {
            "primary": {"color_id": items[2]["id"], "level": "base"},
            "accent": {"color_id": items[0]["id"], "level": "700"},
        }
        theme = BrandTheme.objects.create(
            name="Marca", palette=items, role_map=roles, is_active=True
        )
        theme.refresh_from_db()
        shade = color_engine.generate_office_variations(self.colors[0])[-1]["hex"]
        self.assertEqual(theme.primary_color, "#FFEB3B")
        self.assertEqual(theme.accent_color, shade)
        css = self.client.get(reverse("vettryx_ui:theme_css")).content.decode()
        self.assertIn("--brand-primary: #FFEB3B;", css)
        self.assertIn(f"--brand-accent: {shade};", css)
        data = self.client.get(reverse("vettryx_ui:theme_api")).json()
        self.assertEqual(data["role_map"], roles)
        self.assertEqual(data["matrix"][2]["label"], "Sol")
        self.assertEqual(data["semantic"]["accent"], shade)
        self.assertFalse(data["wcag_audit"]["passed"])
        self.assertIn("Primária sobre superfície", " ".join(data["wcag_audit"]["warnings"]))
        theme.palette.pop(2)
        theme.save(update_fields=["palette"])
        theme.refresh_from_db()
        self.assertEqual(theme.primary_color, "#023047")
        self.assertEqual(theme.accent_color, shade)
        theme.reset_to_defaults()
        theme.refresh_from_db()
        self.assertEqual(theme.role_map, {})
        self.assertEqual(theme.get_palette(), color_engine.DEFAULT_VETTRYX_PALETTE)

    def test_editor_post_and_invalid_mapping(self):
        from vettryx_ui_core.forms import BrandThemeForm

        items = color_engine.palette_items(self.colors)
        data = {"name": "Marca", "default_mode": "light", "palette_json": json.dumps(items)}
        ref = {"color_id": items[3]["id"], "level": "base"}
        data["role_map_json"] = json.dumps({"surface": ref, "muted": ref})
        form = BrandThemeForm(data)
        self.assertTrue(form.is_valid(), form.errors)
        theme = form.save()
        self.assertEqual(theme.surface_color, self.colors[3])
        self.assertEqual(theme.muted_color, self.colors[3])
        for invalid in ([], {"unknown": "default"}, {"primary": {**ref, "level": "400"}}):
            data["role_map_json"] = json.dumps(invalid)
            self.assertIn("role_map_json", BrandThemeForm(data).errors)

    def test_preset_roles(self):
        for preset in color_engine.PRESET_PALETTES.values():
            mapping = preset["role_map"]
            audit = color_engine.audit_palette_wcag(preset["palette"], mapping)
            self.assertTrue(audit["passed"], audit["warnings"])
            self.assertEqual(mapping["surface"], "default")
            self.assertEqual(mapping["muted"], "default")
            tokens = color_engine.build_theme_tokens(preset["palette"], mapping)
            self.assertEqual(tokens["semantic"]["primary"], preset["palette"][0])

    def test_preview_api(self):
        user = User.objects.create_user(username="editor", is_staff=True)
        self.client.force_login(user)
        items = color_engine.palette_items(self.colors)
        roles = {"secondary": {"color_id": items[2]["id"]}}
        preview = self.client.post(
            reverse("vettryx_ui:theme_palette_api"),
            data={"palette": items, "role_map": roles},
            content_type="application/json",
        ).json()
        self.assertEqual(preview["light_vars"]["--brand-secondary"], "#FFEB3B")
        self.assertIn("Link sobre superfície", " ".join(preview["wcag_audit"]["warnings"]))
        page = self.client.get(reverse("vettryx_ui:theme_settings"))
        self.assertContains(page, "data-ui-role=", count=5)
        self.assertContains(page, "role_map_json")

    def test_neutral_styles(self):
        static = Path(color_engine.__file__).parent / "static/vettryx_ui"
        css = (static / "css/components.css").read_text(encoding="utf8")
        block = css.split(".ui-md-code,", 1)[1].split("}", 1)[0]
        self.assertIn("var(--neutral-panel)", block)
        self.assertNotIn("--brand-surface", block)
        self.assertRegex(
            css,
            r'\[data-asset-card="favicon"\] .vtx-asset-preview \{\s*'
            r"width: 64px;\s*height: 64px;",
        )
        self.assertRegex(
            css,
            r'\[data-asset-card="logo_dark"\] .vtx-asset-preview \{\s*'
            r"background-color: #0A1014;",
        )


class MobileLayoutTests(SimpleTestCase):
    css = Path(color_engine.__file__).parent / "static/vettryx_ui/css"

    def test_sticky_bar_below_topbar(self):
        css = (self.css / "components.css").read_text(encoding="utf8")
        layout = (self.css / "layout.css").read_text(encoding="utf8")
        bar = css.split(".vx-sticky-bar {", 1)[1].split("}", 1)[0]
        topbar = layout.split(".vtx-topbar {", 1)[1].split("}", 1)[0]
        self.assertIn("top: var(--vx-topbar-height, 64px);", bar)
        self.assertIn("background: var(--bg-card);", bar)
        self.assertLess(
            int(re.search(r"z-index:\s*(\d+)", bar)[1]),
            int(re.search(r"z-index:\s*(\d+)", topbar)[1]),
        )
        bottom = css.split(".vx-sticky-bar--bottom {", 1)[1].split("}", 1)[0]
        self.assertIn("top: auto;", bottom)
        self.assertIn("bottom: 0;", bottom)

    def test_topbar_avatar(self):
        css = (self.css / "components.css").read_text(encoding="utf8")
        shared = css.split(".vx-topbar-avatar,\n.vx-avatar-initials {", 1)[1].split("}", 1)[0]
        for prop in ("width: 28px", "height: 28px", "border-radius: 999px", "flex-shrink: 0"):
            self.assertIn(prop, shared)
        self.assertIn("object-fit: cover", css.split(".vx-topbar-avatar {", 1)[1].split("}", 1)[0])
        self.assertIn(
            "place-items: center", css.rsplit(".vx-avatar-initials {", 1)[1].split("}", 1)[0]
        )

    def test_dark_button_contrast(self):
        css = (self.css / "components.css").read_text(encoding="utf8")
        tokens = (self.css / "tokens.css").read_text(encoding="utf8")
        dark = tokens.split('[data-theme="dark"] {', 1)[1].split("}", 1)[0]
        primary = css.split('[data-theme="dark"] .vx-btn--primary,', 1)[1].split("}", 1)[0]
        self.assertIn("var(--cor-brand-primary) 30%, var(--vtx-deep-blue)", primary)
        self.assertIn("color: #F8FAFC", primary)
        # Limite de luminância do fundo mesmo com uma marca totalmente branca.
        base = re.search(r"--vtx-deep-blue: #([0-9A-Fa-f]+)", tokens)[1]
        rgb = bytes(round(c * 0.70 + 255 * 0.30) for c in bytes.fromhex(base))
        self.assertGreaterEqual(color_engine.contrast_ratio("#" + rgb.hex(), "#F8FAFC"), 4.5)
        self.assertNotIn('[data-theme="dark"] .vx-btn--secondary {', css)
        hover = css.split(".vx-btn--secondary:hover {", 1)[1].split("}", 1)[0]
        self.assertIn("background-color: var(--bg-subtle)", hover)
        bg = re.search(r"--bg-subtle: (#[\da-fA-F]+)", dark)[1]
        fg = re.search(r"--text-primary: var\([^,]+, (#[\da-fA-F]+)", dark)[1]
        self.assertGreaterEqual(color_engine.contrast_ratio(bg, fg), 4.5)

    def test_sticky_summary_uses_full_width(self):
        css = (self.css / "components.css").read_text(encoding="utf8")
        wrapper = ".vx-sticky-bar > :has(> .vx-summary-strip, > .vtx-actions-row)"
        header = ".vx-sticky-bar .vtx-actions-row"
        strip = ".vx-sticky-bar .vx-summary-strip"
        for selector in (wrapper, header, strip):
            rule = css.split(selector + " {", 1)[1].split("}", 1)[0]
            self.assertIn("width: 100%;", rule)
            if selector == strip:
                self.assertIn("flex: 1 1 100%;", rule)
            else:
                self.assertIn("display: flex;", rule)
                self.assertIn("align-items: center;", rule)
            if selector == header:
                self.assertIn("justify-content: space-between;", rule)

    def test_responsive_metadata_and_summary(self):
        css = (self.css / "components.css").read_text(encoding="utf8")
        self.assertRegex(css, r"dl, dt, dd\s*\{\s*margin: 0;")
        self.assertIn(".vx-meta-item dt", css)
        self.assertIn(".vx-meta-item dd", css)
        self.assertRegex(css, r"\.vx-summary-strip \{[^}]+repeat\(4, minmax\(0, 1fr\)\)")
        self.assertIn(".vx-summary-strip > :last-child", css)
        mobile = css.split("@media (width < 768px) {", 1)[1]
        self.assertRegex(mobile, r"\.vx-meta-grid \{\s*grid-template-columns: minmax\(0, 1fr\)")
        self.assertRegex(mobile, r"\.vx-summary-strip,[^{]+\{[^}]+repeat\(2, minmax\(0, 1fr\)\)")
        self.assertIn("th:nth-child(n+3) { grid-row: 3;", mobile)
        self.assertIn("td:nth-child(n+3) { grid-row: 4;", mobile)

    def test_viewport_and_drawer_controls(self):
        for name in ("base", "auth_base"):
            page = render_to_string(f"vettryx_ui/{name}.html")
            self.assertIn("width=device-width, initial-scale=1, viewport-fit=cover", page)
            if name == "base":
                self.assertIn('id="vtx-sidebar"', page)
                self.assertRegex(
                    page,
                    r'<button[^>]*data-sidebar-toggle[^>]*aria-controls="vtx-sidebar"'
                    r'[^>]*aria-expanded="false"',
                )

    def test_shell_and_auth_styles(self):
        layout = (self.css / "layout.css").read_text(encoding="utf8")
        auth = (self.css / "auth.css").read_text(encoding="utf8")
        tokens = (self.css / "tokens.css").read_text(encoding="utf8")
        for sheet in (layout, auth):
            self.assertIn("100dvh", sheet)
            self.assertIn("env(safe-area-inset-", sheet)
            self.assertIn("@media (max-width: 480px)", sheet)
        self.assertIn("prefers-reduced-motion: reduce", tokens)
        self.assertRegex(layout, r"\.vtx-topbar-right\s*\{[^}]*flex-wrap: wrap")
        self.assertRegex(layout, r"\.vtx-page-title\s*\{[^}]*text-overflow: ellipsis")
        desktop = r"@media \(min-width: 961px\)\s*\{(?:[^{}]|\{[^{}]*\})*\}"
        self.assertIn(".is-sidebar-collapsed .vtx-nav-label", layout)
        self.assertNotIn(".is-sidebar-collapsed", re.sub(desktop, "", layout))

    def test_action_and_status_colors(self):
        css = (self.css / "components.css").read_text(encoding="utf8")

        def rule(selector):
            matches = re.findall(rf"^{re.escape(selector)}\s*\{{([^}}]*)\}}", css, re.M)
            self.assertEqual(len(matches), 1, selector)
            return dict(re.findall(r"([\w-]+):\s*([^;]+);", matches[0]))

        def luminance(value):
            self.assertRegex(value, r"^#[0-9a-fA-F]{6}$")
            channels = [channel / 255 for channel in bytes.fromhex(value[1:])]
            linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
            weights = (0.2126, 0.7152, 0.0722)
            return sum(c * weight for c, weight in zip(linear, weights, strict=True))

        self.assertEqual(rule(".vx-btn--primary")["background-color"], "var(--cor-brand-primary)")
        secondary = rule(".vx-btn--secondary")
        self.assertEqual(secondary["background-color"], "transparent")
        self.assertEqual(secondary["border"], "1px solid var(--borda-suave)")
        self.assertEqual(secondary["color"], "var(--text-primary)")
        self.assertEqual(rule(".vx-btn--ghost")["color"], "var(--cor-brand-primary)")

        backgrounds = {
            "btn--danger": ("#B91C1C", "#FCA5A5"),
            "btn--danger:hover": ("#991B1B", "#FECACA"),
            "badge--ok": ("#DCFCE7", "#14532D"),
            "badge--warn": ("#FEF3C7", "#78350F"),
            "badge--danger": ("#FEE2E2", "#7F1D1D"),
            "badge--neutral": ("#F3F4F6", "#374151"),
        }
        for variant, colors in backgrounds.items():
            for prefix, expected in zip(("", '[data-theme="dark"] '), colors, strict=True):
                with self.subTest(variant=variant, theme=prefix):
                    props = rule(f"{prefix}.vx-{variant}")
                    self.assertEqual(props["background-color"], expected)
                    low, high = sorted((luminance(expected), luminance(props["color"])))
                    self.assertGreaterEqual((high + 0.05) / (low + 0.05), 4.5)

    def test_component_styles(self):
        css = (self.css / "components.css").read_text(encoding="utf8")
        self.assertRegex(css, r"\.vtx-modal-dialog\s*\{[^}]*max-height: 90dvh")
        self.assertRegex(css, r"\.vtx-modal-body\s*\{[^}]*overflow-y: auto")
        self.assertRegex(css, r"\.vtx-pagination-list\s*\{[^}]*flex-wrap: wrap")
        self.assertIn("minmax(min(100%, 240px), 1fr)", css)
        self.assertIn("env(safe-area-inset-", css)
        mobile = css.split("@media (max-width: 768px), (pointer: coarse)")[1].split("@media")[0]
        self.assertRegex(mobile, r"input:not\([^{]+\{[^}]*font-size: 16px")
        self.assertRegex(mobile, r"\.vtx-btn,[^{]+\{[^}]*min-height: 44px")

    def test_datatable_page_sizes(self):
        from django.test import RequestFactory
        from django.views.generic import ListView

        from vettryx_ui_core.datatables import VettryxDataTableMixin

        class Listing(VettryxDataTableMixin, ListView):
            paginate_by = 20

        view = Listing()
        for size in ("10", "20", "50", "100", "0", "999", "abc"):
            view.request = RequestFactory().get("/", {"records_per_page": size})
            expected = int(size) if size in {"10", "20", "50", "100"} else 20
            self.assertEqual(view.get_paginate_by([]), expected)
        view.paginate_by = None
        view.request = RequestFactory().get("/", {"records_per_page": "50"})
        self.assertIsNone(view.get_paginate_by([]))

    def test_compact_pagination(self):
        from django.core.paginator import Paginator

        page = render_to_string(
            "vettryx_ui/includes/pagination.html",
            {"page_obj": Paginator(range(30), 10).page(2), "query_string": "q=abc"},
        )
        self.assertIn('class="vtx-pagination-current"', page)
        self.assertIn("Página 2 de 3", page)
        for icon in ("first_page", "chevron_left", "chevron_right", "last_page"):
            self.assertIn(f">{icon}</span>", page)
        self.assertIn('name="records_per_page"', page)
        self.assertIn('<option value="10" selected>', page)
        self.assertIn("?page=1&amp;q=abc", page)
        self.assertIn("?page=3&amp;q=abc", page)


class PwaTests(TestCase):
    def setUp(self):
        self.theme = BrandTheme.objects.create(
            name="Marca Teste",
            tagline="Portal",
            is_active=True,
            palette=[{"id": "blue", "hex": "#123456"}, {"id": "paper", "hex": "#FAFAFA"}],
            role_map={"primary": {"color_id": "blue"}, "surface": {"color_id": "paper"}},
        )

    def shells(self, cookie=None):
        from django.test import RequestFactory

        request = RequestFactory().get("/")
        if cookie is not None:
            request.COOKIES["vx_theme"] = cookie
        for name in ("base", "auth_base"):
            yield render_to_string(f"vettryx_ui/{name}.html", request=request)

    def test_disabled(self):
        for page in self.shells():
            for marker in (
                "manifest.webmanifest",
                "theme-color",
                "apple-touch-icon",
                "mobile-web-app",
                "pwa-register.js",
            ):
                self.assertNotIn(marker, page)
        for url in ("/manifest.webmanifest", "/sw.js", "/offline/", "/pwa/icons/192.png"):
            self.assertEqual(self.client.get(url).status_code, 404)

    @override_settings(VETTRYX_UI_PWA_ENABLED=True)
    def test_manifest_and_install_only(self):
        for page in self.shells():
            self.assertIn('rel="manifest"', page)
            self.assertIn('name="theme-color" content="#123456"', page)
            self.assertIn('rel="apple-touch-icon"', page)
            self.assertNotIn("pwa-register.js", page)
        response = self.client.get("/manifest.webmanifest")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/manifest+json")
        data = json.loads(response.content)
        self.assertEqual(data["name"], self.theme.name)
        self.assertEqual(data["short_name"], self.theme.name)
        self.assertEqual(data["description"], "Portal")
        self.assertEqual(data["theme_color"], "#123456")
        self.assertEqual(data["background_color"], "#FAFAFA")
        self.assertEqual(data["display"], "standalone")
        self.assertEqual(
            [i["src"] for i in data["icons"]],
            ["/pwa/icons/192.png", "/pwa/icons/512.png", "/pwa/icons/maskable-512.png"],
        )
        self.assertEqual(
            [(i["sizes"], i["type"], i["purpose"]) for i in data["icons"]],
            [
                ("192x192", "image/png", "any"),
                ("512x512", "image/png", "any"),
                ("512x512", "image/png", "maskable"),
            ],
        )
        cached = self.client.get("/manifest.webmanifest", HTTP_IF_NONE_MATCH=response["ETag"])
        self.assertEqual(cached.status_code, 304)
        self.assertEqual(self.client.get("/sw.js").status_code, 404)

    @override_settings(VETTRYX_UI_PWA_ENABLED=True)
    def test_fallback_icons(self):
        for name in ("180", "192", "512", "maskable-512"):
            response = self.client.get(f"/pwa/icons/{name}.png")
            size = int(name.split("-")[-1])
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response["Content-Type"], "image/png")
            with Image.open(io.BytesIO(response.content)) as image:
                self.assertEqual(image.format, "PNG")
                self.assertEqual(image.size, (size, size))
                image.verify()
        self.assertEqual(self.client.get("/pwa/icons/2048.png").status_code, 404)

    def test_initial_theme(self):
        for cookie in (None, "invalid", "light", "dark"):
            expected = "dark" if cookie == "dark" else "light"
            for page in self.shells(cookie):
                self.assertIn(f'data-theme="{expected}"', page.split("<head>")[0])
                self.assertIn("vtx-sun", page)
                self.assertIn("vtx-moon", page)

    def test_white_logo_contrast(self):
        from unittest.mock import patch

        from vettryx_ui_core.pwa import render_pwa_icon_png

        self.theme.logo_light = "white.png"
        for size, maskable in ((192, False), (512, False), (512, True)):
            stream = io.BytesIO()
            Image.new("RGBA", (32, 32), "white").save(stream, "PNG")
            with patch.object(self.theme.logo_light.storage, "open", return_value=stream):
                png = render_pwa_icon_png(self.theme, size, maskable)
            with Image.open(io.BytesIO(png)) as icon:
                self.assertEqual(icon.getpixel((0, 0)), (10, 16, 20))
                self.assertEqual(icon.getpixel((size // 2, size // 2)), (255, 255, 255))

    def test_invalid_media_and_logo_fallback(self):
        from unittest.mock import patch

        from vettryx_ui_core.pwa import render_pwa_icon_png

        fallback = render_pwa_icon_png(self.theme, 192)
        self.theme.favicon = "missing.png"
        self.theme.logo_light = "broken.png"
        with patch.object(
            self.theme.favicon.storage,
            "open",
            side_effect=[FileNotFoundError(), io.BytesIO(b"broken")],
        ):
            self.assertEqual(render_pwa_icon_png(self.theme, 192), fallback)
        with patch.object(
            self.theme.favicon.storage,
            "open",
            side_effect=[io.BytesIO(b"broken"), _make_test_png()],
        ):
            png = render_pwa_icon_png(self.theme, 512, maskable=True)
            with Image.open(io.BytesIO(png)) as icon:
                self.assertEqual(icon.getpixel((256, 256)), (2, 48, 71))
                self.assertNotEqual(icon.getpixel((0, 0)), (2, 48, 71))

    @override_settings(
        VETTRYX_UI_PWA_ENABLED=True,
        VETTRYX_UI_PWA_OFFLINE_ENABLED=True,
        VETTRYX_UI_PWA_SCOPE="/portal/",
        VETTRYX_UI_PWA_START_URL="/portal/",
        VETTRYX_UI_PWA_APP_ID="/portal/",
        VETTRYX_UI_PWA_SHORT_NAME="App",
        VETTRYX_UI_PWA_CACHE_PREFIX="Portal Teste",
    )
    def test_public_offline_and_worker(self):
        for page in self.shells():
            self.assertIn("pwa-register.js", page)
            self.assertIn('data-sw-scope="/portal/"', page)
        response = self.client.get("/sw.js")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/javascript")
        self.assertEqual(response["Service-Worker-Allowed"], "/portal/")
        self.assertEqual(response["Cache-Control"], "no-cache")
        self.assertContains(response, "portal-teste-")
        self.assertNotContains(response, "/* PWA_CONFIG */")
        self.assertEqual(self.client.post("/sw.js").status_code, 405)
        manifest = json.loads(self.client.get("/manifest.webmanifest").content)
        self.assertEqual(manifest["short_name"], "App")
        self.assertEqual(manifest["scope"], "/portal/")
        page = self.client.get("/offline/")
        self.assertContains(page, "Tentar novamente")
        self.assertNotContains(page, "theme.css")
        self.assertNotContains(page, self.theme.name)
        self.assertNotContains(page, "data-vtx-shell")

    @override_settings(VETTRYX_UI_PWA_ENABLED=True)
    def test_tenant_revalidation(self):
        other = BrandTheme(name="Outra marca", palette=["#DDEEFF"])

        def resolve(request):
            return other if request.headers.get("X-Tenant") else self.theme

        with self.settings(VETTRYX_UI_THEME_RESOLVER=resolve):
            first = self.client.get("/manifest.webmanifest")
            second = self.client.get(
                "/manifest.webmanifest", HTTP_X_TENANT="other", HTTP_IF_NONE_MATCH=first["ETag"]
            )
            self.assertEqual(second.status_code, 200)
            self.assertEqual(json.loads(second.content)["name"], other.name)
            self.assertIn("private", second["Cache-Control"])
            self.assertIn("no-cache", second["Cache-Control"])
            self.assertNotEqual(first["ETag"], second["ETag"])


class BiBoardTests(SimpleTestCase):
    def render_board(self, widgets):
        from django.template import Context, Template

        template = Template(
            '{% load vettryx_ui %}{% vettryx_bi_board "sales" "/metrics/" "/details/" '
            '"/save/" "/reset/" widgets "Vendas" %}'
        )
        return template.render(Context({"widgets": widgets}))

    def test_board_and_customizer(self):
        page = self.render_board(
            [
                {
                    "id": "total",
                    "title": "Vendas <br>",
                    "type": "horizontalBar",
                    "days": 90,
                    "width": "full",
                },
                {"id": "extra", "enabled": False},
            ]
        )
        for marker in (
            'data-bi-board="sales"',
            'data-metrics-url="/metrics/"',
            'data-preferences-url="/save/"',
            'data-reset-url="/reset/"',
            'data-drilldown-url="/details/"',
            "Vendas &lt;br&gt;",
            "vx-bi-grid",
            "vx-bi-full",
            "Últimos 90 dias",
            "Ver dados",
            "Personalizar Painel",
            "data-bi-customizer",
            'data-bi-item="extra"',
            "Salvar preferências",
            "Restaurar padrão",
            "Subir",
            "Descer",
            'value="horizontalBar" selected',
            'value="90" selected',
            'value="full" selected',
        ):
            self.assertIn(marker, page)
        self.assertEqual(page.count("<canvas"), 1)
        self.assertNotIn('data-bi-metric="extra"', page)
        for option in ("bar", "line", "doughnut", "pie", "7", "30", "365", "half"):
            self.assertIn(f'value="{option}"', page)

    def test_drilldown(self):
        page = self.render_board([{"id": "total"}])
        for marker in (
            "data-bi-drilldown",
            "vx-datatable",
            "Exportar CSV",
            "<tbody>",
            "data-bi-view",
        ):
            self.assertIn(marker, page)
        self.assertIn('data-days="30"', page)
        self.assertIn('data-chart="bar"', page)
        self.assertIn("vx-bi-half", page)
        self.assertIn("bi-dashboard.js", render_to_string("vettryx_ui/js_includes.html"))

    def test_no_active_widgets(self):
        page = self.render_board([{"id": "total", "enabled": False}])
        self.assertNotIn("<canvas", page)
        self.assertIn("Personalize o painel", page)
        self.assertIn('data-bi-item="total"', page)


class ChangelogTests(SimpleTestCase):
    template = "vettryx_ui/components/changelog.html"
    release = {
        "version": "1.2.3",
        "title": "Atualização",
        "notes": [{"category": "Correção", "text": "Texto <script>"}],
    }

    def test_history_and_modal_share_notes(self):
        history = render_to_string(self.template, {
            "releases": [{**self.release, "released_at": "2026-12-29"}, {"version": "1.0.0"}],
            "current_version": self.release["version"],
            "show_trigger": True,
        })
        modal = render_to_string(self.template, {
            "mode": "modal", "release": self.release, "unread": True,
            "ack_url": "/ack/", "history_url": "/changelog/", "csrf_token": "token",
        })
        self.assertEqual(history.count("vx-changelog-current"), 1)
        self.assertEqual(history.count("vx-changelog-group"), history.count("<article") + 1)
        self.assertRegex(
            history,
            r'<div class="vx-changelog-group">\s*<h1>Novidades</h1>\s*<span class="vx-badge',
        )
        self.assertRegex(history, r'</span>\s*</div>\s*<button[^>]+data-modal-open=')
        self.assertRegex(history, r'>Atual</span>\s*</div>\s*<time>2026-12-29</time>')
        self.assertEqual(history.count("<time>"), 1)
        self.assertNotIn("vx-changelog-group", modal)
        self.assertIn('data-modal-open="vx-release-notes-modal"', history)
        for html in (history, modal):
            self.assertIn("vx-badge--warn", html)
            self.assertIn("Texto", html)
            self.assertNotIn("<script>", html)
        self.assertIn("data-release-unread", modal)
        self.assertIn('method="post" action="/ack/"', modal)
        self.assertIn('name="csrfmiddlewaretoken"', modal)
        self.assertIn('form="vx-release-ack"', modal)
        self.assertIn('name="version" value="1.2.3"', modal)
        self.assertIn('href="/changelog/"', modal)

    def test_modal_requires_release_and_urls(self):
        html = render_to_string(self.template, {"mode": "modal", "release": self.release})
        self.assertFalse(html.strip())
