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
    MAX_PALETTE_COLORS,
    MIN_PALETTE_COLORS,
    build_theme_tokens,
    is_valid_hex,
    normalize_hex,
    render_theme_css,
    sanitize_palette,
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
        self.palette = sanitize_palette(self.palette)
        super().save(*args, **kwargs)
        if self.is_active:
            BrandTheme.objects.filter(is_active=True).exclude(pk=self.pk).update(is_active=False)

    def clean(self) -> None:
        super().clean()
        if self.palette is None or self.palette == [] or self.palette == {}:
            self.palette = default_palette_list()
            return

        if isinstance(self.palette, dict):
            raw_items = list(self.palette.values())
        elif isinstance(self.palette, list):
            raw_items = list(self.palette)
        else:
            raise ValidationError(
                {"palette": _("A paleta deve ser uma lista JSON de cores hexadecimais.")}
            )

        if not (MIN_PALETTE_COLORS <= len(raw_items) <= MAX_PALETTE_COLORS):
            raise ValidationError(
                {
                    "palette": (
                        f"A paleta deve conter entre {MIN_PALETTE_COLORS} e "
                        f"{MAX_PALETTE_COLORS} cores."
                    )
                }
            )

        errors: list[str] = []
        normalized: list[str] = []
        for idx, value in enumerate(raw_items, start=1):
            if not is_valid_hex(value):
                errors.append(f"Cor inválida na posição {idx}: '{value}'.")
            else:
                normalized.append(normalize_hex(value))

        if errors:
            raise ValidationError({"palette": errors})

        self.palette = normalized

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
        return build_theme_tokens(self.get_palette())

    def get_office_matrix(self) -> list[dict[str, Any]]:
        """Retorna a matriz tonal estilo Office da paleta atual."""
        return self.get_tokens()["matrix"]

    def to_css(self) -> str:
        """Gera a folha de estilo dinâmica para o endpoint /theme.css."""
        return render_theme_css(self.get_palette())

    def reset_to_defaults(self, save: bool = True) -> None:
        """Restaura cores e modo padrão para os valores oficiais da VETTRYX Tech."""
        self.palette = default_palette_list()
        self.default_mode = self.MODE_LIGHT
        if save:
            self.save(update_fields=["palette", "default_mode", "updated_at"])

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
