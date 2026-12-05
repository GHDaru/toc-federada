# Spec 013 — Embarque no GHDARU App: pronta para admissão em produção e operável pelo chat

> Siglas: TOC — Teoria das Restrições · APH — Aplicação ↔ Harness (o padrão da fronteira,
> `GHDaru/protocolos`) · ADR — Architecture Decision Record (Registro de Decisão
> Arquitetural) · RF/RI/RNF/RN/INT — requisito funcional / de interface / não funcional /
> regra de negócio / integração · US — User Story · DoR — Definition of Ready (Definição de
> Pronto para começar) · DoD — Definition of Done (Definição de Pronto) · CI — integração
> contínua · API — interface de programação de aplicações (aqui, o serviço FastAPI) ·
> HTTP — HyperText Transfer Protocol · JSON — JavaScript Object Notation · URL — Uniform
> Resource Locator · CSP — Content Security Policy (política de segurança de conteúdo) ·
> CORS — Cross-Origin Resource Sharing · XFO — o cabeçalho `X-Frame-Options` · eTLD+1 —
> *effective Top-Level Domain plus one*, o "site" no sentido do navegador · PSL — Public
> Suffix List (lista de sufixos públicos) · OTel — OpenTelemetry · FSM — máquina de estados
> finitos · IA — inteligência artificial · SDK — Software Development Kit · TDD —
> desenvolvimento guiado por teste · DDD — Domain-Driven Design · EARS — Easy Approach to
> Requirements Syntax · UI — interface de usuário · ARA — Árvore da Realidade Atual ·
> SQL — Structured Query Language · TTL — Time To Live (tempo de vida) · PR — pull request ·
> SPA — Single-Page Application (a interface servida por um único documento) · p95 — o
> percentil 95 da latência medida · P1–P7 — princípios da constituição deste projeto ·
> R1–R5 — regras herdadas de retrospectiva (`CLAUDE.md`) · NC — Nuvem de Conflito · ARF —
> Árvore da Realidade Futura · APR — Árvore de Pré-Requisitos · AT — Árvore de Transição ·
> S&T — Estratégia e Táticas

- **Status**: Aprovada (gate-spec-013, painel delegado 3x0 com condições). As decisões das
  cinco perguntas e as condições do painel estão incorporadas a este texto. O valor
  concreto da origem de produção continua sendo gate do dono (`[DÚVIDA] 1`). **Emendada**
  em 2026-12-04 pela decisão do dono pelo caminho (b) depois da revisão dos ciclos 003–012
  (seção "Embarque pelo subconjunto sólido": RF-62..RF-76, RI-05, a redação nova do RF-27 e
  do RN-04, DoD 28 a 39). A emenda foi **aprovada** pelo `gate-plan-013` (2026-12-05, painel
  delegado 3x0, aprova com condições; linha `gate-plan-013` em `docs/records/decisoes.jsonl`),
  junto com o plano e o ADR 0022; as condições estão no `plan.md`, seção "Condições do
  `gate-plan-013`"
- **Raia**: **infra, no ciclo inteiro**. É a regra "na dúvida, a mais estrita", condição do
  painel. Vale o bloco de reversibilidade de `docs/governance/operating-model.md:177-183`
  para a migração que a opção A pode exigir em `PropostaDeAcao` (backup ou snapshot antes,
  ensaio, rollback documentado, aprovação humana explícita)
- **Classe de risco**: **alta**. O ciclo muda a fronteira de identidade (§8 do modelo
  operacional, classe "Mudança": contrato de fronteira) e prepara um deploy em produção,
  que é da classe "Financeiro/irreversível" e fica com o dono (fora de escopo)
- **Apetite**: **um ciclo** do método. Se o ciclo estourar, ele perde escopo pelo
  "Sai primeiro" abaixo e não ganha ciclo (`docs/produto/rounds.md`, decisão 2)
- **Data**: 2026-12-04 · **Branch**: `claude/013-embarque-no-ghdaru`, aberto sobre
  `ece976d` (o mesmo commit de `claude/toc-federada-roadmap-docs-rbtk5b`, a base escolhida
  pelo ADR 0042 do hospedeiro)
- **Origem**: pedido do dono para integrar a TOC ao GHDARU App, com escrita autorizada
  neste repositório (registro `auth-escrita-toc-federada` no `ghdaru`) ·
  `ghdaru/docs/adr/0042-embarque-da-toc-base-escolhida-e-divisao-hospedeiro-aplicacao.md`
  (decisões 4 e 6, "Condições de segurança para a admissão da TOC em produção") ·
  `ghdaru/docs/adr/0043-credencial-de-acao-ghda.md` ·
  [`../../mensagens/003-para-ghdaru-o-que-falta-para-embarcar-a-toc.md`](../../mensagens/003-para-ghdaru-o-que-falta-para-embarcar-a-toc.md)
  (A1, A5, A6, §5, §6) · para a emenda,
  [`revisao-dos-ciclos-003-012.md`](revisao-dos-ciclos-003-012.md) e o registro
  `dono-caminho-b-embarque` em `docs/records/decisoes.jsonl`
- **Lido do lado de fora, somente leitura (P1)**: `ghdaru` em `dev@575dcde6`;
  `GHDaru/protocolos` em `04eca6d4a267358be2e2a583f8ceef22deb137f5` (HEAD destacado do
  clone local, conferido)

## O quê e por quê

Os ciclos 003 a 012 construíram a TOC federada inteira: serviço, banco, borda
`/aph/actions`, introspecção, admissão, manifesto, FSM de proposta. Nenhum foi promovido, e
nenhum ponto da junta foi exercitado contra o hospedeiro real. O hospedeiro fechou do lado
dele o que bloqueava o embarque. O registro federado agora persiste (ciclo 089). Desde o
ciclo 090, a chamada de ação leva a identidade do usuário numa **credencial de ação**
`ghda_`, de uso único, que a aplicação troca na introspecção. Isso fecha o achado A1 da
nossa mensagem 003 pela sugestão que nós mesmos fizemos lá. O ADR 0042 do hospedeiro
dividiu o trabalho e deixou do lado da TOC uma lista curta e verificável.

Este ciclo deixa a TOC **pronta para ser admitida e embarcada em produção** e
**operável pelo chat do hospedeiro**. Ele fecha nesse ponto. O deploy, a admissão real e o
aceite em produção vão para um ciclo infra posterior (`[DÚVIDA] 4`, decidida). As frentes:

1. **CI.** O repositório não tem workflow nenhum, e a prova de verde até hoje foi local.
   Sem CI Linux não há como separar defeito de ambiente (frente 8) nem dar ao gate do
   painel uma evidência que ele mesmo possa reexecutar.
2. **Identidade falsa por padrão.** É o risco mais alto. `TOC_AMBIENTE` tem padrão
   `desenvolvimento` em dois lugares: no campo da dataclass
   (`apps/api/src/toc_api/infra/configuracao.py:39`) e na leitura do ambiente
   (`apps/api/src/toc_api/infra/configuracao.py:58`). Esse ambiente monta um provedor
   falso com o token fixo e público `tok-desenvolvimento-facilitadora`, de leitura e escrita
   (`apps/api/src/toc_api/infra/identidade/falso.py:35-46,127-136`), consultado em toda rota
   (`apps/api/src/toc_api/http/dependencias.py:74-75`). A fábrica de produção confere a
   admissão e depois chama a mesma composição
   (`apps/api/src/toc_api/http/arranque.py:77-80`). Resultado: um deploy sem a variável,
   **mesmo com admissão completa**, aceita esse token. É a condição 1 do ADR 0042.
3. **Descritores de deploy.** Não existe Dockerfile, `railway.json` nem `vercel.json`
   (busca por esses nomes no repositório: nenhum resultado). Sem eles, a CSP
   `frame-ancestors`, a reescrita para a API e a réplica única que o ADR 0042 exige são
   intenção, não arquivo.
4. **Manifesto real.** O manifesto que circula ainda diz "Rascunho do ciclo 001" e usa o
   domínio reservado `.example`
   (`specs/006-acoes-governadas-e-snapshot/contracts/manifesto.json:4`, `:9-10`). As telas
   divergem entre os três registros (F-16).
5. **Credencial de ação `ghda_`.** Hoje `principal_de`
   (`apps/api/src/toc_api/http/aph.py:115-143`) só reconhece a sessão do embarque e o
   provedor de desenvolvimento. Uma `ghda_` cai em `401 SESSAO_EXPIRADA`, e o chat do
   hospedeiro não opera a TOC.
6. **Gate duplo.** O hospedeiro já pede a confirmação humana antes de chamar, e a TOC cria
   outra proposta `awaiting_approval` (`apps/api/src/toc_api/http/aph.py:380-391`). Na TOC
   não existe lugar nenhum para decidir essa segunda proposta: a listagem de pendentes tem
   a porta (`apps/api/src/toc_api/dominio/federacao/portas.py:74`) e nenhuma rota que a
   chame. **Decidido: opção A** (`[DÚVIDA] 2`). A confirmação feita no hospedeiro, provada
   pela troca, é a decisão humana da proposta, sob dez condições.
7. **Delegação dos gates.** O ADR 0017 registra neste repositório a delegação do dono ao
   painel. A **Cauda em lote dos ciclos 003–012 saiu deste ciclo** e virou ciclo próprio,
   em paralelo (`[DÚVIDA] 3`, decidida).
8. **Falhas só de Windows.** Precisam ficar separadas de defeito real, com a CI Linux como
   juiz.
9. **Embarque pelo subconjunto sólido** (emenda). A revisão em contexto fresco dos ciclos
   003–012 aprovou com ressalvas o 003, o 006, o 007 e o 010 e reprovou o 004, o 005, o
   008, o 009, o 011 e o 012. O dono escolheu embarcar primeiro o subconjunto sólido. Tirar
   uma tela do manifesto não fecha a rota dela: hoje a composição monta todos os
   roteadores sem condição (`apps/api/src/toc_api/http/app.py:136-164`), e a importação do
   011 continuaria podendo sobrescrever dados entre inquilinos. Por isso a frente declara
   a superfície de produção por módulo, fecha as rotas que herdam defeito de módulo
   reprovado e corrige as ressalvas do subconjunto que estão no caminho do embarque
   (ADR 0022).

**Por que agora e não depois.** O pré-requisito do hospedeiro (credencial de ação) existe
em `dev` lá. Cada semana com a TOC fora dos gates deixa um padrão inseguro de identidade a
uma variável de distância de produção.

## Round 013 — apetite, entrega e corte

Declarado aqui e transcrito como "Round 013" em `docs/produto/rounds.md`, com a linha do
ciclo 013 em `docs/roadmap.md`, **antes do gate do plan** (RF-60). Os seis campos são os
mesmos dos outros rounds. A emenda do caminho (b) muda três campos (Entrega, Aptidão e Sai
primeiro), e a transcrição em `docs/produto/rounds.md` acompanha na onda de documentos.

- **Apetite**: um ciclo.
- **Entrega**: CI Linux; identidade que falha fechada; descritores de deploy versionados;
  manifesto de admissão parametrizado e telas reconciliadas; troca da credencial de ação
  na borda; gate duplo resolvido pela opção A; ADR 0017 da delegação; a superfície de
  produção pelo subconjunto sólido, com as ressalvas do caminho do embarque corrigidas ou
  fechadas (ADR 0022).
- **Fora**: a Cauda em lote de 003 a 012 (ciclo próprio); a correção dos ciclos reprovados
  (ciclo de correção próprio, depois do embarque); deploy, admissão real, migração de
  produção e o aceite em produção (ciclo infra posterior); tudo no `ghdaru` e no
  `protocolos`.
- **Aptidão executável**: a CI verde em Linux com as linhas da DoD (27 na versão aprovada,
  39 com a emenda), incluindo o 401 ao token fixo em produção, a recusa por `action_id`
  divergente, a imagem que morre com código 78 sem admissão e o 404 das rotas dos módulos
  excluídos.
- **Depende de**: o contrato do ciclo 090 do hospedeiro (em `dev` lá) e o schema normativo
  em `04eca6d4`.
- **Sai primeiro**, nesta ordem: (0) a navegação escondida para os módulos excluídos no
  build de produção (RI-05). Fica o 404 das rotas. (1) A regeneração da jornada viva sob os
  cabeçalhos do `vercel.json` (RI-04). Fica o teste de cabeçalho por `jq` da DoD 10. (2) A
  publicação do bloco de evidência como resumo do job (RF-06). Fica a saída integral no log
  do job. (3) A correção barata de falhas de Windows (RF-50). Fica só a lista. Depois do
  item (3), e só nesta ordem, uma correção de ressalva pode virar dívida declarada no
  `qa-report.md` e no `checklist.md` §6, com o teste que a reproduz mantido: (4) a do traço
  duplicado ao reconfirmar proposta terminal (RF-69, D-20); (5) a da geração da nuvem que
  sobrescreve texto humano (RF-73, D-24); (6) por último, a da proposta presa em
  `executing` (RF-70, D-21). **Nunca sai**: a frente 2 inteira, a troca da `ghda_` com
  conferência de `action_id` e de `app_id`, a CSP de moldura única, as dez condições do gate
  duplo, o ADR 0017, a superfície de produção com o 404 das rotas excluídas, as correções do
  traço por capability (RF-68, D-19), do `context_hash` omitido (RF-71, D-22) e do `app_id`
  do grant (RF-72, D-23), e as condições do `gate-plan-013`. A ordem de corte é do
  `gate-plan-013`.

## O que entra como dado

- **ADR 0003** (federação Nível 2, `mode: embedded`, `app_id: toc`, identidade só por
  introspecção, site distinto) e **ADR 0002** (Vercel + Railway + Neon próprio). Esta spec
  os executa e não os rediscute
  ([`../../docs/adr/0003-federacao-aph-nivel-2-embedded.md`](../../docs/adr/0003-federacao-aph-nivel-2-embedded.md),
  [`../../docs/adr/0002-stack-herdada-da-irma.md`](../../docs/adr/0002-stack-herdada-da-irma.md)).
- **ADR 0009** (a interface decide proposta por `/toc/propostas`) e **ADR 0011** (a
  confirmação é transição atômica no banco, e a `idempotency_key` deduplica). A opção A do
  gate duplo os reaproveita e não reabre nenhum dos dois.
- **ADR 0006** (base sintética): toda fixture, teste e captura deste ciclo usa as personas
  fictícias. Ele declara fora do seu alcance a política de dado real em produção (linhas
  100-101). Ver L-09.
- **O contrato do hospedeiro para a chamada de ação** (ciclo 090, em `dev` no `ghdaru`):
  `POST {origin}/aph/actions/{action_id}` com `Authorization: Bearer ghda_…`, corpo
  `{"params": …}`, timeout de 5 s, sem redirecionamento (`follow_redirects=False`). A troca
  usa `POST /auth/introspect` com a nossa `ghd_`. A resposta de sucesso vem numa **quarta
  forma**, com `action_id` a mais, como desvio declarado do §B.6.3. A aplicação **DEVE**
  responder 401 quando o `action_id` trocado diferir do caminho e 403 a quem não pode.
  Fontes F-06 a F-09.
- **O `origin` do manifesto é a origem do iframe** (Anexo B, `protocolos/padrao/anexo-b-federacao.md:60`
  e `:87`). Por isso a API fica atrás da mesma origem por reescrita, e não o contrário
  (`[DÚVIDA] 1`, decidida).
- **A política por papel do hospedeiro** (spec 088 de lá): o `user` do inquilino recebe só
  `toc:read`, e o `admin` recebe `toc:read` e `toc:write`. Pelo ADR 0042, 4 das 20 ações
  são de leitura, então as 16 mutadoras só existem para o `admin` (F-10). Com a superfície
  de produção da emenda, o catálogo de produção fica com 5 ações, 2 de leitura (RF-65), e o
  número novo vai ao hospedeiro por mensagem (RF-76).
- **As condições de segurança do ADR 0042** valem como requisito. Estão mapeadas uma a uma
  na seção "Condições de segurança do ADR 0042 × requisitos".
- **O roteiro de admissão do hospedeiro** (runbook de admissão federada). Antes de ligar
  `FEDERATION_REMOTE_ACTIONS_ENABLED`, o operador confere as três obrigações da app: troca,
  `action_id` e 403 (F-11). Esta spec torna as três verificáveis do nosso lado.
- **O que a matriz de aderência mediu em 2026-09-06**: 46 de 60 linhas atendidas, com
  APH-3.1 parcial porque as telas divergem
  ([`../../docs/integracao/aderencia-aph.md`](../../docs/integracao/aderencia-aph.md), linha 102).
- **A revisão em contexto fresco dos ciclos 003–012 e a decisão do dono pelo caminho (b)**
  ([`revisao-dos-ciclos-003-012.md`](revisao-dos-ciclos-003-012.md)): os vereditos por
  ciclo, as ressalvas dos aprovados e a lista do que (b) exige para não ser só cosmético. A
  emenda executa essa lista, e o gate do plan decide, ressalva a ressalva, o que entra no
  013 e o que fica fechado.

## Épicos, features e user stories

### E13.1 — Integração contínua (frente 1)

**F13.1.1 — CI no GitHub Actions como prova em Linux** — suíte do serviço contra
PostgreSQL real, interface, canal, arquitetura e os portões de `scripts/`, com denominador
na saída.

- US-01 — Como **painel delegado do dono**, quero que todo PR rode as mesmas provas em
  Linux, para decidir o gate sobre evidência que eu possa reexecutar, e não sobre o que o
  autor rodou na máquina dele.
  - Dado um PR aberto, Quando a CI roda, Então a suíte do serviço executa contra um
    PostgreSQL de serviço e o relatório mostra **zero** testes pulados por ausência de
    banco, e o agregador `scripts/evidencia.sh` imprime o denominador de cada portão.

### E13.2 — Identidade que falha fechada (frente 2)

**F13.2.1 — Sem ambiente explícito, sem provedor falso** — o padrão silencioso
`desenvolvimento` deixa de existir, e a fábrica de produção recusa subir quando o tipo
montado é o falso.

- US-02 — Como **Administradora do tenant**, quero que o serviço da TOC se recuse a subir
  quando a configuração aceitaria um token público, para que um esquecimento de variável
  no deploy vire uma falha visível no log, e não uma porta aberta.
  - Dado um contêiner com os seis parâmetros de admissão e **sem** `TOC_AMBIENTE`, Quando
    ele sobe pela fábrica de produção, Então o processo termina com código de saída
    diferente de zero e o código de recusa na última linha do log. Nenhuma porta abre.
- US-03 — Como **Administradora do tenant**, quero a prova de que o token fixo de
  desenvolvimento não abre nada em produção, para aprovar a admissão sem confiar na
  palavra de ninguém.
  - Dado `TOC_AMBIENTE=producao`, Quando o token `tok-desenvolvimento-facilitadora` chega
    como portador em qualquer rota autenticada registrada, Então a resposta é 401 em
    todas.

### E13.3 — Descritores de deploy versionados (frente 3)

**F13.3.1 — Serviço: Dockerfile e `railway.json`** — imagem e `startCommand` que partem pela
fábrica de produção, 1 réplica, 1 worker, healthcheck em `/saude`.

- US-04 — Como **dono**, quero criar o serviço no Railway apontando para um descritor
  versionado, para não tomar decisão de configuração na hora do deploy.
  - Dado o Dockerfile do serviço, Quando a CI constrói a imagem e a executa sem nenhuma
    variável de admissão, Então o contêiner termina com o código de saída 78 e o código
    `ADMISSAO_*_AUSENTE` na última linha do log.

**F13.3.2 — Interface: `vercel.json`** — CSP `frame-ancestors` igual à origem do hospedeiro,
nenhum XFO contraditório, nenhum CORS aberto, e reescrita para a API só em produção.

- US-05 — Como **Administradora do tenant**, quero que só o GHDARU App consiga emoldurar a
  TOC, e que a chamada do chat chegue à API pela mesma origem, para que um site malicioso
  não a embarque e a ação não dependa de CORS.
  - Dado o `vercel.json` versionado, Quando a CI lê os cabeçalhos e as reescritas
    declarados, Então existe exatamente uma CSP com `frame-ancestors
    https://app.ghdaru.com.br`, nenhum XFO `DENY` ou `SAMEORIGIN`, nenhum
    `Access-Control-Allow-Origin: *`, e as reescritas de `/aph/`, `/toc/` e `/saude` vêm
    antes do fallback da SPA e valem só no ambiente de produção.

### E13.4 — Manifesto real (frente 4)

**F13.4.1 — Manifesto de admissão parametrizado pela origem de produção** — sem rascunho,
sem `.example`, com eTLD+1 distinto do hospedeiro, e validado pelo schema normativo e
pelo validador do hospedeiro.

- US-06 — Como **Administradora do tenant**, quero receber um manifesto sem "Rascunho" e
  com a origem real, para que a impressão (`manifest_sha256`) que eu aprovo seja a do
  conteúdo que vai circular.
  - Dado o parâmetro de origem de produção ausente, Quando o manifesto de admissão é
    produzido, Então a produção falha nomeando o parâmetro e nenhum arquivo com
    `.example` é gerado.
  - Dado o parâmetro `https://toc.ghdaru.com.br` (mesmo site do hospedeiro), Quando o
    manifesto é produzido, Então a produção recusa citando o eTLD+1 `ghdaru.com.br`.

**F13.4.2 — Reconciliação das telas, com o serviço como fonte única** — o manifesto sai do
registro do serviço, a interface é conferida contra ele na CI, e a Nuvem de Conflito
existe no serviço.

- US-07 — Como **Agente de IA da fundação** (persona de contrato), quero que toda tela que
  o manifesto declara exista no registro do serviço com os seus campos, para que um
  snapshot dela não chegue a mim vazio sem ninguém perceber.
  - Dado o registro do serviço como fonte, Quando a CI produz o manifesto e roda a paridade
    com a interface, Então ela imprime as três contagens, `toc.nuvem` está no serviço com
    ao menos um campo `ai_visible`, e toda tela fora do manifesto aparece na lista de
    exclusão com o motivo.

### E13.5 — Credencial de ação `ghda_` na borda federada (frente 5)

**F13.5.1 — Troca, conferência de `action_id` e `app_id`, e decisão por capability** — a
borda troca a credencial antes de qualquer efeito, confere a ação e a aplicação, decide
pelas `capabilities` no caso de uso e nunca ecoa o token.

- US-08 — Como **Gestora** operando a TOC pelo chat do GHDARU App, quero que a ação que eu
  confirmei chegue à TOC com a minha identidade e o meu inquilino, para que o resultado
  seja o dos meus projetos e fique no traço com o meu nome.
  - Dado uma chamada `POST /aph/actions/<ação de leitura>` com `Bearer ghda_…` cuja troca
    devolve `active: true`, o mesmo `action_id` do caminho e `app_id` `toc`, Quando a borda
    processa, Então a resposta é `200 {"result": …}`, o resultado é escopado ao `tenant_id`
    da troca e a linha de traço tem o `user.id` da troca.
- US-09 — Como **Administradora do tenant**, quero que uma credencial emitida para uma ação
  não sirva para outra, para que um defeito ou um ataque no meio do caminho não
  transforme uma leitura em escrita.
  - Dado uma troca que devolve `action_id` `toc.a` para uma chamada em
    `/aph/actions/toc.b`, Quando a borda processa, Então a resposta é 401, nenhum caso de
    uso roda, e nem a resposta nem o log contêm o token.

**F13.5.2 — Os outros portadores continuam como estão** — o grant de embarque nunca é
portador, e a sessão do embarque segue o caminho de hoje.

- US-10 — Como **Administradora do tenant**, quero que o grant `ghdg_` apresentado como
  portador na borda seja recusado, para que a credencial do handshake nunca vire chave de
  ação.
  - Dado `Authorization: Bearer ghdg_…` em `/aph/actions/<ação>`, Quando a borda processa,
    Então a resposta é 401 e a introspecção **não** é chamada com esse valor.

### E13.6 — Gate duplo (frente 6)

**F13.6.1 — Opção A: a confirmação do hospedeiro é a decisão humana, provada pela troca** —
uma proposta, uma FSM, uma decisão registrada com decisor e via, gravada antes do efeito.

- US-11 — Como **Gestora** (papel `admin` no inquilino), quero confirmar uma ação mutadora
  no chat uma vez e vê-la executada, para que a confirmação não termine numa proposta que
  ninguém consegue achar até expirar.
  - Dado uma ação `risk: confirm` confirmada no hospedeiro e chamada com `ghda_` válida,
    Quando a borda processa, Então a proposta nasce, a decisão fica gravada no agregado com
    decisor = `user.id` da troca e via = hospedeiro, `executing` vai ao banco antes do
    efeito, o traço tem os parâmetros executados (ou o hash deles), e o `result` diz o
    desfecho real.
- US-12 — Como **Administradora do tenant**, quero que a marca "decidido no hospedeiro" só
  exista para o caminho que realmente trocou a credencial, para que um token de
  desenvolvimento batizado com prefixo `ghda_` não pule o gate.
  - Dado `TOC_IDENTIDADES_FALSAS` com uma chave `ghda_teste` em desenvolvimento, Quando essa
    chave chega a uma ação mutadora, Então a proposta para em `awaiting_approval`, porque
    a marca vem do tipo do caminho da troca, nunca do texto do token.

### E13.7 — Delegação registrada (frente 7)

**F13.7.1 — ADR 0017, primeira tarefa do ciclo** — um ADR próprio diz quem decide os gates,
com que maioria, até quando e o que nunca é delegado. É registrado antes do gate do plan.

- US-13 — Como **dono**, quero a delegação dos meus gates ao painel registrada neste
  repositório com as minhas palavras, para que quem audite a TOC sem ler o `ghdaru` saiba
  por que um gate "humano" foi decidido por três especialistas.
  - Dado o ADR 0017, Quando `scripts/check-adrs-sucessao.sh` roda antes do gate do plan,
    Então ele está no índice e em `docs/records/decisoes.jsonl`, cita a frase do dono
    literalmente e nomeia no campo "Princípios tocados" os Princípios II e III do Maestro e
    o P1.

### E13.8 — Falhas só de Windows (frente 8)

**F13.8.1 — Defeito de ambiente separado de defeito real** — cada falha local de Windows
fica listada com causa e saída, e a CI Linux é o juiz.

- US-14 — Como **Dev-agent** trabalhando em Windows, quero a lista das falhas que só
  existem aqui, com a causa, para não gastar o ciclo consertando o que a CI Linux prova
  que não é defeito.
  - Dado a suíte rodada em Windows e em Linux, Quando comparo os relatórios, Então cada
    falha que só aparece em Windows está no `qa-report.md` com a saída colada e uma das
    três causas conhecidas, e a CI Linux está verde.

### E13.9 — Embarque pelo subconjunto sólido (frente 9, emenda do ADR 0022)

**F13.9.1 — Superfície de produção por lista de módulos** — uma fonte única diz quais
módulos vão ao ar; rotas, catálogo, despacho e manifesto saem dela, e o que ficou de fora
não é montado.

- US-15 — Como **Administradora do tenant**, quero que só os módulos revistos como sólidos
  respondam em produção, para que um defeito de um ciclo reprovado não alcance os dados do
  meu inquilino só porque a tela dele saiu do manifesto.
  - Dado o serviço com `TOC_AMBIENTE=producao`, Quando chega
    `POST /toc/portabilidade/importacoes` ou `POST /toc/nc/derivacoes` com um portador
    válido, Então a resposta é 404 e nenhum caso de uso roda.

**F13.9.2 — Ressalvas dos ciclos sólidos no caminho do embarque** — o traço lido por
capability, a proposta que não duplica traço nem fica presa, o `context_hash` que falha
fechado, o `app_id` do grant conferido e a geração da nuvem que preserva o texto humano.

- US-16 — Como **Gestora**, quero que o traço que eu leio seja o meu e que uma geração
  aceita não apague o que o grupo escreveu na nuvem, para confiar no que a TOC mostra
  depois da assistência.
  - Dado uma nuvem com uma entidade escrita pelo grupo, Quando uma geração aceita é
    aplicada, Então o texto dessa entidade continua igual e o resultado diz quantos textos
    foram preservados.

## Entidades e modelo de domínio

Nenhum agregado novo de domínio TOC. O ciclo mexe na fronteira e no agregado de proposta.
O detalhe vai no `data-model.md`, que passou a **obrigatório** (`ART:data-model=yes`,
condição 6 da `[DÚVIDA] 2`).

- **Principal** (objeto de valor, existente — `apps/api/src/toc_api/dominio/federacao/principal.py:137-175`):
  passa a nascer também da troca de uma credencial de ação, pela **mesma**
  `principal_de_introspeccao`. Não existe segundo construtor de identidade (RF-07 da spec
  003). Invariantes novas: (1) o principal de uma chamada de ação vale só para aquela
  requisição, não abre sessão e não é reaproveitável; (2) a resposta da troca só produz
  principal quando `action_id` é igual ao do caminho e `app_id` é igual ao `APP_ID`
  configurado; (3) no caminho `ghda_`, resposta com `role` nunca produz principal; (4) pela
  emenda, a resposta do grant de embarque também só produz principal com `app_id` igual ao
  configurado (RF-72).
- **Credencial de ação** (`ghda_`): **não é entidade nossa**. É um token opaco do hospedeiro,
  de uso único e 30 s de vida. Nunca é persistida, registrada em log ou ecoada.
- **PropostaDeAcao** (agregado, existente): ganha o registro da decisão humana vinda do
  hospedeiro: **decisor** (`user.id` da troca) e **via** (`hospedeiro` ou `interface`).
  Invariantes: (1) a via `hospedeiro` só é atribuída pelo caminho que fez a troca, nunca
  pelo conteúdo do token; (2) a transição `confirmed → executing` é gravada no banco antes
  do efeito, como já faz o ADR 0011; (3) a proposta decidida pelo hospedeiro guarda os
  parâmetros executados, ou o hash deles. Se isso exigir migração, ela segue o bloco de
  reversibilidade (raia infra). Pela emenda: (4) proposta com `context_hash` não é
  confirmada sem hash (RF-71); (5) nenhuma proposta termina a execução em `executing` por
  exceção dentro do processo (RF-70).
- **TraçoDeExecução** (entidade, existente): ganha decisor, via e os parâmetros executados
  (ou o hash), sem o token. Pela emenda, uma proposta já terminal não ganha segunda linha
  (RF-69), e a leitura do traço passa por caso de uso com capability (RF-68).
- **NuvemDeConflito** (agregado TOC, existente): pela emenda, a aplicação de uma geração
  aceita preenche só texto vazio (RF-73). É a única mudança em agregado de domínio TOC.
- **Configuracao do ambiente** (objeto de valor, existente): perde o padrão
  `desenvolvimento`, no campo e na leitura. Ambiente passa a ser declaração obrigatória
  para que o provedor falso exista **e** para que a superfície completa exista (RF-63).
- **Superfície de produção** (objeto de valor novo, dado puro): a lista de módulos, cada um
  com ciclo, estado (`embarcado` ou `excluido`), motivo, ações e telas. Invariantes: toda
  ação do catálogo e toda tela do registro pertencem a exatamente um módulo (RF-62).
- **Manifesto de admissão** (artefato, não entidade): derivado do registro de telas do
  serviço, do catálogo e da superfície de produção, mais um parâmetro de origem de
  produção.
- **Registro de telas** (objeto de valor versionado, existente): o do **serviço** passa a
  ser a fonte única. O manifesto sai dele e a interface é conferida contra ele.
- **Eventos de domínio**: nenhum novo. A recusa na borda já deixa traço pelo mecanismo da
  spec 006 (RF-21 de lá).

## Requisitos funcionais

### F13.1.1 — CI no GitHub Actions

RF-01: O REPOSITÓRIO DEVE ter um workflow de CI no GitHub Actions disparado em todo push e
em todo PR, rodando em Linux. 🟡

RF-02: A CI DEVE executar a suíte do serviço (`pytest`) contra um PostgreSQL real
provisionado como serviço do job, e DEVE falhar quando algum teste for pulado por ausência
de banco. Teste pulado por falta de banco é vermelho, não amarelo. 🟡

RF-03: A CI DEVE executar `vitest` da interface, `scripts/check-canal.sh` (o `node --test`
do canal), `lint-imports` (por `scripts/check-arquitetura.sh`), o agregador
`scripts/evidencia.sh` e `scripts/tests/run-sabotagem.sh`. 🟡

RF-04: QUANDO um portão depender do schema normativo, A CI DEVE obter `GHDaru/protocolos`
somente para leitura, fixado no commit `04eca6d4`. Na ausência do schema, o portão sai 2 e
a CI fica vermelha; ele nunca é pulado (P1, R2). 🟡

RF-05: QUANDO qualquer passo falhar, A CI DEVE terminar vermelha com a saída integral do
passo. Estão proibidos `continue-on-error`, `|| true`, filtro `-k` que exclua teste
existente e marcador de pulo novo para ficar verde. 🟡

RF-06: A CI DEVE publicar o bloco Markdown do `scripts/evidencia.sh` (denominador e código
de saída de cada portão, regra R2) como resumo do job, para ser colado no `qa-report.md`
sem transcrição (R1). 🟡

### F13.2.1 — Sem ambiente explícito, sem provedor falso

RF-07: SE `TOC_AMBIENTE` estiver ausente ou vazio, O SISTEMA NÃO DEVE montar o provedor de
identidade falso. O padrão `desenvolvimento` deixa de existir nos dois lugares: no campo da
dataclass (`apps/api/src/toc_api/infra/configuracao.py:39`) e na leitura do ambiente
(`apps/api/src/toc_api/infra/configuracao.py:58`). 🟡

RF-08: QUANDO o serviço subir pela fábrica de produção (`toc_api.http.arranque:aplicacao`),
O SISTEMA DEVE recusar-se a subir se o provedor de identidade montado for do **tipo**
`ProvedorDeIdentidadeFalso`, qualquer que seja o valor de `TOC_AMBIENTE`. A detecção é pelo
tipo montado, nunca pelo valor da variável. A recusa sai com código categorizado próprio,
código de saída diferente de zero e nenhuma porta aberta (mesma forma do RF-04 da
spec 003). 🟡

RF-09: QUANDO `TOC_AMBIENTE` tiver valor fora de `desenvolvimento` e `teste`, O SISTEMA
DEVE responder 401 ao token `tok-desenvolvimento-facilitadora` em toda rota autenticada
registrada (`/toc/*` e `/aph/*`). É a evidência exigida pela condição 1 do ADR 0042. 🟡

RF-10: QUANDO `TOC_AMBIENTE=desenvolvimento` for declarado explicitamente e a fábrica não
for a de produção, O SISTEMA DEVE continuar montando o provedor falso como hoje. O custo
para quem desenvolve é declarar a variável, documentado no exemplo de ambiente do serviço. 🟡

### F13.3.1 — Serviço: Dockerfile e `railway.json`

RF-11: O REPOSITÓRIO DEVE versionar um Dockerfile do serviço cujo comando de partida é a
fábrica de produção `toc_api.http.arranque:aplicacao`. Partir de `criar_app` pularia a
recusa de admissão do §B.4.1. 🟡

RF-12: O `railway.json` DEVE declarar build pelo Dockerfile, healthcheck em `/saude`,
exatamente **1 réplica** e um `startCommand` **explícito** com a fábrica de produção, para
que nenhuma configuração do painel do Railway troque o comando em silêncio. O processo DEVE
rodar com **1 worker**, porque sessão de conversa, limitador e grants vivem em memória do
processo (ADR 0011, "Dívida declarada"; ADR 0042, condição 6). 🟡

RF-13: A CI DEVE construir a imagem do serviço em todo PR, sem publicá-la, e DEVE
executá-la sem variáveis de admissão. O contêiner termina com o código 78
(`apps/api/src/toc_api/http/arranque.py:32`) e o código `ADMISSAO_*_AUSENTE` na última
linha do log. 🟡

RF-14: A imagem NÃO DEVE conter arquivo de ambiente (`.env*`), credencial nem cadeia de
conexão. A verificação é uma varredura do sistema de arquivos da imagem construída na CI
(P7). 🟡

### F13.3.2 — Interface: `vercel.json` e a origem admitida

RF-15: O `vercel.json` DEVE declarar, para toda rota servida pela interface, o cabeçalho
`Content-Security-Policy` com um único `frame-ancestors`, exatamente
`https://app.ghdaru.com.br`. Sem `*`, sem esquema solto e sem segunda origem. 🟡

RF-16: Um portão DEVE recusar o build quando a origem em `frame-ancestors` divergir da
origem do hospedeiro declarada como parâmetro de produção (`VITE_GHD_HOST_ORIGIN`). As duas
fontes não podem discordar em silêncio. 🟡

RF-17: A interface NÃO DEVE enviar `X-Frame-Options` com `DENY` ou `SAMEORIGIN` (que
recusariam o embarque) nem `ALLOW-FROM` (obsoleto). A coerência é a ausência de XFO, e a
CSP é a única política de moldura (L-06). 🟡

RF-18: Nenhuma resposta do serviço ou da interface DEVE carregar
`Access-Control-Allow-Origin: *` nem refletir a origem pedida. A verificação é um pedido com
`Origin` estranho que recebe resposta sem cabeçalho de CORS (condição 5 do ADR 0042). 🟡

RF-19: QUANDO o hospedeiro chamar `POST {origin}/aph/actions/{action_id}` na **origem
admitida** (a da interface, que é a do manifesto), a requisição DEVE alcançar a borda do
serviço por **reescrita na Vercel**, com o cabeçalho `Authorization` preservado e sem
nenhum 3xx, porque o hospedeiro usa `follow_redirects=False`. O mesmo vale para `/toc/*`,
`/aph/*` e `/saude` chamados pela interface, como o proxy de desenvolvimento já faz
(`apps/web/vite.config.ts:43-47`). 🟡

RF-57: A reescrita para a API de produção DEVE valer só no ambiente de produção da Vercel.
As implantações de pré-visualização (`*-git-*` e afins) não alcançam a API de produção. 🟡

RF-58: As reescritas de `/aph/:path*`, `/toc/:path*` e `/saude` DEVEM vir antes do fallback
da SPA, e nenhuma rota de tela **da própria interface** DEVE ficar sob `/toc/` ou `/aph/`.
Isso inclui a URL de embarque (`url` do manifesto), que hoje é `/toc/embarcado`. As
`screens[].route` do manifesto são rotas do shell do hospedeiro e continuam sob `/toc/`
(RF-02 da spec 006). 🟡

### F13.4.1 — Manifesto de admissão parametrizado

RF-20: O manifesto de admissão DEVE ser produzido a partir do registro de telas do serviço
e do catálogo, mais **um** parâmetro de build, a origem de produção da interface, que
preenche `origin`, `url` e `endpoints.openapi`. O parâmetro não tem valor padrão. QUANDO
ele faltar, a produção DEVE falhar nomeando-o, sem cair em `.example`. 🟡

RF-21: QUANDO a origem não for `https`, trouxer caminho ou consulta, ou tiver eTLD+1 igual
ao do hospedeiro (pela PSL), a produção DEVE recusar nomeando o motivo. O eTLD+1 do
hospedeiro é `ghdaru.com.br`: `toc.ghdaru.com.br` é recusado, e o valor sugerido
`ghdaru-toc.vercel.app` é aceito porque `vercel.app` é sufixo público (L-05). 🟡

RF-22: O manifesto de admissão NÃO DEVE conter a palavra "Rascunho" nem o domínio
`.example` em campo nenhum. 🟡

RF-23: O manifesto DEVE declarar `capabilities_required` exatamente
`["toc:read", "toc:write"]` (condição 3 do ADR 0042), e todo `screens[].id` e todo
`action_id` DEVEM começar por `toc.`. O prefixo é o que vem antes do primeiro ponto, como
o hospedeiro confere desde a spec 088 dele (F-12). 🟡

RF-24: O manifesto de admissão DEVE passar sem erro em `scripts/check-manifesto.sh` (schema
normativo mais as sabotagens) **e** no validador do hospedeiro (`validate_manifest` mais a
checagem de namespace). A evidência do segundo é a saída colada no `qa-report.md`, com o
commit do `ghdaru` lido, executada somente para leitura (L-08). 🟡

### F13.4.2 — Reconciliação das telas

RF-25: O registro de telas do serviço DEVE ser a fonte única: o manifesto sai dele, e um
teste de paridade na CI compara o serviço com a interface, imprime as três contagens e
falha em qualquer divergência. 🟡

RF-26: A tela da Nuvem de Conflito (`toc.nuvem`) DEVE existir no registro do serviço com
seus campos `ai_visible`. Assim o snapshot dela deixa de chegar ao modelo com zero campos
(achado A-01 do ciclo 012, APH-3.1). 🟡

RF-27: As quatro telas `toc.snt_*` DEVEM entrar no manifesto pela decisão do dono pelo
caminho (b) (ADR 0022), condicionadas ao `gate-merge-013`: o ciclo 010 foi aprovado com
ressalvas, e a única ressalva com caminho de ataque (a importação) fica fechada (RF-74). Toda
outra tela fora do manifesto DEVE estar na lista de exclusão **derivada da superfície de
produção**, com o motivo do módulo dela (RF-67). Ausência sem motivo é a divergência que a
matriz achou. *(Redação anterior, substituída pela emenda: as `toc.snt_*` entravam só com a
promoção do ciclo delas, e a lista de exclusão era um arquivo à parte.)* 🟡

### F13.5.1 — Troca, conferências e decisão por capability

RF-28: QUANDO `POST /aph/actions/{action_id}` receber `Authorization: Bearer ghda_…`, O
SISTEMA DEVE trocar a credencial em `POST {HOST_BASE_URL}/auth/introspect`, servidor a
servidor, autenticando-se com `TOC_APP_CREDENTIAL` e com o token no corpo. A troca vem
antes de validar `params`, antes do limite de taxa por inquilino e antes de qualquer
efeito. 🟡

RF-29: O despacho do portador DEVE ser pelo prefixo. `ghda_` segue **só** pela troca, e
nunca pelo resolvedor de sessão do embarque nem pelo provedor de desenvolvimento. Os demais
portadores seguem exatamente o caminho de hoje. 🟡

RF-30: O SISTEMA DEVE aceitar a resposta de sucesso da troca na quarta forma (a do grant
com `action_id` a mais) e DEVE responder 401 quando o `action_id` devolvido divergir do
`action_id` do caminho, ou vier ausente. É o "DEVE" do guia do hospedeiro, §4.1 (F-08). 🟡

RF-31: No caminho `ghda_`, O SISTEMA DEVE recusar com 401, **incondicionalmente**, resposta
que traga `role`. Hoje a recusa de `role` só vale quando a resposta traz `app_id`
(`apps/api/src/toc_api/dominio/federacao/principal.py:171`). Recusa também com 401
`{"active": false}` e resposta sem `user.id`, `tenant_id` ou `capabilities`, sem executar e
sem distinguir o motivo na resposta (§B.6.5). 🟡

RF-51: O SISTEMA DEVE responder 401 quando o `app_id` devolvido pela troca diferir do
`APP_ID` configurado na admissão, ou vier ausente. 🟡

RF-32: O SISTEMA DEVE derivar o principal da chamada exclusivamente de `user`, `tenant_id`
e `capabilities` da troca. Nunca de `role`, de `params`, do manifesto nem de texto de
modelo (P2, item 3). 🟡

RF-33: QUANDO o hospedeiro recusar a nossa credencial (401) ou estiver indisponível (rede,
timeout, 5xx), O SISTEMA DEVE falhar fechado. Não executa, responde ao hospedeiro com
status 5xx (que ele traduz como indisponibilidade, e não como "identidade não aceita") e,
no caso do 401, sinaliza rotação sem retry (RF-11 da spec 003). 🟡

RF-34: O SISTEMA NÃO DEVE ecoar a credencial `ghda_`, nem trecho dela, no `result`, em
cabeçalho de resposta, em log, em span, em linha de traço de auditoria ou em mensagem de
erro. 🟡

RF-35: QUANDO o principal da troca não tiver a capability exigida, O SISTEMA DEVE
responder 403 se o `action_id` existir no catálogo base, e 404 só se não existir. Regras da
decisão: (1) 403 e 404 só saem depois de uma troca autenticada; (2) a conferência de
`action_id` (401, RF-30) vem antes da de capability; (3) o 403 é decidido no caso de uso,
sem `Depends` na rota, e por isso
`test_a_camada_http_nao_decide_acesso_em_lugar_nenhum` continua verde; (4) `GET /aph/catalog`
continua compondo por ausência (§B.7.3), provado por teste. 🟡

RF-36: O traço de auditoria DEVE carregar o `user.id`, o `tenant_id` e o `action_id` da
troca em toda chamada com `ghda_`, executada ou recusada depois da troca. É a app atuante
no traço com escopo de usuário e inquilino (APH-7.4). 🟡

### F13.5.2 — Os outros portadores

RF-37: QUANDO o portador apresentado na borda for um grant de embarque (`ghdg_…`), O SISTEMA
DEVE responder 401 sem chamar a introspecção com esse valor. O grant nunca é portador
(§B.6.2). 🟡

### F13.6.1 — Gate duplo, opção A

RF-38: Para ação `risk: confirm` chamada com `ghda_` trocada com sucesso, O SISTEMA DEVE
criar a proposta e fazê-la atravessar a FSM única até o desfecho na mesma chamada,
registrando a confirmação do hospedeiro como a decisão humana. A decisão vai num ADR com
"Princípios tocados: P2" como **interpretação**, sem incrementar a versão da
constituição. 🟡

RF-39: O SISTEMA NÃO DEVE executar mutação chamada por portador que não seja uma `ghda_`
trocada com sucesso sem passar por `awaiting_approval` e por uma decisão humana na própria
TOC. O caminho da sessão do embarque e o de `/toc/propostas` (ADR 0009) não mudam. 🟡

RF-40: O `result` devolvido ao hospedeiro DEVE dizer o desfecho real, com `status` do
vocabulário fechado do §A.3. Em lote, nunca afirma `executed` se algum alvo falhou
(APH-5.9). 🟡

RF-52: A marca "decidido no hospedeiro" DEVE vir do **tipo do caminho** que fez a troca,
nunca do texto do token. `TOC_IDENTIDADES_FALSAS` aceita chave com prefixo `ghda_`, e essa
chave segue o caminho do provedor falso, sem a marca (condição 5). 🟡

RF-53: A decisão DEVE ser gravada no agregado `PropostaDeAcao` com decisor = `user.id` da
troca e via = `hospedeiro` (condição 6). 🟡

RF-54: A transição `confirmed → executing` DEVE ser gravada no banco antes do efeito, pela
reserva condicionada do ADR 0011 (condição 7). 🟡

RF-55: O traço DEVE registrar, junto com o decisor, os parâmetros executados ou o hash
deles. A `ghda_` amarra a ação e não os parâmetros. O ADR declara esse risco residual, e a
mensagem ao `ghdaru` sugere o hash dos parâmetros na troca como endurecimento futuro
(condição 8, RF-59). 🟡

RF-56: QUANDO o orçamento restante do hospedeiro não cobrir o p95 medido da execução, O
SISTEMA DEVE desistir antes de mutar. QUANDO a mutação já tiver começado e terminar depois
do timeout do hospedeiro, a repetição DEVE ser deduplicada pela chave do ADR 0011. O traço
é a fonte para reconciliar o que o hospedeiro registrou como falha. O ADR trata os dois
casos, e um teste cobre cada um (condição 9). 🟡

A ausência de `context_hash` na chamada federada fica declarada no ADR (condição 10): não
há snapshot de tela federada, então o APH-5.4 não se aplica a esse caminho. O RF-41 da
versão anterior (a lista de pendentes da opção B) saiu, porque a opção B foi descartada.

### F13.7.1 — Delegação registrada

RF-42: O ADR 0017 (`docs/adr/0017-<slug>.md`) DEVE ser a primeira tarefa do ciclo e ser
registrado com `scripts/record-decision.sh` **antes do gate do plan**, sem esperar
ratificação, porque as palavras do dono bastam como decisão humana (painel, 2x1). O ADR
contém:
- a citação literal "Toda dúvida chama 3 especialistas, consolide, registre em adr e
  prossiga" e a autorização de escrita (`auth-escrita-toc-federada`, ADRs 0038 e 0042 do
  `ghdaru`);
- o painel de três especialistas, com maioria de 2 em 3;
- os Princípios II e III do Maestro como princípios tocados, citando como o texto que ele
  lê de outro modo `docs/governance/operating-model.md:200-202` e
  `docs/governance/artifacts.md:71`, e a leitura de `docs/governance/principles.md:29-30`
  (o dono responde pela política, pelos gates e pelos critérios, não por cada item);
- o P1;
- o escopo e a expiração;
- o que fica **fora** do painel: o valor da origem, o deploy, a migração de produção, os
  segredos, as permissões da sessão e o custo. 🟡

RF-43: O ADR da delegação DEVE entrar em `docs/adr/README.md` e em
`docs/records/decisoes.jsonl`, com `scripts/check-adr.sh` e `scripts/check-adrs-sucessao.sh`
verdes. 🟡

Os RF-44 a RF-48 da versão anterior (a Cauda em lote de 003 a 012) **saíram deste ciclo**
para um ciclo próprio (`[DÚVIDA] 3`, decidida).

### F13.8.1 — Falhas só de Windows

RF-49: As falhas que só ocorrem em Windows DEVEM estar listadas no `qa-report.md` com a
saída colada e a causa. As três conhecidas são o separador `\` em
`apps/api/tests/aplicacao/test_governanca_de_capacidades.py:319`, os scripts bash chamados
direto e o código de saída 78. Nenhuma DEVE ser contornada com pulo de teste. 🟡

RF-50: A CI Linux DEVE ser a prova de verde do ciclo. Uma falha só de Windows PODE ser
corrigida aqui apenas se o diff ficar local ao teste ou ao script e a CI Linux continuar
verde. 🟡

### Registros fora do código

RF-59: O ciclo DEVE produzir três registros:
- uma `mensagens/NNN-para-ghdaru-<assunto>.md` com a sugestão de amarrar o hash dos
  parâmetros na troca (RF-55);
- a leitura do §B.7.3 que sustenta o 403 (RF-35), no ADR do ciclo;
- uma `mensagens/NNN-para-protocolos-<assunto>.md` com a mesma leitura do §B.7.3, como nota
  ao protocolo.

Os três seguem P1: relatar, nunca escrever lá. 🟡

RF-60: O ciclo DEVE registrar o round 013 em `docs/produto/rounds.md`, com os seis campos da
seção "Round 013" acima, e a linha do 013 em `docs/roadmap.md`, os dois **antes do gate do
plan**. 🟡

RF-61: O `checklist.md` DEVE registrar que `FEDERATION_REMOTE_ACTIONS_ENABLED` não liga para
a TOC no hospedeiro antes do aceite em produção do ciclo infra posterior. Registra também a
migração manual pelo dono, com backup antes (`[DÚVIDA] 4`). 🟡

### Embarque pelo subconjunto sólido (emenda do ADR 0022)

O dono escolheu o caminho (b) depois da revisão em contexto fresco dos ciclos 003–012:
embarcar o esqueleto federado (003), as ações governadas (006), a Nuvem de Conflito (007) e
a S&T (010), e deixar os reprovados (004, 005, 008, 009, 011 e 012) fora do manifesto **e**
fora da superfície HTTP de produção até um ciclo de correção próprio. Os requisitos abaixo
são o que a revisão listou como condição para (b) não ser só cosmético. A tabela de módulos,
o motivo de cada exclusão e a proposta ressalva a ressalva estão no ADR 0022.

#### F13.9.1 — Superfície de produção por lista de módulos

RF-62: A superfície de produção DEVE ser declarada numa fonte única versionada: uma lista de
módulos, cada um com ciclo de origem, estado (`embarcado` ou `excluido`), motivo, as ações
do catálogo e as telas do registro que pertencem a ele, mais uma tabela na camada HTTP com
os roteadores de cada módulo. Toda ação do catálogo, toda tela do registro e toda rota da
aplicação completa DEVEM pertencer a exatamente um módulo, conferido por teste. Hoje a
composição monta todos os roteadores sem condição (`apps/api/src/toc_api/http/app.py:136-164`). 🟡

RF-63: SE `TOC_AMBIENTE` estiver ausente, vazio ou com valor fora de `desenvolvimento` e
`teste`, O SISTEMA DEVE montar só os roteadores dos módulos embarcados (a superfície
**restrita**). A superfície completa existe só com `TOC_AMBIENTE` igual a `desenvolvimento`
ou `teste`, e nenhuma variável a liga em produção. A fábrica de produção monta a restrita, e
um teste o prova. 🟡

RF-64: QUANDO a superfície restrita estiver montada, uma rota de módulo excluído DEVE
responder 404 sem invocar caso de uso nenhum. Quando o caminho for compartilhado com uma
rota de leitura que ficou (`POST /toc/projetos` ao lado de `GET /toc/projetos`), a resposta
é 405, também sem caso de uso. O teste percorre toda rota da aplicação completa ausente da
restrita e imprime quantas conferiu, quantas deram 404 e quantas deram 405 (R2). 🟡

RF-65: O catálogo composto, o catálogo servido e o despacho do executor DEVEM conter só as
ações dos módulos embarcados: 5 em produção, 2 de leitura (`toc.listar_projetos` e
`toc.exportar_projeto`) e 3 mutadoras (as da Nuvem de Conflito). Ação de módulo excluído é
inexistente no catálogo base de produção: `POST /aph/actions/<ação excluída>` responde 404
`ACTION_NOT_FOUND` depois da troca (RF-35), e uma proposta já gravada de ação excluída não
executa. 🟡

RF-66: A rota `POST /toc/nc/derivacoes` e a escrita genérica do núcleo DEVEM ficar fora da
superfície de produção, cada uma num roteador próprio. A derivação lê a ARA
(`apps/api/src/toc_api/aplicacao/nuvem.py:206`) e é o achado do 008 (pula a validação do
Efeito Indesejável e a referência cruzada). A escrita genérica do núcleo (criar projeto
genérico, nós, arestas, lixeira, excluir e restaurar) é a superfície do 004 reprovado
(`apps/api/src/toc_api/http/roteadores/projetos.py:1`). Em produção, de projetos fica só
listar e abrir. 🟡

RF-67: O manifesto de admissão DEVE declarar só as telas e as ações dos módulos embarcados
(7 telas e 5 ações neste ciclo), e a lista de exclusão DEVE ser derivada da mesma
superfície, uma entrada por tela de módulo excluído com o motivo do módulo (10 neste
ciclo). Tela ou ação sem módulo é recusa do gerador, nomeando o `id`. Não existe segundo
arquivo de exclusão mantido à mão (emenda da decisão 3 do ADR 0021). 🟡

#### F13.9.2 — Ressalvas dos ciclos sólidos no caminho do embarque

RF-68: `GET /aph/traco` DEVE decidir o acesso num caso de uso, e não na rota, que hoje lê o
repositório direto e não confere capability (`apps/api/src/toc_api/http/aph.py:396-404`,
achado B1 do 006). Sem identidade → 401; sem `toc:read` → 403; com `toc:read` e sem
`toc:write` → só as linhas do próprio usuário; com `toc:write` → as linhas do inquilino.
Nenhuma linha de outro inquilino, em caso nenhum. 🟡

RF-69: QUANDO uma proposta já terminal for confirmada de novo, O SISTEMA NÃO DEVE gravar
nova linha de traço. Hoje o ramo de transição inválida grava o traço sempre que a proposta
está terminal (`apps/api/src/toc_api/aplicacao/federacao/acoes.py:450-464`), e a auditoria
conta decisões que não houve. A resposta continua `409 INVALID_TRANSITION`. 🟡

RF-70: QUANDO o executor levantar exceção que não é de domínio depois da reserva, O SISTEMA
DEVE concluir a proposta como `failed`, gravá-la, registrar o traço e logar a exceção com o
`trace_id`, sem detalhe interno no desfecho (RI-03). Hoje o executor captura só erro de
domínio e três tipos (`apps/api/src/toc_api/infra/federacao/executor.py:215-225`), e o resto
deixa a proposta presa em `executing` (`apps/api/src/toc_api/aplicacao/federacao/acoes.py:198-241`).
A queda do processo entre a reserva e o desfecho fica fora deste requisito, declarada como
risco residual no `checklist.md`. 🟡

RF-71: QUANDO uma proposta tiver `context_hash` e a decisão chegar sem ele, O SISTEMA DEVE
dar o mesmo desfecho do hash divergente. Hoje o hash omitido passa
(`apps/api/src/toc_api/dominio/federacao/proposta.py:364-368`). Proposta sem hash, como a da
borda federada (condição 10 da opção A), não muda. A interface DEVE enviar na decisão o hash
que tiver para a proposta, porque hoje envia só `aprovado`
(`apps/web/src/api/cliente.ts:389-392`). 🟡

RF-72: QUANDO o grant de embarque for trocado, O SISTEMA DEVE responder 401 sem abrir sessão
se o `app_id` devolvido diferir do `APP_ID` configurado na admissão, ou vier ausente. É a
mesma conferência do RF-51, estendida ao grant: hoje `principal_de_introspeccao` não compara
o `app_id` com nada (`apps/api/src/toc_api/dominio/federacao/principal.py:137-175`). 🟡

RF-73: QUANDO uma geração aceita for aplicada à nuvem, O SISTEMA DEVE preencher só as
entidades e o racional que estiverem vazios, preservar byte a byte o texto que o grupo já
escreveu e devolver no resultado quantos textos foram preservados. Hoje a aplicação
sobrescreve as cinco entidades e o racional de uma vez
(`apps/api/src/toc_api/dominio/nuvem.py:951-958`). Premissas e injeções continuam
acumulando. 🟡

RF-74: A importação da S&T DEVE ficar fechada em produção, sem correção neste ciclo. A única
entrada é a importação consolidada do 011 (`POST /toc/portabilidade/importacoes`), do
módulo `portabilidade`, excluído; o roteador da S&T só exporta
(`apps/api/src/toc_api/http/roteadores/snt.py:319-322`). O 404 dessa rota é caso nomeado do
teste do RF-64, e a validação de `pai` fora de faixa e de ciclo
(`apps/api/src/toc_api/dominio/snt.py:1101-1102`) vai para o ciclo de correção. 🟡

#### F13.9.3 — Medida e registro

RF-75: O ciclo DEVE medir, contra o caminho da NC e da S&T, os achados que a revisão atribuiu
ao 004 e ao 005 e que podem atravessar para o subconjunto, porque a NC e a S&T usam o núcleo
do 004 como biblioteca (`apps/api/src/toc_api/dominio/snt.py:1107`,
`apps/api/src/toc_api/dominio/nuvem.py:946`): o 403 sem traço nem log, o isolamento só por
inquilino e os eventos de domínio não persistidos. Cada um ganha uma linha no
`qa-report.md` com `arquivo:linha` e o veredito "atravessa" ou "não atravessa"; o que
atravessar vai ao `gate-merge-013` como correção ou risco aceito com nome. 🟡

RF-76: O ciclo DEVE produzir uma `mensagens/NNN-para-ghdaru-<assunto>.md` dizendo que a TOC
embarca pelo subconjunto, com a tabela de módulos do ADR 0022, a divergência com a decisão 6
do ADR 0042 de lá ("o mínimo para embarcar é 003, 004, 005 e 006") e o catálogo de produção
com 5 ações, 2 de leitura, contra as 20 (4 de leitura) que a política por papel considerou.
Segue P1: relatar, nunca escrever lá. 🟡

## Requisitos de interface

RI-01: Este ciclo não desenha tela nova. A opção A do gate duplo dispensa a lista de
pendentes, e `ART:ux-design` fica `no`. 🟡

RI-02: Fora do iframe e com `TOC_AMBIENTE=desenvolvimento`, a casca local DEVE continuar
mostrando o aviso de modo de desenvolvimento sem identidade da fundação (RI-08 da
spec 003). A mudança da frente 2 não pode apagá-lo. 🟡

RI-03: As frases que a borda devolve no `result` ao hospedeiro DEVEM ser em português,
caber em 2 000 caracteres (o teto do hospedeiro) e não expor detalhe interno (URL da
introspecção, pilha de erro, token, nome de tabela). 🟡

RI-04: Embarcada sob a CSP do RF-15, a jornada de embarque existente DEVE continuar
renderizando sem erro de moldura, já com a URL de embarque fora de `/toc/` (RF-58). A prova
é a jornada viva regenerada sobre um build servido com os cabeçalhos do `vercel.json`. É o
item (1) do "Sai primeiro"; o item (0) é a navegação do RI-05. 🟡

RI-05: No build de produção, a interface NÃO DEVE oferecer navegação para os módulos
excluídos da superfície (ARA, ARF, APR, AT, cadeia, focalização, lixeira) nem o botão de
derivar a nuvem a partir da ARA. A lista vem do arquivo gerado da mesma superfície do
RF-62, nunca de uma segunda lista escrita na interface. Em desenvolvimento, tudo continua
visível. É o item (0) do "Sai primeiro": se sair, o 404 das rotas continua. 🟡

## Requisitos não funcionais

RNF-01: A CI DEVE terminar em menos de 10 minutos (RNF-10 da spec 003). Acima disso o
portão deixa de ser rodado antes do push. 🟡

RNF-02: A borda com `ghda_` DEVE responder dentro do orçamento de 5 s do hospedeiro, com
prazo total próprio de cerca de 4 s. O tempo-limite da troca DEVE ser configurável, com
padrão ≤ 1,5 s. Hoje são 5 s em `apps/api/src/toc_api/infra/federacao/introspeccao.py:32`,
e `apps/api/src/toc_api/infra/federacao/composicao.py:102-105` nem repassa o valor. Timeout
da troca antes do efeito vira 5xx, e nada executa. O span OTel mede troca e execução
**separadas**, e é dele que sai o p95 do RF-56 (P5). 🟡

RNF-03: Chamadas com `ghda_` inválida NÃO DEVEM amplificar carga contra a introspecção do
hospedeiro sem limite (RNF-08 da spec 006). Regras:
- a chave do limite nunca confia em `X-Forwarded-For` vindo do cliente;
- atrás da reescrita da Vercel, a chave vem do cabeçalho confiável dela
  (`x-vercel-forwarded-for` ou `x-real-ip`), aceito só quando a requisição chega pela
  reescrita;
- há um teto **global** de trocas por janela de tempo;
- o limite por inquilino continua depois da troca;
- a recusa por limite é 429, sem chamar o hospedeiro. 🟡

RNF-04: A troca, as conferências de `action_id` e `app_id` e a recusa DEVEM ter span OTel e
log estruturado correlacionados pelo `trace_id`, sem o token (P5; RNF-01 da spec 003). 🟡

RNF-05: `TOC_APP_CREDENTIAL` DEVE viver só no servidor. Nenhuma variável `VITE_*`, nenhum
arquivo versionado e nenhum bundle a contém (P7; condição 2 do ADR 0042). A verificação
varre o bundle de produção e a árvore com um padrão **delimitado** (prefixo seguido de
corpo de credencial), que não acusa o literal do prefixo usado no próprio código. 🟡

RNF-06: A cobertura dos caminhos de recusa da borda DEVE incluir, cada um com teste: sem
portador, portador de formato errado, `ghda_` inativa, `action_id` divergente, `app_id`
divergente, resposta com `role`, sem capability com ação existente (403), ação inexistente
(404), hospedeiro 401, hospedeiro 5xx, timeout da troca e orçamento insuficiente antes de
mutar. Na fronteira, o caminho de recusa é o que importa (RNF-05 da spec 003). 🟡

RNF-07: Base 100% sintética em toda fixture, teste e captura do ciclo (ADR 0006). O portão
é `scripts/check-vazamento.sh`, reexecutado. 🟡

RNF-08: As decisões deste ciclo NÃO DEVEM introduzir dependência nova sem justificativa
escrita no plan. Em particular, o cálculo de eTLD+1 pela PSL (RF-21) declara de onde vem a
lista e como ela é atualizada. 🟡

## Regras de negócio

RN-01: A TOC **não amplia** a autoridade que chega do hospedeiro. O `user` do inquilino
recebe só `toc:read` e vê as ações de leitura (4 de 20, pelo ADR 0042). As 16 mutadoras
existem só para o `admin`. É decisão de produto do hospedeiro, tomada com esse número à
vista, e a TOC a respeita pela ausência no catálogo composto (§B.7.3). Com a superfície de
produção da emenda, o número em produção é 2 de 5, e a TOC o informa ao hospedeiro (RF-76)
sem mudar a política dele. 🟡

RN-02: Uma credencial de ação vale para **uma** chamada. A TOC não a guarda, não a
reapresenta e não abre sessão com ela. 🟡

RN-03: Verbo mutador nasce `action_proposal` em todos os caminhos (P2, item 4). A opção A
muda **quem** registra a decisão humana (o hospedeiro, provado pela troca), e nunca se ela
existe. 🟡

RN-04: Promoção encadeada: nenhum ciclo é promovido antes dos que ele pressupõe
([`../../docs/roadmap.md`](../../docs/roadmap.md), seções "não pode começar sem"). O ADR 0042
do hospedeiro (decisão 6) leu o mínimo para embarcar como 003, 004, 005 e 006. **Emenda
(ADR 0022):** o dono escolheu embarcar o subconjunto sólido (003, 006, 007 e 010) antes da
promoção do 004 e do 005, que foram reprovados. O subconjunto usa o núcleo do 004 como
biblioteca e não expõe a superfície dele em produção; os achados do 004 e do 005 que podem
atravessar são medidos (RF-75), e a divergência com a decisão 6 do ADR 0042 é relatada ao
hospedeiro (RF-76). As telas `toc.snt_*` entram no manifesto pela decisão do dono,
condicionadas ao `gate-merge-013` (RF-27). 🟡

RN-05: Nenhum dado de produção entra neste repositório: nem captura do embarque real, nem
resposta real da introspecção, nem nome de usuário real. A evidência contra o hospedeiro
real, quando houver, usa usuário e inquilino de teste fictícios (ADR 0006). 🟡

RN-06: Um módulo excluído só volta a `embarcado` por um ciclo de correção que o reveja, com
ADR que suceda o 0022 na parte daquele módulo. A volta muda o manifesto, logo o
`manifest_sha256`, e exige readmissão pelo dono. 🟡

## Integrações

INT-01: `POST {HOST_BASE_URL}/auth/introspect`, a troca da credencial de ação. Requisição
com `Authorization: Bearer ghd_<TOC_APP_CREDENTIAL>` e corpo `{"token": "ghda_…"}`. Resposta
de sucesso na quarta forma, com `action_id`, sem `role`. Inativa: `{"active": false}`,
igual byte a byte. Nossa credencial recusada: 401 uniforme. Contrato:
`ghdaru/specs/090-identidade-na-chamada-da-acao/contracts/troca-da-credencial-de-acao.md`
(F-07). Consumo: RF-28..RF-33, RF-51, RF-72 (a mesma conferência de `app_id` no grant).

INT-02: `POST {origin}/aph/actions/{action_id}`, a chamada do hospedeiro. `Authorization`
é o único cabeçalho com dado, o corpo é exatamente `{"params": …}`, o timeout é de 5 s e
não há redirecionamento. Tabela de leitura do hospedeiro: 2xx `{"result": <string>}`, 401
(identidade não aceita), 403 (recusado para você), qualquer outro (indisponível). Contrato:
`ghdaru/specs/090-identidade-na-chamada-da-acao/contracts/chamada-de-acao-federada.md`
(F-06). Consumo: RF-19, RF-28..RF-40, RF-52..RF-58, RF-65.

INT-03: GitHub Actions, com PostgreSQL como serviço do job, Node para `vitest` e o canal,
Python e `uv` para o serviço, Docker para a imagem, e o checkout somente-leitura do
`GHDaru/protocolos` fixado em `04eca6d4`. Consumo: RF-01..RF-06, RF-13, RF-14, RF-25.

INT-04: Railway (Dockerfile, `railway.json` com `startCommand`) e Vercel (`vercel.json`
com CSP e reescritas só em produção), como **descritores** versionados. Nenhuma credencial
de provedor entra no repositório nem na CI. O domínio direto do Railway é público, e o que
o protege é só a autenticação da borda (L-14). Consumo: RF-11..RF-19, RF-57, RF-58.

INT-05: Admissão no hospedeiro pelo runbook dele: registrar, revisar, anexar o manifesto e
aprovar com `manifest_sha256`. É operação do dono, no ciclo infra posterior. Este ciclo
entrega o que ela consome (manifesto, parâmetros, `checklist.md`) e não a executa.
Consumo: RF-20..RF-24, RF-61, RF-67.

INT-06: **O que este ciclo NÃO integra**: o leitor de `ai_actions` e o snapshot federado do
hospedeiro (A3, condição 7 do ADR 0042, lado de lá), a suíte `suite-federacao.mjs` contra o
hospedeiro publicado, e a levada da quarta forma ao Anexo B (dívida
`debt-090-credencial-de-acao-no-anexo-b`, do hospedeiro).

## Telas e fluxos

### 6.1 Ação de leitura pelo chat (fluxo feliz)
1. A Gestora pede no chat do GHDARU App algo sobre os projetos da TOC e confirma a ação.
2. O hospedeiro emite uma `ghda_` e chama `POST {origin}/aph/actions/<ação>` com
   `{"params": …}`.
3. A Vercel, em produção, reescreve para a borda do serviço sem 3xx e com `Authorization`
   (RF-19, RF-57, RF-58).
4. A borda aplica o teto global e o limite pela chave confiável (RNF-03) e troca a `ghda_`
   na introspecção, com prazo de no máximo 1,5 s (RF-28, RNF-02).
5. A resposta é `active: true`, sem `role`, com `action_id` igual ao do caminho e `app_id`
   igual ao configurado (RF-30, RF-31, RF-51). O principal nasce de `user`, `tenant_id` e
   `capabilities` (RF-32).
6. O caso de uso verifica a capability (§B.7.2, 403 se faltar) e executa. O traço registra
   usuário, inquilino e ação (RF-35, RF-36).
7. `200 {"result": …}`, sem token (RF-34) e dentro do prazo de cerca de 4 s (RNF-02).

### 6.2 Ação mutadora pelo chat (opção A)
Igual ao 6.1 até o passo 5. Depois:
1. A proposta nasce marcada "decidido no hospedeiro" pelo tipo do caminho (RF-52).
2. A decisão é gravada com decisor e via (RF-53).
3. Se o orçamento restante não cobre o p95, a borda desiste antes de mutar (RF-56).
4. `confirmed → executing` vai ao banco (RF-54).
5. A execução roda, e o traço registra os parâmetros executados ou o hash (RF-55).
6. O `result` diz o desfecho real (RF-40).

### 6.3 Recusas da borda
`action_id` ou `app_id` divergente → 401. `role` presente → 401. Troca inativa → 401. Sem
capability com ação existente → 403. Ação inexistente → 404, só depois da troca. Nossa
credencial recusada, hospedeiro fora do ar ou timeout da troca → 5xx, nada executado.
`ghdg_` como portador → 401. Limite excedido → 429. Nenhuma recusa ecoa token ou detalhe
interno.

### 6.4 Arranque recusado
Sem `TOC_AMBIENTE`, ou com `ProvedorDeIdentidadeFalso` montado sob a fábrica de produção,
ou sem parâmetro de admissão: o processo morre com código diferente de zero e o código de
recusa na última linha do log. Nenhuma porta abre.

### 6.5 Superfície de produção (emenda)
1. O serviço sobe com `TOC_AMBIENTE=producao` (ou sem a variável): monta só os roteadores dos
   módulos `federacao`, `projetos_leitura`, `nuvem` e `snt` (RF-63).
2. Uma chamada a rota de módulo excluído responde 404, ou 405 em caminho compartilhado com
   leitura, e nenhum caso de uso roda (RF-64).
3. O chat do hospedeiro vê no catálogo só as 5 ações embarcadas; uma ação excluída chamada
   pela borda responde 404 depois da troca (RF-65).
4. A interface embarcada não oferece navegação para os módulos excluídos (RI-05).

## Condições de segurança do ADR 0042 × requisitos

| Condição (ADR 0042 do `ghdaru`) | Lado | Requisitos deste ciclo |
|---|---|---|
| 1 · `TOC_AMBIENTE` explícito; arranque recusa o provedor falso; teste com 401 ao token fixo | TOC | RF-07, RF-08, RF-09 |
| 2 · `ghd_` só em `TOC_APP_CREDENTIAL`, nunca em `VITE_*`; reemitida a cada readmissão | TOC (a reemissão é do dono) | RNF-05; a troca de valor na readmissão é operação, fora de escopo |
| 3 · escopos = `capabilities_required` (`toc:read`, `toc:write`) | TOC declara; o dono concede | RF-23 |
| 4 · todo `risk: confirm` nasce `action_proposal`; `permission="ask"` no hospedeiro; ações remotas só depois da 088b | TOC e hospedeiro | RN-03, RF-38..RF-40, RF-52..RF-56; `FEDERATION_REMOTE_ACTIONS_ENABLED` só depois do aceite (RF-61) |
| 5 · CSP `frame-ancestors` com a origem do hospedeiro, descritor versionado; nenhum CORS aberto | TOC | RF-15..RF-19, RF-57, RF-58 |
| 6 · réplica única dos dois lados enquanto grant e sessão viverem em memória | TOC (o nosso lado) | RF-12 |
| 7 · A3 resolvido antes de snapshot federado no contexto | hospedeiro | nenhum: fora de escopo (INT-06), declarado para ninguém procurar |

## Rastreabilidade das frentes

| Frente | Mensagem 003 (TOC → `ghdaru`) | ADR 0042 do `ghdaru` | Requisitos |
|---|---|---|---|
| 1 · CI | §6: "o que é nosso, e ainda não existe" | Contexto (medição só local, falha de Windows); decisão 6 (prova) | RF-01..RF-06, RNF-01 |
| 2 · Identidade falsa por padrão | não está na 003 (achado do hospedeiro na leitura para o ADR 0042) | Condição 1 | RF-07..RF-10 |
| 3 · Descritores de deploy | A5 e §5 item 7 (réplica única) | Decisão 4 (Railway com 1 réplica); condições 5 e 6 | RF-11..RF-19, RF-57, RF-58, RNF-05 |
| 4 · Manifesto real | §6 (origem e `url` não definitivos); A6 (namespace) | Decisão 4 (origem de eTLD+1 distinto, sem "Rascunho", reconciliar telas); condição 3 | RF-20..RF-27 |
| 5 · Credencial `ghda_` | A1 (bloqueio central, e a sugestão de credencial por execução trocada na introspecção) | Decisão 2 (ciclo 090 do hospedeiro); condição 4 | RF-28..RF-37, RF-51, RNF-02..RNF-04, RNF-06 |
| 6 · Gate duplo | A4, consequência: "todo verbo mutador nasce `action_proposal`, recusável do lado do hospedeiro" | Consequências: "gate duplo a decidir do lado da TOC" | RF-38..RF-40, RF-52..RF-56, RN-03 |
| 7 · Delegação | — | A delegação no cabeçalho do ADR 0042 (extensão do ADR 0038) | RF-42, RF-43 |
| 7b · Cauda em lote (saiu para ciclo próprio) | §6 (ciclos construídos, nenhum promovido) | Decisão 6 | ciclo próprio; RN-04 |
| 8 · Falhas de Windows | — | Contexto (a falha de `test_governanca_de_capacidades` medida no Windows) | RF-49, RF-50 |
| 9 · Subconjunto sólido (emenda) | — | Decisão 6 (o mínimo para embarcar), da qual a emenda diverge e que ela relata | RF-62..RF-76, RI-05, RN-04, RN-06; ADR 0022 |

## Itens APH que o ciclo avança (lado aplicação)

A matriz [`../../docs/integracao/aderencia-aph.md`](../../docs/integracao/aderencia-aph.md)
é re-verificada no mesmo PR, com `scripts/contar-aderencia-aph.py` colado.

| Item | Hoje | Depois deste ciclo | Por quê |
|---|---|---|---|
| APH-3.1 (registro de telas) | ◑ parcial | ● atendido | RF-25..RF-27, RF-67: o serviço é a fonte única, a paridade roda na CI, `toc.nuvem` existe e as exclusões saem da superfície com motivo |
| APH-4.1 / APH-4.3 (catálogo como única superfície, derivado de permissão) | ● atendido | ● atendido, com o catálogo de produção recortado pela mesma superfície que monta as rotas | RF-62, RF-65 |
| §B.6.2 (nunca confiar na credencial) | ● atendido | ● atendido, com evidência nova | a credencial de ação é trocada antes de agir (RF-28, RF-29, RF-37) |
| §B.6.3 / APH-9.5 (formas da introspecção) | só as três formas do schema | quarta forma aceita como **desvio declarado do hospedeiro**, marcado na matriz | RF-30, RF-31, RF-51; a maturidade fica como está (🧪 na norma) |
| §B.6.4 (o grant pertence à aplicação) | ● atendido | ● atendido, com o `app_id` do grant conferido | RF-72 |
| APH-7.2 (autorização fora do modelo) | ● atendido | ● atendido, estendido à borda e à leitura do traço | RF-32, RF-35, RF-68 |
| APH-7.4 (auditoria com escopo) | ● atendido | ● atendido, com usuário real, decisor e via na borda, sem linha duplicada | RF-36, RF-53, RF-55, RF-69 |
| APH-5.1 / APH-5.2 (proposta e confirmação proporcional) | ● atendido | ● atendido, com a via da decisão humana declarada e nenhuma proposta presa em `executing` | RF-38..RF-40, RF-52..RF-54, RF-70 |
| APH-5.4 (`context_hash` na confirmação) | ● atendido | ● atendido, agora fechado também para o hash omitido; **não aplicável** ao caminho federado, com a declaração no ADR | RF-71; condição 10 da opção A |
| §B.7.3 (ausência, não recusa) | ● atendido | ● atendido no catálogo; a leitura do status da borda (403) fica registrada | RF-35, RF-59 |
| §B.5.2 / §B.5.4 (namespace; origem de site distinto) | ● §B.5.2; site distinto não publicado | ● §B.5.2; site distinto **verificado no manifesto**, ainda não publicado | RF-21, RF-23. Publicado só no aceite em produção |
| APH-8.1, a nossa metade (chave nunca no cliente) | ✦ delegado, metade nossa medida | idem, com a `ghd_` varrida no bundle | RNF-05 |
| Nota "a fatia do hospedeiro chama sem credencial" (seção do §4.9) | verdadeira em 2026-09-06 | reescrita: o hospedeiro manda `ghda_`, e a TOC troca | RF-28..RF-37 |

**Não avança**, e fica dito: §B.11.3/§B.12.1 (a autodeclaração formal de Nível 2 em ADR é o
gate do ciclo 012, reprovado e fora da superfície), APH-6.2/APH-6.6 (nenhum `ui_command`
nasce aqui) e §B.9.1 (a aplicação continua sem emitir `ghd.action_result`).

## Linguagem ubíqua

Termos que este ciclo introduz ou fixa. Entram no mesmo PR numa tabela "Termos da
fronteira" em [`../../docs/produto/visao.md`](../../docs/produto/visao.md) §5. A
localização é decisão reversível e de baixo raio, tomada aqui pela R3. O §5 de hoje é só
domínio TOC, e a fronteira não tinha onde morar.

| Termo | O que é |
|---|---|
| **Credencial de ação** (`ghda_`) | Portador opaco, de uso único e 30 s de vida, que o hospedeiro manda numa chamada de ação, amarrado a um `action_id` e à nossa admissão (não aos parâmetros). Só vale depois de trocado |
| **Troca** (da credencial) | A introspecção de uma credencial de ação, autenticada pela nossa `ghd_`. É o único lugar onde a identidade da chamada nasce |
| **Origem admitida** | A origem `https` do iframe, registrada na admissão e declarada no manifesto. É para ela que o hospedeiro chama as ações, e ela reescreve para a API |
| **Ambiente explícito** | `TOC_AMBIENTE` declarado. Sem ele não existe provedor de identidade falso nem superfície completa |
| **Gate duplo** | Uma ação confirmada no hospedeiro que pediria um segundo aceite na TOC. É o nome do problema da frente 6, resolvido pela opção A |
| **Via da decisão** | Por onde veio a decisão humana de uma proposta: `hospedeiro` (provada pela troca) ou `interface` (a própria TOC) |
| **Painel delegado** | Os três especialistas em contexto fresco que decidem, por 2 de 3, os gates que o dono delegou (ADR 0017) |
| **Superfície de produção** | A lista declarada de módulos que vão ao ar, numa fonte única de onde saem as rotas montadas, o catálogo, o despacho e o manifesto (ADR 0022) |
| **Módulo embarcado / excluído** | O estado de um módulo na superfície. Excluído não é montado em produção, não tem ação no catálogo nem tela no manifesto, e volta só por ciclo de correção |

## Raia, risco e artefatos condicionais

- **Raia**: infra no ciclo inteiro (condição do painel). Toda migração tem backup ou
  snapshot antes, ensaio e rollback documentado. Nenhuma ação irreversível é feita por
  agente, e deploy é autorizado só pelo dono.
- **Classe de risco**: alta (fronteira de identidade). O `TAIL:security` **deste** ciclo é
  obrigatório e em contexto fresco, e cobre as frentes 2, 3, 5, 6 e 9.
- **Artefatos condicionais**: proposta para o `plan.md`, que é quem declara `ART:*`:

| Artefato | Proposta | Por quê |
|---|---|---|
| `research.md` | no | As incógnitas foram decididas pelo painel. O cálculo de eTLD+1 é dependência a justificar (RNF-08), não incógnita |
| `data-model.md` | **yes** (obrigatório, condição 6 da `[DÚVIDA] 2`) | Decisor, via e parâmetros executados (ou o hash deles) em `PropostaDeAcao` e no traço, e a migração se houver |
| `contracts/` | yes | O contrato da borda com `ghda_` (status por caso, ordem das conferências), os parâmetros de build e de deploy (variáveis, sem valores), as reescritas e o contrato do manifesto parametrizado, com a lista de exclusão derivada da superfície |
| `checklist.md` | yes | As 7 condições do ADR 0042, as 3 obrigações do runbook do hospedeiro, `FEDERATION_REMOTE_ACTIONS_ENABLED` desligada até o aceite, a migração manual com backup e a superfície de produção que vai circular |
| `ux-design.md` | no | Sem tela nova: a opção A dispensa a lista de pendentes, e o RI-05 só esconde navegação |

## Fora de escopo

- **A Cauda em lote dos ciclos 003 a 012.** Saiu deste ciclo para um **ciclo próprio**, que
  corre em paralelo e revisa sobre a base `ece976d`, para não ser alvo móvel. Ele dá
  veredito por ciclo, com `TAIL:security` em contexto fresco em cada um, e segue a promoção
  encadeada (RN-04). O roteiro de promoção manual, enquanto a dívida Dv-3 existir, é de
  [`../../docs/governance/como-fechar-um-ciclo.md`](../../docs/governance/como-fechar-um-ciclo.md).
  O 002 fica `n/a`, com o motivo de `docs/roadmap.md:133-141` (não executado por decisão).
  Neste ciclo ficam só o ADR 0017 e o `TAIL:security` do próprio 013.
- **Corrigir os ciclos reprovados** (004, 005, 008, 009, 011 e 012), inclusive a validação da
  importação da S&T e a reconciliação de propostas deixadas em `executing` por queda do
  processo. Vão para um ciclo de correção próprio, depois do embarque, com a revisão e as
  dívidas do ADR 0022 como entrada. As ressalvas do 003, do 006 e do 010 que o ADR 0022
  marca "fora do 013" vão junto.
- **Criar contas, projetos, domínios ou segredos** no Railway, na Vercel, no Neon ou no
  GitHub (inclusive proteção de branch e segredo da CI), e **reservar o nome do projeto na
  Vercel**. É do dono pelo ADR 0038 do `ghdaru`, e o painel não o substitui.
- **O deploy em produção, a migração no Neon de produção, a admissão real no hospedeiro e
  o aceite em produção.** Vão para um ciclo infra posterior. A migração é manual, feita
  pelo dono, com backup antes.
- **Dados reais** (ADR 0006): nenhum dado real de pessoa em fixture, teste, captura, spec
  ou evidência. A política de dado real **em produção** (retenção, backup, exportação) o
  ADR 0006 deixa para as specs de M7 e M8, e ela não nasce aqui (L-09).
- **Qualquer escrita no `ghdaru` ou no `protocolos`** (P1). Lacuna encontrada lá vira
  `mensagens/NNN-para-<repo>-<assunto>.md`. Isso inclui o leitor de `ai_actions` (A3), as
  chaves `FEDERATION_*`, o hash dos parâmetros na troca e levar a quarta forma ao Anexo B.
- **A autodeclaração de Nível 2 em ADR**, que é o gate humano do ciclo 012 e continua lá.
- **Executor de `ui_command`** (APH-6.2/6.6) e **snapshot de tela federada no contexto do
  modelo**, que dependem do A3 do hospedeiro.
- **Mais de uma réplica ou de um worker**, que reabre a classe de corrida do ADR 0011 e a
  do ADR 0043 do hospedeiro.
- **Corrigir as falhas de Windows** além do que o RF-50 permite.
- **Rodar `suite-federacao.mjs` contra o hospedeiro publicado e a paridade sozinha ×
  embarcada** (ADR 0042, decisão 4), que são aceite pós-deploy.

## Entregáveis

- **Primeiro, antes do gate do plan:** o ADR 0017 registrado (RF-42, RF-43), o round 013
  em `docs/produto/rounds.md` e a linha do 013 em `docs/roadmap.md` (RF-60).
- Workflow de CI (`.github/workflows/<nome>.yml`) com:
  - PostgreSQL de serviço;
  - checkout somente-leitura do `protocolos`;
  - construção e execução da imagem;
  - paridade de telas;
  - o bloco do `scripts/evidencia.sh` no resumo do job.
- Correção da configuração, da fábrica de identidade e do arranque (frente 2), com os
  testes que nascem vermelhos (P4).
- Dockerfile e `railway.json` do serviço, com `startCommand` explícito.
- `vercel.json` da interface, com:
  - CSP de moldura única, sem XFO e sem CORS aberto;
  - reescritas ordenadas, só em produção;
  - a URL de embarque fora de `/toc/`.
- Produção do manifesto de admissão a partir do registro do serviço, da superfície de
  produção e do parâmetro de origem, com a lista de exclusão derivada e `toc.nuvem` no
  serviço.
- Troca da credencial de ação na borda, com:
  - as conferências de `action_id`, `app_id` e `role`;
  - a decisão por capability no caso de uso (403/404);
  - o traço com usuário;
  - limite de taxa pela chave confiável e teto global;
  - os prazos do RNF-02;
  - a tabela de recusas testada.
- Gate duplo pela opção A, com as dez condições, o ADR do ciclo ("Princípios tocados: P2",
  como interpretação) e o `data-model.md`.
- A superfície de produção (ADR 0022), com:
  - a fonte única dos módulos e a tabela de roteadores por módulo;
  - os roteadores da derivação da nuvem e da escrita genérica do núcleo separados;
  - o catálogo e o despacho recortados;
  - as correções das ressalvas que o gate do plan puser no 013 (RF-68..RF-73);
  - a navegação da interface de produção sem os módulos excluídos (RI-05).
- As mensagens ao `ghdaru` (hash dos parâmetros; embarque pelo subconjunto) e ao
  `protocolos` (leitura do §B.7.3) (RF-59, RF-76).
- `contracts/`, `checklist.md` e `data-model.md`.
- A matriz de aderência re-verificada, a tabela "Termos da fronteira" e o `CHANGELOG.md`.

## Critérios de aceite (DoD)

| # | Critério | Verificação executável |
|---|---|---|
| 1 | A CI existe e roda em todo push e PR (RF-01) | `ls .github/workflows/` mostra o workflow; execução no PR do ciclo com o link e o código de saída colados no `qa-report.md` |
| 2 | Suíte do serviço contra PostgreSQL real, sem pulo por falta de banco (RF-02) | `pytest -q -rs` no job: a linha de resumo colada e nenhuma razão de pulo que cite banco ou `DATABASE_URL` |
| 3 | Interface, canal, arquitetura, agregador e sabotagens na CI (RF-03, RF-06) | `npx vitest run`, `scripts/check-canal.sh`, `scripts/check-arquitetura.sh`, `scripts/evidencia.sh` e `scripts/tests/run-sabotagem.sh` no job, com o bloco do agregador no resumo |
| 4 | Schema normativo obtido somente para leitura e nunca pulado (RF-04, RF-05) | sabotagem: CI com o checkout do `protocolos` removido sai vermelha com `scripts/check-manifesto.sh` → código `2`; `grep -rn "continue-on-error" .github` vazio |
| 5 | Sem ambiente, sem falso, nos dois padrões (RF-07) | `pytest apps/api/tests -q -k ambiente_ausente`: `Configuracao()` sem argumentos e a leitura de ambiente sem `TOC_AMBIENTE` não montam `ProvedorDeIdentidadeFalso` |
| 6 | Fábrica de produção recusa pelo tipo montado (RF-08) | `pytest -q -k arranque_recusa_falso`: subprocesso com admissão completa e `TOC_AMBIENTE=desenvolvimento` sai com código diferente de zero e o código de recusa na última linha; o teste afirma o tipo, não a variável |
| 7 | Token fixo dá 401 em produção, em toda rota (RF-09, RF-10) | `pytest -q -k token_fixo_em_producao`: varre as rotas registradas e imprime quantas conferiu (R2) |
| 8 | Imagem parte pela fábrica de produção e recusa sem admissão (RF-11, RF-13) | na CI: `docker build` e depois `docker run` sem variáveis → código `78` e `ADMISSAO_` na última linha, colados |
| 9 | Réplica, worker e `startCommand`; imagem sem segredo (RF-12, RF-14) | `jq` sobre `railway.json`: réplicas = 1, healthcheck `/saude` e `startCommand` contendo `toc_api.http.arranque:aplicacao` com 1 worker; varredura `.env`/`ghd_`/`postgres://` no sistema de arquivos da imagem → `0` |
| 10 | CSP de moldura única, sem XFO e sem CORS aberto (RF-15..RF-18) | `jq` sobre `vercel.json`: um único `frame-ancestors https://app.ghdaru.com.br` e nenhum `X-Frame-Options`; o portão de divergência, sabotado com outra origem, sai vermelho; `curl -H "Origin: https://evil.example"` contra o serviço de teste volta sem `Access-Control-Allow-Origin` |
| 11 | Reescrita ordenada, só em produção, sem 3xx e com `Authorization` (RF-19, RF-57, RF-58) | `pytest -q -k reescrita` sobre o `vercel.json`: as reescritas de `/aph/`, `/toc/` e `/saude` antes do fallback da SPA; condição de ambiente de produção presente; nenhuma rota de tela da interface sob `/toc/` ou `/aph/`; nenhum `redirects`; o encaminhamento preserva `Authorization`. A prova contra a Vercel real é do aceite pós-deploy |
| 12 | Manifesto parametrizado, sem rascunho, eTLD+1 distinto (RF-20..RF-22) | `pytest -q -k manifesto_de_admissao`: sem parâmetro falha nomeando-o; `toc.ghdaru.com.br` recusado; `ghdaru-toc.vercel.app` aceito; `grep -c "Rascunho"` e `grep -c ".example"` no gerado → `0` |
| 13 | Capabilities e namespace (RF-23) | `scripts/check-manifesto.sh` com sabotagens novas (id sem `toc.`, capability extra), todas recusadas, contagem colada |
| 14 | Validador do hospedeiro aceita (RF-24) | `python` contra `validate_manifest` do clone somente-leitura do `ghdaru`: `erros: 0`, com o commit lido colado |
| 15 | Telas reconciliadas pela fonte única (RF-25..RF-27) | `pytest -q -k paridade_de_telas` na CI imprime as contagens (serviço, interface, manifesto, excluídas); a sabotagem que remove `toc.nuvem` do serviço sai vermelha; a que atribui uma tela a dois módulos da superfície sai vermelha |
| 16 | Troca da `ghda_` antes de agir, com `action_id`, `app_id` e `role` conferidos (RF-28..RF-31, RF-51) | `pytest -q -k credencial_de_acao`: introspecção falsa por contrato com os casos ativa, inativa, `action_id` divergente, `action_id` ausente, `app_id` divergente e com `role` (com e sem `app_id`) → 200 no primeiro e 401 em todos os outros; nenhum caso de uso invocado nos 401 |
| 17 | Principal só da troca, sem eco (RF-32, RF-34, RF-36) | o mesmo teste confere o principal e a linha de traço (usuário, inquilino, ação); `grep -c "ghda_"` sobre os logs capturados e os corpos de resposta → `0` |
| 18 | Falha fechada com o hospedeiro (RF-33) | `pytest -q -k credencial_de_acao_hospedeiro`: 401 da nossa `ghd_`, 5xx e timeout → 5xx, nada executado, sinal de rotação no log |
| 19 | 403/404 na ordem certa e `ghdg_` como portador (RF-35, RF-37) | `pytest -q -k borda_recusas`: sem capability com ação existente → 403; ação inexistente → 404; nenhum dos dois sem troca autenticada; `action_id` divergente → 401 mesmo sem capability; `GET /aph/catalog` sem a ação (ausência); `test_a_camada_http_nao_decide_acesso_em_lugar_nenhum` verde; `ghdg_` → 401 com zero chamadas à introspecção |
| 20 | Prazos e limite de taxa (RNF-02, RNF-03) | `pytest -q -k orcamento_da_borda`: a troca obedece ao prazo configurado (padrão ≤ 1,5 s), timeout da troca → 5xx sem efeito, a borda responde em ~4 s; rajada com `ghda_` inválida → 429 pelo teto global; `X-Forwarded-For` forjado não muda a chave; a contagem de chamadas ao hospedeiro é impressa |
| 21 | Gate duplo pela opção A (RF-38..RF-40, RF-52..RF-55) | ADR do ciclo com "Princípios tocados: P2" em `docs/adr/`; `pytest -q -k gate_duplo`: proposta executada na mesma chamada, com decisor e via gravados; `executing` no banco antes do efeito; parâmetros (ou hash) no traço; chave `ghda_teste` do provedor falso fica em `awaiting_approval`; sessão do embarque continua em `awaiting_approval` |
| 22 | Delegação registrada antes do gate do plan (RF-42, RF-43) | `scripts/check-adr.sh` e `scripts/check-adrs-sucessao.sh` com código `0` e denominador; `grep -c adr-0017 docs/records/decisoes.jsonl` → `1`, com data anterior à do gate do plan; `grep -c "Toda dúvida chama 3 especialistas"` no ADR → `1` |
| 23 | Mutação contra o timeout do hospedeiro (RF-56) | `pytest -q -k mutacao_tardia`: orçamento restante menor que o p95 → desistência antes de mutar, nada gravado; mutação que termina depois do timeout + repetição com a mesma chave → uma execução só (ADR 0011), e o traço registra o desfecho para reconciliar |
| 24 | Windows separado da Linux (RF-49, RF-50) | `qa-report.md` lista cada falha só de Windows com a saída; CI Linux verde no mesmo commit; `grep -rn "skipif" apps/api/tests` sem entrada nova |
| 25 | Segredo nunca no cliente, com padrão delimitado (RNF-05) | `npm run build` e depois `grep -rEc "ghda?_[A-Za-z0-9_-]{20,}" apps/web/dist` → `0` (o padrão exige corpo de credencial e não acusa o literal do prefixo); `grep -rn "VITE_.*CREDENTIAL" apps/web` vazio |
| 26 | Matriz e caminhos coerentes | `scripts/contar-aderencia-aph.py`, `scripts/check-caminhos.sh`, `scripts/check-links.sh` e `scripts/check-specs.sh` com código `0` e denominador colado |
| 27 | Registros fora do código (RF-59..RF-61) | `ls mensagens/` mostra a nova mensagem ao `ghdaru` (hash dos parâmetros) e a ao `protocolos` (§B.7.3); `grep -n "Round 013" docs/produto/rounds.md` e a linha do 013 em `docs/roadmap.md`, com commit anterior ao gate do plan; `grep -c FEDERATION_REMOTE_ACTIONS_ENABLED` no `checklist.md` do ciclo → ≥ `1` |
| 28 | Superfície numa fonte única, restrita por padrão (RF-62, RF-63) | `pytest -q -k superficie_de_producao`: toda ação e toda tela em exatamente um módulo; toda rota da aplicação completa com módulo; `TOC_AMBIENTE` ausente, vazio, `producao` e valor desconhecido → restrita; a fábrica de produção monta a restrita; imprime 11 módulos, 5 ações e 7 telas na restrita |
| 29 | Rotas dos módulos excluídos fechadas em produção (RF-64, RF-66, RF-74) | `pytest -q -k rotas_excluidas`: cada rota da completa ausente da restrita → 404, ou 405 em caminho compartilhado, com zero casos de uso invocados; casos nomeados `POST /toc/nc/derivacoes` → 404 e `POST /toc/portabilidade/importacoes` → 404; imprime "rotas excluídas conferidas: N · 404: X · 405: Y" |
| 30 | Catálogo e despacho recortados (RF-65) | `pytest -q -k catalogo_de_producao`: o catálogo restrito tem as 5 ações; `GET /aph/catalog` na restrita sem ação de módulo excluído; `POST /aph/actions/toc.suggest_udes` com `ghda_` trocada → 404 `ACTION_NOT_FOUND`; proposta gravada de ação excluída → `failed` sem caso de uso |
| 31 | Manifesto e lista de exclusão derivados da superfície (RF-67, RF-27) | `pytest -q -k manifesto_de_admissao`: o gerado tem 7 telas (com as quatro `toc.snt_*`) e 5 ações; a lista derivada tem as 10 telas excluídas com motivo, igual byte a byte à versionada; tela sem módulo → `MANIFESTO_SEM_MODULO`; `pytest -q -k paridade_de_telas` imprime manifesto 7 e excluídas 10 |
| 32 | Traço lido por caso de uso com capability (RF-68) | `pytest -q -k traco_por_capability`: sem `toc:read` → 403; só `toc:read` → só as próprias linhas; `toc:write` → as do inquilino; anônimo → 401; outro inquilino → nenhuma linha; `test_a_camada_http_nao_decide_acesso_em_lugar_nenhum` verde |
| 33 | Reconfirmar proposta terminal não duplica o traço (RF-69) | `pytest -q -k reconfirmar_terminal`: vencida, negada e executada confirmadas de novo → 409 e a contagem de linhas de traço da proposta continua `1` |
| 34 | Proposta não fica presa em `executing` (RF-70) | `pytest -q -k execucao_com_excecao_fora_do_dominio`: `RuntimeError` e erro de banco simulado depois da reserva → proposta `failed` gravada, uma linha de traço, desfecho sem pilha nem mensagem interna, log com `trace_id` |
| 35 | `context_hash` omitido falha fechado (RF-71) | `pytest -q -k contexto_omitido`: com hash e sem hash na decisão → o desfecho do hash divergente; sem hash nos dois → confirma; `npx vitest run` com o teste da decisão que envia o hash e o do 409 por hash divergente |
| 36 | O grant confere o `app_id` (RF-72) | `pytest -q -k grant_app_id`: `app_id` divergente ou ausente → 401 e nenhuma sessão aberta; `app_id` `toc` → 201 |
| 37 | A geração da nuvem preserva o texto humano (RF-73) | `pytest -q -k geracao_preserva_texto_humano`: entidade e racional escritos ficam byte a byte; os vazios são preenchidos; o resultado diz quantos foram preservados; nuvem vazia → tudo preenchido |
| 38 | Achados transversais medidos e divergência relatada (RF-75, RF-76) | `grep -c "atravessa" specs/013-embarque-no-ghdaru/qa-report.md` → ≥ `3`, cada linha com `arquivo:linha`; `ls mensagens/` mostra a mensagem ao `ghdaru` sobre o embarque pelo subconjunto |
| 39 | Navegação da interface de produção sem os módulos excluídos (RI-05) | `npx vitest run`: no build de produção, nenhuma entrada de navegação para ARA, ARF, APR, AT, cadeia, focalização e lixeira, e nenhum botão de derivar a nuvem; em desenvolvimento, todas presentes |

A linha 23 da versão anterior (Cauda em lote) saiu com a frente para o ciclo próprio. O
número 23 passou a medir a condição 9 do gate duplo. As linhas 28 a 39 são da emenda do
caminho (b) (ADR 0022).

## Fontes

F-01: `apps/api/src/toc_api/infra/configuracao.py:39` e `:58` — o padrão
`"desenvolvimento"` no campo da dataclass e na leitura de `TOC_AMBIENTE` — uso: RF-07 🟢

F-02: `apps/api/src/toc_api/infra/identidade/falso.py:35-46,127-136` — os ambientes de
mentira, o token fixo `tok-desenvolvimento-facilitadora` com `toc:read` e `toc:write`, e a
fábrica que monta `ProvedorDeIdentidadeFalso` quando o ambiente é `desenvolvimento` ou
`teste` — uso: RF-07..RF-10, RF-52, RF-63 🟢

F-03: `apps/api/src/toc_api/http/dependencias.py:74-75` e
`apps/api/src/toc_api/http/arranque.py:77-80` — o provedor é consultado em toda rota, e a
fábrica de produção admite e depois chama `criar_app`, sem impedir o falso — uso: RF-08 🟢

F-04: `apps/api/src/toc_api/http/aph.py:115-143` e `:344-391` — `principal_de` resolve só
a sessão do embarque e o provedor de desenvolvimento; a borda recusa anônimo com 401, devolve
404 `ACTION_NOT_FOUND` a ação fora do catálogo composto e cria proposta `awaiting_approval`
para ação mutadora — uso: RF-28..RF-40 🟢

F-05: `apps/api/src/toc_api/dominio/federacao/portas.py:74` — `listar_pendentes` declarado
na porta, sem chamador na camada HTTP (busca por `listar_pendentes` em
`apps/api/src/toc_api/http/`: zero ocorrências) — uso: frente 6 🟢

F-06: `ghdaru/specs/090-identidade-na-chamada-da-acao/contracts/chamada-de-acao-federada.md:8-57`
— a requisição do hospedeiro (`Authorization` único, `{"params": …}`, 5 s, sem
redirecionamento) e as sete obrigações da app (troca antes de agir, 401 inativa, 401
`action_id` divergente, 403 sem permissão, `result` até 2 000 caracteres, sem eco, aceitar
a quarta forma) — uso: INT-02, RF-28..RF-35 🟢

F-07: `ghdaru/specs/090-identidade-na-chamada-da-acao/contracts/troca-da-credencial-de-acao.md:8-88`
— a troca em `POST /auth/introspect` com a `ghd_` da app, a tabela completa do ramo `ghda_`
e a resposta de sucesso na quarta forma, sem `role` — uso: INT-01, RF-30, RF-31, RF-51 🟢

F-08: `ghdaru/docs/integration/guia-desenvolvedor-app-federada.md:200-267` — §4.1 do guia:
"**Recusar com 401** se o `action_id` devolvido pela troca **diferir** do `action_id` do
caminho chamado. Esta conferência é **DEVE**" — e a tabela do que o usuário lê por status —
uso: RF-30, RF-33, RF-35, RI-03 🟢

F-09: `ghdaru/docs/adr/0043-credencial-de-acao-ghda.md:32-62` — credencial `ghda_` de 192
bits, 30 s, amarrada ao `action_id`, quarta forma como desvio declarado (2x1), em memória
com réplica única — uso: frente 5, L-10 🟢

F-10: `ghdaru/docs/integration/guia-desenvolvedor-app-federada.md:135-154` e
`ghdaru/docs/adr/0042-embarque-da-toc-base-escolhida-e-divisao-hospedeiro-aplicacao.md:91`
— a política por papel (`user` só com `<app_id>:read`) e "4 das 20 ações são de leitura" —
uso: RN-01, RF-76 🟢

F-11: `ghdaru/docs/integration/runbook-admissao-federada.md:42-47` — antes de ligar as ações
remotas, o operador confere troca, `action_id` e 403 — uso: `checklist.md`, RF-61 🟢

F-12: `ghdaru/docs/integration/guia-desenvolvedor-app-federada.md:120-133` — o namespace
cobrado pela admissão: capabilities `<app_id>:`, ids com prefixo antes do primeiro ponto —
uso: RF-23 🟢

F-13: `ghdaru/docs/adr/0042-embarque-da-toc-base-escolhida-e-divisao-hospedeiro-aplicacao.md:5-9`
e `:43-84` — a delegação ao painel ("Toda dúvida chama 3 especialistas, consolide, registre
em adr e prossiga"), as decisões 1 a 6 e as sete condições de segurança para a admissão da
TOC em produção — uso: toda a spec, RF-42, RN-04 🟢

F-14: `ghdaru/docs/adr/0038-painel-de-tres-especialistas-como-delegado-do-dono.md:16-41` — o
painel de três especialistas, maioria de 2 em 3, o que fica fora da delegação e a expiração
— uso: RF-42 🟢

F-15: `specs/006-acoes-governadas-e-snapshot/contracts/manifesto.json:4` e `:9-10` — "Rascunho
do ciclo 001" e as origens `.example` no manifesto que circula, com a URL de embarque em
`/toc/embarcado` — uso: RF-20..RF-22, RF-58 🟢

F-16: contagem das telas declaradas, feita em 2026-12-04 por busca do padrão de `id` nos
três arquivos: `apps/web/src/telas/registro.ts` com **17**,
`apps/api/src/toc_api/dominio/federacao/telas.py` com **16** (sem `toc.nuvem`) e
`specs/006-acoes-governadas-e-snapshot/contracts/manifesto.json` com **12** (sem
`toc.nuvem` nem as quatro `toc.snt_*`). Confirma a medição de 2026-09-06 em
`docs/integracao/aderencia-aph.md:102` — uso: RF-25..RF-27 🟢

F-17: `apps/api/src/toc_api/infra/federacao/introspeccao.py:32` e
`apps/api/src/toc_api/infra/federacao/composicao.py:102-105` — `TEMPO_LIMITE_PADRAO = 5.0`,
igual ao orçamento inteiro do hospedeiro, e a composição que constrói `IntrospeccaoHttp` sem
repassar tempo-limite — uso: RNF-02 🟢

F-18: `docs/adr/0011-trava-da-proposta-e-dedup-real-da-chave.md:173-177` — sessão de conversa
em memória e por processo, uma réplica, "no dia de duas réplicas … entra nesta mesma classe"
— uso: RF-12; as decisões 2 a 4 do mesmo ADR sustentam RF-54 e RF-56 🟢

F-19: `apps/api/tests/aplicacao/test_governanca_de_capacidades.py:319` —
`str(arquivo.relative_to(RAIZ))`, que no Windows produz `\` — uso: RF-49 🟢

F-20: `apps/api/src/toc_api/http/arranque.py:32` — `CODIGO_DE_SAIDA_DA_RECUSA = 78`
(EX_CONFIG) — uso: RF-13, RF-49 🟢

F-21: `scripts/check-manifesto.sh:24` — o schema normativo é lido do clone irmão
`protocolos/`, e o portão sai 2 sem ele — uso: RF-04 🟢

F-22: `docs/adr/0006-base-sintetica-desde-o-dia-1.md:100-101` — a política de dado real em
produção é "matéria das specs de M8 e M7", fora do ADR — uso: L-09 🟢

F-23: `protocolos/padrao/schemas/federacao-introspeccao.schema.json` em `04eca6d4` — o
`oneOf` de três formas fechadas do qual a quarta forma é desvio — uso: RF-30, itens APH 🟢

F-24: `apps/api/src/toc_api/dominio/federacao/principal.py:171` — a recusa de `role` só
quando a resposta traz `app_id` — uso: RF-31 🟢

F-25: `docs/governance/operating-model.md:177-183` e `:200-202`, `docs/governance/artifacts.md:71`
e `docs/governance/principles.md:29-30` — o bloco de reversibilidade da raia infra, os
gates indelegáveis, o `TAIL:gate` humano e o Accountable humano "pela política, pelos gates
e pelos critérios — não por cada item" — uso: Raia, RF-42 🟢

F-26: `docs/roadmap.md:133-141` — o ciclo 002 não executado, "decisão, não atraso" —
uso: o `n/a` do 002 no ciclo da Cauda 🟢

F-27: [`revisao-dos-ciclos-003-012.md`](revisao-dos-ciclos-003-012.md) — os vereditos por
ciclo, as ressalvas dos aprovados, a escolha do dono pelo caminho (b) e a lista "O que (b)
exige para não ser só cosmético" — uso: frente 9, RF-62..RF-76 🟢

F-28: `apps/api/src/toc_api/http/app.py:136-164` — os onze roteadores montados sem condição
nenhuma; e `apps/api/src/toc_api/http/roteadores/projetos.py:1` — "Projetos, nós e arestas —
a superfície HTTP do M1 (spec 004)" — uso: RF-62, RF-63, RF-66 🟢

F-29: `apps/api/src/toc_api/dominio/federacao/catalogo.py:310-888` (as 20 ações),
`apps/api/src/toc_api/infra/federacao/executor.py:104-204` (os casos de uso da ARA, do M4 e
do M6 instanciados sempre que há adaptador, e o despacho das 20) e
`apps/api/src/toc_api/infra/federacao/composicao.py:125-152` (o mesmo adaptador servindo as
portas de todas as ferramentas, e `CATALOGO_TOC` usado direto) — uso: RF-65 🟢

F-30: `apps/api/src/toc_api/aplicacao/nuvem.py:206` e `apps/web/src/api/cliente.ts:404` — a
derivação da nuvem lê a ARA, e a interface a chama — uso: RF-66, RI-05 🟢

F-31: `apps/api/src/toc_api/http/roteadores/portabilidade.py:52-79`,
`apps/api/src/toc_api/aplicacao/portabilidade.py:241`,
`apps/api/src/toc_api/dominio/exportacao.py:937` e
`apps/api/src/toc_api/dominio/snt.py:1070-1124` — o único caminho da importação da S&T, com
`pai` convertido por `int()` e indexado sem conferir faixa nem ciclo; o roteador da S&T só
exporta (`apps/api/src/toc_api/http/roteadores/snt.py:319-322`) — uso: RF-74 🟢

F-32: `apps/api/src/toc_api/http/aph.py:396-404`,
`apps/api/src/toc_api/aplicacao/federacao/acoes.py:450-464` e `:198-241`,
`apps/api/src/toc_api/infra/federacao/executor.py:215-225`,
`apps/api/src/toc_api/dominio/federacao/proposta.py:364-368`,
`apps/api/src/toc_api/dominio/federacao/principal.py:137-175` e
`apps/api/src/toc_api/dominio/nuvem.py:951-958` — as seis ressalvas corrigidas, cada uma no
ponto lido; a porta do traço já filtra por usuário
(`apps/api/src/toc_api/dominio/federacao/portas.py:87`) — uso: RF-68..RF-73 🟢

F-33: `apps/api/src/toc_api/dominio/snt.py:1107` e `apps/api/src/toc_api/dominio/nuvem.py:946`
— a S&T importada é um `Projeto` do núcleo, e a aplicação da geração exige o projeto ativo
pelo núcleo: o subconjunto usa o 004 como biblioteca — uso: RF-75, RN-04 🟢

F-34: `apps/web/src/api/cliente.ts:386` e `:389-392` — a interface manda `contexto_hash` na
criação, quando o tem, e só `aprovado` na decisão — uso: RF-71, L-16 🟢

## Lacunas e assunções

L-01: **O número de testes pulados sem banco** ("176") veio do pedido de abertura do ciclo,
não de execução nossa. Assunção: o T0 do `tasks.md` o mede no Windows e na CI Linux e cola
as duas saídas (R1). Risco **baixo**: o RF-02 vale qualquer que seja o número.

L-02: **A credencial de ação está em `dev` no hospedeiro, não em `main`.** O ADR 0043 está
"Proposto (ciclo 090)", e o merge do 090 foi para `dev`. Assunção: a TOC implementa contra o
contrato do 090, e a operação pelo chat em produção espera a promoção do 090 lá. Risco
**alto** para o objetivo "operável pelo chat", que não depende só de nós.

L-03: **Telas divergentes** (F-16: 17 × 16 × 12). Decidido pelo painel: o serviço é a fonte
única, `toc.nuvem` entra nele, e as `toc.snt_*` só entram no manifesto com a promoção dos
ciclos delas. **Emendado pelo ADR 0022**: as `toc.snt_*` entram pela decisão do dono,
condicionadas ao `gate-merge-013`, e a lista de exclusão passa a ser derivada da superfície.
Se a interface tiver tela que o serviço não declara, o plan decide se ela entra no serviço
ou sai da interface. Risco **médio**: mudar o manifesto é mudar o que o admin aprova.

L-04: **O hospedeiro está fora do ar desde 2026-12-02** (ADR 0042, Consequências). Nada
deste ciclo depende do hospedeiro publicado; o aceite em produção, no ciclo infra
posterior, depende. Risco **médio**.

L-05: **`vercel.app` é sufixo público na PSL**, então `ghdaru-toc.vercel.app` tem eTLD+1
próprio e distinto de `ghdaru.com.br`. A Prioridades foi admitida assim
(`ghdaru-prioridades.vercel.app`, runbook do hospedeiro). Assunção a verificar no plan
contra a lista em uso. Risco **baixo**.

L-06: **XFO**: `ALLOW-FROM` é obsoleto, e `DENY`/`SAMEORIGIN` recusariam o embarque.
Decisão desta spec pela R3, mantida no gate: **omitir XFO** e deixar a CSP como a única
política de moldura. Risco **baixo**: navegador sem suporte a `frame-ancestors` fica sem
proteção de moldura, e é o mesmo cenário em que ele não tem `postMessage` com origem
verificada.

L-07: **A URL de embarque mora hoje sob `/toc/`** (`/toc/embarcado`, F-15), e a reescrita do
RF-58 reserva `/toc/` para a API. Assunção: a URL de embarque muda de caminho junto com o
manifesto parametrizado. A mudança é da interface e do manifesto, não do hospedeiro. O
plan confere que nenhuma rota da SPA dependa de `/toc/`. Risco **médio**: é a peça da qual
depende a tela embarcada.

L-08: **O validador do hospedeiro (`validate_manifest`) não roda na CI.** Assunção: a CI roda
o schema normativo e a nossa checagem de namespace, e a execução contra o validador do
hospedeiro é evidência local colada no `qa-report.md` com o commit do `ghdaru` lido, como a
mensagem 003 fez. Pôr o `ghdaru` na CI exigiria segredo de leitura do dono. Risco **baixo**.

L-09: **Produção receberá texto real de usuários** (ADR 0042, Consequências), e o ADR 0006
deixa essa política de fora (F-22). Assunção: este ciclo não a decide nem a implementa. O
`checklist.md` registra como condição do aceite em produção o backup do Neon antes da
migração e o ensaio de restauração existente (`scripts/ensaio-de-restauracao.sh`). Risco
**médio**.

L-10: **Uma réplica e um worker dos dois lados.** A dupla execução no hospedeiro e a sessão
de conversa aqui dependem disso (F-09, F-18). Assunção: o RF-12 fixa a réplica, e qualquer
escala é ciclo novo. Risco **baixo** enquanto o RF-12 valer.

L-11: **`GHDaru/protocolos` pode exigir credencial para checkout na CI.** Assunção: o
repositório é legível pela CI. Se não for, o segredo de leitura é do dono e a CI fica
vermelha até ele existir: nunca pulada (RF-04). Risco **médio**.

L-12: **A sessão do embarque continua aceita como portador na borda** (o caminho de hoje).
Assunção: mudar o mínimo. A borda passa a reconhecer `ghda_` pelo prefixo e não deixa de
reconhecer o que já reconhecia, sempre com `awaiting_approval` (RF-39). Restringir a borda
só à `ghda_` seria outra decisão, com ADR. Risco **baixo**: quem tem a sessão já alcança
`/toc/propostas`.

L-13: **A `ghda_` não amarra os parâmetros.** Um hospedeiro comprometido poderia mandar
parâmetros diferentes dos que a pessoa confirmou, sob uma credencial válida para aquela
ação. Mitigação neste ciclo: o traço registra os parâmetros executados ou o hash deles
(RF-55), e a mensagem ao `ghdaru` sugere o hash na troca. Risco **médio**, declarado como
residual no ADR do gate duplo.

L-14: **O domínio direto do Railway é público.** Quem o descobre chama a borda sem passar
pela Vercel. Assunção: a borda não confia em nada que só a reescrita daria, salvo o
cabeçalho de IP confiável, aceito só pela reescrita (RNF-03). O que protege o domínio
direto é a autenticação da borda (troca da `ghda_`, sessão do embarque). Risco **médio**,
declarado no contrato de deploy.

L-15: **O subconjunto usa o núcleo do ciclo 004, reprovado, como biblioteca** (F-33).
Excluir o roteador do 004 não exclui o código dele, e a revisão não disse se o 403 sem
traço, o isolamento só por inquilino e os eventos não persistidos ficam restritos aos
módulos reprovados. Assunção: o RF-75 mede cada um contra o caminho da NC e da S&T antes do
`gate-merge-013`. Risco **médio**: um achado que atravesse vira correção ou risco aceito, e
pode pesar no apetite.

L-16: **A interface pode criar proposta com `context_hash` e decidir sem ele** (F-34). Se
criar, a correção do RF-71 invalida toda decisão feita pela interface até ela mandar o hash.
Assunção: a tarefa da correção mede primeiro, e a interface passa a mandar o hash no mesmo
PR. Risco **médio**: sem a parte da interface, o RF-71 quebra o caminho do ADR 0009.

## Clarify

Todas as cinco perguntas foram decididas no gate-spec-013 (painel delegado, 3x0 com
condições). Ficam registradas aqui com a decisão, para a rastreabilidade do porquê.

- [DÚVIDA] 1 — **Origem de produção da interface. Decidida.** É parâmetro de build sem
  valor padrão. O valor sugerido é `https://ghdaru-toc.vercel.app`. Domínio sob
  `ghdaru.com.br` é proibido (RF-21). O dono reserva o nome do projeto antes de o manifesto
  circular, e o valor concreto é gate **do dono**, fora do painel. Há um único
  `frame-ancestors`, exatamente `https://app.ghdaru.com.br`. A API fica atrás da mesma
  origem, por reescrita na Vercel. A alternativa de a origem apontar para a API foi
  descartada, porque o `origin` do manifesto é a origem do iframe (Anexo B,
  `protocolos/padrao/anexo-b-federacao.md:60` e `:87`).
- [DÚVIDA] 2 — **Gate duplo. Decidida: opção A, unânime.** A confirmação do hospedeiro,
  provada pela troca, é a decisão humana da proposta. O ADR declara "Princípios tocados:
  P2" como interpretação, sem incrementar a versão da constituição. Condições:
  (1) vale só para `ghda_` trocada com `action_id` igual;
  (2) a FSM continua uma só, com traço da decisão e de quem decidiu;
  (3) a sessão do embarque e `/toc/propostas` seguem exigindo a decisão na TOC;
  (4) a origem é **provada** pela troca autenticada, não alegada pelo cliente (P2, item 8);
  (5) a marca vem do tipo do caminho, nunca do texto do token (RF-52);
  (6) decisor e via ficam no agregado, e o `data-model.md` é obrigatório (RF-53);
  (7) `confirmed → executing` vai ao banco antes do efeito (RF-54);
  (8) o traço registra os parâmetros executados ou o hash deles, o ADR declara o risco
  residual, e uma mensagem ao `ghdaru` sugere o hash na troca (RF-55, L-13);
  (9) a mutação tardia é tratada com desistência ou deduplicação, com teste (RF-56);
  (10) a ausência de `context_hash` fica declarada, porque o APH-5.4 não se aplica ao
  caminho federado.
- [DÚVIDA] 3 — **Cauda em lote e quem decide os gates. Decidida.** A Cauda de 003 a 012
  **saiu do 013** e virou ciclo próprio, em paralelo, sobre a base `ece976d`, com veredito
  e `TAIL:security` em contexto fresco por ciclo, na promoção encadeada. O 002 fica `n/a`
  (`docs/roadmap.md:133-141`). Delegação, por 2x1: as palavras do dono bastam como decisão
  humana, e o ADR 0017 é a primeira tarefa, registrado antes do gate do plan sem esperar
  ratificação (RF-42). Ficam fora do painel: o valor da origem, o deploy, a migração de
  produção, os segredos, as permissões e o custo.
- [DÚVIDA] 4 — **Onde o 013 fecha. Decidida: aceita a recomendação.** O 013 fecha em
  "pronta para admissão". O aceite em produção vai para um ciclo infra posterior. A
  migração é manual, feita pelo dono, com backup antes. O `checklist.md` registra que
  `FEDERATION_REMOTE_ACTIONS_ENABLED` não liga para a TOC antes desse aceite (RF-61).
- [DÚVIDA] 5 — **403 × 404 na borda. Decidida: aceita a recomendação.** 403 quando o
  `action_id` existe no catálogo base e falta a capability, e 404 só quando ele não existe.
  Os dois só depois de troca autenticada. O 403 é decidido no caso de uso, sem `Depends`
  na rota. A conferência de `action_id` (401) vem antes da de capability. `GET /aph/catalog`
  continua compondo por ausência, com teste. A leitura do §B.7.3 fica registrada no ADR do
  ciclo e numa nota ao protocolo (RF-35, RF-59).

**Decisão posterior ao gate da spec, sem pergunta aberta:** depois da revisão em contexto
fresco dos ciclos 003–012, o dono escolheu o caminho (b) com as palavras "vai pela (b),
siga" (registro `dono-caminho-b-embarque`). Não é dúvida: é decisão do dono, executada pela
emenda (RF-62..RF-76, RI-05) e pelo ADR 0022. O que fica para o painel no `gate-plan-013` é
o mecanismo e, ressalva a ressalva, o que entra no 013 e o que fica fechado. O painel decidiu
em 2026-12-05 (3x0, aprova com condições): as propostas do plano ficam como estão, a ordem de
corte das correções está no "Sai primeiro" acima, e as demais condições estão no `plan.md`.
