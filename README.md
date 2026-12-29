# vettryx-ui-core

**Pacote oficial de UI, Design System e White-Label da VETTRYX Tech para aplicações Django (`v1.0.0`).**

Compatível com **Python `>=3.13,<4.0`** e **Django `>=5.2,<7.0`**, projetado sob a regra arquitetural inegociável de **zero `<style>`, `<script>` inline ou atributos inline (`style=`, `on*=`)** em templates HTML (compatível com CSP estrita e auditado automaticamente na suíte de testes).

---

## Arquitetura do Repositório

- **`vettryx_ui_core`**: núcleo principal (motor matemático de cores estilo Office + WCAG 2.2 AA, modelo `BrandTheme`, endpoint `/theme.css` com `ETag`/`304`, API `/api/v1/theme/`, editor `/settings/theme/`, template tags, DataTable + CSV, máscaras, autocomplete de endereço e i18n `pt-BR`/`en`/`es`).
- **`vettryx_ui_showcase`** *(opcional)*: catálogo visual interativo estilo Storybook Django exibindo todos os tokens, auditoria WCAG 2.2 AA e componentes em tempo real.

Consulte [AGENTS.md](AGENTS.md) para regras de governança e [API_CONTRACT.md](API_CONTRACT.md) para os contratos públicos congelados da série `v1.x`.

---

## 1. Instalação

### Via Git (Tag Estável)

```bash
# Poetry
poetry add "git+https://github.com/vettryx/vettryx-ui-core.git#v1.0.0"

# pip
pip install "git+https://github.com/vettryx/vettryx-ui-core.git@v1.0.0"
```

### Via Wheel da GitHub Release ou Registro Privado PEP 503

```bash
pip install vettryx_ui_core-1.0.0-py3-none-any.whl
# ou via índice privado VETTRYX
pip install vettryx-ui-core==1.0.0 --extra-index-url https://pypi.vettryx.com.br/simple/
```

---

## 2. Configuração Passo a Passo no Django

### `settings.py`

```python
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

INSTALLED_APPS = [
    # Django padrão...
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # VETTRYX UI Core
    "vettryx_ui_core",
    # Opcional: catálogo visual em ambiente de desenvolvimento/homologação
    # "vettryx_ui_showcase",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",  # I18n (pt-BR, en, es)
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "vettryx_ui_core.context_processors.brand_theme",
                "vettryx_ui_core.context_processors.ui_navigation",
            ],
        },
    },
]

# Internacionalização
LANGUAGE_CODE = "pt-br"
USE_I18N = True
LANGUAGES = [
    ("pt-br", "Português"),
    ("en", "English"),
    ("es", "Español"),
]

# Assets enviados pelo cliente (logos e favicon)
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
# Em produção (DEBUG=False), sirva MEDIA_URL via Nginx, WhiteNoise/S3 ou Django Storages.

# Navegação da Sidebar (opcional)
VETTRYX_UI_APP_TITLE = "Meu Sistema Corporativo"
VETTRYX_UI_NAVIGATION = [
    {"label": "Dashboard", "url": "/", "icon": "home"},
    {"label": "Personalização", "url_name": "vettryx_ui:theme_settings", "staff_only": True},
]
```

### `urls.py`

```python
from django.urls import include, path

urlpatterns = [
    path("i18n/", include("django.conf.urls.i18n")),  # Necessário para language_switcher.html
    path("", include("vettryx_ui_core.urls")),
    # Opcional: catálogo visual
    # path("showcase/", include("vettryx_ui_showcase.urls")),
]
```

Aplique a migração inicial do `BrandTheme`:

```bash
python manage.py migrate vettryx_ui_core
```

---

## 3. Guia de Uso dos Componentes

### Estendendo os Shells Base (`base.html` e `auth_base.html`)

```django
{# templates/base.html do projeto consumidor #}
{% extends "vettryx_ui/base.html" %}

{% block title %}Painel — {{ brand_theme.name }}{% endblock %}
{% block page_title %}Visão Geral{% endblock %}

{% block topbar_actions %}
    {% include "vettryx_ui/includes/language_switcher.html" %}
{% endblock %}

{% block content %}
    {# Conteúdo da página #}
{% endblock %}
```

Para telas de login, 2FA e recuperação de senha, estenda `vettryx_ui/auth_base.html` e preencha o bloco `{% block auth_content %}`.

### Template Tags Utilitárias (`{% load vettryx_ui %}`)

```django
{% load vettryx_ui %}

{# Badges semânticos: ok, warn, danger, info, neutral #}
{% vettryx_badge "Aprovado" variant="ok" %}
{% vettryx_badge "Pendente" variant="warn" %}

{# Cards de KPI #}
<div class="vtx-grid vtx-grid-3">
    {% vettryx_kpi "Receita" "R$ 145k" subtitle="Mês atual" trend="+12%" trend_variant="ok" %}
</div>

{# Campos de formulário acessíveis (zero style= inline) #}
<form method="post" novalidate data-address-group>
    {% csrf_token %}
    {% vettryx_field form.document %}
    {% vettryx_field form.cep %}
    {% vettryx_field form.street %}
    <button type="submit" class="vtx-btn vtx-btn-primary">Salvar</button>
</form>
```

### Máscaras Automáticas e Autocomplete Bidirecional de Endereço

```python
# Em seu Django Form:
document = forms.CharField(widget=forms.TextInput(attrs={"class": "vtx-input", "data-mask": "cpf-cnpj"}))
phone = forms.CharField(widget=forms.TextInput(attrs={"class": "vtx-input", "data-mask": "phone"}))
cep = forms.CharField(widget=forms.TextInput(attrs={"class": "vtx-input", "data-mask": "cep", "data-address-cep": ""}))
street = forms.CharField(widget=forms.TextInput(attrs={"class": "vtx-input", "data-address-street": ""}))
state = forms.CharField(widget=forms.TextInput(attrs={"class": "vtx-input", "data-mask": "uf", "data-address-state": ""}))
```

> Suporta tanto campos simples quanto Django Formsets com prefixo (`addresses-0-cep`, `addresses-0-street`) e nunca consulta nem preenche CEP zerado (`00000-000`).

### DataTable Declarativa + Exportação CSV Server-Side

```django
{% load vettryx_ui %}
{% vettryx_datatable "clientes-table" columns rows csv_filename="clientes.csv" %}
```

```python
from django.views.generic import ListView
from vettryx_ui_core import VettryxDataTableMixin


class ClientListView(VettryxDataTableMixin, ListView):
    model = Client
    csv_filename = "clientes.csv"
    csv_columns = [("name", "Nome"), ("email", "E-mail"), ("status", "Status")]
    allowed_ordering = ("name", "created_at")  # Whitelist segura contra order_by arbitrário
```

Acesse `?export=csv&order_by=name` para download imediato em UTF-8 com BOM (`utf-8-sig`) e delimitador `;` pronto para Excel PT-BR.

---

## 4. Multi-Tenant, Cache (`/theme.css`) e Acessibilidade WCAG 2.2 AA

### Multi-Tenant (`VETTRYX_UI_THEME_RESOLVER`)

```python
# meu_projeto/themes.py
from vettryx_ui_core import BrandTheme


def resolve_tenant_theme(request):
    tenant = getattr(request, "tenant", None)
    if not tenant:
        return None  # Fallback automático para BrandTheme.get_active()
    return BrandTheme.objects.filter(name=tenant.name).first()
```

```python
# settings.py
VETTRYX_UI_THEME_RESOLVER = "meu_projeto.themes.resolve_tenant_theme"
VETTRYX_UI_THEME_CSS_MAX_AGE = 300  # segundos (ETag SHA-256 + 304 Not Modified; private em multi-tenant)
```

### Auditoria Programática WCAG 2.2 AA

```python
from vettryx_ui_core import audit_palette_wcag

report = audit_palette_wcag(["#023047", "#39E74F", "#00C2FF", "#F0F8FF", "#64748B"])
assert report["passed"] is True
```

---

## Documentação Adicional

- [API_CONTRACT.md](API_CONTRACT.md) — Contratos públicos congelados da série `v1.x`
- [AGENTS.md](AGENTS.md) — Governança arquitetural e regra zero-inline
- [ROADMAP.md](ROADMAP.md) — Marcos de evolução do projeto
- [CHANGELOG.md](CHANGELOG.md) — Histórico detalhado de versões

## Histórico e modal de novidades

Use o mesmo componente na página de histórico e uma vez no layout autenticado.
Passe `show_trigger=True` somente quando o modal estiver disponível.

```django
{% include "vettryx_ui/components/changelog.html" with releases=releases current_version=current_version show_trigger=True %}
```

```django
{% include "vettryx_ui/components/changelog.html" with mode="modal" release=current_release unread=show_release_notes_modal ack_url=ack_url history_url=history_url %}
```

Cada versão fornece `version`, `title` e `notes` com `category` e `text`.
Os campos `summary`, `released_at` e `channel` são opcionais.
Resolva as URLs no consumidor e preserve o contexto CSRF.
O Core abre o modal quando `unread` é verdadeiro. Tanto × quanto **Entendi**
enviam `version` por POST para `ack_url`, que deve redirecionar após a leitura.
