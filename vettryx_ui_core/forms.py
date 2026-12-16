"""Formulários de configuração White-Label do vettryx_ui_core."""

from __future__ import annotations

import json
from typing import Any

from django import forms
from django.utils.translation import gettext_lazy as _

from vettryx_ui_core.color_engine import (
    DEFAULT_VETTRYX_PALETTE,
    MAX_PALETTE_COLORS,
    MIN_PALETTE_COLORS,
    is_valid_hex,
    normalize_hex,
)
from vettryx_ui_core.models import BrandTheme


class BrandThemeForm(forms.ModelForm):
    """Formulário de edição do tema de marca (paleta dinâmica de 1 a 20 cores, modo e assets)."""

    palette_json = forms.CharField(
        required=True,
        widget=forms.HiddenInput(attrs={"data-palette-json-input": ""}),
    )

    class Meta:
        model = BrandTheme
        fields = [
            "name",
            "tagline",
            "default_mode",
            "logo_light",
            "logo_dark",
            "favicon",
        ]
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "vtx-input",
                    "placeholder": "Ex.: VETTRYX Tech",
                }
            ),
            "tagline": forms.TextInput(
                attrs={
                    "class": "vtx-input",
                    "placeholder": _("Subtítulo opcional exibido no cabeçalho ou login"),
                }
            ),
            "default_mode": forms.Select(
                attrs={
                    "class": "vtx-select",
                }
            ),
            "logo_light": forms.FileInput(
                attrs={
                    "class": "vtx-file-input",
                    "accept": "image/*",
                }
            ),
            "logo_dark": forms.FileInput(
                attrs={
                    "class": "vtx-file-input",
                    "accept": "image/*",
                }
            ),
            "favicon": forms.FileInput(
                attrs={
                    "class": "vtx-file-input",
                    "accept": "image/*,.ico",
                }
            ),
        }

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        current_palette = (
            self.instance.get_palette()
            if self.instance and self.instance.pk
            else list(DEFAULT_VETTRYX_PALETTE)
        )
        self.fields["palette_json"].initial = json.dumps(current_palette)

    def clean_palette_json(self) -> list[str]:
        raw = self.cleaned_data.get("palette_json", "")
        try:
            parsed = json.loads(raw)
        except ValueError as exc:
            raise forms.ValidationError(
                _("Formato JSON inválido para a paleta de cores.")
            ) from exc

        if not isinstance(parsed, list):
            raise forms.ValidationError(
                _("A paleta deve ser uma lista de cores hexadecimais.")
            )

        if not (MIN_PALETTE_COLORS <= len(parsed) <= MAX_PALETTE_COLORS):
            raise forms.ValidationError(
                f"Informe entre {MIN_PALETTE_COLORS} e {MAX_PALETTE_COLORS} cores."
            )

        normalized: list[str] = []
        for idx, color in enumerate(parsed, start=1):
            if not is_valid_hex(color):
                raise forms.ValidationError(
                    f"Cor hexadecimal inválida na posição {idx}: '{color}'."
                )
            normalized.append(normalize_hex(color))
        return normalized

    def save(self, commit: bool = True) -> BrandTheme:
        instance: BrandTheme = super().save(commit=False)
        instance.palette = self.cleaned_data["palette_json"]
        if commit:
            instance.save()
        return instance
