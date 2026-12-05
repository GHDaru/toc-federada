# Plan 013 — Embarque no GHDARU App: pronta para admissão em produção e operável pelo chat

> Siglas: TOC — Teoria das Restrições · APH — Aplicação ↔ Harness · ADR — Architecture
> Decision Record (Registro de Decisão Arquitetural) · API — interface de programação de
> aplicações (o serviço FastAPI) · CI — integração contínua · CSP — Content Security Policy ·
> CORS — Cross-Origin Resource Sharing · XFO — o cabeçalho `X-Frame-Options` · SPA —
> Single-Page Application · PSL — Public Suffix List · eTLD+1 — *effective Top-Level Domain
> plus one* · FSM — máquina de estados finitos · OTel — OpenTelemetry · DoR/DoD — Definition
> of Ready / Definition of Done (Definição de Pronto para começar / de Pronto) · TDD —
> desenvolvimento guiado por teste · DDD — Domain-Driven Design · YAGNI — You Aren't Gonna
> Need It · JSON — JavaScript Object Notation · HTTP — HyperText Transfer Protocol · IP —
> Internet Protocol · SHA-256 — Secure Hash Algorithm de 256 bits · p95 — percentil 95 da
> latência medida · TTL — Time To Live · RF/RI/RNF/RN/INT — requisitos da spec 013 · P1–P7 —
> princípios da constituição do projeto · R1–R5 — regras herdadas (`CLAUDE.md`) · ARA —
> Árvore da Realidade Atual · ARF — Árvore da Realidade Futura · APR — Árvore de
> Pré-Requisitos · AT — Árvore de Transição · NC — Nuvem de Conflito · S&T — Estratégia e
> Táticas

- **Spec**: [`spec.md`](spec.md) — Aprovada (`gate-spec-013`, painel delegado 3x0, com as
  condições incorporadas), **emendada** pela decisão do dono pelo caminho (b) (seção
  "Embarque pelo subconjunto sólido", RF-62..RF-76, RI-05), e a emenda foi aprovada pelo
  `gate-plan-013` junto com este plano (painel 3x0, aprova com condições; as condições estão
  incorporadas em "Condições do `gate-plan-013`", abaixo) · **Raia**: **infra**, no ciclo inteiro (plena + bloco de
  reversibilidade) · **Classe de risco**: alta · **Apetite**: um ciclo · **Data**: 2026-12-04
- **Branch**: `claude/013-embarque-no-ghdaru`, lido em `6cf11d8`
- **Lido do lado de fora, somente leitura (P1)**: `ghdaru` em `dev@575dcde6` (ADR 0043, os
  contratos do ciclo 090, o guia do desenvolvedor de app federada); `GHDaru/protocolos` em
  `04eca6d` (Anexo B §B.6 e §B.7)
- **ADRs novos deste plano** (Aceitos no `gate-plan-013`; o 0021 lido com a emenda da decisão
  1 do 0022): 0018 (opção A do gate
  duplo), 0019 (leitura do §B.7.3 e o 403), 0020 (topologia de produção e descritores),
  0021 (manifesto gerado do registro do serviço), 0022 (embarque pelo subconjunto sólido:
  superfície de produção por lista de módulos, e as ressalvas corrigidas ou fechadas). O ADR
  0017 (delegação) já está Aceito e registrado, antes deste plano, como o RF-42 manda.
- **Entrada nova desta versão**: a revisão em contexto fresco dos ciclos 003–012
  ([`revisao-dos-ciclos-003-012.md`](revisao-dos-ciclos-003-012.md)) e a decisão do dono pelo
  caminho (b): embarcar o esqueleto federado (003), as ações governadas (006), a Nuvem de
  Conflito (007) e a S&T (010), e deixar fora da superfície de produção os reprovados (004,
  005, 008, 009, 011, 012) até um ciclo de correção próprio.
- **Fora deste plano, por decisão**: corrigir os ciclos reprovados (ciclo de correção
  próprio, depois do embarque); a Cauda em lote dos ciclos 003 a 012 (ciclo próprio, em
  paralelo); qualquer escrita no `ghdaru` ou no `protocolos`; deploy, migração de produção,
  admissão real e aceite em produção (ciclo infra posterior, do dono).

## Constitution Check (docs/governance/principles.md — Maestro I–VIII)

| Princípio | Conformidade |
|---|---|
| I. Spec-driven | ✅ Toda decisão abaixo deriva de um requisito numerado da spec aprovada; onde o plano precisa escolher entre duas leituras da spec (RF-29 × RF-52; a letra do RNF-03), a escolha vai declarada em Complexity Tracking e ao gate, e não resolvida em silêncio no código. A decisão do dono pelo caminho (b) chegou depois do `gate-spec-013`: em vez de virar código direto, ela entrou na spec como emenda numerada (RF-62..RF-76, RI-05), e a emenda vai ao gate com este plano. |
| II. Human-governed orchestration | ⚠️ Os gates de spec, plano e merge deste ciclo são decididos pelo painel de três especialistas como delegado do dono (ADR 0017); a tensão com o texto "não delegável" do modelo operacional está declarada no próprio ADR 0017 e em Complexity Tracking. O que nunca vai ao painel fica com o dono e está listado no `checklist.md` §3: origem de produção, deploy, migração de produção, segredos, custo. O caminho (b) é decisão **do dono**, com as palavras dele; o painel decide só o mecanismo e o que de cada ressalva entra no 013. |
| III. Reversibility / risk gates | ✅ Raia infra: a única mudança de esquema (migração 0010) é aditiva, tem ensaio upgrade → downgrade → upgrade na CI e o rollback de produção escrito no `data-model.md` §3.4; os descritores de deploy são inertes até o dono usá-los; a recusa de arranque transforma esquecimento de configuração em falha visível. A superfície de produção falha fechada: sem `TOC_AMBIENTE`, ou com qualquer valor fora de `desenvolvimento` e `teste`, só os módulos embarcados são montados (ADR 0022), e a volta de um módulo é uma linha na fonte única mais readmissão. Nenhuma ação irreversível é feita por agente. |
| IV. Test-first / verifiable DoD | ✅ As 39 linhas da DoD da spec (27 da versão aprovada e 12 da emenda) têm comando; cada tarefa de código do `tasks.md` nomeia o teste vermelho que vem antes; cada portão criado ou mudado e cada correção de ressalva tem sabotagem nomeada (S-01 a S-51; as S-43 a S-51 são das condições do `gate-plan-013`), que o `TAIL:mutation` executa. |
| V. Context economy / boundary | ✅ O ciclo é cortado em nove fatias por fronteira (CI, identidade e arranque, troca e borda, governança da proposta, descritores, manifesto e telas, superfície de produção, Nuvem de Conflito, interface da superfície), com dono de arquivo declarado por fatia; o único arquivo compartilhado (as portas da federação) muda numa tarefa só, antes de as fatias abrirem em paralelo, e a composição (`composicao.py`) continua de uma fatia só, que liga o que as outras entregam com teste de unidade. |
| VI. Living artifacts | ✅ O manifesto passa a sair do código que serve as telas (ADR 0021), e a lista de exclusão passa a sair da mesma fonte que monta as rotas e recorta o catálogo (ADR 0022); o `vercel.json` sai dos parâmetros de produção e a CI confere byte a byte (ADR 0020); a matriz de aderência APH, a tabela "Termos da fronteira" e o `CHANGELOG.md` mudam no mesmo pull request; o `data-model.md` é consumido pela migração 0010. |
| VII. Light governance / YAGNI | ✅ Descartados por YAGNI, com porta de volta: a lista de pendentes da opção B; proxy por função da Vercel; segunda réplica; política de dado real em produção (L-09); executor de `ui_command`; interruptor por variável para cada módulo (ADR 0022, alternativas); corrigir a validação de um importador que fica fechado. A única dependência nova (`tldextract`) é justificada no ADR 0021 e fica fora da imagem. |
| VIII. Intelligible communication | ✅ Todo artefato do ciclo abre com o bloco de siglas; os termos novos (decisão humana, orçamento da borda, janela de repetição, confirmação do hospedeiro, parâmetros de produção, superfície de produção, módulo embarcado e módulo excluído) entram na tabela "Termos da fronteira" de `docs/produto/visao.md` §5 no mesmo pull request. |

### Project Constitution Check (docs/governance/constitution.md — P1–P7)

| Princípio | Conformidade |
|---|---|
| P1. Fronteira de escrita | ✅ Só este repositório. O que falta do lado de lá vira mensagem: o hash dos parâmetros na troca (`ghdaru`), a leitura do §B.7.3 (`protocolos`) e o embarque pelo subconjunto, que diverge da decisão 6 do ADR 0042 do hospedeiro e muda a contagem do catálogo de 20 para 5 ações (`ghdaru`), em `mensagens/` (RF-59, RF-76). O validador do hospedeiro e o `protocolos` na CI são lidos, nunca escritos. |
| P2. Federação por contrato | ⚠️ Tocado por **interpretação**, sem emenda: a confirmação do hospedeiro, provada pela troca, é a decisão humana da proposta (ADR 0018, com as dez condições); e o 403 da borda lê o §B.7.3 como regra do catálogo, não do status de execução (ADR 0019). Sem segundo protocolo (a troca usa a mesma rota de introspecção), sem login próprio (o principal nasce da mesma `principal_de_introspeccao`), autorização no caso de uso (nenhum `Depends`, e o traço passa a ser lido por caso de uso com capability, D-19), verbo mutador continua nascendo `action_proposal`. O catálogo segue a única superfície executável, agora recortado pela mesma fonte que recorta as rotas (ADR 0022). |
| P3. Domínio puro (DDD + hexagonal) | ✅ As conferências da troca e do grant, a decisão humana, o JSON canônico, a superfície de produção e o gerador do manifesto são funções e dados puros; troca, estimador de p95, limitador e PSL entram por porta ou injeção; a tabela de roteadores por módulo mora na camada HTTP, e o domínio não conhece roteador; o `import-linter` continua portão, agora também na CI. |
| P4. TDD | ✅ Toda tarefa de código começa pelo teste vermelho nomeado no `tasks.md`; os defeitos medidos pela spec (o padrão `desenvolvimento`, o `role` só recusado com `app_id`, o tempo-limite de 5 s não repassado) e as ressalvas da revisão (o traço sem capability, o traço duplicado, a proposta presa, o hash omitido, o `app_id` do grant, a sobrescrita da nuvem) entram primeiro como teste que os reproduz. |
| P5. Observabilidade de nascença | ✅ A borda ganha span com dois filhos separados (troca e execução); o p95 do RF-56 sai da duração medida; log estruturado com `trace_id` e sem token; o traço da proposta ganha decisor, via e o hash dos parâmetros; a proposta que falha por exceção fora do domínio deixa traço e log com `trace_id`, sem detalhe interno no desfecho (D-21). |
| P6. Jornada viva | ⚠️ Nenhuma tela nova (`ART:ux-design=no`). A jornada de embarque (J-01) é regenerada sob os cabeçalhos do `vercel.json` e com a URL de embarque fora de `/toc/` (RI-04), e a interface de produção deixa de oferecer navegação para os módulos excluídos (RI-05). O RI-04 é o **primeiro** item do "Sai primeiro" da spec, e o RI-05 sai antes dele: se o apetite estourar, a jornada fica para o ciclo infra e o motivo vai ao `qa-report.md`; o teste de cabeçalho por `jq` e o 404 das rotas excluídas ficam. |
| P7. Segredo nunca no cliente | ✅ `TOC_APP_CREDENTIAL` só no Railway; varredura do bundle e da imagem com padrão delimitado; `.dockerignore` exclui `.env*`; o arranque recusa o provedor falso (o token público) pelo tipo. |

**Verdito.** Nenhuma violação que exija retrabalho. Três tensões declaradas (Maestro II, P2
como interpretação, P6 com corte possível) e as escolhas de leitura vão ao gate em Complexity
Tracking.

## Complexity Tracking

| # | O que | Princípio ou requisito | Por que fica assim | O que limita |
|---|---|---|---|---|
| CT-1 | gates decididos pelo painel delegado | Maestro II | é a decisão do dono, com as palavras dele (ADR 0017) | o dono retoma qualquer gate; os itens do `checklist.md` §3 nunca vão ao painel |
| CT-2 | a confirmação do hospedeiro como decisão humana | P2 (interpretação) | é a opção A, 3x0 no `gate-spec-013`; o texto do P2 não muda | as dez condições, cada uma com mecanismo e teste (ADR 0018, tabela) |
| CT-3 | precedência do provedor falso sobre a troca para `ghda_` | RF-29 × RF-52 | a spec pede as duas coisas; a precedência só existe onde o provedor falso existe, e a fábrica de produção o recusa pelo tipo (D-03) | em produção o RF-29 vale sem exceção; testes provam os dois lados (sabotagens S-10 e S-11) |
| CT-4 | `x-vercel-forwarded-for` e `x-real-ip` não aceitos | letra do RNF-03 | não há como provar que a requisição veio pela reescrita (L-14) | o teto global é o limite efetivo; a escolha é a leitura **mais estrita** do requisito (ADR 0020, decisão 7) |
| CT-5 | `vercel.json` gerado com valores **sugeridos** | `[DÚVIDA] 1` (valor é do dono) | a DoD exige o arquivo versionado; o valor concreto é gate do dono | campo `estado: sugerido`; o modo `--admissao` do gerador recusa; o `checklist.md` cobra a troca antes do deploy |
| CT-6 | ADR 0018 declara a conta do registro §A.7 (43 e 50) antes do código | R1 | o corpo do ADR é imutável depois do commit, e a conta é cobrada do ADR mais novo que a declara (precedente dos ADRs 0011, 0013 e 0014) | as duas entradas de `scripts/evidencia-colada.json` só são reapontadas no commit do código (T-19); antes disso continuam no ADR 0014 |
| CT-7 | a lista de exclusão é **derivada** da superfície e tem as 10 telas dos módulos excluídos; as quatro `toc.snt_*` entram no manifesto | RF-27, RN-04 (emendados) | decisão do dono pelo caminho (b); uma segunda fonte para a mesma fronteira é a divergência que a matriz achou (ADR 0022, decisão 1) | as `toc.snt_*` só circulam depois do `gate-merge-013`; o manifesto deste ciclo não circula, só é gerado na CI (`checklist.md` §5) |
| CT-8 | desenvolvimento e teste montam a superfície **completa** | Maestro III, RF-63 | as suítes e as jornadas dos módulos excluídos são a evidência de que o ciclo de correção precisa (ADR 0022, decisão 3) | a completa só existe com `TOC_AMBIENTE` exatamente `desenvolvimento` ou `teste`, que só montam o provedor falso, que a fábrica de produção recusa; a restrita tem teste próprio (DoD 28 e 29) |
| CT-9 | caminho compartilhado com rota de leitura responde 405, e não 404 | RF-64 | é o FastAPI que responde assim quando o caminho existe com outro método; forjar 404 exigiria rota falsa montada | o teste aceita `{404, 405}`, imprime as duas contagens e exige zero casos de uso invocados |
| CT-10 | o subconjunto usa o núcleo do ciclo 004, reprovado, como biblioteca | RN-04 (emendado), ADR 0042 decisão 6 do hospedeiro | a NC e a S&T são agregados sobre o `Projeto` do núcleo; tirar o núcleo é tirar o subconjunto | os achados do 004 e do 005 que podem atravessar são medidos contra o caminho do subconjunto antes do `gate-merge-013` (RF-75); a divergência vai ao hospedeiro por mensagem (RF-76) |

## Artefatos deste ciclo (declare todos os cinco — silêncio não é decisão)

| Artefato | Declaração | Por quê |
|---|---|---|
| `research.md` | `ART:research=no` | As cinco incógnitas foram decididas no gate-spec-013; o cálculo de eTLD+1 é dependência a justificar, e a justificativa está no ADR 0021 e na decisão D-12 deste plano. A revisão dos ciclos 003–012 é entrada já escrita, não pesquisa a fazer. |
| `data-model.md` | `ART:data-model=yes` | Obrigatório pela condição 6 da dúvida 2: decisor e via no agregado PropostaDeAcao, o hash dos parâmetros no traço, a migração 0010 e o bloco de reversibilidade por ambiente. As correções da emenda (D-20, D-21, D-22) mudam comportamento do agregado sem coluna nova. |
| `contracts/` | `ART:contracts=yes` | Quatro contratos: a borda com a credencial de ação, a troca na introspecção, os descritores de deploy com os parâmetros de produção, e o manifesto gerado com a lista de exclusão derivada da superfície. |
| `checklist.md` | `ART:checklist=yes` | As sete condições do ADR 0042 do hospedeiro, as três obrigações do roteiro de admissão, o interruptor de ações remotas desligado até o aceite, a migração manual com backup, o que é do dono e a superfície de produção que vai circular. |
| `ux-design.md` | `ART:ux-design=no` | Nenhuma tela nova: a opção A dispensa a lista de pendentes; as mudanças visíveis são a URL de embarque e a navegação para os módulos excluídos, que some no build de produção (RI-05), e a casca de desenvolvimento continua com o aviso de hoje. |

## Modelo de domínio e linguagem ubíqua

- **Linguagem ubíqua.** O projeto mantém uma: o domínio TOC em `docs/produto/visao.md` §5, e
  a fronteira na tabela "Linguagem ubíqua" da spec 013, que entra em `visao.md` §5 como
  "Termos da fronteira" neste ciclo. Os nomes deste plano saem dela (credencial de ação,
  troca, origem admitida, ambiente explícito, gate duplo, via da decisão, painel delegado,
  superfície de produção, módulo embarcado, módulo excluído). Este plano **propõe** cinco
  termos novos para a mesma tabela, no mesmo pull request (T-28): **confirmação do
  hospedeiro** (a prova, nascida só da troca, de que uma pessoa confirmou no hospedeiro),
  **decisão humana** (decisor + via, registrada na proposta), **orçamento da borda** (o tempo
  que resta até o prazo de cerca de 4 s), **janela de repetição** (o intervalo em que a mesma
  ação com os mesmos parâmetros devolve o desfecho da primeira) e **parâmetros de produção**
  (as três origens em deploy/producao.json).
- **Agregado tocado**: `PropostaDeAcao` (ganha a decisão humana; o `context_hash` omitido
  passa a falhar fechado; o traço só sai quando a proposta se torna terminal na chamada).
  **Agregado de domínio TOC tocado**: `NuvemDeConflito`, só na aplicação da geração, que
  passa a preservar texto humano (D-24). **Objetos de valor novos**:
  `ConfirmacaoDoHospedeiro`, `DecisaoHumana`, `ViaDaDecisao`, e o par `Modulo`/`Superficie`
  (dado puro, sem comportamento além das invariantes). **Entidade que cresce**:
  `TracoDeExecucao` (decisor, via, `params_sha256`). **Portas que mudam**:
  `PortaDeIntrospeccao` (+ troca da credencial de ação), `RepositorioDePropostas` (+ busca
  por chave), `EstimadorDeLatencia` (nova). `RepositorioDeTraco` **não** muda: o filtro por
  usuário que a D-19 usa já existe (`apps/api/src/toc_api/dominio/federacao/portas.py:87`).
  Invariantes I-1 a I-4 no [`data-model.md`](data-model.md).
- Nenhum evento de domínio nasce.

## Decisões de desenho

| # | Decisão | Requisitos | Registro |
|---|---|---|---|
| D-01 | **CI num workflow, quatro jobs** (`servico`, `interface`, `imagem`, `portoes`), Linux, `permissions: contents: read`, ações fixadas por SHA, sem segredo. O pulo por falta de banco vira **falha**: a fixture `url_postgres` de `apps/api/tests/integracao/conftest.py` chama `pytest.fail` em vez de `pytest.skip` quando `TOC_EXIGIR_POSTGRES=1`, e a CI liga a variável. O `protocolos` é obtido somente leitura em `04eca6d4`, num subdiretório irmão dentro do diretório de trabalho do job. O bloco de `scripts/evidencia.sh` vai ao resumo do job e ao log | RF-01..RF-06, RNF-01 | contrato de descritores §4 |
| D-02 | **Ambiente explícito**: `Configuracao.ambiente` passa a `str \| None = None`, a leitura devolve `None` para ausente ou vazio, e `criar_provedor_de_identidade` monta `ProvedorQueNegaTudo` para `None` | RF-07, RF-09, RF-10, RI-02 | ADR 0020 (6) |
| D-03 | **A fábrica de produção recusa o provedor falso pelo tipo**: depois de admitir e compor, `aplicacao()` confere `isinstance(composicao.identidade, ProvedorDeIdentidadeFalso)` e, se verdadeiro, escreve uma linha JSON com `ARRANQUE_IDENTIDADE_FALSA` e sai 78, antes de abrir porta. Depois da conferência de tipo vem a da superfície (D-27), que fecha o caso em que o provedor não é o falso e a superfície é a completa | RF-08 | ADR 0020 (6) |
| D-04 | **Serviço**: Dockerfile, `.dockerignore` (exclui `.env*`), `railway.json` com `startCommand` explícito, `numReplicas: 1`, um worker, healthcheck `/saude`, reinício com poucas tentativas, sem migração no arranque | RF-11..RF-14 | ADR 0020 (5) |
| D-05 | **Interface**: parâmetros de produção em deploy/producao.json (com `estado`); `vercel.json` **gerado** e versionado já gerado; reescritas com `has` de host de produção antes do fallback; fallback que exclui `aph`, `toc` e `saude`; CSP de moldura única; sem XFO e sem CORS; conferência de moldura no `prebuild`; URL de embarque `/embarcado?embarcado=1` | RF-15..RF-19, RF-57, RF-58, RI-04 | ADR 0020 (1–4) |
| D-06 | **Despacho do portador na borda**, em cinco passos: anônimo → 401; `ghdg_` → 401 sem introspecção; `ghda_` reconhecida pelo provedor **falso** montado → caminho falso sem marca; `ghda_` → troca; outro → `resolver_principal` de hoje | RF-29, RF-37, RF-52, L-12 | ADR 0018 (3); CT-3 |
| D-07 | **Troca**: método novo `trocar_credencial_de_acao` no mesmo adaptador de introspecção, com tempo-limite por chamada (padrão 1,5 s, repassado pela composição); guarda pura `conferir_resposta_da_troca` (`role` incondicional, `action_id`, `app_id`) antes da mesma `principal_de_introspeccao`; caso de uso `TrocarCredencialDeAcao` devolve o principal **e** a `ConfirmacaoDoHospedeiro`; o principal vale só para a requisição | RF-28, RF-30..RF-34, RF-51, RN-02, RNF-02 | contrato da troca |
| D-08 | **403 × 404**: `_autorizar` levanta `AcaoNaoPermitida`, subclasse de `AcaoDesconhecida`; só o caminho `ghda_` a traduz em 403 (`UNAUTHORIZED`); os outros caminhos seguem com 404. O "catálogo base" é o recortado pela superfície (D-18): ação de módulo excluído é inexistente, logo 404. A classe `AcaoNaoPermitida` (ao lado de `AcaoDesconhecida`, `apps/api/src/toc_api/dominio/federacao/catalogo.py:56`) e o `_autorizar` são da fatia D (T-51); a tradução em 403 na borda é da fatia C (T-15) | RF-35, RF-65 | ADR 0019; ADR 0022 (5) |
| D-09 | **Opção A**: `ProporAcao` aceita `confirmacao_do_hospedeiro`; com ela, `risk: confirm` atravessa `apresentar` → orçamento → `confirmar(DecisaoHumana.do_hospedeiro)` → reserva no banco → efeito → traço com decisor, via e hash; sem ela, para em `awaiting_approval`. `DecidirProposta` registra `DecisaoHumana.na_interface`. Migração 0010 aditiva | RF-38..RF-40, RF-52..RF-55, RN-03 | ADR 0018 (1, 2, 4, 5, 7); `data-model.md` |
| D-10 | **Orçamento e janela de repetição**: prazo de cerca de 4 s contado da chegada; desistência antes de mutar quando o restante é menor que o p95 da ação (estimador em memória, p95 inicial configurável); chave de idempotência derivada com janela de 60 s sobre o índice único do ADR 0011; código próprio novo `ORCAMENTO_ESGOTADO` (503) | RF-56, RNF-02 | ADR 0018 (6) |
| D-11 | **Limite de taxa em três camadas**: teto global de trocas (antes da troca), chave de origem de rede que nunca vem do cliente (antes da troca), inquilino (depois); 429 sem chamar o hospedeiro | RNF-03 | ADR 0020 (7); CT-4 |
| D-12 | **Manifesto gerado** por função pura do registro de telas do serviço, do catálogo, da **superfície de produção** (de onde sai a lista de exclusão) e da origem; eTLD+1 pela PSL completa (domínios privados incluídos) via `tldextract` com a lista embarcada, sem rede, no grupo de desenvolvimento; `scripts/check-manifesto.sh` passa a validar o gerado, com quatro sabotagens novas | RF-20..RF-24, RF-67, RNF-08 | ADR 0021; ADR 0022 (1) |
| D-13 | **Paridade das telas**: `toc.nuvem` entra no serviço; a interface exporta o registro por um teste exportador do Vitest; o pytest `paridade_de_telas` compara `id` e campos `ai_visible` e imprime as quatro contagens (serviço 17, interface 17, manifesto 7, excluídas 10); sem o arquivo exportado, falha nomeando o comando | RF-25..RF-27 | ADR 0021 (1–2); ADR 0022 (2) |
| D-14 | **Falhas só de Windows**: listadas no `qa-report.md` com a saída e a causa; corrigidas só quando o diff fica local ao teste ou ao script (a primeira candidata é o separador em `apps/api/tests/aplicacao/test_governanca_de_capacidades.py:319`, que passa a usar `as_posix()`); a CI Linux é o juiz | RF-49, RF-50 | — |
| D-15 | **Observabilidade da borda**: span com dois filhos (`toc.troca_da_credencial`, `toc.execucao`); atributos permitidos e proibidos no contrato da borda §7; teste que captura logs, spans e corpos e conta `ghda_` = 0 | RNF-04, RF-34, RF-36, P5 | contrato da borda §7 |
| D-16 | **Superfície de produção como dado puro de domínio**: apps/api/src/toc_api/dominio/federacao/superficie.py (novo) declara os onze módulos da tabela do ADR 0022 (nome, ciclo, estado, motivo, ações, telas) e `superficie_para(ambiente)`: completa só para `desenvolvimento` e `teste`, restrita para ausente, vazio e qualquer outro valor. As invariantes (toda ação e toda tela em exatamente um módulo) são conferidas na construção e por teste. A camada HTTP declara, ao lado de `criar_app`, a tabela "módulo → roteadores", e `criar_app` monta só os roteadores dos módulos da superfície; um teste exige que toda rota da aplicação completa pertença a exatamente um módulo | RF-62, RF-63 | ADR 0022 (1–3) |
| D-17 | **Recorte de dois roteadores para a superfície ficar exata**: a derivação `POST /toc/nc/derivacoes` sai do roteador da nuvem para um roteador próprio no mesmo arquivo (módulo `nuvem_derivacao`); a escrita genérica do núcleo (criar projeto genérico, nós, arestas, lixeira, excluir, restaurar) sai do roteador de projetos para um roteador próprio no mesmo arquivo (módulo `nucleo_generico`). Os caminhos e os casos de uso não mudam; muda o roteador que os carrega. Em produção, caminho inexistente dá 404 e caminho compartilhado com leitura dá 405 (CT-9) | RF-64, RF-66 | ADR 0022 (4, 5) |
| D-18 | **Catálogo e despacho recortados pela mesma superfície**: `catalogo_da_superficie(superficie)` (função pura em `superficie.py`, que lê `CATALOGO_TOC` ali dentro; `catalogo.py` só ganha a classe da D-08) devolve um `Catalogo` só com as ações dos módulos embarcados; a composição da federação passa a recebê-lo como argumento obrigatório em vez de usar `CATALOGO_TOC` direto (`apps/api/src/toc_api/infra/federacao/composicao.py:142`, `:152` e `:163`, D-28), e o executor passa a despachar só `action_id` presente no catálogo que recebeu, devolvendo `failed` sem executar para o resto, inclusive em proposta já gravada | RF-65 | ADR 0022 (2e) |
| D-19 | **Traço lido por caso de uso com capability** (B1 do 006): caso de uso novo `ConsultarTraco` em `apps/api/src/toc_api/aplicacao/federacao/`; anônimo → 401 (como hoje); sem `toc:read` → 403; com `toc:read` e sem `toc:write` → só as linhas do próprio `usuario_id`, pelo filtro que a porta já tem; com `toc:write` → as linhas do inquilino. A rota de `apps/api/src/toc_api/http/aph.py:396-404` deixa de ler `fed.tracos` e de decidir acesso | RF-68 | ADR 0022 (6) |
| D-20 | **Confirmar de novo uma proposta terminal não duplica o traço**: em `DecidirProposta`, o traço do ramo de `TransicaoInvalida` só é gravado quando o estado **lido** não era terminal e a proposta se tornou terminal nesta chamada (`apps/api/src/toc_api/aplicacao/federacao/acoes.py:450-464`); a resposta continua `409 INVALID_TRANSITION` | RF-69 | ADR 0022 (6) |
| D-21 | **Proposta não fica presa em `executing`**: em `_executar`, qualquer exceção que escapar do executor depois da reserva conclui a proposta `failed`, com mensagem fixa sem detalhe interno (RI-03), grava condicionada a `executing`, registra o traço e loga a exceção com `trace_id` (P5). A corrida (`CorridaDeDecisao`) continua com o tratamento de hoje. A queda do processo entre a reserva e o desfecho fica como risco residual (G-16) | RF-70 | ADR 0022 (6) |
| D-22 | **`context_hash` omitido falha fechado**: em `PropostaDeAcao.confirmar`, proposta **com** hash e decisão **sem** hash têm o mesmo desfecho do hash divergente (`apps/api/src/toc_api/dominio/federacao/proposta.py:364-368`). Proposta sem hash (a da borda federada, condição 10 do ADR 0018) não muda. A interface passa a enviar, na decisão por `/toc/propostas`, o hash que ela tem para a tela; hoje ela envia só `aprovado` (`apps/web/src/api/cliente.ts:389-392`), e a T-41 mede de onde vem o hash que ela manda na criação (`apps/web/src/api/cliente.ts:386`) antes de mudar. O fechamento vale nos **dois** caminhos de decisão: `POST /toc/propostas/{id}/decisao` (`apps/api/src/toc_api/http/roteadores/propostas.py:115`) e o `decidir` do APH (`POST /aph/sessions/{sessao_id}/proposals/{proposal_id}`, `apps/api/src/toc_api/http/aph.py:291`); nenhuma rota completa o hash ausente com o da proposta | RF-71 | ADR 0022 (6) |
| D-23 | **O grant confere o `app_id`** (ressalva do 003): a conferência de `app_id` da troca (D-07) vira guarda pura compartilhada, e `EstabelecerIdentidade` (`apps/api/src/toc_api/aplicacao/federacao/identidade.py:18`) a chama com o `APP_ID` da admissão antes de `principal_de_introspeccao`; `app_id` ausente ou divergente → 401 `UNAUTHORIZED` no embarque, sem sessão aberta | RF-72 | ADR 0022 (6) |
| D-24 | **A geração da nuvem preserva o texto humano** (ressalva do 007): `aplicar_geracao` preenche só entidade com texto vazio e só o racional vazio; texto já escrito fica, e o resultado devolve quantos foram preservados, que entra no span e no desfecho. As premissas e injeções continuam acumulando, como hoje (`apps/api/src/toc_api/dominio/nuvem.py:951-958`) | RF-73 | ADR 0022 (6) |
| D-25 | **A importação da S&T fica fechada, sem correção no 013**: a única entrada é `POST /toc/portabilidade/importacoes`, do módulo `portabilidade`, que não é montado em produção; o 404 dela entra no teste das rotas excluídas com nome próprio. A validação de `pai` e de ciclo vai para o ciclo de correção | RF-74 | ADR 0022 (6) |
| D-26 | **Os achados do 004 e do 005 que podem atravessar são medidos**: para o 403 sem traço nem log, o isolamento só por inquilino e os eventos de domínio não persistidos, uma linha no `qa-report.md` com o caminho da NC e da S&T por `arquivo:linha` e o veredito "atravessa" ou "não atravessa"; o que atravessar vai ao `gate-merge-013` como correção ou risco aceito. Junto, a mensagem ao `ghdaru` sobre o embarque pelo subconjunto | RF-75, RF-76 | ADR 0022 (7) |
| D-27 | **Um predicado só de ambiente, e a fábrica de produção recusa a superfície completa** (condições S1 e A3 do `gate-plan-013`): `e_ambiente_de_mentira(ambiente)` num módulo novo de domínio, apps/api/src/toc_api/dominio/federacao/ambiente.py, com comparação **exata** contra `desenvolvimento` e `teste` (sem `strip` nem `lower`, como o ADR 0022 decisão 3 diz "exatamente"); `superficie_para` e `criar_provedor_de_identidade` passam a chamá-lo, e a normalização de hoje (`apps/api/src/toc_api/infra/identidade/falso.py:127`) sai. Em `aplicacao()`, depois da conferência de tipo da D-03, se `superficie_para(ambiente)` for a completa, uma linha JSON com `ARRANQUE_SUPERFICIE_COMPLETA` e saída 78, qualquer que seja o provedor montado | RF-08, RF-63 | ADR 0020 (6); ADR 0022 (3) |
| D-28 | **Sem catálogo padrão e sem registro de telas inteiro na composição** (S2, A1, A2): o parâmetro `catalogo` do `ExecutorDoCatalogo` perde o padrão `CATALOGO_TOC` (`apps/api/src/toc_api/infra/federacao/executor.py:91`); `compor_federacao` passa a exigir `catalogo` e `registro_de_telas` como argumentos sem padrão, e usa o mesmo objeto recebido nas linhas `:142` (os casos de uso), `:152` (a composição), `:153` (o registro que `apps/api/src/toc_api/http/aph.py:218` usa para sanitizar o snapshot) e `:163` (`ComporCatalogo`). `superficie.py` ganha `registro_da_superficie(superficie)`, irmã da `catalogo_da_superficie`. A chamada em `apps/api/src/toc_api/http/app.py:98` passa os dois recortes. Fora de `catalogo.py`, `superficie.py` e dos testes, nenhum arquivo do serviço cita `CATALOGO_TOC` | RF-65, RF-67 | ADR 0022 (2e) |
| D-29 | **`ghda_` fora da borda é 401 sem introspecção** (S3): em toda rota que não é `POST /aph/actions/{action_id}`, o resolvedor único do portador (`resolver_principal`, `apps/api/src/toc_api/http/dependencias.py:44`, usado também pelo `principal_de` de `apps/api/src/toc_api/http/aph.py:115`) recusa a `ghda_` com 401 `UNAUTHORIZED` antes de qualquer chamada ao hospedeiro, inclusive a chave `ghda_teste` do provedor falso em desenvolvimento e teste; a credencial de ação vale para uma ação e só na borda | RF-29, RF-37 | ADR 0018 (3) |
| D-30 | **A troca não bloqueia o laço de eventos** (S4): o cliente `httpx` síncrono chamado de dentro de `async def` (`apps/api/src/toc_api/http/aph.py:147` e `:341`) passa a rodar por `anyio.to_thread.run_sync` (ou a rota vira `def` síncrona, que o FastAPI já leva para o pool de threads); a escolha vai ao `qa-report.md` com a medida | RNF-02 | — |
| D-31 | **Lista de referência das rotas da restrita** (A4): um arquivo versionado de testes, apps/api/tests/federacao/rotas_da_superficie_restrita.txt (novo), uma linha `MÉTODO caminho` por rota da aplicação restrita, ordenada; o teste compara a varredura de `app.routes` com o arquivo e falha nomeando a rota a mais ou a menos. Rota nova dentro de `aph.py` (módulo embarcado) entra só pela edição do arquivo, que aparece no diff | RF-62, RF-64 | ADR 0022 (2d) |
| D-32 | **Dívidas do caminho de produção aceitas pelo dono, por nome, antes do deploy** (S5): sessões em memória sem TTL nem teto; `POST /toc/embarque` sem limite de taxa; a decisão da proposta não amarrada a quem a propôs; as chaves vazias que `_marcas` (`apps/api/src/toc_api/infra/federacao/limitador.py:28`) nunca poda. Cada uma medida por `arquivo:linha` (T-52) e listada no `checklist.md` §6 como item que bloqueia o deploy até o aceite do dono; o painel não as aceita | — (dívida declarada) | `checklist.md` §6 |

## Corte por fronteira (para trabalho em paralelo sem colisão)

| Fatia | Arquivos que só ela escreve | Depende de |
|---|---|---|
| A · CI e portões | .github/workflows/ci.yml (novo); `apps/api/tests/integracao/conftest.py`; `scripts/evidencia.sh` (só se precisar de linha nova) | — |
| B · Identidade e arranque | `apps/api/src/toc_api/infra/configuracao.py`; `apps/api/src/toc_api/infra/identidade/falso.py`; `apps/api/src/toc_api/http/arranque.py`; apps/api/.env.example (novo); apps/api/src/toc_api/dominio/federacao/ambiente.py (novo, o predicado da D-27) | — (a T-46, que confere a superfície no arranque, espera a T-34 da G) |
| P · Portas (tarefa única, antes de C e D) | `apps/api/src/toc_api/dominio/federacao/portas.py` e os duplos de teste das portas | B |
| G · Superfície de produção | apps/api/src/toc_api/dominio/federacao/superficie.py (novo); `apps/api/src/toc_api/http/app.py`; `apps/api/src/toc_api/http/roteadores/nuvem.py`; `apps/api/src/toc_api/http/roteadores/projetos.py`; `apps/api/src/toc_api/infra/federacao/executor.py`; apps/api/tests/federacao/rotas_da_superficie_restrita.txt (novo, D-31) | B (o ambiente explícito e o predicado) |
| C · Troca e borda | `apps/api/src/toc_api/dominio/federacao/principal.py`; `apps/api/src/toc_api/infra/federacao/introspeccao.py`; `apps/api/src/toc_api/infra/federacao/limitador.py`; os casos de uso novos da troca e da consulta do traço em `apps/api/src/toc_api/aplicacao/federacao/`; `apps/api/src/toc_api/aplicacao/federacao/identidade.py`; `apps/api/src/toc_api/http/aph.py`; `apps/api/src/toc_api/http/dependencias.py` (D-29); `apps/api/src/toc_api/infra/federacao/composicao.py` | P, G |
| D · Governança da proposta | `apps/api/src/toc_api/dominio/federacao/catalogo.py` (só a classe `AcaoNaoPermitida`, D-08); `apps/api/src/toc_api/dominio/federacao/proposta.py`; o objeto de valor novo da decisão; `apps/api/src/toc_api/dominio/federacao/traco.py`; `apps/api/src/toc_api/aplicacao/federacao/acoes.py`; `apps/api/src/toc_api/infra/federacao/repositorio_sql.py`; `apps/api/src/toc_api/infra/federacao/memoria.py`; `apps/api/src/toc_api/infra/persistencia/tabelas.py`; a migração 0010 (nova); `apps/api/src/toc_api/dominio/federacao/wire.py` (um código); `scripts/evidencia-colada.json` (duas entradas) | P |
| E · Descritores | apps/api/Dockerfile, apps/api/.dockerignore, `railway.json`, deploy/producao.json, apps/web/vercel.json e os dois scripts da interface (todos novos); `apps/web/package.json` (`prebuild`) | — |
| F · Manifesto e telas | `apps/api/src/toc_api/dominio/federacao/telas.py`; o gerador (novo); a ferramenta de linha de comando (nova); `scripts/check-manifesto.sh`; o exportador e o teste de paridade; `apps/web/.env.example` e os testes da interface que citam `/toc/embarcado` | E (a origem vem de deploy/producao.json), G (a superfície) |
| H · Nuvem de Conflito | `apps/api/src/toc_api/dominio/nuvem.py`; `apps/api/src/toc_api/aplicacao/nuvem.py` | — |
| I · Interface da superfície | `apps/web/src/api/cliente.ts`; o componente de navegação da interface; apps/web/src/telas/superficie-de-producao.json (gerado pela ferramenta da fatia F, versionado) | F, D (a regra do hash, D-22) |

`composicao.py` é de C, que liga também o que D e G criaram: D e G entregam as peças com
teste de unidade, C as compõe. `catalogo.py` é escrito só pela D, e só para a classe
`AcaoNaoPermitida` (T-51, condição A5 do `gate-plan-013`); o recorte do catálogo é função de
`superficie.py` (D-18). `app.py` é da G; a única linha dele que C toca é a chamada
`compor_federacao(` (`apps/api/src/toc_api/http/app.py:98`), na T-47, depois de a T-35
fechar. O `acoes.py` é da D: a T-15 (C) não o edita, e a mudança do `_autorizar` e do
comentário de alcance vai para a T-51. Os documentos (mensagens, matriz, glossário,
`CHANGELOG.md`, site, a linha do round 013 em `docs/produto/rounds.md`, a medição da D-26)
ficam para a última onda, num contexto só.

## Reversibilidade (raia infra)

| Ação | Reversível? | Engenharia da reversão | Prova (vai ao `qa-report.md`) | Aprovação |
|---|---|---|---|---|
| Migração 0010 na CI e no desenvolvimento | sim | banco efêmero / `alembic downgrade 0009` | ciclo upgrade → downgrade → upgrade num esquema limpo, com a deriva de esquema verde nos dois sentidos | — |
| Migração 0010 em produção | sim, com perda das colunas novas no downgrade | branch do Neon antes; ensaio de restauração; exportar as três colunas antes do downgrade (`data-model.md` §3.4) | **fora deste ciclo**; registrado como pendente do dono no `checklist.md` §4 | **dono, explícita** |
| Descritores (Dockerfile, `railway.json`, `vercel.json`, deploy/producao.json) | sim | `git revert`; nada é aplicado em plataforma neste ciclo | CI verde com os testes estruturais | merge |
| Workflow de CI | sim | `git revert` | execução no pull request do ciclo | merge |
| Recusa de arranque e ambiente explícito | sim | `git revert`; quem desenvolve declara `TOC_AMBIENTE` | DoD 5–7 | merge |
| Superfície de produção (módulos excluídos fora do ar) | sim | uma linha na fonte única volta um módulo a `embarcado`; muda o manifesto, logo exige readmissão do dono | DoD 28–31 | merge (e readmissão, do dono) |
| Correções das ressalvas (D-19 a D-24) | sim | `git revert`; nenhuma muda esquema | DoD 32–37 | merge |
| Mensagens ao `ghdaru` e ao `protocolos` | sim (são arquivos daqui) | — | `ls mensagens/` | merge |
| ADRs 0018–0022 e as linhas em `docs/records/decisoes.jsonl` | não se reescrevem (somente acréscimo) | sucessão por ADR novo; linha nova de estado | `scripts/check-adrs-sucessao.sh` | gate do plano |
| Deploy, admissão, aceite em produção | — | — | **fora deste ciclo** | dono |

## Riscos

| # | Risco | Lacuna | Mitigação |
|---|---|---|---|
| G-1 | A credencial de ação está em `dev` no hospedeiro, não em `main`: "operável pelo chat" depende da promoção do 090 lá | L-02 | implementar contra o contrato do 090, com duplo por contrato; o aceite real é do ciclo infra |
| G-2 | O `protocolos` exigir credencial no checkout da CI | L-11 | CI vermelha até o dono prover segredo de leitura; nunca pulada |
| G-3 | A Vercel não preservar `Authorization` numa reescrita externa, ou reescrever o host de forma que o `has` não case | RF-19, RF-57 | prova estrutural aqui; prova real no aceite pós-deploy, primeiro item do roteiro do ciclo infra. No mesmo item, o fluxo SSE (Server-Sent Events) de `GET /aph/sessions/{sessao_id}/events` atravessando a reescrita externa da Vercel: tempo-limite da reescrita e bufferização conferidos com um turno real, os eventos chegando em ordem e sem esperar o fim do turno (nota de arquitetura do `gate-plan-013`; `checklist.md` §3) |
| G-4 | A expansão de `${PORT}` no `startCommand` do Railway não ser a de um shell | D-04 | `sh -c "exec …"` explícito; conferido no aceite pós-deploy |
| G-5 | O hospedeiro reescrever a consulta da `url` de embarque e perder `?embarcado=1` | L-07 | a tarefa T-26 confere no clone somente leitura do `ghdaru`; se reescrever, para e vira mensagem |
| G-6 | A janela de repetição deduplicar um pedido legítimo repetido em menos de 60 s | D-10 | a frase do `result` diz o que aconteceu; janela configurável; consequência declarada no ADR 0018 |
| G-7 | O estimador de p95 em memória volta ao valor inicial a cada reinício | D-10 | p95 inicial conservador e configurável; uma réplica (ADR 0020) |
| G-8 | Portões do método ficarem vermelhos por efeito colateral dos ADRs novos: `tools/product-site/README.md` já cola `adrs=16` com 17 ADRs no disco, e passará a 22 | R1, R2 | regenerar o site pelo gerador versionado (ADR 0008) na onda de documentos (T-32); medir antes |
| G-9 | Sabotagens novas mudarem as contagens que `scripts/tests/sabotagem/README.md` cola | R1 | atualizar o README no mesmo commit de cada sabotagem; `scripts/check-evidencia-colada.sh` cobra |
| G-10 | A paridade das telas exigir dependência nova para ler o registro TypeScript | D-13 | o exportador é um teste do Vitest, sem dependência; se não couber, a comparação roda no Vitest contra o JSON do serviço, e a troca do comando da DoD 15 vai ao `qa-report.md` como desvio declarado |
| G-11 | O apetite estourar | spec "Sai primeiro" | a ordem da spec, com o RI-05 à frente: navegação escondida (RI-05, parte da T-44), jornada viva (RI-04, T-31), resumo do job (RF-06, T-06), correção barata de Windows (RF-50, parte de T-30). Depois do item (3), e só nesta ordem, viram dívida declarada no `qa-report.md` e no `checklist.md` §6: D-20 (T-39), D-24 (T-42) e, por último, D-21 (T-40). Nunca saem: frente 2, troca com `action_id` e `app_id`, CSP de moldura única, as dez condições, ADR 0017, a superfície de produção com o 404 das rotas excluídas, as correções D-19, D-22 e D-23, e as condições do `gate-plan-013` (D-27 a D-31) |
| G-12 | O subconjunto usar o núcleo do 004 como biblioteca e herdar achados que a revisão atribuiu ao 004 ou ao 005 (403 sem traço, isolamento só por inquilino, eventos não persistidos) | L-15; CT-10 | medir antes do gate de merge (D-26, T-45); o que atravessar vira correção ou risco aceito com nome |
| G-13 | A correção do `context_hash` (D-22) invalidar toda decisão feita pela interface, que hoje não envia o hash na decisão | L-16 | a T-41 mede primeiro se a interface cria proposta com hash; a T-44 faz a interface enviá-lo na decisão no mesmo pull request; o teste de ponta da interface cobre criar e decidir |
| G-14 | Uma rota nova de um ciclo futuro nascer sem módulo e ser montada sem ninguém decidir | D-16 | a invariante "toda rota da aplicação completa pertence a exatamente um módulo" derruba a CI, e rota sem módulo nunca é montada na restrita |
| G-15 | A política por papel do hospedeiro ter sido decidida olhando 4 ações de leitura em 20, e o catálogo de produção ter 2 em 5 | RF-76 | mensagem ao `ghdaru` com o número novo; a decisão de política é de lá |
| G-16 | A queda do processo entre a reserva e o desfecho deixar a proposta em `executing` | D-21 | declarado no `checklist.md` §6; a reconciliação é do ciclo de correção; uma réplica e um worker reduzem a janela |
| G-17 | A interface embarcada perder fluxos que os usuários usariam (derivar a nuvem da ARA, editar o diagrama genérico, excluir e restaurar projeto) | ADR 0022 | é a consequência aceita do caminho (b); a navegação some no build de produção (RI-05); a volta de cada módulo é decisão do ciclo de correção |
| G-18 | Dívidas no caminho de produção que o embarque herda (sessões sem TTL nem teto, `POST /toc/embarque` sem limite de taxa, decisão não amarrada a quem propôs) | S5 do `gate-plan-013` | D-32: medidas por `arquivo:linha` (T-52) e aceitas **pelo dono, por nome**, no `checklist.md` §6 antes do deploy; o painel não as aceita |
| G-19 | O limitador acumular chaves vazias para sempre (`_marcas` nunca poda, `apps/api/src/toc_api/infra/federacao/limitador.py:28`), crescendo a memória com o número de chaves de origem distintas | S5 do `gate-plan-013` | dívida declarada (D-32), com a medida da T-52; uma réplica e reinício pela plataforma limitam o raio até o ciclo de correção |

## Gates (DoR / DoD)

**DoR — o ciclo não abre sem:**
- spec aprovada (`gate-spec-013`) e ADR 0017 registrado antes deste plano — os dois feitos;
- round 013 em `docs/produto/rounds.md` e a linha do 013 em `docs/roadmap.md` antes do gate
  do plano (RF-60) — presentes no branch; a linha do "Sai primeiro" do round ganhou o RI-05 e
  a ordem de corte das correções junto com as condições do `gate-plan-013` (M5);
- as cinco linhas novas de `docs/records/decisoes.jsonl` para os ADRs 0018 a 0022, por
  `scripts/record-decision.sh`, e `scripts/check-adrs-sucessao.sh` verde (T-03);
- `gate-plan-013` do painel sobre este plano e sobre a emenda da spec, com as decisões
  listadas abaixo — feito em 2026-12-05, 3x0, aprova com condições (linha `gate-plan-013` em
  `docs/records/decisoes.jsonl`); as condições estão em "Condições do `gate-plan-013`".

**DoD — o ciclo não fecha sem:** as 39 linhas da DoD da spec com a saída colada e o tamanho
examinado (R1, R2); a CI Linux verde no commit do fechamento; o ensaio da migração 0010; as
sabotagens S-01 a S-51 executadas e recusadas; as linhas da verificação do plano abaixo (as
das condições do `gate-plan-013` inclusive) com a saída colada; o `checklist.md` com o que é nosso marcado e
o que é do dono explicitamente pendente; a Cauda completa com evidência.

## Decisões que vão ao gate do plano

1. As leituras de Complexity Tracking que não são simples execução da spec: CT-3
   (precedência RF-29 × RF-52), CT-4 (letra do RNF-03), CT-5 (`vercel.json` com valores
   sugeridos e `estado`), CT-6 (a conta do registro §A.7 declarada no ADR 0018), CT-8
   (superfície completa em desenvolvimento e teste), CT-9 (405 em caminho compartilhado) e
   CT-10 (o núcleo do 004 como biblioteca do subconjunto).
2. Os ADRs 0018, 0019, 0020, 0021 e 0022, de Proposta para Aceita; o 0021 lido com a emenda
   da decisão 3 feita pelo 0022 (lista de exclusão derivada; as `toc.snt_*` no manifesto).
3. O código próprio novo `ORCAMENTO_ESGOTADO` e a janela de repetição de 60 s (D-10).
4. A dependência `tldextract` no grupo de desenvolvimento (D-12, RNF-08).
5. A URL de embarque `<origem>/embarcado?embarcado=1` (D-05, L-07).
6. A invariante I-1 sem restrição de banco nesta migração (`data-model.md` §3.1), como dívida
   para o ciclo infra.
7. A emenda da spec pelo caminho (b): RF-62..RF-76, RI-05, a nova redação do RF-27 e do
   RN-04, e as DoD 28 a 39.
8. **Ressalva a ressalva, corrigir no 013 ou fechar** (proposta do ADR 0022, decisão 6):

   | Ressalva | Ciclo | Proposta | Decisão |
   |---|---|---|---|
   | `GET /aph/traco` sem capability nem caso de uso (B1), com o escopo "próprias linhas com `toc:read`, inquilino com `toc:write`" | 006 | corrigir (D-19) | gate |
   | reconfirmar proposta terminal duplica o traço | 006 | corrigir (D-20) | gate |
   | proposta presa em `executing` por exceção fora do domínio | 006 | corrigir (D-21) | gate |
   | `context_hash` omitido falha aberto, e a interface passa a enviar o hash | 006 | corrigir (D-22) | gate |
   | `app_id` do grant não conferido | 003 | corrigir (D-23) | gate |
   | geração da nuvem sobrescreve as cinco entidades e o racional | 007 | corrigir (D-24) | gate |
   | importação da S&T sem validação de `pai` e de ciclo | 010 | fechar (D-25) | gate |
   | escrita genérica do núcleo (criar projeto genérico, nós, arestas, lixeira, excluir, restaurar) fora de produção | 004 | fechar (D-17) | gate |
   | demais ressalvas do 003, do 006 e do 010 (tabela do ADR 0022) | 003, 006, 010 | fora do 013, como dívida declarada | gate |

## Condições do `gate-plan-013`

O painel aprovou 3x0 com condições (linha `gate-plan-013` em `docs/records/decisoes.jsonl`,
2026-12-05). As propostas da tabela acima foram aceitas como estão (D-19 a D-25 no 013; o
resto como dívida), e os ADRs 0018 a 0022 passaram a Aceita, o 0021 lido com a emenda da
decisão 1 do 0022. Cada condição virou decisão, tarefa, teste e, onde ela prova que um portão
morde, sabotagem:

| Condição | Decisão | Tarefa | Teste ou prova | Sabotagem |
|---|---|---|---|---|
| S1 · `aplicacao()` sai 78 com a superfície completa, qualquer que seja o provedor; um predicado só de ambiente | D-27 | T-07, T-34, T-46 | `test_arranque_recusa_superficie_completa` (subprocesso: admissão completa, `TOC_AMBIENTE=teste`, `TOC_IDENTIDADES_FALSAS='{inválido'` → código ≠ 0); `test_predicado_de_ambiente_unico_*` (`Teste`, ` teste `, `desenvolvimentoo` com a mesma resposta nos dois lugares) | S-43, S-44 |
| S2 · executor sem catálogo padrão; o mesmo objeto recortado em toda a composição | D-28 | T-36, T-47 | `test_executor_sem_catalogo_padrao`; `test_composicao_usa_o_mesmo_catalogo_recortado` (por `is`: executor, `ComporCatalogo`, `ProporAcao`, `DecidirProposta`) | S-45, S-46 |
| S3 · `ghda_` fora da borda → 401 | D-29 | T-48 | `test_ghda_fora_da_borda_*` (`/aph/traco`, `/aph/catalog`, `/toc/propostas`, uma rota `/toc/*` → 401, zero chamadas ao duplo do hospedeiro) | S-48 |
| S4 · a troca não bloqueia o laço de eventos | D-30 | T-49 | `test_troca_fora_do_laco_de_eventos` (duplo lento; `/saude` concorrente < 200 ms) | S-49 |
| S5 · dívidas de produção aceitas pelo dono por nome; `_marcas` sem poda como dívida | D-32 | T-52 | `checklist.md` §6, itens bloqueantes com `arquivo:linha` | n/a: aceite do dono, não portão |
| S6 · hash omitido falha fechado nos dois caminhos de decisão | D-22 | T-41 | `test_contexto_omitido_nas_duas_rotas_*` (`/toc/propostas/{id}/decisao` e o `decidir` do APH → `cancelled`) | S-50 |
| A1 · `compor_federacao` exige o catálogo recortado; nenhum `CATALOGO_TOC` fora de `catalogo.py`, `superficie.py` e testes | D-28 | T-47 | linha "Sem catálogo inteiro na composição" da verificação abaixo | S-46 |
| A2 · registro de telas recortado na composição | D-28 | T-47 | `test_snapshot_de_tela_excluida_sanitizado` | S-47 |
| A3 · (a mesma do S1) | D-27 | T-07, T-34 | idem S1 | S-44 |
| A4 · lista de referência das rotas da restrita | D-31 | T-50 | `test_rotas_da_restrita_iguais_a_referencia` | S-51 |
| A5 · colisão de fatia em `acoes.py` e `catalogo.py` | D-08 | T-51 (D), T-15 (C) | corte por fronteira acima; a T-15 não edita `acoes.py` | n/a: posse de arquivo |
| A6 · testes de `criar_app(` sem `TOC_AMBIENTE` | D-16 | T-02 (medida), T-35 (correção no mesmo commit) | a contagem colada na T-02 e a suíte verde no commit da T-35 | n/a: medida e correção |
| Nota · SSE pela reescrita externa da Vercel | — | aceite pós-deploy (ciclo infra) | G-3; `checklist.md` §3 | n/a: aceite do dono |
| M1 · status da spec cita o gate | — | — | `spec.md`, linha de status | n/a: texto |
| M2 · relação 0021 × 0022 nos dois arquivos; status Aceita | — | — | cabeçalho "Emendado por" do 0021; `scripts/check-adr.sh`, `scripts/check-adrs-sucessao.sh` | n/a: registro |
| M3 · resposta do hospedeiro ao RF-76 antes da admissão | — | T-45 | `checklist.md` §5, item bloqueante do dono | n/a: do dono |
| M4 · ordinais do "Sai primeiro" | — | T-06, T-30, T-31, T-44 | `tasks.md` | n/a: texto |
| M5 · ordem de corte das correções | — | — | G-11; "Sai primeiro" da spec, do `tasks.md` e de `docs/produto/rounds.md` | n/a: texto |
| M6 · T-27 vermelho antes da T-14 | — | T-27 (Onda 3) | a falha da T-27 colada no `qa-report.md` antes do primeiro commit da T-14 | n/a: ordem |

## Verificação (DoD)

As 39 linhas da spec, §"Critérios de aceite (DoD)", com os comandos de lá, mais:

| Verificação do plano | Comando | Esperado |
|---|---|---|
| Plano completo | `scripts/check-specs.sh` | código 0; o 013 com as duas tabelas, os cinco `ART:` e a cauda |
| Caminhos citados | `scripts/check-caminhos.sh` | código 0 e o número de caminhos conferidos |
| ADRs | `scripts/check-adr.sh` e `scripts/check-adrs-sucessao.sh` | código 0; 22 ADRs examinados |
| Método | `scripts/check-conformance.sh 013 --ticked-only` durante o ciclo; sem a opção no fechamento | código 0 |
| Migração | ensaio upgrade → downgrade → upgrade na CI | sem resíduo; deriva de esquema verde |
| Superfície | `pytest -q -k "superficie_de_producao or rotas_excluidas or catalogo_de_producao"` | as três invariantes e o 404/405 de toda rota excluída, com as contagens impressas |
| Predicado único e arranque (D-27) | `pytest -q -k "predicado_de_ambiente_unico or arranque_recusa_superficie_completa"` | os três valores com a mesma resposta na superfície e na identidade; o subprocesso sai com código ≠ 0 e `ARRANQUE_SUPERFICIE_COMPLETA` na última linha |
| Sem catálogo inteiro na composição (D-28) | `grep -rln "CATALOGO_TOC" apps/api/src \| grep -vE "dominio/federacao/(catalogo\|superficie)\.py$"` | saída vazia; e `pytest -q -k "executor_sem_catalogo_padrao or composicao_usa_o_mesmo_catalogo_recortado or snapshot_de_tela_excluida"` verde |
| `ghda_` fora da borda (D-29) | `pytest -q -k ghda_fora_da_borda` | 401 nas quatro rotas, com a contagem de chamadas ao duplo impressa (`0`) |
| Troca fora do laço (D-30) | `pytest -q -k troca_fora_do_laco_de_eventos` | `/saude` concorrente < 200 ms, com o tempo medido impresso |
| Rotas da restrita (D-31) | `pytest -q -k rotas_da_restrita_iguais_a_referencia` | igual ao arquivo de referência, com o número de rotas impresso |
| Hash omitido nos dois caminhos (D-22) | `pytest -q -k contexto_omitido_nas_duas_rotas` | `cancelled` pelas duas rotas |
