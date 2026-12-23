# AGENTS.md — Regras de Arquitetura e Governança (`vettryx-ui-core`)

Siga a governança central em [vettryx/.github/AGENTS.md](https://github.com/vettryx/.github/blob/main/AGENTS.md) e as regras técnicas obrigatórias deste pacote.

## 1. Regra Inegociável: Zero Código Inline em Templates HTML

É **estritamente proibido** utilizar em qualquer template HTML (`vettryx_ui_core/templates/**/*.html`):

- Tags `<style>` ou `</style>`
- Tags `<script>` com código inline (apenas `<script src="..." defer></script>` apontando para arquivos estáticos versionados)
- Atributos de estilo inline: `style="..."`
- Atributos manipuladores de evento inline: `onclick`, `onchange`, `onsubmit`, `oninput`, `onkeyup`, `onkeydown`, `onload`, `onerror`, etc.

### Fonte única de verdade para UI/UX

O `vettryx-ui-core` é a fonte única de verdade para a UI/UX dos projetos consumidores. Centralize aqui as alterações compartilhadas e reutilize os componentes do pacote.

- Use Material Symbols Outlined na web e nos PDFs.
- Use DataTables AJAX e a paginação do pacote nas listagens dinâmicas.
- Use `.vx-tabs` para abas, `date-picker` para datas e `searchable-select` para seleções com busca.
- Para gerar PDFs, estenda `vettryx_ui/pdf/base.html`. Para exibi-los, use `vettryx_ui/pdf/viewer.html`.

### Responsabilidades dos arquivos estáticos

- **Estilos (CSS):** `vettryx_ui_core/static/vettryx_ui/css/`
  - `tokens.css`: Variáveis Light/Dark (`[data-theme="dark"]`), escalas tonais e fallbacks semânticos.
  - `layout.css`: Grid da sidebar colapsável, topbar, containers e responsividade.
  - `components.css`: Cards, botões, formulários, tabelas, badges semânticos, modais, toasts, paginação e editor de tema.
  - `auth.css`: Estilos dedicados a telas de autenticação (login, 2FA, recuperação de senha).
  - `pdf.css` define a apresentação dos documentos PDF.
  - `pdf-viewer.css` define a interface do visualizador de PDF.
- **Comportamento (JavaScript):** `vettryx_ui_core/static/vettryx_ui/js/`
  - `theme-switcher.js`: Alternância Claro/Escuro com `localStorage` e leitura de `data-default-mode`.
  - `modals-and-toasts.js`: Modais declarativos (`data-modal-open`, `data-modal-close`, `data-confirm`) e sistema de toasts.
  - `theme-editor.js`: Editor dinâmico da grade tonal estilo Office + remoção assíncrona de assets via API.
  - `input-masks.js`: Máscaras automáticas declarativas (`data-mask="cpf|cnpj|cpf-cnpj|cep|phone|uf"`).
  - `address-autocomplete.js`: Busca bidirecional `CEP <-> Logradouro` (ViaCEP com fallback BrasilAPI).
  - `datatable.js` controla as tabelas, as consultas AJAX e a paginação.
  - `date-picker.js` controla a seleção de datas no calendário.
  - `searchable-select.js` permite pesquisar e selecionar opções.
  - `file-input.js` gerencia os campos de seleção de arquivos.
  - `bi-dashboard.js` controla a interação com os painéis de BI.
  - `pwa-register.js` registra o service worker da PWA.
  - `service-worker.js` gerencia o cache e as requisições da PWA.
  - `offline.js` controla a interface sem conexão.
- **Theming Dinâmico (White-Label):**
  - Servido exclusivamente via endpoint CSS dinâmico (`/theme.css` pela `ThemeCSSView`), injetando CSS Custom Properties (`:root` e `[data-theme="dark"]`) sem nunca recorrer a `<style>` inline nos templates.

> **Auditoria Automatizada:** A suíte de testes (`tests/test_ui_core.py`) contém uma auditoria estática obrigatória que percorre todos os arquivos `.html` do pacote e falha o build imediatamente caso detecte qualquer tag `<style>`, `<script>` inline ou atributo `style=` / `on*=`.

## 2. Convenções do Pacote Django

- **Namespace de URLs:** `vettryx_ui`
- **AppConfig:** `vettryx_ui_core.apps.VettryxUiCoreConfig` (`name = "vettryx_ui_core"`)
- **Context Processors:** `vettryx_ui_core.context_processors.brand_theme` e `vettryx_ui_core.context_processors.ui_navigation`
- **Compatibilidade** conforme `pyproject.toml` exige Python `>=3.13,<4.0`, Django `>=5.2,<7.0` e Ruff com `target-version = "py313"`.

### Verificações obrigatórias do pacote

Execute na raiz do repositório e exija sucesso nos dois comandos.

```sh
ruff check .
python -m django test tests --settings=tests.settings -v 2
```

## 3. Commits e Documentação

- Mensagens de commit devem seguir o padrão Conventional Commits em **Português do Brasil (pt-BR)**.
- Atualize `CHANGELOG.md` e `ROADMAP.md` sempre que novas entregas ou marcos forem concluídos.

## 4. Estabilidade SemVer (`v1.x`) e Contratos Congelados

- A partir da versão **`1.0.0`**, todos os tokens CSS, atributos `data-*`, blocos de template, template tags, settings, rotas nomeadas e exports Python descritos em `API_CONTRACT.md` estão **congelados** para toda a série `1.x`.
- Alterações que quebrem qualquer item de `API_CONTRACT.md` são proibidas em releases `1.x.y` e exigem bump *major* (`v2.0.0`) com nota de migração explícita em `CHANGELOG.md`.
- Toda alteração deve manter `tests/test_ui_core.py` (incluindo os testes de contrato `v1.0.0` e a auditoria anti-inline) 100% verdes.
