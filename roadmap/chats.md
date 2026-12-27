# Painel de chats web

**Status (27/12/2026): implementado em `chat-panel.patch`; falta usar com os sites de verdade.**
Ficaram de fora o microfone e o modo dividido. Ideia vinda do Zendia
([`ideias.md`](ideias.md#5-zendia)). O que depende dos sites está em [A confirmar](#a-confirmar-antes-de-começar).

ChatGPT, Claude, Gemini e outros abertos ao lado da página, sem ocupar uma guia, cada um com sua
própria sessão.

**Por que, se já existe o kAIri?** O kAIri exige um agente instalado (Claude Code, Codex ou
Antigravity) e age nas guias. O painel serve a quem só tem a conta no site. Ele não lê páginas
nem age: só recebe o texto que o usuário mandar.

## Como funciona para o usuário

1. Um atalho ou o botão no rodapé da sidebar abre o painel à direita, sobre a página, com o
   mesmo visual do chat do kAIri.
2. Na primeira vez, uma lista de serviços. Nada carrega até o usuário escolher um.
3. No topo do painel: seletor de serviço, voltar, recarregar, nova conversa e fechar.
4. Com texto selecionado, o menu de contexto oferece "Enviar para o ChatGPT" (o último serviço
   usado), com Perguntar, Resumir, Explicar e Traduzir. O texto entra no campo do chat e
   **quem aperta Enter é o usuário**.
5. Trocar de guia mantém o painel aberto. Fechar esconde; reabrir volta à mesma conversa.

## Decisões

| Questão | Escolha | Por quê |
|---|---|---|
| Sessão | Isolada por serviço, por padrão | O chat não vê os cookies da navegação, nem um serviço os do outro. O custo é entrar na conta de novo. |
| Usar a sessão normal | Opção por serviço | Para quem já está conectado e prefere não repetir o login. |
| Envio do texto | Inserir no campo, sem enviar | Parâmetros como `?q=` variam por site, põem o texto na URL e podem enviar sozinhos. |
| Posição | Flutuante na v1; encaixado, com a página encolhendo, na v2 | A flutuante reaproveita a geometria do kAIri. A encaixada mexe no layout do card, do split view e do modo compacto. |
| kAIri e chats juntos | Um fecha o outro | Ocupam o mesmo lugar. |
| Janela anônima | Sem painel | Mesma regra do kAIri. |
| Extração da página inteira | Fora da v1 | Só vai o texto selecionado, então fica claro o que sai do navegador. |

## Serviços

ChatGPT, Claude, Gemini, Perplexity, Copilot, Grok, DeepSeek e Kimi, mais endereços do usuário
(só `https`). A lista embutida guarda `id`, nome, URL inicial e ícone local: buscar o favicon
antes da escolha já seria uma conexão com o serviço.

## Arquitetura

Tudo num `patches/sora/chats.patch`, no fim da `series`.

| Peça | Onde | O que faz |
|---|---|---|
| Serviços e prefs | `chrome/browser/sora/chats/sora_chats.{h,cc}` | Lista embutida, endereços do usuário, validação da URL, montagem do texto de cada comando. Com testes unitários. |
| Painel | `chrome/browser/ui/views/sora_chats/sora_chats_panel.{h,cc}` | Um por janela. Widget filho com sombra, cabeçalho em Views e um `WebView` por serviço aberto. |
| Atalho e botão | `chrome_command_ids.h`, `chrome_action_id.h`, `browser_actions.cc`, `browser_command_controller.cc`, `sora_keyboard_shortcuts.cc` | `IDC_SORA_CHATS`. Precisa da ação registrada, senão o comando não roda (ver `command-fixes.patch`). |
| Menu de contexto | `render_view_context_menu.cc` | Submenu ao lado de "Perguntar ao kAIri". |
| Configurações | `appearance_page.html.ts` | Escolher serviços, sessão, esconder o item do menu, limpar dados. |

### O que já existe e dá para reaproveitar

- **Painel:** `SoraKairiBar` (`kairi-core.patch`) já posiciona um widget filho sobre a guia ativa
  e acompanha troca de guia e redimensionamento. Extrair a parte comum só se ficar mais simples
  que repetir.
- **Foco:** o widget precisa ser ativável e abrir com `ShowInactive()`, como em
  `child-widget-focus.patch`; com `Activatable::kNo` o teclado não chega à página.
- **Isolamento:** `SiteInstance::CreateForFixedStoragePartition`, como `CreateSpaceSiteInstance`
  (`workspace-creator.patch`), com domínio próprio, `sorachat`, e o `id` do serviço como nome.
  Não usar `soraspace`: `GetSpaceIsolation` tomaria o chat por um espaço isolado.
- **Limpar dados:** a mesma sequência de `ClearSpaceDataIfUnused` (`space-cleanup.patch`).
- **Página fora de uma guia:** o `GlanceController` (`glance.patch`, `glance-polish.patch`) já
  resolve delegate, tab helpers e diálogos de JS para um `WebContents` assim.
- **Backup:** prefs `sora.chats.*` entram sozinhas no `settings-backup.patch`.

### Prefs

| Pref | Conteúdo |
|---|---|
| `sora.chats.services` | Serviços visíveis e sua ordem, com os endereços do usuário |
| `sora.chats.last` | Último serviço usado |
| `sora.chats.shared_session` | Serviços que usam a sessão normal |
| `sora.chats.context_menu` | Mostrar o item no menu (ligado) |

### Navegação e login

- Um link para fora do serviço abre numa guia normal da janela.
- Redirecionamentos de login ("Entrar com o Google") ficam no painel, na mesma partição.
- Uma janela de login aberta por `window.open` precisa manter o `opener` e a partição. Ela abre
  como popup, não como guia: uma guia seria restaurada na sessão normal.
- A regra que separa link de login é a parte mais delicada. Ponto de partida: só um clique em link
  com destino a outra origem e nova guia sai do painel; navegação no próprio quadro fica.

### Envio do texto

1. Se a página ainda carrega, espera terminar.
2. Um script em mundo isolado procura o maior campo editável visível e lhe dá foco, sem seletores
   por site.
3. O texto entra como edição do usuário, pelo mesmo caminho do "Colar à força"
   (`force-paste.patch`), sem sobrescrever a área de transferência.
4. Sem campo (tela de login, site mudou), o painel mostra "Não achei o campo do chat" com um botão
   **Copiar texto**.

O texto só é inserido se a origem ainda for a do serviço escolhido, conferida logo antes. Nunca
numa página de login ou de terceiros.

### Memória

O `WebContents` nasce no primeiro uso. Escondido por 30 minutos, é destruído, guardando a URL para
reabrir na mesma conversa. Não descarregar se houver áudio, microfone em uso ou texto não enviado.

## Etapas

| # | Entrega | Pronto quando |
|---|---|---|
| 1 | Painel com um serviço, isolado, com atalho | Dá para entrar na conta, conversar, fechar e reabrir na mesma conversa, e o login sobrevive a reiniciar o Sora |
| 2 | Lista de serviços, seletor, endereços do usuário, botão na sidebar | Dois serviços abertos não compartilham cookies |
| 3 | Seleção → chat | O texto entra no campo dos serviços da lista, sem enviar |
| 4 | Configurações, limpar dados, descarregar por tempo, strings com pt-BR | Limpar dados sai da conta daquele serviço e de nenhum outro |
| 5 (v2) | Painel encaixado e largura ajustável | Funciona com split view e modo compacto |

As etapas 1 a 4 são a v1, tamanho **M**. A etapa 1 vem primeiro porque testa o maior risco, o login.

## Testes

- **Unitários** (`sora_unittests`): validação de URL (recusa `http`, `chrome://`, `file://`),
  texto de cada comando, leitura das prefs.
- **No navegador** (`sora_browsertests`, com servidor local, sem os sites reais): cookies isolados
  entre serviços e da navegação; popup de login na mesma partição; texto inserido e não enviado;
  texto recusado quando a origem mudou; limpar dados; sem painel em janela anônima; a ferramenta
  `tabs` do kAIri não lista o painel.
- **À mão, em cada serviço:** login por e-mail e pelo Google, anexar arquivo, microfone, baixar
  arquivo, copiar resposta, Esc e Ctrl+F.

## A confirmar antes de começar

- [ ] **Login do Google e passkeys** num `WebContents` fora de uma guia. O Google recusa
  navegadores embutidos; aqui o motor é o mesmo das guias, mas só o teste diz.
- [ ] **uBlock Origin** sem uma guia: se filtra e se quebra algum serviço.
- [ ] **Arquivo, microfone, download e pedidos de permissão:** quais dependem de `TabFeatures` e
  precisam de tratamento no delegate, como aconteceu no Glance.
- [ ] **Termos de uso** de cada serviço quanto a abrir o site num painel.
- [ ] **Atalho:** sugestão Ctrl+Shift+K, se estiver livre na `accelerator_table.cc` da versão atual.
- [ ] **Inserção do texto** nos editores ricos de cada site.

## Riscos

- **O login falha no painel.** Sem ele não há função. Saída: usar a sessão normal, com o login
  feito numa guia.
- **Os sites mudam.** Sem seletores por site, o que quebra é a inserção, e resta copiar o texto.
- **Privacidade.** O texto selecionado vai para um terceiro. O menu diz o nome do serviço, e nada é
  enviado sem o Enter do usuário.
- **Manutenção.** O patch toca o menu de contexto e a tabela de comandos, que mudam a cada versão
  do Chromium. O resto fica em arquivos novos.
