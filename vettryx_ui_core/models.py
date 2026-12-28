"""Modelos White-Label do pacote vettryx_ui_core."""

from __future__ import annotations

import importlib
from collections.abc import Callable
from typing import Any

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import OperationalError, ProgrammingError, models
from django.http import HttpRequest
from django.utils.translation import gettext_lazy as _

from vettryx_ui_core.color_engine import (
    DEFAULT_VETTRYX_PALETTE,
    build_theme_tokens,
    palette_items,
    render_theme_css,
    sanitize_palette,
    validate_role_map,
)


def default_palette_list() -> list[str]:
    """Callable serializável para o default do JSONField de paleta (1 a 20 cores)."""
    return list(DEFAULT_VETTRYX_PALETTE)


# Alias mantido para compatibilidade com a migração inicial 0001_initial.py
default_palette_dict = default_palette_list


class BrandTheme(models.Model):
    """Configuração White-Label de identidade visual da aplicação."""

    MODE_LIGHT = "light"
    MODE_DARK = "dark"
    MODE_SYSTEM = "system"

    MODE_CHOICES = [
        (MODE_LIGHT, _("Claro")),
        (MODE_DARK, _("Escuro")),
        (MODE_SYSTEM, _("Sistema")),
    ]

    ALLOWED_ASSET_FIELDS: tuple[str, ...] = ("logo_light", "logo_dark", "favicon")

    name = models.CharField(
        _("Nome da Marca"),
        max_length=120,
        default="VETTRYX Tech",
    )
    tagline = models.CharField(
        _("Slogan / Subtítulo"),
        max_length=200,
        blank=True,
        default="",
    )
    is_active = models.BooleanField(
        _("Ativo"),
        default=True,
        db_index=True,
    )
    default_mode = models.CharField(
        _("Modo Padrão"),
        max_length=10,
        choices=MODE_CHOICES,
        default=MODE_LIGHT,
    )
    palette = models.JSONField(
        _("Paleta de Cores"),
        default=default_palette_list,
        blank=True,
    )
    role_map = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Mapeamento de Papéis",
        help_text="Define explicitamente qual cor (e variação tonal) da paleta "
        "aplica-se a cada papel da interface.",
    )
    primary_color = models.CharField(
        max_length=7, default=DEFAULT_VETTRYX_PALETTE[0], editable=False
    )
    accent_color = models.CharField(
        max_length=7, default=DEFAULT_VETTRYX_PALETTE[1], editable=False
    )
    secondary_color = models.CharField(
        max_length=7, default=DEFAULT_VETTRYX_PALETTE[2], editable=False
    )
    surface_color = models.CharField(
        max_length=7, default=DEFAULT_VETTRYX_PALETTE[3], editable=False
    )
    muted_color = models.CharField(max_length=7, default=DEFAULT_VETTRYX_PALETTE[4], editable=False)
    logo_light = models.ImageField(
        _("Logo (Tema Claro)"),
        upload_to="vettryx_ui/logos/",
        blank=True,
        null=True,
    )
    logo_dark = models.ImageField(
        _("Logo (Tema Escuro)"),
        upload_to="vettryx_ui/logos/",
        blank=True,
        null=True,
    )
    favicon = models.ImageField(
        _("Favicon"),
        upload_to="vettryx_ui/favicons/",
        blank=True,
        null=True,
    )
    created_at = models.DateTimeField(_("Criado em"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Atualizado em"), auto_now=True)

    class Meta:
        verbose_name = _("Tema de Marca")
        verbose_name_plural = _("Temas de Marca")
        ordering = ["-is_active", "-updated_at"]

    def __str__(self) -> str:
        status = "ativo" if self.is_active else "inativo"
        return f"{self.name} ({status})"

    def save(self, *args: Any, **kwargs: Any) -> None:
        fields = kwargs.get("update_fields")
        if fields is None or {"palette", "role_map"}.intersection(fields):
            self.palette = palette_items(self.palette or default_palette_list(), strict=True)
            semantic = self.get_tokens()["semantic"]
            for role, color in semantic.items():
                setattr(self, f"{role}_color", color)
            if fields is not None:
                kwargs["update_fields"] = set(fields) | {f"{role}_color" for role in semantic}
        super().save(*args, **kwargs)
        if self.is_active:
            BrandTheme.objects.filter(is_active=True).exclude(pk=self.pk).update(is_active=False)

    def clean(self) -> None:
        super().clean()
        try:
            self.palette = palette_items(self.palette or default_palette_list(), strict=True)
        except ValueError as exc:
            raise ValidationError({"palette": str(exc)}) from exc
        try:
            validate_role_map(self.role_map)
        except ValueError as exc:
            raise ValidationError({"role_map": str(exc)}) from exc

    @property
    def has_custom_logo(self) -> bool:
        """Retorna True se houver logo customizada (clara ou escura) configurada."""
        return bool(self.logo_light or self.logo_dark)

    @classmethod
    def get_active(cls) -> BrandTheme:
        """Retorna o tema ativo ou cria um padrão caso ainda não exista no banco."""
        try:
            active = cls.objects.filter(is_active=True).first()
            if active is not None:
                return active
            existing = cls.objects.first()
            if existing is not None:
                existing.is_active = True
                existing.save(update_fields=["is_active", "updated_at"])
                return existing
            return cls.objects.create(name="VETTRYX Tech", is_active=True)
        except (OperationalError, ProgrammingError):
            return cls(name="VETTRYX Tech", is_active=True, palette=default_palette_list())

    def get_palette(self) -> list[str]:
        """Retorna a lista sanitizada de 1 a 20 cores hexadecimais."""
        return sanitize_palette(self.palette)

    def get_tokens(self) -> dict[str, Any]:
        """Retorna todos os tokens, matriz Office e classes utilitárias da paleta atual."""
        return build_theme_tokens(self.palette, self.role_map)

    def get_office_matrix(self) -> list[dict[str, Any]]:
        """Retorna a matriz tonal estilo Office da paleta atual."""
        return self.get_tokens()["matrix"]

    def to_css(self) -> str:
        """Gera a folha de estilo dinâmica para o endpoint /theme.css."""
        return render_theme_css(self.palette, self.role_map)

    def reset_to_defaults(self, save: bool = True) -> None:
        """Restaura cores e modo padrão para os valores oficiais da VETTRYX Tech."""
        self.palette = default_palette_list()
        self.role_map = {}
        self.default_mode = self.MODE_LIGHT
        if save:
            self.save(update_fields=["palette", "role_map", "default_mode", "updated_at"])

    def clear_asset(self, field_name: str, save: bool = True) -> bool:
        """Remove fisicamente e limpa um asset de imagem (logo_light, logo_dark ou favicon)."""
        if field_name not in self.ALLOWED_ASSET_FIELDS:
            raise ValueError(f"Campo de asset não permitido: '{field_name}'.")
        field_file = getattr(self, field_name)
        if not field_file:
            return False
        field_file.delete(save=False)
        setattr(self, field_name, None)
        if save:
            self.save(update_fields=[field_name, "updated_at"])
        return True


def _load_theme_resolver() -> Callable[[HttpRequest], BrandTheme | None] | None:
    """Carrega o resolvedor multi-tenant configurado em settings.VETTRYX_UI_THEME_RESOLVER."""
    resolver_setting = getattr(settings, "VETTRYX_UI_THEME_RESOLVER", None)
    if not resolver_setting:
        return None
    if callable(resolver_setting):
        return resolver_setting
    if isinstance(resolver_setting, str):
        module_path, _, attr_name = resolver_setting.rpartition(".")
        if not module_path or not attr_name:
            raise ValueError(
                f"Caminho inválido em VETTRYX_UI_THEME_RESOLVER: '{resolver_setting}'."
            )
        module = importlib.import_module(module_path)
        resolver = getattr(module, attr_name)
        if not callable(resolver):
            raise TypeError(
                f"Objeto '{resolver_setting}' em VETTRYX_UI_THEME_RESOLVER não é callable."
            )
        return resolver
    raise TypeError(
        "VETTRYX_UI_THEME_RESOLVER deve ser um caminho pontilhado (str) ou um callable."
    )


def is_multitenant_resolver_configured() -> bool:
    """Retorna True quando VETTRYX_UI_THEME_RESOLVER estiver ativo nas configurações."""
    return bool(getattr(settings, "VETTRYX_UI_THEME_RESOLVER", None))


def resolve_brand_theme(request: HttpRequest | None = None) -> BrandTheme:
    """Resolve o BrandTheme ativo com suporte nativo a multi-tenant e fallback seguro."""
    if request is not None:
        resolver = _load_theme_resolver()
        if resolver is not None:
            resolved = resolver(request)
            if isinstance(resolved, BrandTheme):
                return resolved
    return BrandTheme.get_active()


class PushSubscription(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE
    )
    endpoint = models.TextField(unique=True, max_length=4096)
    p256dh = models.CharField(max_length=128)
    auth = models.CharField(max_length=64)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"PushSubscription #{self.pk}"
