# Changelog

Todas as mudanças notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/),
e este projeto adere ao [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Não publicado]

- A CI envia versão, stack e dependências instaladas à Hub em tags `v*` e execuções manuais.
- Releases notificam Hub e Solutions por GitHub Actions. O template valida o SHA e os testes, gera um patch na main e publica o ZIP na Central de Releases.

## [1.10.12] - 2026-12-29

### Corrigido

- Mantém o título de Novidades em 1,5 rem e ajusta o espaço entre os badges de cada versão para 0,5 rem.

## [1.10.11] - 2026-12-29

### Corrigido

- Agrupa os badges e reduz os títulos da página de Novidades.
- Uniformiza a altura dos atalhos por módulo e alinha os rodapés na mesma linha.

## [1.10.10] - 2026-12-29

### Corrigido

- Ajustados o espaçamento dos KPIs e a distribuição dos filtros em colunas responsivas.
- Padronizados os botões compactos e o espaçamento das ações nas tabelas.

## [1.10.9] - 2026-12-29

### Corrigido

- Centralizados o histórico e o modal em `vettryx_ui/components/changelog.html`, com notas compartilhadas e confirmação por POST.
- A classe `.vx-kpi-grid` aplica a grade responsiva diretamente, preservando as grades existentes.

## [1.10.8] - 2026-12-29

### Corrigido

- Grades de KPIs ajustam a quantidade de colunas ao espaço disponível, com largura mínima de 220 px por card.

## [1.10.7] - 2026-12-29

### Corrigido

- O modal de novidades alinha o botão de fechar no canto superior direito,
  cada badge com sua nota e as ações nas extremidades do rodapé.
- Links `.vx-kpi` mantêm o texto sem sublinhado ao passar o mouse, receber foco e após a visita.

## [1.10.6] - 2026-12-29

### Adicionado

- `.vx-pulse-dot` indica novidades e `.vx-changelog-current` destaca a versão atual.
- Badges e cartões de módulos aceitam `.vx-badge--core` e `.vx-module-card--core`
  ou as variantes `--dependent` para dependentes.
- `.vx-field--synced` sinaliza campos sincronizados automaticamente.
- `.vx-item-removing` anima a saída do item. Remova o elemento ao fim da
  animação ou imediatamente quando o usuário preferir movimento reduzido.

## [1.10.5] - 2026-12-29

### Corrigido

- Avatar circular de 28 px na barra superior, com recorte proporcional da foto e iniciais centralizadas.
- Botão secundário com fundo transparente, borda sutil e texto de alto contraste nos dois temas.

## [1.10.4] - 2026-12-29

### Corrigido

- A barra lateral usa a logo escura nos dois temas e recorre à clara quando falta a escura.
  A marca ocupa até 220 × 60 px na barra expandida e 44 × 36 px na recolhida.
- Meu Perfil ganha estilos compartilhados para avatar, cabeçalho, senha atual, status e eventos.
  Botões de ação usam largura automática por padrão.

## [1.10.3] - 2026-12-29

### Corrigido

- A barra lateral exibe uma única logo por tema, com 48 px de altura quando expandida e 32 px quando recolhida no desktop.

## [1.10.2] - 2026-12-27

### Corrigido

- Web Push aceita endpoints de até 4.096 caracteres e informa o motivo de erros 4xx. Aplique a migração '0004' ao atualizar.
- O menu móvel alinha as ações à esquerda, mantém a versão compacta e melhora o contraste no tema escuro.

## [1.10.1] - 2026-12-27

- Web Push aguarda a ativação do Service Worker, valida a chave VAPID e informa falhas de permissão, registro e API.
- Usuários autenticados podem ativar notificações pelo banner ou dispensá-lo neste dispositivo. O modo offline é opcional.

## [1.10.0] - 2026-12-26

- O manifesto aceita atalhos e destino de compartilhamento.
- Web Push opcional com VAPID, indicadores e inscrição por usuário. Aplique a migração 0003.
- Controles de câmera, localização, compartilhamento e fila de formulários offline.
  Consulte o [contrato de integração](API_CONTRACT.md) antes de habilitar o reenvio.

## [1.9.2] - 2026-12-23

### Corrigido

- O corpo do PDF mantém o fundo branco e as margens do cabeçalho e do rodapé continuam transparentes.
- Os calendários e seletores pesquisáveis são inicializados nos filtros e nos resultados atualizados por AJAX.

## [1.9.1] - 2026-12-23

### Corrigido

- Seletor de registros por página compacto e alinhado ao rótulo.
- Filtros AJAX alinhados com a ação de limpeza e botão de envio disponível sem JavaScript.
- Abas com indicador ativo nos temas claro e escuro e rolagem horizontal sem barra visível.

## [1.9.0] - 2026-12-23

- Adiciona Material Symbols Outlined local para web e PDF e padroniza a barra de filtros.
- Remove o texto sobreposto nos campos de data nativos.
- Adiciona listagens AJAX com filtros automáticos, ordenação, histórico e paginação com tamanho configurável.

## [1.8.2] - 2026-12-23

- O visualizador de PDF usa botões com ícones SVG e links sem sublinhado em todos os estados.
- A barra fixa exibe subtotais em cartões e destaca o total geral na grade responsiva.
- Botões alinham ícones e texto com anel de foco único.
- O modal de novidades usa cartões e badges mais compactos.
- Abas permanecem em uma linha com rolagem horizontal em todas as telas.
- Máscaras reconhecem telefones com DDI 55 e exibem DD/MM/AAAA nos campos de data.
- Os filtros phone_br, cep_br e currency_br formatam telefones, CEP e reais em telas e PDFs.
- Blocos informativos do PDF recebem borda fina uniforme, mantendo corpo branco e margens transparentes.

## [1.8.1] - 2026-12-23

- PDFs com margens transparentes, papel branco, fontes locais e logos raster de até 400 px de largura.
- Visualizador `vettryx_ui/pdf/viewer.html` com `back_url`, `document_title`, `download_url` e `pdf_url`.

## [1.8.0] - 2026-12-22

- Base para PDFs A4 com tema da marca, cabeçalho, rodapé paginado e conversão pelo Gotenberg.

## [1.7.1] - 2026-12-22

- Corrige o espaçamento das abas após a barra fixa e aplica as cores do tema aos botões ativos e inativos.

## [1.7.0] - 2026-12-22

- Calendário mensal e máscara DD/MM/AAAA para campos de texto.
- Grupo responsivo para select pesquisável e botão de cadastro rápido.

## [1.6.4] - 2026-12-22

- A barra sticky ocupa toda a largura interna mesmo com um contêiner intermediário. As ações ficam à direita e o resumo distribui os totais em quatro colunas iguais ou duas no celular.

## [1.6.3] - 2026-12-22

- Listas de descrição sem recuo padrão. Use `dl.vx-meta-grid` com pares `dt` e `dd` agrupados em `div.vx-meta-item`.
- `.vx-summary-strip` organiza quatro itens de resumo e destaca o último. Abaixo de 768 px, a faixa e a tabela de quatro totais da barra sticky passam a duas colunas.
- Botões com hierarquia visual no tema escuro e prioridade das variantes atuais sobre as legadas.

## [1.6.2] - 2026-12-21

- A barra superior de ações respeita a altura da topbar (`--vx-topbar-height`, padrão de 64 px) e fica abaixo dela na ordem de empilhamento.
- O botão primário usa a cor de contraste do tema escuro mesmo sem CSS dinâmico.

## [1.6.1] - 2026-12-21

- Barras de ações e resumo com `.vx-sticky-bar` no topo e modificador `.vx-sticky-bar--bottom` na base.
- Select com busca sem acentos e navegação por teclado via `data-searchable-select` ou `.vx-select--search`. Após inserir ou clonar linhas, chame `window.VettryxUI.initSearchableSelects(container)`.

## [1.6.0] - 2026-12-18

- Ações comuns seguem a marca. Ações destrutivas e badges de estado usam cores fixas com contraste testado nos dois temas.
- Novas variantes `.vx-btn--ghost` e `.vx-btn--danger` para Hub e Solutions.

## [1.5.1] - 2026-12-18

- Abas com rolagem horizontal abaixo de 768 px e espaçamento uniforme nos formulários.
- Checkboxes e interruptores alinhados aos rótulos e seletor de arquivos em português.

## [1.5.0] - 2026-12-17

- Painel BI personalizável com gráficos por período, consulta de registros por segmento e exportação CSV.

## [1.4.1] - 2026-12-17

- O painel e a autenticação aplicam o tema do cookie antes da primeira pintura.
- O seletor usa sol e lua. Abaixo de 768 px, a barra agrupa ações em um menu e trunca títulos longos.
- Ícones PNG do PWA recebem fundo contrastante conforme as cores visíveis da marca.

## [1.4.0] - 2026-12-17

### Adicionado

- Instalação optativa com manifesto, ícones PNG e metadados derivados da marca. Ative com `VETTRYX_UI_PWA_ENABLED = True`.
- Página pública de indisponibilidade e Service Worker com cache restrito à página e aos seus estáticos. Para ativar, habilite também `VETTRYX_UI_PWA_OFFLINE_ENABLED = True`.
- Ambas as opções ficam desativadas por padrão. Consulte [o contrato PWA](API_CONTRACT.md) para configurar identidade, escopo e cache.

## [1.3.0] - 2026-12-17

### Adicionado

- Paginação compacta até 480px, áreas de toque ampliadas e suporte à preferência por movimento reduzido.
- Ajustes para recortes de tela, altura dinâmica e autenticação em telas pequenas.

### Corrigido

- O menu móvel mantém os rótulos visíveis mesmo quando a barra lateral foi recolhida no desktop. A barra superior acomoda ações em várias linhas.
- Modais longos permitem rolar o conteúdo e manter as ações visíveis. O foco retorna ao acionador ao fechar o diálogo.
- Campos, uploads e indicadores aceitam conteúdo longo em telas estreitas. O editor preserva as opções de tons ao alterar o HEX.

## [1.2.0] - 2026-12-17

### Adicionado

- Paleta de até 20 cores nomeadas e mapeamento de papéis por ID e tom, com prévia e alertas WCAG 2.2 AA.
- A API de tema inclui `role_map` e `wcag_audit`. Execute `python manage.py migrate` para aplicar `0002_palette_roles` antes de usar a nova versão.

### Corrigido

- O fundo e os textos secundários usam neutros por padrão, inclusive em paletas legadas com cores vibrantes nas posições quatro e cinco.
- Código em Markdown, foco de botões e prévias de imagens usam cores neutras. Os cards do editor têm espaçamento uniforme.

## [1.1.0] - 2026-12-17

### Adicionado

- Filtros Django e funções Python `render_release_notes` e `render_release_inline` para notas de versão com HTML escapado e links HTTP e HTTPS.
- Estilos `.ui-md-*` para os temas claro e escuro.

## [1.0.1] - 2026-12-16

### Corrigido

- Adicionada função `pick_contrasting_fg(bg_hex)` em `color_engine.py` e tokens automáticos `*-fg` (`--brand-primary-fg`, `--brand-accent-fg`, `--brand-secondary-fg`, `--brand-surface-fg`, `--brand-muted-fg`, `--brand-color-{idx}-fg`, `--brand-color-{idx}-{level}-fg`) no `/theme.css`, garantindo contraste WCAG em botões (`.vx-btn--primary`, `.vx-btn--accent`), badges (`.vx-badge--ok`) e matriz tonal Office.
- Ordem de carregamento em `css_includes.html` ajustada para `/theme.css?v=<timestamp>` após `components.css` com cache-busting automático ao salvar/resetar o tema.
- Preview ao vivo instantâneo via CSSOM (`document.documentElement.style.setProperty`) em `theme-editor.js` ao alterar, adicionar/remover cores ou selecionar presets.
- Suporte a `VETTRYX_UI_BASE_TEMPLATE` no context processor `brand_theme` e em `theme_settings.html` para herança transparente do shell do projeto hospedeiro.

## [1.0.0] - 2026-12-16

### Adicionado

- **Release Estável (`Development Status :: 5 - Production/Stable`)** com contratos públicos congelados da série `v1.x` documentados em `API_CONTRACT.md` e governança SemVer registrada em `AGENTS.md`.
- Exports públicos lazy em `vettryx_ui_core`: `BrandTheme`, `resolve_brand_theme`, `audit_palette_wcag`, `VettryxDataTableMixin` e `__version__`.
- Aliases tonais congelados `--brand-color-{idx}-{100,200,300,500,700}` no endpoint `/theme.css` e atributo contratual `data-remove-brand-asset` no editor White-Label.
- Workflow automatizado de release e publicação `.github/workflows/release.yml` (validação com Ruff/migrations/Django tests, build `sdist`/`wheel` com `twine check`, GitHub Release automática com artefatos e publicação condicional via `VETTRYX_PYPI_TOKEN`).
- Documentação completa de integração para projetos Django corporativos em `README.md`.
- Suíte dedicada de testes de contrato `v1.0.0` em `tests/test_ui_core.py`.

## [0.3.0] - 2026-12-16

### Adicionado

- Auditoria WCAG 2.2 AA automatizada (`audit_palette_wcag`) em `color_engine.py`, validando contraste mínimo (`4.5:1` texto normal e `3.0:1` componentes UI) em modos Claro e Escuro.
- Melhorias estruturais de acessibilidade: skip link `.vx-skip-link` (`#vx-main-content`), foco visível de alto contraste (`:focus-visible`) e atributos ARIA (`aria-expanded`, `role="dialog"`, `aria-modal`, `aria-live`).
- Internacionalização completa (`pt-BR`, `en`, `es`) em arquivos Python e templates, catálogos compilados `.po`/`.mo` em `vettryx_ui_core/locale/` e componente `vettryx_ui/includes/language_switcher.html`.
- App opcional de catálogo visual interativo `vettryx_ui_showcase` com demonstração em tempo real de tokens, matriz Office, auditoria WCAG 2.2 AA, botões, badges, KPIs, paginação, formulário com máscaras/CEP, modais, toasts e DataTable.

## [0.2.0] - 2026-12-16

### Adicionado

- Suporte multi-tenant nativo no `BrandTheme` via `resolve_brand_theme(request)` e configuração `VETTRYX_UI_THEME_RESOLVER` (aceita caminho pontilhado importável ou callable), integrado ao context processor `brand_theme`, `ThemeCSSView` e `ThemePaletteAPIView` (`/api/v1/theme/`).
- Template tags utilitárias em `{% load vettryx_ui %}`: `vettryx_badge`, `vettryx_kpi`, `vettryx_field` e `vettryx_datatable`, com templates zero-inline em `vettryx_ui/components/`.
- Componente completo de DataTable com controlador declarativo `datatable.js` (busca instantânea, filtros por coluna, ordenação clicável, reset e exportação CSV com BOM UTF-8 e delimitador `;`) e `VettryxDataTableMixin` para exportação server-side (`?export=csv`) e ordenação segura por whitelist (`allowed_ordering`).
- Cache configurável no endpoint `/theme.css` via `VETTRYX_UI_THEME_CSS_MAX_AGE` (default `300`), com `ETag` SHA-256 determinístico, resposta `304 Not Modified` para `If-None-Match` e `Cache-Control` (`private` em multi-tenant e `public` em single-tenant).

## [0.1.1] - 2026-12-16

### Alterado

- Consolidação de regras úteis de reset, tipografia, utilitários de texto (`.text-brand`, `.text-danger`, `.text-success`, `.text-warning`, `.text-muted`, `.accesskey`) e controle de logos em `vettryx_ui_core/static/vettryx_ui/css/tokens.css`.

### Removido

- Removida a pasta legada duplicada `src/` (`src/css/` e `src/js/`) da raiz do repositório, mantendo todos os assets exclusivamente em `vettryx_ui_core/`.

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
