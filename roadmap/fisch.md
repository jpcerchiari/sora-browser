# Fisch no Sora: Fischipedia integrada

**Status (25/11/2026): feito, em `patches/sora/fisch.patch`.** Bang, ferramenta do kAIri (testada contra a wiki real) e item no menu com o Glance. Falta: confirmar robots.txt e termos da Miraheze; o item do menu e o Glance não foram vistos na tela.

A Fischipedia (https://fischipedia.org) é a wiki oficial do Fisch, o jogo de pesca do Roblox, mantida pelos próprios devs. Este plano junta três integrações, a fazer depois do kAIri:

1. Bang `!fisch` na barra de endereço.
2. kAIri especialista em Fisch, lendo a wiki.
3. "Procurar na Fischipedia" no texto selecionado, abrindo no Glance.

Só o domínio oficial `fischipedia.org` é usado: existem cópias da wiki que pedem o login do Roblox.

## O que já foi verificado (24/11/2026)

- **Motor:** MediaWiki hospedado pela Miraheze. Imagens e mídia vêm de `static.wikitide.net`. Não há Cloudflare nem 403.
- **Artigo:** `https://fischipedia.org/wiki/<Título_com_underscores>`.
- **Busca da página:** `https://fischipedia.org/w/index.php?search=<termo>`. Um título exato abre direto o artigo (o "Ir" do MediaWiki); um termo vago mostra a lista de resultados.
- **API:** fica em `https://fischipedia.org/w/api.php`. Em `/api.php` dá 404.
  - Busca: `?action=query&list=search&srsearch=<termo>&format=json`. "Megalodon" deu 944 resultados.
  - Texto puro: `?action=query&prop=extracts&explaintext=1&titles=<Título>&format=json` (extensão TextExtracts). Mantém os títulos das seções e remove templates e infobox.
  - Wikitext: `?action=parse&page=<Título>&prop=wikitext&format=json`. A `{{FishInfobox}}` traz os dados estruturados do peixe.
- **Páginas úteis:** `/wiki/Events`, `/wiki/Fishing_Rods`, `/wiki/Version_History`. Ainda não abri essas três.
- **Licença:** o conteúdo é CC BY-NC-SA 4.0, então citar e linkar a fonte é obrigatório.
- **Pendente:** ler o `robots.txt` e os Termos de Uso, para confirmar se há limite de requisições na API.

## 1. Bang `!fisch`

- **Onde:** em `components/omnibox/browser/sora_bangs.cc` (de `bangs.patch`), adicionar `!fisch` e o atalho `!fp`, apontando para `https://fischipedia.org/w/index.php?search={query}`.
- **Por que essa URL:** com um título exato, ela cai direto no artigo; com um termo vago, mostra a lista de resultados.
- **Teste:** um caso a mais em `sora_bangs_unittest.cc`.
- **Patch:** cabe dentro do próprio `bangs.patch`, ou num `fisch.patch` pequeno se for melhor manter separado.

## 2. kAIri especialista em Fisch

Uma ferramenta nova, `fischipedia`, no servidor MCP do Sora (`kairi_mcp.cc` e `kairi_tab_tools.cc`, ou um `kairi_fischipedia.{h,cc}` próprio):

- **`fischipedia(action: "search", query)`:** chama a API de busca e devolve os 8 primeiros títulos, cada um com seu trecho, sem o HTML de `<span class="searchmatch">`.
- **`fischipedia(action: "page", title)`:** devolve o extrato em texto puro da página, cortado em cerca de 20 mil caracteres, junto com o link `https://fischipedia.org/wiki/...`. Opcionalmente, devolve também os campos da `{{FishInfobox}}` (raridade, local, isca, clima, horário), lidos do wikitext.
- **Rede:** a requisição sai do browser process com um `network::SimpleURLLoader` na URL loader factory do perfil, sem cookies (`credentials_mode: kOmit`), aceitando só o host `fischipedia.org` e com tempo limite de 10 s.
- **Cache:** em memória por 10 minutos, por consulta, para não repetir a mesma busca.
- **Prompt:** uma linha a mais na primeira mensagem ("Para perguntas sobre o jogo Fisch, do Roblox, use a ferramenta `fischipedia` e cite as páginas com link"). A descrição da ferramenta diz quando usá-la, então o agente decide sozinho.
- **Interface:** os passos do agente mostram `fischipedia`. Os links das páginas citadas aparecem na resposta, que já é renderizada como Markdown com links.
- **Testes:** limpeza dos trechos de busca, montagem das URLs da API e leitura da infobox, com respostas gravadas como fixtures em `sora_unittests`.

Exemplo: no Ctrl+K, "qual a melhor isca pro Megalodon e em que horário?". O agente chama `fischipedia search`, depois `page Megalodon`, e responde citando a página.

## 3. "Procurar na Fischipedia" no texto selecionado

- **Menu de contexto:** um item novo quando há texto selecionado, ao lado de "Perguntar ao kAIri", em `render_view_context_menu.cc`.
  - Para não aumentar o build com um ID novo em `chrome_command_ids.h`, ele reaproveita o padrão do item do kAIri, ou entra no mesmo bloco de IDs do Sora.
  - Ele aparece só quando o texto selecionado é curto (até 60 caracteres, como o nome de um peixe ou de uma vara).
- **Abertura:** a busca abre no Glance (`GlanceController`, de `glance.patch`) com `https://fischipedia.org/w/index.php?search=<seleção>`. Assim a página da wiki aparece por cima, sem sair do site em que você está, e dá para trazê-la como aba ou split pelos botões do Glance.
- **Comando do kAIri:** entra também na lista de comandos da seleção ("Procurar na Fischipedia"). Ele roda a ferramenta da parte 2 e mostra o resumo do peixe ou item no cartão do kAIri, com o link.
- **Configuração:** uma opção em Configurações > Aparência para esconder o item, para quem não joga.
- **Strings:** em `sora_strings.grdp`, com a tradução pt-BR.

## Ordem

1. A bang (pequena), com o teste.
2. A ferramenta `fischipedia` do kAIri, com os testes das respostas gravadas.
3. O item do menu de contexto com o Glance, e o comando na seleção do kAIri.
4. O build, o patch (`fisch.patch` ou junto dos patches que tocam), a linha no README e os prints.

## Riscos

- O limite de requisições da API da Miraheze ainda não foi confirmado. O cache de 10 minutos e o tempo limite reduzem o risco.
- A licença CC BY-NC-SA exige atribuição: as respostas do kAIri sempre linkam a página de origem.
- A `{{FishInfobox}}` pode mudar de formato na wiki. A leitura dela é um extra; o texto puro continua funcionando se ela quebrar.
