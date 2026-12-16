"""Formulário demonstrativo do catálogo visual vettryx_ui_showcase."""

from __future__ import annotations

from django import forms


class ShowcaseDemoForm(forms.Form):
    """Demonstra vettryx_field, máscaras automáticas e autocomplete de endereço."""

    full_name = forms.CharField(
        label="Nome / Razão Social",
        max_length=120,
        required=True,
        help_text="Exemplo de campo obrigatório com validação nativa.",
        widget=forms.TextInput(
            attrs={
                "class": "vtx-input",
                "placeholder": "VETTRYX Tech Ltda",
            }
        ),
    )
    document = forms.CharField(
        label="CPF ou CNPJ",
        max_length=18,
        required=True,
        help_text="Máscara automática declarativa via data-mask='cpf-cnpj'.",
        widget=forms.TextInput(
            attrs={
                "class": "vtx-input",
                "data-mask": "cpf-cnpj",
                "placeholder": "000.000.000-00 ou 00.000.000/0000-00",
            }
        ),
    )
    phone = forms.CharField(
        label="Telefone / WhatsApp",
        max_length=15,
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "vtx-input",
                "data-mask": "phone",
                "placeholder": "(11) 99999-9999",
            }
        ),
    )
    cep = forms.CharField(
        label="CEP",
        max_length=9,
        required=False,
        help_text="Busca automática ViaCEP / BrasilAPI ao perder foco (ignora 00000-000).",
        widget=forms.TextInput(
            attrs={
                "class": "vtx-input",
                "data-mask": "cep",
                "data-address-cep": "",
                "placeholder": "01001-000",
            }
        ),
    )
    street = forms.CharField(
        label="Logradouro",
        max_length=160,
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "vtx-input",
                "data-address-street": "",
                "placeholder": "Praça da Sé",
            }
        ),
    )
    neighborhood = forms.CharField(
        label="Bairro",
        max_length=100,
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "vtx-input",
                "data-address-neighborhood": "",
                "placeholder": "Sé",
            }
        ),
    )
    city = forms.CharField(
        label="Cidade",
        max_length=100,
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "vtx-input",
                "data-address-city": "",
                "placeholder": "São Paulo",
            }
        ),
    )
    state = forms.CharField(
        label="UF",
        max_length=2,
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "vtx-input",
                "data-mask": "uf",
                "data-address-state": "",
                "placeholder": "SP",
            }
        ),
    )
