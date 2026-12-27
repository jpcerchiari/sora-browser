# Ideias de outros navegadores

Funções de quatro navegadores que valeria trazer para o Sora. Ficaram de fora o que o Sora já
tem e o que já está em [`README.md`](README.md) (o que falta em compact mode, essentials,
workspaces, split view, pastas e Glance).

Analisado em 22/11/2026, a partir dos clones mais recentes de cada repositório.
As do Zendia, na [seção 5](#5-zendia), entraram em 27/12/2026, lidas do site.

## Andamento

| Ideia | Situação |
|---|---|
| Voltar fecha a guia, congelamento infinito, economia de memória | Feito: `chromium-defaults.patch` |
| Copiar URL (Ctrl+Shift+C) | Feito: `copy-url-shortcut.patch` (usa o `IDC_COPY_URL` do Chromium, com o aviso "Link copiado") |
| Restauração preguiçosa | Feito: `lazy-session-restore.patch` |
| Global Privacy Control | Feito: `global-privacy-control.patch` (sempre ligado, como no Zen) |
| Fechar guias acima, Descarregar guia | Feito: `tab-menu-items.patch` (do menu de guias do Firefox e do Zen) |
| Shift + clique direito abre o menu do navegador | Feito: `shift-context-menu.patch` (o site ainda recebe o evento, mas não pode cancelá-lo) |
| Guia fixada volta à URL fixada | Feito: `pinned-tab-reset.patch` ("Redefinir guia fixada" e "Substituir URL fixada pela atual" no menu da guia, como no Zen; falta o botão de reset no lugar do fechar, que é visual) |
| Menos avisos e infobars | Feito: `quieter-ui.patch` (sem infobar de navegador padrão, fixar na barra de tarefas e PDF na abertura, e sem as bolhas de dica de recurso; avisos legais e alertas continuam) |
| Colar à força | Feito: `force-paste.patch` ("Colar à força" no menu de campos editáveis; insere o texto sem disparar o evento de colar) |
| Importar do Zen | Feito: `zen-import.patch` (o Zen aparece primeiro em "Importar favoritos e configurações": histórico, favoritos, senhas e formulários pelo importador do Firefox, e os espaços viram workspaces com suas guias, e os essentials, guias fixadas; ficam de fora temas, pastas, split view e o histórico de voltar das guias) |
| Ctrl+Tab em ordem MRU | Fora: o Zen mantém a ordem da lista (o `browser.ctrlTab.sortByRecentlyUsed` do Firefox fica desligado) |
| Shield de navegação e copiar link limpo | Feito: `link-shield.patch` (tira parâmetros de rastreio e desembrulha redirecionamentos antes de carregar; "Copiar endereço do link" copia limpo; confirmado com servidor local) |
| Abrir guias novas ao lado da ativa | Feito: `new-tab-position.patch` (opção em Configurações → Aparência, desligada por padrão) |
| Bangs | Feito: `bangs.patch` (`!yt gato` ou `gato !yt`, uns 60 bangs populares; a lista completa do DuckDuckGo ficaria para depois) |
| Roteamento de espaço | Feito: `workspace-routes.patch` ("Sempre abrir example.com neste espaço" no menu da guia; vale para guias novas) |
| Abrir a barra de endereço de qualquer app | Feito: `global-hotkey.patch` (Ctrl+Alt+Espaço) |
| Proteção contra fingerprinting | Parte feita: `fingerprint-noise.patch` (ruído do Bromite sempre ligado em retângulos, texto e pixels do canvas; falta áudio e `hardwareConcurrency`) |
| uBlock Origin embutido | Feito: `ublock-origin.patch` (1.77.0, como extensão de componente, como no Helium; vem pelo `downloads.ini` e entra no zip e no instalador; confirmado no out\Dev: compila as listas de filtro no perfil) |
| Menos RAM que o Chrome | Feito: `tab-unloading.patch` (guias inativas descarregam em 30 min no modo Equilibrado, 10 no Máximo, em vez de 4 h). Medido com `sora/tools/measure_memory.ps1`, 10 sites: Chrome 1.436 MB, Sora 1.170 MB, Sora com uBlock 1.079 MB, Sora com só a guia ativa carregada 142 MB. V8 lite, modo low-end e limite de GPU não mudam nada; isolamento de sites parcial economizaria ~12% com custo de segurança (não feito) |
| Boas-vindas na primeira execução | Feito: `welcome-page.patch` (importar, navegador padrão, buscador, bloquear anúncios e essentials, como no Zen; o uBlock ganhou uma opção para desligar em Configurações → Aparência) |
| Modo escuro forçado nos sites | Já existe: `chrome://flags/#enable-force-dark` (um botão por site seria outro trabalho) |
| Atalhos de teclado personalizáveis | Feito: `keyboard-shortcuts.patch` (Configurações → Aparência → Atalhos de teclado, 18 comandos; Ctrl+T/W/N não dá para digitar no campo, porque o navegador os segura) |
| Barra de progresso | Feito: `load-bar.patch` (só no modo compacto, onde nada mais mostra que a página carrega) |
| Comandos na barra de endereço | Feito: `address-bar-commands.patch` (com `>` lista só comandos; sem ele, até dois depois do primeiro resultado) |
| Toast "Guia fechada · Reabrir" | Feito: `closed-tab-toast.patch` (dá para desligar em Configurações → Aparência) |
| Renomear guia | Feito: `rename-tab.patch` (duplo clique no título ou menu da guia; o nome volta com a sessão) |
| Controles de mídia na sidebar | Feito: `media-bar.patch` (para a guia que toca fora da tela) |
| Painel de chats web | Feito: `chat-panel.patch` (plano e o que falta em [`chats.md`](chats.md)) |
| Janela pequena | Feito: `little-window.patch` (desligada por padrão; Configurações → Aparência) |
| Biblioteca | Feito: `library.patch` (downloads, favoritos e histórico com uma busca só, no lugar de Downloads no rodapé; mídia fica em `media-bar.patch` e os espaços, no rodapé) |
| Tradução local | Feito: `translate.patch` (Bergamot e os modelos do Firefox, tudo no computador; baixa cada idioma uma vez, depois de perguntar. Não usa a API do Chromium, que depende de componentes do Google. Falta: iframes, continuar traduzindo ao mudar de página e oferecer sozinho) |
| Boosts | Parte feita: `zap.patch` (esconder elementos; faltam o CSS próprio e o filtro de cor) |
| Sync, mods da comunidade, live folders | Fora: pedem um servidor, uma UI em CSS e as pastas de guias, nessa ordem |

Até o Boas-vindas, tudo isso compila no `out\Dev`. A GPC foi confirmada no navegador (o servidor recebe `Sec-GPC: 1`); o resto ainda falta testar na tela.

## Os quatro repositórios

| Repositório | O que é | O que serve para o Sora |
|---|---|---|
| [zen-browser/desktop](https://github.com/zen-browser/desktop) | Firefox com a UI do Zen, a referência visual do Sora. | As funções em si. O código é JS/CSS do Gecko e não dá para portar, só reimplementar. |
| [imputnet/helium](https://github.com/imputnet/helium) | ungoogled-chromium com patches próprios, no Chromium 158.0.8127.36 (o Sora está no 157.0.8103.78). | **A fonte mais barata.** Mesma base e mesmo formato de patch: muita coisa entra quase direto. Licença GPL-3.0 (veja abaixo). |
| [driceroland/Search](https://github.com/driceroland/Search) | Navegador para macOS em Swift/WebKit, com ideias do Arc. ~42 mil linhas, MIT. | Ideias bem acabadas e documentadas (um arquivo por função). Código não aproveitável. |
| [JMJAJ/yet-another-browser](https://github.com/JMJAJ/yet-another-browser) ("brxswer") | Navegador mínimo em Rust/Slint sobre CEF ou WebView2, focado em bloquear telemetria. MIT. | O "shield" em camadas: tirar parâmetros de rastreio, desembrulhar redirecionamentos e falsificar beacons. |

> **Licença do Helium.** Os patches do Helium são GPL-3.0. Copiar um deles deixa o código
> derivado sob GPL-3.0, e o Sora hoje segue a BSD do ungoogled-chromium. Os itens de **1 linha**
> abaixo não chegam a ser código (só ligam uma feature que já existe no Chromium). Nos maiores,
> decida antes: aceitar a GPL nesses arquivos, ou ler o patch para entender e escrever o seu.

Tamanho: **XS** ≈ uma linha ou um flag · **P** < 300 linhas · **M** 300–1500 · **G** mais que isso
ou um modelo novo.

---

## 1. Quase de graça: features que o Chromium já tem, desligadas

Conferidas no `build/src` do Sora: todas existem e estão `DISABLED_BY_DEFAULT`.

| Ideia | Onde existe | Como fazer no Sora | Tam. |
|---|---|---|---|
| **Voltar fecha a guia aberta por um link** e devolve à guia que a abriu | Helium `core/enable-back-to-opener`; Zen `zen.tabs.close-on-back-with-no-history`; Search (pedido #921) | `kBackToOpener` → `ENABLED_BY_DEFAULT` em `chrome/browser/ui/tabs/features.cc:43` | XS |
| **Congelar guias em segundo plano** sem limite de quantidade | Helium `core/infinite-tab-freezing` | `kInfiniteTabsFreezing` → enabled em `components/performance_manager/features.cc:238` | XS |
| **Economia de memória ligada por padrão** | Helium `core/memory-saving-by-default`; Search `Sleep.swift` ("guias que você não usa vão dormir") | Default da pref em `components/performance_manager/user_tuning/prefs.cc` | XS |
| **Modo escuro forçado para sites sem tema escuro** | Search `Dusk.swift` | `kForceWebContentsDarkMode` já existe (`about_flags.cc:6356`). Falta só um botão por site, ou deixar como flag | XS–M |

## 2. Pequenas, portáveis do Helium

| Ideia | Onde existe | Notas | Tam. |
|---|---|---|---|
| **Ctrl+Tab na ordem de uso recente (MRU)** | Helium `core/tab-cycling-mru` (+ `brave/tab-cycling-mru-impl`); Zen `zen.tabs.ctrl-tab.*` | 131 linhas, 9 arquivos. O Zen ainda pula os essentials e as guias não carregadas, e vale copiar isso também. | P |
| **Copiar URL** no menu da guia e em **Ctrl+Shift+C** | Helium `core/copy-url-tab-context-menu`; Zen `cmd_zenCopyCurrentURL`; Search ⇧⌘C | Com a barra de endereço escondida, é o jeito rápido de pegar o link. | P |
| **Copiar link limpo** (sem `utm_*`, `fbclid`, `gclid`…) | Search `CleanLink.swift`; brxswer `shield/params.rs` | O Search mantém de propósito uma lista curta e nunca mexe em URL assinada. Dá para reaproveitar a lista do brxswer. | P |
| **Hibernar guia** e **silenciar guia** no menu da guia | Helium `core/hibernate-tab-context-menu`, `core/mute-tab-context-menu` | 267 linhas. Combina com o descarte de guias que o Sora já desenha a 50%. | P |
| **Fechar guias à esquerda** (acima, nas guias verticais) | Helium `core/close-tabs-to-left` | Com guias verticais, o rótulo vira "acima". | P |
| **Abrir guias novas ao lado da ativa** (opção) | Helium `core/open-new-tabs-next-to-active-tab-option` | | P |
| **Barra de progresso de carregamento** na barra de endereço | Helium `ui/progress-bar`; Search (pedido #443, "nada indica que a página carrega com a coluna escondida") | Importante no Sora: o compact mode esconde o throbber. | P |
| **Indicador de zoom opcional** e **mais níveis de zoom** | Helium `ui/page-zoom-indicator`, `ui/add-more-zoom-presets` | O Zen esconde o ícone de zoom, e o Sora também (`omnibox-idle.patch`). Isso deixaria a escolha para o usuário. | P |
| **Colar à força** quando o site bloqueia colar | Helium `core/force-paste-action` | Item no menu de contexto. | P |
| **Shift + clique direito** abre o menu nativo mesmo em sites que capturam o clique direito | Helium `core/shift-right-click-context-menu` | Mesmo comportamento do Firefox, e portanto do Zen. | P |
| **Menos avisos e infobars** (navegador padrão, dicas, toasts de update) | Helium `core/disable-annoying-infobars`, `disable-user-education-nags`, `add-default-browser-reject-button`, `disable-update-toast` | Limpa as bolhas do Chrome que não combinam com o visual do Zen. | P |
| **Toast "Guia fechada · Reabrir"** | brxswer (fechar nunca pede confirmação, toast com reabrir, pilha de 25); Helium `ui/toast` (estilo) | O Chromium já tem `ToastController`. | P |
| **Global Privacy Control** (`Sec-GPC: 1` + `navigator.globalPrivacyControl`) | Helium `core/network/global-privacy-control-pref`; brxswer | O tree do Sora não tem a pref. | P |

## 3. Médias: funções de destaque

| Ideia | Onde existe | Como fazer no Sora | Tam. |
|---|---|---|---|
| **Comandos na barra de endereço** ("compact", "novo espaço", "dividir", "copiar URL", "fixar guia"…) | Zen `urlbar/ZenUBGlobalActions.sys.mjs` (≈25 ações); brxswer (sugestões `>` e Ctrl+K, uma tabela de comandos só) | O omnibox do Chromium já tem *actions/pedals* (`components/omnibox/browser/actions/`). Basta um provider que liste os comandos do Sora como `IDC_*`. Combina com a barra flutuante do Ctrl+T. | M |
| **Importar do Zen e do Arc** (workspaces, essentials, guias) | Helium `core/add-zen-importer` (478 linhas), `core/add-arc-importer`; Search `ImportZen.swift`, `ImportArc.swift` | Quem vem do Zen traz os espaços dele. Mapear: espaço → grupo, essential → guia fixada. | M |
| **Restauração preguiçosa da sessão**: guias restauradas só carregam quando você clica | Helium `core/lazy-session-restore` (690 linhas); Search ("guias da última sessão voltam na hora e não custam nada") | Agora o Sora restaura a sessão por padrão (`restore-session.patch`). Com muitas guias, isso pesa na abertura. | M |
| **Renomear guia** (duplo clique no título) | Zen `tabs/ZenTabRenamer.mjs` | Título salvo na sessão como dado extra da guia. | M |
| **Pinned tab volta à URL fixada** e botão "reset" | Helium `core/pins/*` (pin-state, pinned-url, hibernate-on-close, open-links-outside); Zen `restore-pinned-tabs-to-pinned-url` | Já está no roadmap ("Pinned tabs: reset button"). O Helium tem uma implementação completa em Chromium para estudar, incluindo links que saem da guia fixada e abrem fora. | M |
| **Roteamento de espaço**: links de certos sites abrem sempre num workspace | Zen `space-routing/`; Search `SpaceRoutes.swift` (o "Air Traffic Control" do Arc) | Um `NavigationThrottle` que move a navegação para o grupo do espaço. O Helium tem um throttle parecido em `pins/open-links-outside`. | M |
| **Bangs** (`!w gato`, `!yt`) e **palavras-chave** (`yt gato`) | Helium `core/add-native-bangs` (1204 linhas) + `ui/bangs-ui`; Search `Keyword.swift` | As palavras-chave já existem no Chromium ("atalhos de pesquisa de site"). Bastaria pré-cadastrar algumas. Bangs completos são o patch grande do Helium. | XS / M |
| **Controles de mídia na sidebar** (tocando agora, pausar, pular) | Zen `media/ZenMediaController` | Reaproveitar o Global Media Controls do Chromium e desenhar no rodapé da sidebar. Já está no mapa do roadmap. | M |
| **Atalhos de teclado personalizáveis** | Helium `core/custom-keyboard-shortcuts` (2316 linhas) + página de settings; Zen `kbs/` | O Sora acumula atalhos próprios (Alt+1…9, Ctrl+Alt+C…). Grande, mas o Helium já resolveu. | M–G |
| **Bloqueador de anúncios embutido** (uBlock Origin como componente) | Helium `core/ublock-*` (instala como componente, defaults próprios, uncloaking de CNAME); Search `Shield.swift`; brxswer | O ungoogled mantém o MV2 (`extensions-manifestv2.patch`), então o uBO completo funciona. O Helium mostra como empacotar e manter atualizado. | M |
| **Proteção contra fingerprinting** (ruído em canvas, áudio, `hardwareConcurrency`) | Helium `core/noise/*` + `ui/helium-noise-page-info` | ~1000+ linhas com página de info. Privacidade sem trocar de navegador. | M |
| **Shield de navegação**: tirar parâmetros de rastreio *antes* de carregar e desembrulhar `google.com/url?q=` | brxswer camada P (`shield/params.rs`, com proteção contra loop de 3 redirecionamentos) | `NavigationThrottle` que reescreve a URL. Mesma lista do "copiar link limpo". | M |
| **Animação de download** (o arco até o botão de downloads) | Zen `downloads/zen-download-arc-animation.css` | O Sora já tem animação em arco no Glance. Dá para reaproveitar. | P–M |
| **Captura de parte da página** | Helium `core/enable-screenshots` (liga o recurso do Chromium); Search `Snap.swift` | Começa como flag, ver o que o 157 tem. | XS–M |

## 4. Grandes, para depois

| Ideia | Onde existe | Por que é grande | Tam. |
|---|---|---|---|
| **Boosts**: CSS próprio por site, filtro de cor e "Zap" (clique num elemento e ele some de vez naquele site) | Zen `boosts/` (editor, Zap bar, compartilhar boost); Search `SiteStyles.swift`, `Curtain.swift` (o seletor é injetado antes do primeiro frame) | Picker de elemento, gerador de seletor, armazenamento por site e injeção no início do documento (`ContentScript` ou `UserScripts`). | G |
| **Biblioteca** (downloads, histórico, espaços, mídia num painel só) | Zen `library/` | Já está no roadmap (substituir Downloads no rodapé). | G |
| **Live folders** (pasta preenchida por RSS ou releases do GitHub) | Zen `live-folders/` (providers RSS e GitHub); Search `LiveFolders.swift` | Depende das pastas de guias fixadas, que ainda não existem. | G |
| **Janela pequena** para links vindos de outros apps (ler e fechar, ou "abrir no Sora") | Zen `little-window/`; Search `Little.swift` | No Chromium dá para partir de uma janela `TYPE_POPUP` com uma barra própria. | M–G |
| **Trocar de espaço com gesto** (dois dedos no touchpad, botões laterais do mouse) | Zen `spaces/ZenSpacesSwipe.mjs`; Search `SpaceSwipe.swift` | O roadmap só cita Ctrl + roda. O gesto exige ler o scroll horizontal da sidebar com animação. | M |
| **Ctrl+Tab visual** com miniaturas das guias, em ordem MRU | Search `TabSwitcher.swift` | Depende do MRU (seção 2). As miniaturas vêm do `ThumbnailTabHelper`. | G |
| **Sync criptografado sem conta Google** | Helium `core/sync/*` (vault com criptografia, provider por extensão); Search `ICloudSync.swift` | Muito código, e o ungoogled tira o sync do Google. | G |
| **Tradução local** | Helium `core/translate/*` (provider próprio); Search `Translate.swift` (no aparelho) | O ungoogled desliga o tradutor do Google. Ver se a API de tradução no dispositivo do Chromium 157 serve. | G |
| **Abrir a barra de endereço de qualquer app** (atalho global, como o Spotlight) | Search `Launcher.swift`; Zen `kbs/ZenGlobalShortcuts` | Hotkey global no Windows (`RegisterHotKey`) que traz a janela com a barra flutuante do Ctrl+T. | M |
| **Mods/temas da comunidade** | Zen `mods/` (marketplace de CSS) | No Chromium a UI não é CSS. Só daria com temas de cor, não com mods de layout. | G |

## 5. Zendia

[Zendia](https://zendiabrowser.vercel.app/?v=2) (v0.2.6, BSD-2-Clause,
[código](https://github.com/Planckify-Labs/zendia-desktop)) é um navegador no estilo do Zen
sobre o motor Ladybird, com a interface em Rust (Freya). Código não aproveitável no Chromium, só
as ideias. Analisado em 27/12/2026 pelo texto do site; o navegador não foi testado nem o código
lido. Os tamanhos são estimativas.

| Ideia | No Zendia | Como fazer no Sora | Tam. |
|---|---|---|---|
| **Painel de chats web** | ChatGPT, Claude, Gemini e outros, ou uma URL própria, num painel flutuante, deslizante ou dividido; cada serviço com seus próprios cookies; texto selecionado vai para resumir, explicar ou traduzir | Plano em [`chats.md`](chats.md). Complementa o kAIri para quem não tem um agente instalado. | M |
| **Comandos na barra de endereço** | Barra única (Ctrl+K) que filtra ações de split e de espaço | É a mesma ideia da seção 3, já feita. No Sora, Ctrl+K já é o kAIri: ficaria na barra flutuante do Ctrl+T. | M–G |
| **Página "O que o Sora acessa sozinho"** | Tabela com cada conexão automática, o destino e como desligar | Levantar as conexões reais (atualizador, listas do uBlock, extensões, sugestões de busca) e conferir com captura de rede num perfil novo. Página em `docs/`, com link no README. | P |
| **Aviso de senhas vazadas** | Baixa a lista de vazamentos da Mozilla uma vez por dia e compara no computador | Compensa um pouco a falta do Safe Browsing. É mais uma conexão, então desligado por padrão. Ver antes os termos de uso da lista. | M |
| **Textura e vidro por espaço** | Intensidade do vidro e texturas (grão, areia, jeans, tweed) por espaço | Começar só pelo grão, na cor do espaço. O desfoque real custa GPU. | P–M |
| **Biblioteca** | Downloads, histórico, favoritos e mídia num painel | Já está no [`README.md`](README.md) e na seção 4; serve de referência de design. | G |

**Para depois:** modo Vim que também navega pela sidebar (nas páginas, uma extensão já resolve);
baixar vídeo com corte e SponsorBlock (quebra quando os sites mudam, e há risco com termos de uso
e direitos autorais); torrent nativo; sync criptografado pelo Firefox Sync (ver "Sync
criptografado" na seção 4).

**A verificar antes de tudo:** o Zendia anuncia Widevine funcionando no Spotify. Não há menção a
Widevine nos patches, nas flags nem na documentação do Sora. Testar Spotify e Netflix no Sora; se
falharem, isso passa na frente desta lista.

---

## Por onde eu começaria

1. **Seção 1 inteira**, num patch `sora/chromium-defaults.patch`: voltar fecha a guia,
   congelamento infinito e economia de memória. Três linhas, ganho imediato.
2. **Ctrl+Tab MRU** e **Copiar URL / link limpo**: pequenos e usados todo dia.
3. **Barra de progresso**: no compact mode hoje não há sinal de que a página está carregando.
4. **Restauração preguiçosa**: o Sora restaura a sessão desde o `restore-session.patch`, e
   sem isso cada abertura carrega todas as guias.
5. **Comandos na barra de endereço**: é o que mais lembra o Zen e aproveita a barra
   flutuante do Ctrl+T que acabou de entrar.
6. **Importar do Zen**: deixa quem vem do Zen trocar sem perder os espaços.
7. **uBlock embutido** e **GPC**: privacidade, alinhada com o ungoogled.
