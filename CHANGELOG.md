# Changelog

Todas as mudanças notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/),
e este projeto adere ao [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [0.1.0] - 2026-12-16

### Adicionado
- Estrutura inicial do pacote Python/Django `vettryx_ui_core` com `poetry-core`.
- Documentação de governança (`AGENTS.md`), planejamento (`ROADMAP.md`) e histórico (`CHANGELOG.md`).
- Motor matemático de cores (`color_engine.py`) com normalização hexadecimal, validação, cálculo de luminância/contraste WCAG, geração de escalas tonais e matriz estilo Office.
- Modelo `BrandTheme` com suporte White-Label (`palette` em `JSONField`, logos claro/escuro, favicon, modo padrão e geração dinâmica de variáveis CSS).
- Views e rotas sob o namespace `vettryx_ui`: `ThemeCSSView` (`/theme.css`), `ThemePaletteAPIView`, `BrandThemeUpdateView` (`/settings/theme/`), `BrandThemeResetView` e `BrandThemeAssetDeleteAPIView`.
- Context processors `brand_theme` e `ui_navigation` e registro no Django Admin (`BrandThemeAdmin`).
- Templates base zero-inline (`base.html`, `auth_base.html`, `css_includes.html`, `js_includes.html`, `theme_settings.html`, `includes/pagination.html`, `includes/confirm_modal.html`).
- Folhas de estilo modulares (`tokens.css`, `layout.css`, `components.css`, `auth.css`) e scripts declarativos (`theme-switcher.js`, `modals-and-toasts.js`, `theme-editor.js`, `input-masks.js`, `address-autocomplete.js`).
- Logotipo vetorial padrão `vettryx-logo.svg`.
- Suíte de testes isolada (`tests/settings.py` e `tests/test_ui_core.py`) cobrindo motor de cores, modelo, views, `/theme.css` e auditoria anti-inline.
