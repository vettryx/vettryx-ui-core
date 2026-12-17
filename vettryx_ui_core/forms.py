"""Formulários de configuração White-Label do vettryx_ui_core."""

from __future__ import annotations

import json
from typing import Any

from django import forms
from django.utils.translation import gettext_lazy as _

from vettryx_ui_core.color_engine import (
    MAX_PALETTE_COLORS,
    MIN_PALETTE_COLORS,
    palette_items,
    validate_role_map,
)
from vettryx_ui_core.models import BrandTheme


class BrandThemeForm(forms.ModelForm):
    """Formulário de edição do tema de marca (paleta dinâmica de 1 a 20 cores, modo e assets)."""

    palette_json = forms.CharField(
        required=True,
        widget=forms.HiddenInput(attrs={"data-palette-json-input": ""}),
    )

    role_map_json = forms.CharField(
        required=False, widget=forms.HiddenInput(attrs={"data-role-map": ""})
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
        self.fields["palette_json"].initial = json.dumps(palette_items(self.instance.palette))
        self.fields["role_map_json"].initial = json.dumps(self.instance.role_map)

    def clean_role_map_json(self):
        raw = self.cleaned_data["role_map_json"]
        try:
            return validate_role_map(json.loads(raw) if raw else self.instance.role_map)
        except ValueError as exc:
            raise forms.ValidationError(_("Mapeamento de papéis inválido.")) from exc

    def clean_palette_json(self):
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

        try:
            return palette_items(parsed, strict=True)
        except ValueError as exc:
            raise forms.ValidationError(str(exc)) from exc

    def save(self, commit: bool = True) -> BrandTheme:
        instance: BrandTheme = super().save(commit=False)
        instance.palette = self.cleaned_data["palette_json"]
        instance.role_map = self.cleaned_data["role_map_json"]
        if commit:
            instance.save()
        return instance
