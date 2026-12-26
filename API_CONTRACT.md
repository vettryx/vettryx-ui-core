# API_CONTRACT.md — Contratos Públicos Congelados (`v1.x`)

Este documento formaliza os contratos públicos estáveis do pacote **`vettryx-ui-core`** a partir da versão **`1.0.0`**.

> **Política de Estabilidade (SemVer):** Nenhuma interface listada neste documento pode ser removida, renomeada ou alterada de forma incompatível na série `v1.x`. Qualquer mudança incompatível exige incremento *major* (`v2.0.0`) acompanhado de guia de migração.

---

## 1. Design Tokens CSS (`:root` e `[data-theme="dark"]`)

Servidos dinamicamente pelo endpoint `/theme.css` (`vettryx_ui:theme_css`) com fallbacks em `vettryx_ui/css/tokens.css`.

### 1.1 Tokens Semânticos de Marca

- `--brand-primary`
- `--brand-accent`
- `--brand-secondary`
- `--brand-surface`
- `--brand-muted`

### 1.2 Tokens Dinâmicos da Matriz Tonal (1 a 20 cores)

Para cada índice `idx` de `1` até `N` (`1 <= N <= 20`):

- Base: `--brand-color-{idx}`
- Variações tonais oficiais: `--brand-color-{idx}-{level}`, onde `{level}` assume `100`, `200`, `300`, `500`, `700` (e aliases numéricos `1..5` preservados para retrocompatibilidade).

### 1.3 Classes Utilitárias Anti-Inline da Matriz Office

- `.bg-brand-c{idx}` — cor base do slot `idx` com cor de texto contrastada (WCAG 2.2 AA)
- `.bg-brand-c{idx}-v{1..5}` — variações tonais `1` a `5` do slot `idx` com cor de texto contrastada

### 1.4 Classes Estruturais e de Componentes

- Acessibilidade: `.vx-skip-link`, `.vtx-sr-only`, `.vtx-hidden`
- Badges semânticos: `.vx-badge`, `.vx-badge--ok`, `.vx-badge--warn`, `.vx-badge--danger`, `.vx-badge--info`, `.vx-badge--neutral`
- Indicadores KPI: `.vx-kpi`, `.vx-kpi-header`, `.vx-kpi-title`, `.vx-kpi-value`, `.vx-kpi-subtitle`
- Campos de formulário: `.vx-field`, `.vx-field--invalid`, `.vx-field-label`, `.vx-field-required`, `.vx-field-error`, `.vx-field-help`
- DataTable: `.vx-datatable`, `.vx-datatable-toolbar`, `.vx-datatable-search`, `.vx-datatable-filter`, `.vx-datatable-table`, `.vx-datatable-empty`
- Componentes base: `.vtx-card`, `.vtx-btn` (`-primary`, `-secondary`, `-ghost`, `-danger`), `.vtx-table`, `.vtx-modal-backdrop`, `.vtx-modal-dialog`, `.vtx-toast`

---

### 1.5 Cores de ações e estados (v1.6.0)

Em `vettryx-solutions` e `vettryx-hub`, combine a classe base `.vx-btn` ou
`.vx-badge` com uma variante. Mantenha o texto da ação ou do estado visível.

As ações normais seguem a paleta do cliente ou a paleta padrão da VETTRYX.

| Variante | Papel | Uso |
| --- | --- | --- |
| `.vx-btn--primary` | Ação principal | Editar, Filtrar, Salvar |
| `.vx-btn--secondary` | Ação secundária | Detalhes, Cancelar, Voltar |
| `.vx-btn--ghost` | Ação discreta | Limpar filtros |

Ações destrutivas e estados usam cores fixas, independentes da marca.
Os tons variam entre os temas claro e escuro para manter contraste de
pelo menos 4,5:1 entre texto e fundo.

| Variante | Cor | Uso |
| --- | --- | --- |
| `.vx-btn--danger` | Vermelho | Remover, Excluir e outras ações destrutivas |
| `.vx-badge--ok` | Verde | Ativo, Sucesso, Aprovado |
| `.vx-badge--warn` | Âmbar | Alerta, Atenção, Pendente |
| `.vx-badge--danger` | Vermelho | Erro, Bloqueado, Crítico |
| `.vx-badge--neutral` | Cinza | Inativo, Neutro |

## 2. Contratos Declarativos JavaScript (`data-*`)

Todo comportamento interativo é ativado exclusivamente por atributos `data-*` (zero código inline em templates):

| Domínio | Atributos Congelados | Script Responsável |
| :--- | :--- | :--- |
| **Tema e Shell** | `data-default-mode`, `data-theme`, `data-theme-toggle`, `data-sidebar-toggle` | `theme-switcher.js` |
| **Modais e Confirmações** | `data-modal-open`, `data-modal-close`, `data-confirm`, `data-confirm-title`, `data-confirm-label` | `modals-and-toasts.js` |
| **Máscaras Automáticas** | `data-mask="cpf-cnpj\|cep\|phone\|uf"` (além de `cpf` e `cnpj`) | `input-masks.js` |
| **Autocomplete de Endereço** | `data-address-cep`, `data-address-street`, `data-address-group` | `address-autocomplete.js` |
| **DataTable e CSV** | `data-datatable`, `data-datatable-search`, `data-datatable-filter`, `data-datatable-sort`, `data-datatable-reset`, `data-datatable-export` | `datatable.js` |
| **Editor White-Label** | `data-remove-brand-asset`, `data-vtx-theme-editor`, `data-preset-key` | `theme-editor.js` |

---

## 3. Contratos Django

### 3.1 Blocos Obrigatórios de Templates Base

- **`vettryx_ui/base.html`:** `title`, `page_title`, `extra_css`, `sidebar_brand`, `sidebar_nav`, `topbar_actions`, `content`, `modals`, `extra_js`
- **`vettryx_ui/auth_base.html`:** `title`, `extra_css`, `auth_title`, `auth_subtitle`, `auth_content`, `auth_footer`, `extra_js`

### 3.2 Template Tags (`{% load vettryx_ui %}`)

- `{% vettryx_badge label variant="neutral" %}`
- `{% vettryx_kpi title value subtitle="" trend="" trend_variant="neutral" %}`
- `{% vettryx_field bound_field help_text="" show_label=True %}`
- `{% vettryx_datatable table_id columns rows empty_message=... searchable=True exportable=True csv_filename="dados.csv" %}`

### 3.3 Settings Django Suportadas

- `VETTRYX_UI_THEME_RESOLVER`: caminho pontilhado (`str`) ou `callable(request) -> BrandTheme | None` para resolução multi-tenant.
- `VETTRYX_UI_THEME_CSS_MAX_AGE`: inteiro em segundos para o header `Cache-Control` do endpoint `/theme.css` (padrão `300`).
- `VETTRYX_UI_NAVIGATION`: lista de itens da sidebar injetados pelo context processor `ui_navigation`.
- `VETTRYX_UI_APP_TITLE`: título padrão da aplicação (padrão `"VETTRYX Tech"`).

### 3.4 Rotas Nomeadas (`app_name = "vettryx_ui"`)

- `vettryx_ui:theme_css` → `/theme.css`
- `vettryx_ui:theme_api` → `/api/v1/theme/`
- `vettryx_ui:theme_palette_api` → `/api/theme/palette/`
- `vettryx_ui:theme_settings` → `/settings/theme/`
- `vettryx_ui:theme_reset` → `/settings/theme/reset/`
- `vettryx_ui:theme_asset_delete` → `/settings/theme/assets/<asset_field>/delete/`
- `vettryx_ui:theme_asset_delete_json` → `/settings/theme/assets/delete/`

### 3.5 Exports Python Públicos (`vettryx_ui_core`)

Disponíveis diretamente via `from vettryx_ui_core import ...`:

- `__version__`
- `BrandTheme`
- `resolve_brand_theme`
- `audit_palette_wcag`
- `VettryxDataTableMixin`

## Papéis da interface (v1.2.0)

- `BrandTheme.palette` aceita de 1 a 20 cores. Cada item salvo tem `id`, `name` e `hex`. Listas de HEX e itens com `role` continuam aceitos. Preserve o ID ao renomear, editar ou reordenar uma cor.
- `BrandTheme.role_map` associa `primary`, `accent`, `secondary`, `surface` e `muted` a `"default"` ou a uma referência como `{"color_id": "oceano", "level": "700"}`. Os tons aceitos são `base`, `100`, `200`, `300`, `500` e `700`.
- `build_theme_tokens(palette, role_map=None)` mantém a leitura das três primeiras cores quando o mapa está vazio. Fundo e textos secundários permanecem neutros até receberem uma referência explícita. Em mapas preenchidos, papéis ausentes e referências removidas usam os padrões oficiais.
- `GET /api/v1/theme/` preserva `palette` como lista de HEX. Cada coluna de `matrix` inclui `id` e `label`. A resposta inclui `role_map` e `wcag_audit` com `standard`, `passed`, `checks` e `warnings`. Avisos de contraste permitem salvar o tema.

## Aplicativo instalável e modo offline (v1.4.0)

A instalação e o modo offline são optativos. O processador `brand_theme` expõe `pwa_config` com `enabled`, `offline_enabled`, `short_name`, `theme_color`, `scope` e `sw_url`.

| Setting | Padrão | Uso |
| --- | --- | --- |
| `VETTRYX_UI_PWA_ENABLED` | `False` | Habilita manifesto, ícones e metadados |
| `VETTRYX_UI_PWA_APP_ID` | `"/"` | Identidade estável da instalação |
| `VETTRYX_UI_PWA_SHORT_NAME` | `""` | Usa até 24 caracteres de `BrandTheme.name` quando vazio |
| `VETTRYX_UI_PWA_START_URL` | `"/"` | Caminho inicial dentro do escopo |
| `VETTRYX_UI_PWA_SCOPE` | `"/"` | Escopo do manifesto e do Service Worker |
| `VETTRYX_UI_PWA_CACHE_PREFIX` | Derivado do ID | Prefixo normalizado com sufixo calculado pelo ID e escopo |
| `VETTRYX_UI_PWA_OFFLINE_ENABLED` | `False` | Habilita o registro do worker e a página offline quando a instalação está ativa |

Configure ID, URL inicial e escopo como caminhos locais absolutos, sem consulta nem fragmento. Use HTTPS em produção e escopos separados para aplicações na mesma origem.

| Rota no namespace `vettryx_ui` | Caminho padrão | Disponibilidade |
| --- | --- | --- |
| `pwa_manifest` | `/manifest.webmanifest` | Instalação |
| `pwa_icon` | `/pwa/icons/<int:size>.png` | Instalação, com tamanho 180, 192 ou 512 |
| `pwa_icon_maskable` | `/pwa/icons/maskable-512.png` | Instalação |
| `pwa_service_worker` | `/sw.js` | Instalação e modo offline |
| `pwa_offline` | `/offline/` | Instalação e modo offline |

As rotas aceitam GET e HEAD e retornam 404 quando desativadas. O manifesto usa as cores resolvidas do tema. Os ícones priorizam favicon, logo clara, logo escura e PNG oficial, nessa ordem.

O worker armazena apenas a página pública offline e os CSS e JS dela sob `/static/vettryx_ui/` na mesma origem. Sirva esses arquivos publicamente nesse caminho para manter apresentação e botão de nova tentativa sem rede. O fallback atende navegações GET quando a conexão falha. Respostas HTTP de erro são preservadas.

Desativar o registro impede novas instalações do worker. Para retirar um worker já instalado, planeje o cancelamento do registro no mesmo escopo antes de remover o endpoint.

## Painel BI (v1.5.0)

Carregue Chart.js 3 ou 4 globalmente antes da inicialização de `bi-dashboard.js`.
Sem a biblioteca, o botão **Ver dados** continua disponível.

```django
{% load vettryx_ui %}
{% vettryx_bi_board "sales" metrics_url drilldown_url preferences_url reset_url widgets "Vendas" %}
```

Use URLs da mesma origem. O servidor deve autorizar cada consulta e alteração
para o usuário atual. As URLs de leitura identificam o painel.

- `widgets` é a lista ordenada do catálogo, incluindo os itens desativados.
  Cada item tem `id` textual único, `title`, `enabled` (padrão verdadeiro),
  `type` (`bar` por padrão, `horizontalBar`, `line`, `doughnut` ou `pie`),
  `days` (7, 30 por padrão, 90 ou 365) e `width` (`half` por padrão ou `full`).
- GET em `metrics_url` recebe `metric` e `days` por gráfico ativo e retorna
  `{"labels":["Sul"],"values":[12]}` com listas de mesmo tamanho.
- GET em `drilldown_url` recebe também `label`, vazio para todos os segmentos.
  Retorne `{"columns":[{"key":"name","label":"Nome"}],"rows":[{"name":"Ana"}]}`.
  A contagem e o CSV usam todos os registros recebidos.
- POST JSON em `preferences_url` recebe `board_id` e `widgets` na ordem escolhida,
  sem os títulos. POST JSON em `reset_url` recebe apenas `board_id`.
  Forneça o cookie `csrftoken` ou a meta `csrf-token` para o cabeçalho
  `X-CSRFToken`. Responda com sucesso 2xx sem redirecionamento.
  O painel recarrega a página para obter as preferências persistidas.

## Material Symbols Outlined na web e no PDF (1.9.0)

Use a classe `.material-symbols-outlined` com a ligadura abaixo. Marque ícones decorativos com `aria-hidden="true"` e forneça um nome acessível ao botão. A fonte local é distribuída pelo pacote `material-symbols` 0.51.0 sob Apache 2.0.

| Ação | Ligadura |
| --- | --- |
| Novo | `add` |
| Editar | `edit` |
| Remover/Excluir | `delete` |
| Detalhes | `visibility` |
| Voltar | `arrow_back` |
| Salvar | `save` |
| Limpar filtros | `filter_alt_off` |
| Visualizar PDF | `picture_as_pdf` |
| Baixar PDF | `download` |
| Primeira página | `first_page` |
| Página anterior | `chevron_left` |
| Próxima página | `chevron_right` |
| Última página | `last_page` |

## Listagens AJAX (1.9.0)

Adicione `data-datatable-ajax` ao contêiner com ID único. Mantenha o formulário GET `.vx-filter-bar` ou `.vx-datatable-toolbar` fora do bloco `data-datatable-results`, ambos dentro do contêiner. Use campos nomeados, um link `.vx-filter-clear` para a URL limpa e um botão de envio para navegação sem JavaScript.

O formulário usa a URL atual. Texto e busca aguardam 500 ms. Seleções e datas completas disparam imediatamente. Datas nativas conservam o valor ISO. Para exibir DD/MM/AAAA, use `type="text"` e `data-mask="date"`.

Retorne HTML completo ou o bloco `data-datatable-results` com tabela e paginação ao receber `X-Requested-With: XMLHttpRequest`. Inclua o bloco também para resultados vazios. Use `th a[data-sort]` com o nome do campo ou `th a.sort-link` com `order_by` no link. Forneça um href funcional e configure `allowed_ordering` no `VettryxDataTableMixin`. O prefixo `-` indica ordem decrescente.

Inclua `vettryx_ui/includes/pagination.html` com `page_obj` e `request`. Se fornecer `query_string`, preserve os filtros, a ordenação e `records_per_page`, excluindo `page`. O mixin respeita `paginate_by` e aceita 10, 20, 50 ou 100 registros por página.

## Recursos PWA da versão 1.10.0

O manifesto aceita VETTRYX_UI_PWA_SHORTCUTS (lista de objetos com name, short_name,
description, url e icons opcional) e VETTRYX_UI_PWA_SHARE_TARGET (objeto com action,
method, enctype e params). O consumidor implementa a rota de destino.

Para push, instale vettryx-ui-core[push], execute migrate e habilite
VETTRYX_UI_PWA_ENABLED e VETTRYX_UI_PWA_OFFLINE_ENABLED em HTTPS.
Defina VETTRYX_PWA_VAPID_PUBLIC_KEY (base64url), VETTRYX_PWA_VAPID_PRIVATE_KEY
(privada no servidor) e VETTRYX_PWA_VAPID_SUBJECT (mailto de contato).
Use um botão data-vx-push-toggle e chame
send_push_to_user(user, title, body, url="/", badge_count=None) de vettryx_ui_core.push.
O envio aceita FCM, Mozilla, Apple e Windows. O clique aceita apenas URLs da origem.
A API autenticada usa GET em /pwa/push/public-key/ para chave e CSRF e POST JSON com
CSRF em /pwa/push/subscribe/ e /pwa/push/unsubscribe/ para inscrição e cancelamento.
Em dispositivos compartilhados, cancele a inscrição antes de sair da conta.

window.VettryxPWA expõe setBadge(count), clearBadge() e
shareOrWhatsApp({ title, text, fileUrl, fileName, phone, fallbackUrl }).
Use um link compartilhável no fallback. A chamada deve partir de uma ação do usuário.
Em botões, data-vx-geolocate usa seletores CSS data-lat-target e data-lng-target.
data-vx-camera usa data-preview-target para uma imagem e data-file-name para o nome
do campo de arquivo (photo por padrão). Coloque o botão dentro do formulário.

Marque formulários POST locais com data-vx-offline-form. Ao enviar sem conexão,
o navegador armazena campos e arquivos em IndexedDB por usuário autenticado.
Evite dados sensíveis em dispositivos compartilhados. O armazenamento local persiste
após logout. A fila requer o contexto request e uma página com formulário marcado.
Ao reconectar, a fila verifica a conta e renova o CSRF antes de cada POST multipart.
Implemente deduplicação por Idempotency-Key e responda HTTP 204 ou 2xx com JSON
{"ok": true}. Redirecionamentos, HTML ou erros mantêm o item para nova tentativa
e interrompem o lote. O cache do Service Worker continua limitado à página offline
pública e aos estáticos autorizados.
