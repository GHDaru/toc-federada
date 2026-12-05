# Dossiê do `gate-merge-013` — o que o painel decide

> Siglas: TOC — Teoria das Restrições · APH — Aplicação ↔ Harness · CI — integração contínua ·
> DoD — Definition of Done (Definição de Pronto) · ADR — Architecture Decision Record ·
> NC — Nuvem de Conflito · S&T — Estratégia e Táticas · RF — requisito funcional da spec 013.

Uma página para o painel delegado (ADR 0017). Montado pelo QA em 2026-12-05, sobre a ponta
`3e3e608` da branch `claude/013-embarque-no-ghdaru` e a CI 47558747853 (commit `ae881c1`;
o `3e3e608` só acrescenta linhas a `docs/records/decisoes.jsonl`). A evidência de cada linha
está no [`qa-report.md`](qa-report.md) §3i. O `TAIL:gate` **não** está marcado: é do painel.

## 1 · O que embarca

O subconjunto sólido do ADR 0022, servido pela superfície **restrita**, que é o padrão de
todo valor de `TOC_AMBIENTE` fora de `desenvolvimento` e `teste`, exatos:

- **4 módulos embarcados de 11**: `federacao` (003, 006), `projetos_leitura` (004, só
  leitura), `nuvem` (007, sem a derivação) e `snt` (010).
- **7 excluídos**: `nucleo_generico`, `nuvem_derivacao`, `ara`, `arvores`, `cadeia`,
  `focalizacao` e `portabilidade`. A fonte é
  `apps/api/src/toc_api/dominio/federacao/superficie.py`.
- **5 ações, 2 de leitura**: `toc.listar_projetos` e `toc.exportar_projeto` (`read`);
  `toc.generate_conflict_cloud`, `toc.suggest_assumptions` e `toc.suggest_injections`
  (`confirm`).
- **7 telas**: `toc.projetos`, `toc.nuvem`, `toc.configuracao` e as quatro `toc.snt_*`.
  As quatro da S&T só circulam depois deste gate (RF-27).
- **52 rotas** na restrita, iguais à lista de referência. São **96** as rotas excluídas:
  94 respondem 404 e 2 respondem 405, com **0** casos de uso invocados.
- **Interface**: a navegação de produção oferece só projetos, NC e S&T (RI-05).

Os números saem da CI 47558747853, job `servico`, das linhas impressas pelo pytest.

## 2 · DoD, linha a linha

Legenda: **V** = verde, com evidência · **V\*** = verde com limite declarado · **X** =
vermelho, com a decisão que o carrega.

| DoD | Estado | Onde |
|---|---|---|
| 1 a 4 (CI, pulos, portões no job, saída por fora) | V | CI 47558747853 |
| 5 a 7 (ambiente explícito, recusa do falso, token fixo → 401 em 46 rotas) | V | pytest local e CI |
| 8, 9 (imagem: 78 + `ADMISSAO_`; `jq` do `railway.json`; varredura 0/0/0) | V | job `imagem` |
| 10, 11 (`frame-ancestors` único, sem XFO, sem CORS, V-1 a V-8) | V | `vercel.json` e pytest |
| 12, 13, 15, 31 (manifesto: 7 telas, 5 ações, 11 sabotagens recusadas) | V | CI `check-manifesto.sh` |
| 14 (`validate_manifest` do hospedeiro, `erros: 0`) | V\* | medido em `dev@40f4fcb8` do `ghdaru` (§3b), não refeito |
| 16 a 21, 23 (troca, borda, 403/404, orçamento, gate duplo, mutação tardia) | V | pytest local e PostgreSQL da CI |
| 22 (ADRs 22, `adr-0017` = 1) | V | `check-adr.sh`, `check-adrs-sucessao.sh` |
| 24 (Windows, CI verde, nenhum `skipif`) | **X** | a CI não está verde: só o `check-caminhos.sh` do `portoes` (abaixo) |
| 25 (segredo fora do bundle: 0) | V | job `interface` |
| 26 (aderência, caminhos, links, specs) | **X** na parte do `check-caminhos.sh` | decisão `caminhos-home-user-pendente-013` |
| 27 (mensagens, round 013, interruptor no checklist) | V | §3i |
| 28 a 30, 32 a 37 (superfície, rotas excluídas, catálogo, traço, reconfirmar, exceção, hash omitido, `app_id`, texto humano) | V | pytest local e CI |
| 38 (achados que atravessam ≥ 3) | V | §3g.1 |
| 39 (navegação de produção) | V | Vitest, 330 de 330 na CI |
| P-2 (`check-caminhos.sh` → 0) | **X** | o mesmo vermelho: 98 citações `/home/user/<repositório irmão>`, nenhuma do 013 |
| P-4 (`check-conformance.sh 013` → 0) | **X** | os dois pisos do método (55 e 61) acima do ciclo 013, anteriores a este ciclo (§3i) |
| P-5 (ensaio da 0010 sem resíduo) | V\* | o teste passou na CI; a linha que ele imprime ficou capturada pelo pytest (§3i) |

## 3 · Cauda

| Passo | Veredito | O que mudou por causa dele |
|---|---|---|
| `TAIL:review` | aprova com ressalvas | R-4 (`e219f90`), R-5 (`487c2d5`), R-6 (`ab5a917`), R-7 medido (§3g.1, §3g.2), R-8 corrigido |
| `TAIL:security` | aprova com ressalvas | S-1 e S-2 (`6373255`), S-3 (`60fe2b0`); resultado por item no §3i |
| `TAIL:mutation` | S-01 a S-51 com sabotagem executada; tabela no §3i | S-11 a S-14 refeitas com a saída impressa; a varredura da S-22 sabotada em bancada; só em parte, declaradas: S-18 (SQL offline), S-23 (sem o `jq`), S-16 (limite medido). O `check-conformance.sh` **não** confere este passo aqui (piso 55, §3i.9) |
| `TAIL:gate` | **aberto** | este dossiê |

## 4 · Dívidas aceitas pelo dono (checklist §6)

O dono aceitou por nome, em 2026-12-05, as **oito** dívidas do caminho de produção: sessões
sem TTL, decisão não amarrada a quem propôs, limitador sem poda, limite por origem global
atrás do proxy, `origem` vinda do cliente, `/saude` com host e nome do banco, varredura do
bundle estreita, e imagem e `uv` sem digest. Aceitou também os **três** achados do 004 e do
005 que atravessam para o subconjunto. O registro é a linha `dono-aceita-dividas-013`. A
dívida do embarque sem limite de taxa foi corrigida e saiu da lista.

## 5 · O que continua aberto, e é do dono ou do hospedeiro

- **Bloqueante para a admissão**: a resposta do hospedeiro à
  `mensagens/010-para-ghdaru-embarque-pelo-subconjunto.md` (RF-76, condição M3, checklist §5).
  Não bloqueia o merge. Bloqueia admitir.
- **Infra de produção**: origem e projeto na Vercel, serviço no Railway, segredos,
  `deploy/producao.json` → `decidido-pelo-dono`, a migração 0010 no Neon com branch de
  backup, e o aceite pós-deploy da reescrita e do SSE. Tudo isso está no checklist §3 e §4,
  e nada disso faz parte deste gate.
- **`FEDERATION_REMOTE_ACTIONS_ENABLED`** não liga para a TOC antes do aceite em produção (RF-61).

## 6 · Tarefas que ficam abertas, e por quê

| Tarefa | Falta |
|---|---|
| T-03 | o aceite pedia os cinco portões com código 0 **antes** do `gate-plan-013`. O `check-caminhos.sh` e o `check-conformance.sh --ticked-only` saem 1 |
| T-13 | a aptidão dos construtores de `ConfirmacaoDoHospedeiro` está verde no pytest, mas **não entrou** no agregador `scripts/evidencia.sh` |
| T-30 | o aceite pede CI Linux verde no mesmo commit; o `portoes` está vermelho só pelo `check-caminhos.sh` |
| T-31 | a jornada J-01 não foi regenerada sob os cabeçalhos do `vercel.json`. O script sobe `vite` de desenvolvimento, não o build servido com os cabeçalhos; depende de soquete Unix do PostgreSQL e de `playwright`, ausentes nesta máquina (§3i). É o item (1) do "Sai primeiro" |

## 7 · Para onde vai o merge — a pergunta que o painel precisa responder

**O que o repositório diz.** A constituição do projeto não traz modelo de branches: a busca por
`branch`, `main` e `dev` em `docs/governance/constitution.md` não acha nada. O modelo vem do
método e do procedimento local:

- `scripts/promote-main.sh:2`: "promotes dev -> main (Maestro's "merge gate")". As linhas
  `:12-13` trazem `DEV` = `dev` e `MAIN` = `main` como padrões. As linhas `:37-44` abortam a
  promoção se o `check-conformance.sh` sair vermelho.
- `docs/governance/operating-model.md:210`: "pull request → human merge gate → release".
  As linhas `:248-249` e `:268` dizem que o gate se registra em `docs/records/decisoes.jsonl`
  pelo `promote-main.sh`.
- `docs/governance/como-fechar-um-ciclo.md:15`: "Promover `dev` → `main` é **aprovar o
  merge**". As linhas `:69-71` dizem que a branch de trabalho deste repositório **não se chama
  `dev`**: chama-se `claude/toc-federada-roadmap-docs-rbtk5b`, informada ao script por
  `MAESTRO_DEV_BRANCH`.

Portanto o destino do merge do 013 é a branch de integração
`claude/toc-federada-roadmap-docs-rbtk5b`, que faz o papel de `dev`. A `main` só recebe a
**promoção** depois, pelo gate humano do `promote-main.sh`.

**O estado medido** (2026-12-05, depois de `git fetch`):

```text
$ git rev-list --count origin/main..origin/claude/toc-federada-roadmap-docs-rbtk5b   → 10
$ git rev-list --count origin/claude/toc-federada-roadmap-docs-rbtk5b..HEAD         → 74
$ git rev-list --count HEAD..origin/claude/toc-federada-roadmap-docs-rbtk5b         → 0
$ git rev-list --count origin/main..HEAD                                            → 84
$ git merge-base --is-ancestor origin/main HEAD; echo $?                            → 0
$ grep -c "gate-main" docs/records/decisoes.jsonl                                   → 1   (gate-main-4d94081, ciclo 001)
```

O merge na branch de integração é um **avanço rápido**: a base é ancestral do 013, com 0
commits divergentes. A `main` tem só o ciclo 001 promovido, com um único `gate-main`. Os
ciclos 003 a 012 vivem nos 10 commits da base que **nunca passaram por gate de promoção**.
Uma promoção para a `main` hoje levaria 003 a 013 juntos, 84 commits, e o
`promote-main.sh:37-44` abortaria pelo `check-conformance.sh` vermelho.

**O que o painel decide.** (a) Confirmar o destino da branch de integração. (b) Registrar
que a promoção para a `main` é outro gate, do dono, e que ela carrega 003–012 sem gate próprio.
Isso exige decisão expressa, ou a revisão daqueles ciclos ([`revisao-dos-ciclos-003-012.md`](revisao-dos-ciclos-003-012.md))
como insumo dela.
