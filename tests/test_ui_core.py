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
from django.test import Client, TestCase
from django.urls import reverse
from PIL import Image

from vettryx_ui_core import color_engine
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

    def test_custom_logo_does_not_duplicate_brand_name_in_sidebar_or_auth(self) -> None:
        theme = BrandTheme.get_active()
        theme.name = "Marca Exclusiva"
        theme.logo_light = _make_test_png("brand_logo.png")
        theme.save()

        base_html = render_to_string(
            "vettryx_ui/base.html",
            {"brand_theme": theme, "brand_default_mode": "light", "ui_navigation": []},
        )
        self.assertIn(theme.logo_light.url, base_html)
        self.assertNotIn("vtx-brand-name", base_html)

        auth_html = render_to_string(
            "vettryx_ui/auth_base.html",
            {"brand_theme": theme, "brand_default_mode": "light"},
        )
        self.assertIn(theme.logo_light.url, auth_html)
        self.assertNotIn("vtx-auth-title", auth_html)


class AntiInlineTemplateAuditTests(TestCase):
    """Auditoria estática obrigatória: zero <style>, <script> inline ou atributos inline."""

    TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "vettryx_ui_core" / "templates"

    STYLE_TAG_RE = re.compile(r"<\s*style\b", re.IGNORECASE)
    INLINE_STYLE_ATTR_RE = re.compile(r"\bstyle\s*=", re.IGNORECASE)
    INLINE_EVENT_ATTR_RE = re.compile(r"\bon[a-z]+\s*=", re.IGNORECASE)
    SCRIPT_TAG_RE = re.compile(
        r"<\s*script\b([^>]*)>(.*?)</\s*script\s*>",
        re.IGNORECASE | re.DOTALL,
    )

    def test_all_templates_have_zero_inline_code(self) -> None:
        html_files = sorted(self.TEMPLATES_DIR.rglob("*.html"))
        self.assertGreater(len(html_files), 0, "Nenhum template HTML encontrado para auditoria.")

        for html_file in html_files:
            content = html_file.read_text(encoding="utf-8")
            rel = html_file.relative_to(self.TEMPLATES_DIR)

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
