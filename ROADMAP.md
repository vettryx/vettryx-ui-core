# ROADMAP — `vettryx-ui-core`

Plano de evolução do pacote oficial de UI, Design System e White-Label da **VETTRYX Tech** para aplicações Django.

## Histórico de versões — 1.10.12 concluída

- [x] Ajustar o espaçamento dos badges e conferir os seletores de KPIs, filtros e ações de tabela do Hub.

## Novidades e atalhos — 1.10.11 concluída

- [x] Alinhar badges e títulos em Novidades e uniformizar os cards de atalhos por módulo.

## Grades e ações de tabela — 1.10.10 concluída

- [x] Ajustar KPIs, filtros e botões de ação com suporte às classes legadas do Hub.

## Novidades e indicadores — 1.10.9 concluída

- [x] Disponibilizar um único include para histórico e modal e padronizar a grade de KPIs.

## Grade de KPIs — 1.10.8 concluída

- [x] Ajustar as colunas dos indicadores à largura disponível no dashboard.

## Modal de novidades e indicadores — 1.10.7 concluída

- [x] Alinhar cabeçalho, notas e rodapé do modal e remover o sublinhado dos links de KPI.

## Estados visuais compartilhados — 1.10.6 concluída

- [x] Indicar novidades, hierarquia de módulos, remoção, sincronização e versão atual.

## Barra superior e ações — 1.10.5 concluída

- [x] Padronizar a foto e as iniciais na barra superior.
- [x] Diferenciar os botões secundários dos primários nos temas claro e escuro.

## Marca e Meu Perfil — 1.10.4 concluída

- [x] Priorizar a logo escura nos dois temas e ampliar a marca na barra lateral.
- [x] Padronizar o perfil, os indicadores de segurança, os eventos e os botões de ação.

## Marca na barra lateral — 1.10.3 concluída

- [x] Alternar as logos por tema e centralizar a marca reduzida na barra recolhida.

## Web Push e menu móvel — 1.10.2 concluída

- [x] Aceitar endpoints FCM longos, detalhar erros de inscrição e alinhar as ações do menu móvel.

## Notificações PWA — 1.10.1 concluída

- [x] Oferecer ativação no primeiro acesso, indicar o estado da inscrição e diagnosticar falhas de Web Push.

## PWA — 1.10.0 concluída

- [x] Atalhos, compartilhamento, Web Push, indicadores, câmera, localização e fila offline.

## PDF e filtros AJAX — 1.9.2 concluída

- [x] Fixar o fundo branco do PDF, inicializar controles após atualizações AJAX e verificar as abas no tema escuro.

## Ajustes de interface — 1.9.1 concluída

- [x] Compactar a paginação, alinhar os filtros AJAX e unificar as abas nos dois temas.

## Listagens e ícones — 1.9.0 concluída

- [x] Material Symbols Outlined na web e no PDF, datas sem sobreposição e filtros responsivos.
- [x] Listagens AJAX com histórico, ordenação e controle de registros por página.

## Acabamento e máscaras — 1.8.2 concluída

- [x] Revisar barra fixa, resumo, botões, novidades, abas e visualizador de PDF.
- [x] Padronizar datas, telefones, filtros brasileiros e bordas dos blocos de PDF.

## Visualizador de PDF — 1.8.1 concluída

- Navegação e download no app/PWA, correções de fundo e otimização de fontes e logos.

## Base reutilizável de PDFs A4 — 1.8.0 concluída

- Templates de impressão e serviço de conversão pelo Gotenberg disponíveis para os projetos consumidores.

## Abas nos temas claro e escuro — 1.7.1 concluída

- Espaçamento entre abas, barra fixa e conteúdo, com rolagem horizontal preservada no celular.

## Datas e ações rápidas — 1.7.0 concluída

- Calendário mensal e máscara DD/MM/AAAA para campos de texto.
- Grupo responsivo para select pesquisável e botão de cadastro rápido.

## Alinhamento da barra sticky — 1.6.4 concluída

- Cabeçalho e totais alinhados às extremidades da barra em telas largas e estreitas.

## Resumos responsivos — 1.6.3 concluída

- Grade de metadados, resumo financeiro em duas linhas no celular e ajustes de contraste nas ações.

## Correções de layout e contraste — 1.6.2 concluída

- Barra de ações abaixo da topbar durante a rolagem e contraste do botão primário corrigido no modo escuro.

## Ações e seleção de itens — 1.6.1 concluída

- Barras sticky e seleção pesquisável reutilizáveis em formulários dinâmicos do Hub e do Solutions.

## Cores de ações e estados — 1.6.0 concluída

- Contrato de cores compartilhado por Hub e Solutions com testes de contraste em ambos os temas.

## UX compartilhada — 1.5.1 concluída

- Abas responsivas, grades de formulário, controles de seleção e upload em português para Hub e Solutions.

## Integração contínua

- [x] Sincronizar a auditoria técnica do UI Core com a Hub pelo workflow de release.
- [x] Notificação de releases, atualização direta na main e publicação automática de patches do Hub e do Solutions.

## v1.5.0 — Painel BI

- [x] Grade responsiva, preferências por painel, detalhamento de gráficos e exportação CSV.

## v1.4.1 — Tema e navegação móvel

- [x] Tema inicial pelo cookie, seletor sol/lua, barra móvel em uma linha e contraste dos ícones PWA.

## v1.4.0 — PWA White-Label

- [x] Manifesto, ícones e metadados de instalação configuráveis por marca
- [x] Registro optativo de Service Worker e página pública para falhas de conexão
- [x] Testes de ativação, isolamento de marca e recuperação de ícones inválidos

## v1.3.0 — Responsividade e acessibilidade móvel

- [x] Navegação móvel independente do desktop e barra superior adaptável
- [x] Modais com rolagem interna, paginação compacta e controles para toque
- [x] Autenticação, formulários e editor de tema adaptados a telas estreitas

## v1.2.0 — Paleta e aplicação na interface

- [x] Cores nomeadas com identificadores estáveis e papéis configuráveis por tom
- [x] Prévia com auditoria WCAG nos temas claro e escuro e presets com neutros seguros
- [x] Contraste de código, foco de botões e prévias de logotipos e favicon

## v1.1.0 — Notas de versão

- [x] Renderização segura de Markdown em Python e nos filtros de `vettryx_ui`
- [x] Estilos para notas de versão nos temas claro e escuro

## v1.0.0 — Release Estável

- [x] API congelada de tokens CSS e contratos JS (`data-*`)
- [x] Publicação automatizada no PyPI / registro privado VETTRYX Tech
- [x] Documentação completa de integração para projetos Django corporativos

## v0.3.0 — Acessibilidade, I18n e Storybook Django

- [x] Auditoria WCAG 2.2 AA automatizada nos presets oficiais
- [x] Internacionalização completa (`pt-BR`, `en`, `es`)
- [x] App opcional de catálogo visual (`vettryx_ui_showcase`) para visualização de todos os componentes em tempo real

## v0.2.0 — Componentes Avançados & Multi-Tenant

- [x] Suporte multi-tenant nativo no `BrandTheme` via resolvedor configurável (`VETTRYX_UI_THEME_RESOLVER`)
- [x] Template tags utilitárias (`vettryx_badge`, `vettryx_kpi`, `vettryx_field`)
- [x] Componente de DataTable com filtros declarativos e exportação CSV
- [x] Cache configurável com ETag/Cache-Control no endpoint `/theme.css`

## v0.1.1 — Higienização e Consolidação de Assets

- [x] Remoção da pasta legada `src/` duplicada na raiz do repositório
- [x] Incorporação de utilitários de reset, tipografia e acessibilidade em `vettryx_ui_core/static/vettryx_ui/css/tokens.css`
- [x] Auditoria da raiz do pacote garantindo estrutura limpa voltada exclusivamente a `vettryx_ui_core/`

## v0.1.0 — Fundação White-Label & Design System Core

- [x] Estrutura de pacote Python/Django com `poetry-core` (`pyproject.toml`)
- [x] Governança arquitetural estrita: zero `<style>`, `<script>` ou atributos inline (`AGENTS.md`)
- [x] Motor matemático de cores (`color_engine.py`) com matriz tonal estilo Office (tints/shades, contraste WCAG, derivação Dark Mode)
- [x] Modelo `BrandTheme` com `palette` (`JSONField`), logos (claro/escuro), favicon e modo padrão
- [x] Views completas: `/theme.css` (`ThemeCSSView`), API de paleta (`ThemePaletteAPIView`), editor de tema (`BrandThemeUpdateView`), reset (`BrandThemeResetView`) e remoção assíncrona de assets (`BrandThemeAssetDeleteAPIView`)
- [x] Context processors `brand_theme` e `ui_navigation`
- [x] Shells base (`base.html`, `auth_base.html`), includes (`css_includes.html`, `js_includes.html`, `pagination.html`, `confirm_modal.html`) e tela `/settings/theme/` (`theme_settings.html`)
- [x] Assets estáticos organizados: `tokens.css`, `layout.css`, `components.css`, `auth.css`, `theme-switcher.js`, `modals-and-toasts.js`, `theme-editor.js`, `input-masks.js`, `address-autocomplete.js` e `vettryx-logo.svg`
- [x] Suíte de testes isolada em SQLite em memória com auditoria anti-inline automatizada
