# ADR 0018 — A confirmação feita no hospedeiro, provada pela troca da credencial de ação, é a decisão humana da proposta (opção A do gate duplo)

> Siglas: ADR — Architecture Decision Record (Registro de Decisão Arquitetural) · APH —
> Aplicação ↔ Harness · FSM — máquina de estados finitos · TOC — Teoria das Restrições ·
> HTTP — HyperText Transfer Protocol · JSON — JavaScript Object Notation · SHA-256 — Secure
> Hash Algorithm de 256 bits · OTel — OpenTelemetry · p95 — percentil 95 da latência medida ·
> RF/RNF — requisito funcional / não funcional da spec 013

- **Status**: Aceita (`gate-plan-013`, 2026-12-05, painel delegado 3x0 com condições)
- **Data**: 2026-12-04 · **Ciclo**: 013 (embarque no GHDARU App), escrito no plano
- **Decisor**: a escolha da opção A é do painel delegado do dono no `gate-spec-013` (3x0,
  com dez condições; ADR 0017). Este ADR registra o **desenho** que cumpre as dez condições
  e vai ao `gate-plan-013` junto com o plano. Ratificado, passa a "Aceita" por linha nova em
  `docs/records/decisoes.jsonl`, nunca por reescrita deste corpo.
- **Sucede**: nenhum. Reaproveita o ADR 0009 (a interface decide proposta por
  `/toc/propostas`) e o ADR 0011 (a reserva `confirmed → executing` no banco e a chave de
  idempotência que deduplica) sem reabrir nenhum dos dois.
- **Princípios tocados**: **P2 (INEGOCIÁVEL), como interpretação, sem emenda e sem
  incremento da versão da constituição.** O item 4 do P2 diz que o verbo mutador "nasce
  como `action_proposal` e atravessa a máquina de estados (proposta → confirmação →
  execução → traço)"; o item 8 diz que o portão "se resolve por política declarada por tipo
  de ação — nunca por origem alegada pelo cliente". Este ADR lê os dois assim: a confirmação
  exigida pelo item 4 é uma **decisão humana registrada na FSM única**, e o texto não exige
  que ela aconteça numa tela da própria aplicação; e a origem dessa decisão é **provada** pela
  troca autenticada (a `ghda_` só existe porque uma pessoa confirmou no hospedeiro), nunca
  alegada por quem chama. Nada do texto do P2 muda; por isso é leitura, e não emenda.
  Toca também os **Princípios II e III do Maestro** (o humano continua decidindo, uma vez, no
  ponto em que vê a ação; o gate continua proporcional ao risco), o **P3** (a marca vem do
  tipo do caminho, não de dado), o **P4** (cada condição tem teste que nasce vermelho) e o
  **P5** (decisor, via e o hash dos parâmetros no traço).

## Contexto

O hospedeiro já pede a confirmação humana antes de chamar uma ação federada
(`permission="ask"`, contrato do ciclo 090 dele, §5). Desde o ciclo 090, a chamada leva uma
**credencial de ação** `ghda_`, de uso único e 30 segundos de vida, que só é emitida dentro
do handler da ação **depois** da confirmação, e que a TOC troca na introspecção
(`ghdaru/specs/090-identidade-na-chamada-da-acao/contracts/chamada-de-acao-federada.md`).

Do lado de cá, a borda `POST /aph/actions/{action_id}` cria uma segunda proposta em
`awaiting_approval` para toda ação mutadora (`apps/api/src/toc_api/http/aph.py:380-391`). Não
existe tela nem rota que a decida: a porta `listar_pendentes` existe
(`apps/api/src/toc_api/dominio/federacao/portas.py:74`) e ninguém a chama. A pessoa confirma
no chat, a TOC responde "aguardando confirmação humana", e a proposta morre por TTL. É o
**gate duplo** da spec 013, frente 6.

## Decisão

**1. Uma proposta, uma FSM, uma decisão humana — registrada no agregado.** Para ação
`risk: confirm` chamada com uma `ghda_` **trocada com sucesso** e com o `action_id` igual ao
do caminho, a borda cria a proposta, a apresenta (`proposed → awaiting_approval`) e a
confirma na mesma chamada com uma `DecisaoHumana(decisor = user.id da troca, via =
hospedeiro)`. A FSM não ganha transição nova: o caminho é o mesmo que a interface percorre
quando a pessoa clica em confirmar (ADR 0009). O que muda é **quem registrou a decisão**,
nunca **se ela existe** (RN-03 da spec 013).

**2. A marca "decidido no hospedeiro" vem do tipo do caminho, nunca do texto do token.**
Só o caso de uso que faz a troca (`TrocarCredencialDeAcao`) constrói o objeto de valor
`ConfirmacaoDoHospedeiro`; `ProporAcao` só aceita a via `hospedeiro` quando recebe esse
objeto. Uma função de aptidão conta, por árvore sintática, os lugares do serviço que
constroem `ConfirmacaoDoHospedeiro` e exige exatamente um. A sabotagem que a constrói na
borda HTTP derruba o portão.

**3. A ordem de despacho do portador na borda, e a tensão RF-29 × RF-52 resolvida por
precedência.** A spec pede as duas coisas: "`ghda_` segue **só** pela troca, nunca pelo
provedor de desenvolvimento" (RF-29) e "`TOC_IDENTIDADES_FALSAS` aceita chave com prefixo
`ghda_`, e essa chave segue o caminho do provedor falso, sem a marca" (RF-52, condição 5). A
leitura que satisfaz as duas:

1. sem `Authorization` → anônimo → 401 (como hoje);
2. `ghdg_` → 401, sem chamar a introspecção (RF-37);
3. `ghda_` **e** o provedor montado é do tipo `ProvedorDeIdentidadeFalso` **e** ele reconhece
   o token → caminho do provedor falso, sem marca (RF-52);
4. `ghda_` → teto global e limite por chave (429), troca, conferências (RF-28..RF-31, RF-51);
5. qualquer outro portador → `resolver_principal`, exatamente como hoje (L-12).

Como a fábrica de produção recusa subir com o provedor falso montado (ADR 0020, decisão 6),
o passo 3 **não existe em produção**, e lá o RF-29 vale sem exceção. A precedência só opera
em `desenvolvimento` e `teste`, onde o RF-52 a pede. A tensão vai declarada ao gate do
plano.

**4. A reserva vai ao banco antes do efeito, com a decisão junto.** A transição
`confirmed → executing` é gravada pela reserva condicionada do ADR 0011 **antes** de o
executor tocar o domínio, e a mesma linha já leva `decisor_id` e `via_da_decisao`. Quem não
grava, não executa.

**5. O traço registra o decisor, a via e o hash dos parâmetros executados.** A `ghda_`
amarra a **ação**, não os **parâmetros** (ADR 0043 do hospedeiro). O traço grava o SHA-256
do JSON canônico dos parâmetros executados (chaves ordenadas, sem as chaves de governança
`__…__`), e não os parâmetros: em produção eles serão texto real de usuário (L-09), e o
traço é o registro de leitura mais aberto do serviço. Os parâmetros em si continuam onde já
estavam, na coluna `args` da proposta. **Risco residual declarado**: um hospedeiro
comprometido pode mandar, sob uma credencial válida para a ação, parâmetros diferentes dos
que a pessoa confirmou. A TOC não tem como saber; o hash no traço permite a reconciliação
depois, e a mensagem ao `ghdaru` sugere amarrar o hash dos parâmetros na própria troca
(RF-59).

**6. Mutação tardia: desistir antes, deduplicar depois.** O hospedeiro espera 5 s. A borda
trabalha com prazo próprio de cerca de 4 s, contado da chegada da requisição (RNF-02):

- **Antes de mutar**: se o tempo que resta até o prazo for menor que o p95 da execução
  daquela ação, a borda **desiste**. A proposta vai a `cancelled` (evento `invalidar`, com
  motivo), o traço registra a desistência, e a resposta é 503 com o código próprio novo
  `ORCAMENTO_ESGOTADO`. O p95 sai de um estimador em memória alimentado pela duração
  medida de cada execução (a mesma que o span OTel mede); antes de juntar amostras
  suficientes, vale um p95 inicial configurável.
- **Depois de mutar**: a confirmação vinda do hospedeiro leva uma chave de idempotência
  **derivada**, `hospedeiro:` + SHA-256 de (inquilino, usuário, `action_id`, parâmetros
  canônicos, janela de tempo), e é o índice único do ADR 0011 que garante uma execução por
  chave. A janela de repetição é de 60 s, configurável; a borda consulta a chave da janela
  corrente e a da anterior, para a repetição que atravessa a fronteira da janela. Uma
  repetição dentro da janela devolve o desfecho da primeira, sem executar de novo; se a
  primeira ainda estiver executando, a borda espera por ela só até o prazo e, esgotado,
  responde 503 `ORCAMENTO_ESGOTADO`. O traço é a fonte para reconciliar o que o hospedeiro
  registrou como falha por tempo.

Consequência declarada da janela: a mesma pessoa pedindo **a mesma** ação **com os mesmos**
parâmetros duas vezes em menos de um minuto recebe o desfecho da primeira. A frase do
`result` diz isso. Variar qualquer parâmetro, ou esperar a janela, executa de novo.

O código `ORCAMENTO_ESGOTADO` entra no registro único do §A.7, sob a permissão do Anexo A
("PODE adicionar os seus", desde que documentados). Com este acréscimo, quando a tarefa que
o implementa entrar, o `CODIGOS_PROPRIOS` tem 43 linhas com esta forma, e o registro §A.7
inteiro (mínimo normativo mais os próprios) tem 50 códigos. As duas entradas de
`scripts/evidencia-colada.json` que cobram essa conta são reapontadas do ADR 0014 para este
no mesmo commit do código.

**7. Os outros portadores não mudam.** A sessão do embarque e `/toc/propostas` continuam
exigindo a decisão na própria TOC (ADR 0009): proposta mutadora chamada por qualquer
portador que não seja uma `ghda_` trocada para em `awaiting_approval` (RF-39). Uma chave do
provedor falso com prefixo `ghda_` também para lá (RF-52).

**8. Sem `context_hash` no caminho federado, e isso fica dito.** A confirmação do APH-5.4
compara o snapshot da tela de onde a proposta nasceu com o da confirmação. Não há snapshot
de tela federada no contexto do modelo do hospedeiro (o leitor de `ai_actions` é o A3 do
lado de lá, fora deste ciclo). O APH-5.4 **não se aplica** a este caminho: a proposta
nasce sem `context_hash`, e a confirmação não o confere. Quando o snapshot federado
existir, este item volta à mesa por ADR novo.

## As dez condições do painel × o mecanismo

| Condição (`gate-spec-013`) | Onde é cumprida |
|---|---|
| 1 · vale só para `ghda_` trocada com `action_id` igual | decisão 3, passo 4; a conferência de `action_id` vem antes de existir principal |
| 2 · FSM única, com traço da decisão e de quem decidiu | decisões 1 e 5 |
| 3 · sessão do embarque e `/toc/propostas` seguem exigindo a decisão na TOC | decisão 7 |
| 4 · origem provada pela troca autenticada, não alegada | decisões 2 e 3 |
| 5 · marca pelo tipo do caminho, nunca pelo texto do token | decisão 2 e a aptidão que conta os construtores |
| 6 · decisor e via no agregado; `data-model.md` obrigatório | decisão 1; `specs/013-embarque-no-ghdaru/data-model.md` |
| 7 · `confirmed → executing` no banco antes do efeito | decisão 4 |
| 8 · parâmetros ou hash no traço, risco residual, mensagem ao `ghdaru` | decisão 5 |
| 9 · mutação tardia tratada, com teste | decisão 6 |
| 10 · ausência de `context_hash` declarada | decisão 8 |

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| **Opção B**: manter a segunda proposta e dar à TOC uma lista de pendentes para decidir | Descartada pelo painel. Pede à pessoa duas confirmações da mesma intenção, em duas telas, e a segunda fica numa superfície que ela não está olhando. O gate vira formalidade, que é o que o Princípio III do Maestro chama de gate desproporcional |
| Executar a ação mutadora vinda do hospedeiro **sem** proposta | Quebra a letra do item 4 do P2: o verbo mutador deixa de atravessar a FSM e o traço perde a decisão. É atalho, não interpretação |
| Marcar a via pelo prefixo `ghda_` do token | Transforma texto do portador em autorização. Uma chave de desenvolvimento batizada com o prefixo pularia o gate (é exatamente o caso que a condição 5 descreve) |
| Pedir ao hospedeiro uma chave de idempotência no corpo | O corpo é exatamente `{"params": …}` pelo contrato do 090, e mudá-lo é escrita no `ghdaru` (P1). Vai como sugestão na mesma mensagem do hash dos parâmetros |
| Chave de idempotência derivada **sem** janela de tempo | O índice único do ADR 0011 é permanente: a mesma ação com os mesmos parâmetros nunca mais executaria para aquela pessoa |

## Consequências

- **Boas.** A pessoa confirma uma vez, no lugar onde vê a ação, e a ação executa. A
  auditoria da TOC diz quem decidiu e por onde, e guarda o hash do que executou.
- **Custo aceito.** Uma gravação a mais por chamada (a reserva com a decisão) e uma
  migração aditiva (decisor e via na proposta; decisor, via e hash no traço), descrita no
  `data-model.md` do ciclo e sujeita ao bloco de reversibilidade da raia infra.
- **Risco residual.** Os parâmetros não são amarrados pela credencial (decisão 5). Fica
  declarado aqui e no `qa-report.md`, e sai do nosso lado só quando o hospedeiro amarrar o
  hash na troca.
- **Dívida.** O estimador de p95 e a espera pela execução em curso vivem em memória do
  processo. Valem com uma réplica e um worker (ADR 0020); com duas, entram na mesma classe
  que o ADR 0011 já declara para a sessão de conversa.

## Verificação

| O que | Como |
|---|---|
| A opção A executa uma vez, com decisor e via | `pytest -q -k gate_duplo` (DoD 21 da spec 013) |
| `executing` vai ao banco antes do efeito | `scripts/check-trava-da-proposta.sh` e o teste de integração do ciclo contra PostgreSQL real |
| A marca não vem do texto | `pytest -q -k gate_duplo` com a chave `ghda_teste` do provedor falso, que para em `awaiting_approval`; aptidão dos construtores de `ConfirmacaoDoHospedeiro` com sabotagem |
| Mutação tardia | `pytest -q -k mutacao_tardia` (DoD 23) |
| A conta do registro §A.7 | `scripts/check-evidencia-colada.sh`, com as duas entradas reapontadas para este ADR |
