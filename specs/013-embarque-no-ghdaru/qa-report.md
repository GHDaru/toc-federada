# QA report 013 — Embarque no GHDARU App

> Siglas: QA — *Quality Assurance* (garantia de qualidade) · DoD — Definition of Done
> (Definição de Pronto) · CI — integração contínua · APH — Aplicação ↔ Harness · ADR —
> Architecture Decision Record (Registro de Decisão Arquitetural) · RF/RI/RNF — requisitos da
> spec 013 · R1–R5 — regras herdadas (`CLAUDE.md`) · ARA — Árvore da Realidade Atual · NC —
> Nuvem de Conflito · S&T — Estratégia e Táticas · SHA — Secure Hash Algorithm.

- **Date**: 2026-12-05 · **Lane**: infra · **Verdict**: em andamento — Ondas 0, 1, 2 e 2b
  executadas por quem implementou; o resto do ciclo, a Cauda e o gate estão pendentes.
- **Branch**: `claude/013-embarque-no-ghdaru`. Ambiente desta bateria: Windows 11, Git Bash,
  Python 3.13 do `uv`, sem PostgreSQL local (os testes de integração pulam aqui; o juiz é o
  job `servico` da CI Linux, D-01). O `protocolos` lido em `04eca6d4`.

> **R1 e R2.** As saídas abaixo são coladas da execução, com o comando ao lado. Onde a
> evidência só existe na CI (o primeiro push do workflow, o tempo total, o bloco no resumo do
> job), a linha diz **pendente** e o porquê: nenhum push foi feito nesta execução.

## 0 · Onda 0 — verificação primeiro

### T-01 · A DoD executável: linha → comando → esperado → tarefa

As 39 linhas da spec (§ Critérios de aceite) e as linhas da verificação do plano. O comando
é o da spec ou do plano; a coluna "tarefa" é quem o faz ficar verde.

| # | Comando | Esperado | Tarefa |
|---|---|---|---|
| 1 | `ls .github/workflows/` e a execução no PR | `ci.yml`; link e código de saída da execução | T-05 |
| 2 | `pytest -q -rs` no job `servico` (com `TOC_EXIGIR_POSTGRES=1`) | resumo colado; nenhuma razão de pulo que cite banco ou `DATABASE_URL` | T-04, T-05 |
| 3 | `npx vitest run`, `scripts/check-canal.sh`, `scripts/check-arquitetura.sh`, `scripts/evidencia.sh`, `scripts/tests/run-sabotagem.sh` no workflow | todos no job, o bloco do agregador no resumo | T-05, T-06 |
| 4 | sabotagem S-02; `grep -rn "continue-on-error" .github` | `scripts/check-manifesto.sh` → `2`; grep vazio | T-05 |
| 5 | `pytest -q -k ambiente_ausente` | `Configuracao()` e a leitura sem `TOC_AMBIENTE` não montam o falso | T-07 |
| 6 | `pytest -q -k arranque_recusa_falso` | subprocesso ≠ 0 e `ARRANQUE_IDENTIDADE_FALSA` na última linha; afirma o tipo | T-08 |
| 7 | `pytest -q -k token_fixo_em_producao` | 401 em toda rota autenticada, contagem impressa | T-07 |
| 8 | `docker build` + `docker run` sem variáveis | `78` e `ADMISSAO_` na última linha | T-20 |
| 9 | `jq` sobre `railway.json`; varredura da imagem | réplicas 1, `/saude`, `arranque:aplicacao` com 1 worker; `0` segredos | T-20, T-21 |
| 10 | `jq` sobre `vercel.json`; build sabotado; `curl -H "Origin: https://evil.example"` | um `frame-ancestors`, sem XFO; build vermelho; sem `Access-Control-Allow-Origin` | T-22, T-23 |
| 11 | `pytest -q -k reescrita` | V-1..V-8 | T-22, T-26 |
| 12 | `pytest -q -k manifesto_de_admissao` | parâmetro ausente nomeado; `toc.ghdaru.com.br` recusado; `ghdaru-toc.vercel.app` aceito; `0` "Rascunho" e `.example` | T-25 |
| 13 | `scripts/check-manifesto.sh` com as sabotagens novas | todas recusadas, contagem colada | T-25 |
| 14 | `validate_manifest` do clone somente leitura do `ghdaru` | `erros: 0` e o commit lido | T-25 |
| 15 | `pytest -q -k paridade_de_telas` | serviço 17, interface 17, manifesto 7, excluídas 10; S-27 vermelha | T-24 |
| 16 | `pytest -q -k credencial_de_acao` | 200 na ativa, 401 nos outros, nenhum caso de uso nos 401 | T-11, T-14 |
| 17 | o mesmo teste + `grep -c "ghda_"` em logs e corpos | principal e traço da troca; `0` | T-13, T-14 |
| 18 | `pytest -q -k credencial_de_acao_hospedeiro` | 401 nosso, 5xx e timeout → 5xx, nada executado | T-12, T-14 |
| 19 | `pytest -q -k borda_recusas` | 403/404 na ordem; `ghdg_` → 401 com zero chamadas | T-14, T-15 |
| 20 | `pytest -q -k orcamento_da_borda` | prazos, 429 pelo teto global, contagem impressa | T-14, T-19 |
| 21 | `pytest -q -k gate_duplo` | executada na mesma chamada com decisor e via; `executing` antes do efeito | T-16, T-18 |
| 22 | `scripts/check-adr.sh`, `scripts/check-adrs-sucessao.sh`; `grep -c adr-0017 docs/records/decisoes.jsonl` | `0` e denominador; `1` | T-03 |
| 23 | `pytest -q -k mutacao_tardia` | desistência antes de mutar; uma execução só | T-19 |
| 24 | lista de Windows no QA; CI verde; `grep -rn "skipif" apps/api/tests` | sem entrada nova | T-04, T-30 |
| 25 | `npm run build` + `grep -rEc "ghda?_[A-Za-z0-9_-]{20,}" apps/web/dist`; `grep -rn "VITE_.*CREDENTIAL" apps/web` | `0`; vazio | T-23 |
| 26 | `scripts/contar-aderencia-aph.py`, `scripts/check-caminhos.sh`, `scripts/check-links.sh`, `scripts/check-specs.sh` | `0` e denominador | T-28, T-33 |
| 27 | `ls mensagens/`; `grep -n "Round 013" docs/produto/rounds.md`; `grep -c FEDERATION_REMOTE_ACTIONS_ENABLED` no checklist | as mensagens; ≥ `1` | T-29 |
| 28 | `pytest -q -k superficie_de_producao` | 11 módulos, 5 ações, 7 telas; invariantes; ausente/vazio/`producao`/desconhecido → restrita | T-34, T-35 |
| 29 | `pytest -q -k rotas_excluidas` | 404/405, zero casos de uso, casos nomeados, contagem | T-35 |
| 30 | `pytest -q -k catalogo_de_producao` | 5 ações; `/aph/catalog` sem excluída; `toc.suggest_udes` → 404 `ACTION_NOT_FOUND`; proposta gravada → `failed` | T-36, T-47, T-14 |
| 31 | `pytest -q -k manifesto_de_admissao` | 7 telas e 5 ações; exclusão byte a byte; `MANIFESTO_SEM_MODULO` | T-43 |
| 32 | `pytest -q -k traco_por_capability` | 403 / próprias / inquilino / 401 / nenhuma | T-37 |
| 33 | `pytest -q -k reconfirmar_terminal` | 409 e traço continua `1` | T-39 |
| 34 | `pytest -q -k execucao_com_excecao_fora_do_dominio` | `failed` gravada, um traço, sem pilha | T-40 |
| 35 | `pytest -q -k contexto_omitido` e `npx vitest run` | o desfecho do hash divergente | T-41, T-44 |
| 36 | `pytest -q -k grant_app_id` | 401 sem sessão; `toc` → 201 | T-38 |
| 37 | `pytest -q -k geracao_preserva_texto_humano` | byte a byte; contagem de preservados | T-42 |
| 38 | `grep -c "atravessa" specs/013-embarque-no-ghdaru/qa-report.md` | ≥ `3`, com `arquivo:linha` | T-45 |
| 39 | `npx vitest run` | navegação de produção sem os excluídos | T-44 |
| P-1 | `scripts/check-specs.sh` | `0`; o 013 completo | T-03 |
| P-2 | `scripts/check-caminhos.sh` | `0` e o número conferido | T-03, T-33 |
| P-3 | `scripts/check-adr.sh` e `scripts/check-adrs-sucessao.sh` | `0`; 22 ADRs | T-03 |
| P-4 | `scripts/check-conformance.sh --ticked-only 013` (sem a opção no fechamento) | `0` | T-03, T-33 |
| P-5 | ensaio upgrade → downgrade → upgrade da 0010 na CI | sem resíduo | T-17 |
| P-6 | `pytest -q -k "superficie_de_producao or rotas_excluidas or catalogo_de_producao"` | invariantes e 404/405 com contagens | T-34, T-35, T-36 |
| P-7 | `pytest -q -k "predicado_de_ambiente_unico or arranque_recusa_superficie_completa"` | mesma resposta nos dois lados; `ARRANQUE_SUPERFICIE_COMPLETA` | T-34, T-46 |
| P-8 | `grep -rln "CATALOGO_TOC" apps/api/src \| grep -vE "dominio/federacao/(catalogo\|superficie)\.py$"` e `pytest -q -k "executor_sem_catalogo_padrao or composicao_usa_o_mesmo_catalogo_recortado or snapshot_de_tela_excluida"` | vazio; verde | T-36, T-47 |
| P-9 | `pytest -q -k ghda_fora_da_borda` | 401 nas quatro rotas, `0` chamadas | T-48 |
| P-10 | `pytest -q -k troca_fora_do_laco_de_eventos` | `/saude` < 200 ms | T-49 |
| P-11 | `pytest -q -k rotas_da_restrita_iguais_a_referencia` | igual ao arquivo, número impresso | T-50 |
| P-12 | `pytest -q -k contexto_omitido_nas_duas_rotas` | `cancelled` pelas duas | T-41 |

**Sabotagens S-01 a S-51** — como cada uma se aplica e a recusa esperada. As executadas nesta
bateria estão em §1–§3 com a saída; as outras são da tarefa da coluna, quando ela abrir.

| S | Tarefa | Aplicação | Recusa esperada |
|---|---|---|---|
| S-01 | T-05 | `continue-on-error: true` num passo do workflow | o passo de guarda sai 1 |
| S-02 | T-05 | sem o checkout do `protocolos` | `scripts/check-manifesto.sh` sai 2; job vermelho |
| S-03 | T-04 | teste de integração com pulo próprio "sem DATABASE_URL" | a guarda do `-rs` no job `servico` sai 1 |
| S-04 | T-07 | o padrão `"desenvolvimento"` de volta ao campo, depois à leitura | `test_ambiente_ausente_*` vermelho, cada metade |
| S-05 | T-08 | a conferência de tipo trocada pelo valor de `TOC_AMBIENTE` | o caso do registro em `teste` vermelho |
| S-06 | T-11 | sem a comparação de `action_id` | casos de `action_id` vermelhos |
| S-07 | T-11 | `role` recusado só com `app_id` | caso de `role` sem `app_id` vermelho |
| S-08 | T-12 | a composição não repassa o tempo-limite | teste de tempo-limite vermelho |
| S-09 | T-13 | `ConfirmacaoDoHospedeiro` construída em `apps/api/src/toc_api/http/aph.py` | aptidão dos construtores vermelha |
| S-10 | T-14 | marca pelo prefixo `ghda_` do texto | `ghda_teste` deixa de parar em `awaiting_approval` |
| S-11 | T-14 | `ghdg_` mandada à introspecção | contagem ≠ 0 |
| S-12 | T-14 | `X-Forwarded-For` do cliente como chave | vermelho |
| S-13 | T-14 | teto global desligado | vermelho |
| S-14 | T-14 | token ecoado no `result` de erro | contagem de `ghda_` ≠ 0 |
| S-15 | T-15 | `_autorizar` volta a levantar `AcaoDesconhecida` | o 403 vermelho |
| S-16 | T-15 | um `Depends` de autorização na rota | `test_a_camada_http_nao_decide_acesso_em_lugar_nenhum` vermelho |
| S-17 | T-16 | confirmar a partir de `awaiting_approval` sem decisão | vermelho |
| S-18 | T-17 | `downgrade` que esquece uma coluna | ensaio com resíduo; deriva vermelha |
| S-19 | T-18 | reserva depois do efeito | `scripts/check-trava-da-proposta.sh` e integração vermelhos |
| S-20 | T-18 | via `hospedeiro` a partir de booleano | teste de tipo vermelho |
| S-21 | T-19 | sem a conferência do orçamento | desistência vermelha |
| S-22 | T-20 | `.env.example` copiado para a imagem | varredura vermelha |
| S-23 | T-21 | `numReplicas: 2`; depois `startCommand` com `criar_app` | vermelho, cada uma |
| S-24 | T-22 | `vercel.json` editado à mão (XFO; 2ª origem; `/aph/` depois do fallback; sem `has`) | V-1, V-2, V-4, V-5 ou V-8 |
| S-25 | T-23 | `VITE_GHD_HOST_ORIGIN=https://outro.exemplo` | build sai 1 |
| S-26 | T-23 | string com forma de credencial (fictícia) num módulo da interface | varredura acha 1 |
| S-27 | T-24 | sem `toc.nuvem` no serviço; tela em dois módulos | vermelho |
| S-28 | T-25 | sem a igualdade de `capabilities_required` no portão | "capability extra" passa; portão sai 1 |
| S-29 | T-25 | padrão de origem com `.example` no gerador | `manifesto_de_admissao` vermelho |
| S-30 | T-34 | `toc.suggest_constraint` fora de `focalizacao` | invariante (a) vermelha nomeando a ação |
| S-31 | T-35 | roteador da ARA incluído fora da tabela | a rota da ARA responde na restrita |
| S-32 | T-34 | `superficie_para(None)` → completa | caso (c) vermelho |
| S-33 | T-36 | executor despacha pela tabela inteira | caso da proposta gravada vermelho |
| S-34 | T-35 | `POST /toc/nc/derivacoes` de volta ao roteador da nuvem | caso nomeado vermelho |
| S-35 | T-37 | a rota volta a ler `fed.tracos.listar` | "só `toc:read`" vermelho |
| S-36 | T-39 | traço sempre que `proposta.terminal` | contagem 2 |
| S-37 | T-40 | sem a captura em `_executar` | proposta presa em `executing` |
| S-38 | T-41 | volta `contexto_hash is not None and` | o omitido confirma |
| S-39 | T-38 | sem a guarda no `EstabelecerIdentidade` | `app_id` `outra` vermelho |
| S-40 | T-42 | `aplicar_geracao` sem conferir o texto atual | caso de A vermelho |
| S-41 | T-43 | `toc.ara` fora de todo módulo | `MANIFESTO_SEM_MODULO` |
| S-42 | T-44 | arquivo da superfície ignorado no build de produção | navegação para a ARA aparece |
| S-43 | T-46 | sem a conferência de superfície em `aplicacao()` | subprocesso sai 0 |
| S-44 | T-34 | `.strip().lower()` de volta à identidade (ou à superfície) | `Teste` e ` teste ` divergem |
| S-45 | T-36 | `catalogo: Catalogo = CATALOGO_TOC` de volta ao executor | `test_executor_sem_catalogo_padrao` vermelho |
| S-46 | T-47 | `ComporCatalogo` volta a receber `CATALOGO_TOC` | teste por `is` vermelho |
| S-47 | T-47 | `REGISTRO_DE_TELAS` inteiro na composição | campo da `toc.ara` passa na restrita |
| S-48 | T-48 | sem a recusa da `ghda_` no `resolver_principal` | `ghda_teste` volta a passar |
| S-49 | T-49 | troca direto no `async def` | `/saude` > 200 ms |
| S-50 | T-41 | a rota do APH completa o hash ausente | o caso do APH confirma |
| S-51 | T-50 | `GET /aph/sonda` nova em `apps/api/src/toc_api/http/aph.py` | vermelho nomeando a rota |

### T-02 · O ponto de partida, medido (R1)

Suíte do serviço no commit `5a017b8` (antes de qualquer código do ciclo), Windows:

```text
$ cd apps/api && uv run pytest -q -rs -p no:cacheprovider
6 failed, 1433 passed, 176 skipped, 11 warnings in 347.69s (0:05:47)
# pulos por razão, contados das linhas SKIPPED:
#   175 "PostgreSQL indisponível em postgresql+psycopg://toc@/toc_federada?host=/var/run/postgresql&port=5433"  (L-01)
#     1 "repositório da norma não montado em /home/user/protocolos" (tests/contrato/test_http_autorizacao.py:295)
```

As 6 falhas são as conhecidas só de Windows (T-30 / D-14): `test_governanca_de_capacidades.py`
(separador `\` na chave do dicionário, linha 332), as duas de subprocesso em
`test_arranque_e_admissao.py` (retorno 1 e `stderr` `None`) e as três de portão chamado como
executável em `test_portas_da_federacao.py` (`OSError: [WinError 193]`). Medido nesta bateria,
a causa do `stderr` `None` é dupla: sem `SYSTEMROOT` o interpretador filho não inicia, e com
ele o filho escreve o log acentuado na página de código do console e a leitura UTF-8 do pai
perde o `stderr` inteiro (`UnicodeDecodeError` na thread de leitura). Os testes de subprocesso
novos deste ciclo passam `SYSTEMROOT` e `PYTHONIOENCODING=utf-8`; os antigos ficam para a T-30.

Telas nos três registros (F-16), por busca do padrão de `id`:

```text
$ grep -cE "^\s*id: ['\"]toc\." apps/web/src/telas/registro.ts                → 17
$ grep -cE '^\s*id="toc\.' apps/api/src/toc_api/dominio/federacao/telas.py       → 16
$ grep -cE '"id": "toc\.[a-z_]+",' specs/006-acoes-governadas-e-snapshot/contracts/manifesto.json → 12 (telas; 20 ações)
```

Códigos de `wire.py`:

```text
$ grep -cE '^    "[A-Z][A-Z0-9_]*": ' apps/api/src/toc_api/dominio/federacao/wire.py   → 42
$ W=…/wire.py; echo $(( $(grep -cE '^    "[A-Z][A-Z0-9_]*",$' $W) + $(grep -cE '^    "[A-Z][A-Z0-9_]*": ' $W) ))  → 49
```

`/aph/openapi.json`: **não é servido** (`GET /aph/openapi.json → 404`; `GET /openapi.json → 200`).

Rotas da aplicação completa (varredura recursiva de `app.routes`, porque na versão instalada
do FastAPI — 0.141.1 — os roteadores incluídos ficam aninhados em `_IncludedRouter` e uma
leitura rasa devolve só `/saude` e as rotas de documentação): **144 rotas (método × caminho)**;
com `TOC_AMBIENTE=producao` e o token fixo, 142 → 401, `POST /toc/embarque` → 400 (autentica
por grant no corpo, não por portador) e `GET /saude` → 200. O registro de hoje: **20 ações**
em `CATALOGO_TOC` e **16 telas** em `REGISTRO_DE_TELAS`, contra 20 ações e 17 telas da tabela
do ADR 0022 (a 17ª é `toc.nuvem`, que a T-24 acrescenta).

G-5 (o hospedeiro reescreve a consulta da `url`?), no clone somente leitura do `ghdaru` em
`dev@40f4fcb8`: **não reescreve**. `apps/web/src/features/federation/domain/frame.ts:79`
devolve `src: screen.embed_url` sem tocar a consulta, e
`apps/api/src/ghdaru_api/http/manifest_loader.py:234` copia `manifest["url"]` para
`embed_url`.

Condição A6 — arquivos de teste que chamam `criar_app(` sem declarar `TOC_AMBIENTE`:

```text
$ for f in $(grep -rln "criar_app(" apps/api/tests | sort); do grep -L "TOC_AMBIENTE" "$f"; done
tests/contrato/test_http_conflito_de_versao.py
tests/contrato/test_saude.py
tests/federacao/test_arranque_e_admissao.py
# 17 arquivos chamam criar_app(
```

O primeiro é falso positivo da busca: ele passa o `AMBIENTE` do `conftest.py` de contrato,
que declara `TOC_AMBIENTE=teste`. Os outros dois foram corrigidos no commit da T-35.

### T-03 · Os registros dos ADRs e os portões

As cinco linhas dos ADRs 0018–0022 já estavam em `docs/records/decisoes.jsonl` antes desta
execução (linhas `adr-0018` a `adr-0022`, de 2026-12-04, e as `adr-00NN-aceita` de
2026-12-05, depois do `gate-plan-013`); o ADR 0017 está registrado (`adr-0017`, 2026-12-04).
Nenhum `scripts/record-decision.sh` foi rodado aqui, e o arquivo não foi tocado.

```text
$ scripts/check-adr.sh
✓ 22 ADR(s): one row each, every row linked to a real file, and the status in the
  index agreeing with the status the ADR declares about itself.
exit=0
$ scripts/check-adrs-sucessao.sh
  ADRs examinados: 22  ·  linhas de tabela no índice: 23  ·  linhas em docs/records/decisoes.jsonl: 32
  verificações executadas: 88  ·  sucessões declaradas: 0  ·  sucedidos declarados: 0  ·  linhas adr-* conferidas: 22
exit=0
$ scripts/check-specs.sh
    013: seções 15/15 presentes, 15 preenchidas · tipos 8/8 · DoD 39/39 linhas com comando · RF 70/70 citados em DoD ou tasks · …
  sinais medidos ao todo: 180 (14 por spec, menos os declarados não aplicáveis por isenção)
exit=0
$ scripts/check-caminhos.sh
✗ 187 caminho(s) citado(s) que não existem:   (126 deles absolutos em /home/user/…)
  arquivos varridos: 178
  caminhos conferidos: 2305  ·  isentos declarados: 331  ·  entregas futuras declaradas: 115  ·  moldes ignorados: 78
exit=1
$ scripts/check-conformance.sh --ticked-only 013
✗ mutation floor 55 is above the newest cycle 013 — TAIL:mutation was charged to nobody.
✗ declared-absence floor 61 is above the newest cycle 013 — 'pendente' would pass as evidence everywhere.
exit=1
```

Dois vermelhos, os dois **anteriores a este ciclo** e não corrigidos aqui (fora das fatias):
o `check-caminhos.sh` no Windows lista os arquivos com `\` (`docs\adr\…`, `specs\001-…`), e as
isenções e entregas futuras são casadas por prefixo com `/`; os 126 caminhos absolutos em
`/home/user/…` são do ambiente de origem dos ciclos antigos. O `check-conformance.sh` acusa os
pisos de mutação (55) e de ausência declarada (61) acima do número do ciclo 013 — regra do
método instalado, não deste ciclo. Os dois ficam para quem decide: a CI Linux dirá se o
`check-caminhos.sh` é só de Windows.

## 1 · Onda 1 — fatia A · CI

**T-04 · pulo por banco vira falha.**
Vermelho — `tests/integracao/test_pulo_por_banco_vira_falha.py::test_pulo_por_banco_vira_falha_com_toc_exigir_postgres`:

```text
SKIPPED [1] test_usa_o_banco.py:3: PostgreSQL indisponível em postgresql+psycopg://toc@127.0.0.1:1/banco_que_nao_existe: (psycopg.errors.ConnectionTimeout) connection timeout expired
FAILED tests/integracao/test_pulo_por_banco_vira_falha.py::test_pulo_por_banco_vira_falha_com_toc_exigir_postgres
1 failed, 1 passed, 2 warnings in 272.11s (0:04:32)
```

Verde (a fixture chama `pytest.fail` com a mesma mensagem quando `TOC_EXIGIR_POSTGRES=1`):
`2 passed, 2 warnings in 54.18s`. Nenhum `skipif` novo: `grep -rn "skipif" apps/api/tests` → 0
linhas. Sabotagem **S-03**, simulada fora do repositório com a mesma guarda do job `servico`:

```text
SKIPPED [1] test_sabotagem_s03.py:5: sem DATABASE_URL
$ guarda do job servico
3:SKIPPED [1] test_sabotagem_s03.py:5: sem DATABASE_URL
::error::teste pulado por falta de banco — na CI isso é vermelho (RF-02)
exit=1
```

**T-05 · o workflow.** `.github/workflows/ci.yml` com os jobs `servico`, `interface`, `imagem`
(só o `docker build`, completado na T-20) e `portoes`; `permissions: contents: read`; ações
fixadas por SHA (resolvidas por `git ls-remote` das etiquetas: `actions/checkout` v4.2.2
`11bd71901bbe5b1630ceea73d27597364c9af683`, `actions/setup-python` v5.6.0
`a26af69be951a213d495a4c3e4e4022e16d87065`, `actions/setup-node` v4.4.0
`49933ea5288caeca8642d1e84afbd3f7d6820020`, `astral-sh/setup-uv` v6.4.3
`e92bafb6253dcd438e0484186d7669ea7a8ca1cc`); PostgreSQL 16 de serviço com autenticação
confiada (nenhuma senha); `protocolos` em `04eca6d4a267358be2e2a583f8ceef22deb137f5`.

```text
$ grep -rn "continue-on-error" .github; echo $?        → 1 (vazio)
$ grep -nE "uses: " .github/workflows/ci.yml | grep -vE "@[0-9a-f]{40} "; echo $?  → 1 (nenhuma ação sem SHA)
```

Sabotagens: **S-01** (cópia do workflow com `continue-on-error: true` no passo do Vitest):

```text
.github/workflows/ci.yml:115:        continue-on-error: true
::error::saída por fora num workflow (RF-05)
passo de guarda exit=1
```

**S-02** (o schema do `protocolos` ausente, pela variável que o portão já lê):

```text
$ TOC_SCHEMA_MANIFESTO=/nao/existe/…/federacao-manifesto.schema.json scripts/check-manifesto.sh
── Manifesto da aplicação × schema normativo do Anexo B ──
✗ schema normativo ausente: /nao/existe/protocolos/padrao/schemas/federacao-manifesto.schema.json
exit=2
```

**Pendente (sem push nesta execução):** o vermelho do primeiro push, o tempo total (< 10 min)
e o verde. **Bloqueio do dono, medido:** o `GHDaru/protocolos` **não é público**
(`git -c credential.helper= ls-remote https://github.com/GHDaru/protocolos` → `could not
read Username`; `api.github.com/repos/GHDaru/protocolos` → 404 sem credencial). O checkout
com o token padrão do job vai falhar, e os jobs `servico` e `portoes` ficam vermelhos até o
dono prover um segredo de leitura (G-2, L-11). O workflow não referencia segredo nenhum.

**T-06 · o bloco do agregador.** Passo `set -o pipefail; scripts/evidencia.sh | tee -a
"$GITHUB_STEP_SUMMARY"`: o `tee` escreve no log e no resumo, e o código do agregador sobrevive
ao cano:

```text
com pipefail exit=1
sem pipefail exit=0
```

Pendente: o link da execução e o bloco colado (exige push).

## 2 · Onda 2 — fatias B e P

**T-07 · ambiente explícito.** Vermelho (com o predicado já criado, para o vermelho ser de
comportamento e não de importação):

```text
FAILED …::test_ambiente_ausente_no_campo_nao_monta_o_falso
FAILED …::test_ambiente_ausente_na_leitura_nao_monta_o_falso[bruto0|bruto1|bruto2]
FAILED …::test_ambiente_ausente_a_aplicacao_recusa_o_token_publico
FAILED …::test_ambiente_exato_valor_aproximado_monta_o_que_nega[Teste| teste |TESTE|Desenvolvimento|desenvolvimento ]
10 failed, 8 passed, 2 warnings in 13.28s
```

Verde: `apps/api/src/toc_api/dominio/federacao/ambiente.py` (`e_ambiente_de_mentira`, comparação
exata), `Configuracao.ambiente: str | None = None`, a leitura devolvendo `None` para ausente ou
só espaço e o valor **como veio** no resto, e a fábrica de identidade chamando o predicado.
`test_token_fixo_em_producao_recebe_401_em_toda_rota_autenticada` imprime
`rotas autenticadas conferidas com o token fixo: 142 · fora do 401: 0` (é caracterização:
com `producao` o provedor já negava). Sabotagem **S-04**:

```text
$ S-04a: o campo volta a ter o padrao "desenvolvimento"
FAILED …::test_ambiente_ausente_no_campo_nao_monta_o_falso
1 failed, 17 passed
$ S-04b: a leitura volta a ter o padrao "desenvolvimento"
FAILED …::test_ambiente_ausente_na_leitura_nao_monta_o_falso[bruto0|bruto1|bruto2]
FAILED …::test_ambiente_ausente_a_aplicacao_recusa_o_token_publico
4 failed, 14 passed
```

**T-08 · a fábrica recusa o falso pelo tipo.** Vermelho: importação de
`recusar_identidade_falsa` e, no processo de verdade com a admissão fictícia e
`TOC_AMBIENTE=desenvolvimento`:

```text
{"nivel": "info", "evento": "admissao_aceita", "app_id": "toc", …}
subiu com ProvedorDeIdentidadeFalso
exit=0
```

Verde: `4 passed in 22.16s` (`pytest -q -k arranque_recusa_falso` casa os três de recusa).
Sabotagem **S-05** (conferência pelo valor `== "desenvolvimento"`):

```text
FAILED …::test_arranque_recusa_falso_montado_pelo_registro_em_teste
FAILED …::test_arranque_recusa_falso_pelo_tipo_e_nao_pela_variavel
FAILED …::test_arranque_aceita_o_provedor_que_nega_mesmo_com_ambiente_de_mentira
3 failed, 1 passed
```

**T-09 · exemplo de ambiente.** `apps/api/.env.example` sem valor secreto, com
`TOC_AMBIENTE=desenvolvimento`; o `apps/api/README.md` aponta para ele e diz que qualquer
outro valor monta a restrita. `scripts/check-vazamento.sh` **vermelho no Windows, por causa
anterior**: os três achados são de `scripts/tests/run-sabotagem.sh:172`, `:180` e `:184`,
linhas marcadas `SABOTAGEM-SINTETICA`; a isenção casa `caminho.startswith("scripts/tests/")`
(`scripts/check-vazamento.sh:106`) e o Windows entrega `scripts\tests\…`. Nenhum achado nos
arquivos deste ciclo. O verde é da CI Linux. A exclusão da imagem é da T-20.

**T-10 · portas.** Vermelho: `ImportError: cannot import name 'EstimadorDeLatencia'`. Verde:
`27 passed` em `test_portas_da_federacao.py` (as 3 falhas restantes do arquivo são as de
Windows da T-02). `por_chave_de_idempotencia` real na memória (com teste) e no SQL; a troca
no `IntrospeccaoHttp` e o estimador em memória nascem com a forma e levantam
`NotImplementedError` nomeando a T-12 e a T-19 — ver §5, desvio 2.
`scripts/check-arquitetura.sh` → `Contracts: 3 kept, 0 broken.`

## 3 · Onda 2b — fatia G · superfície de produção

**T-34 · a superfície como dado puro.** Vermelho:
`ModuleNotFoundError: No module named 'toc_api.dominio.federacao.superficie'`. Verde, com as
contagens impressas:

```text
  ações do catálogo conferidas: 20 · sem módulo: [] · em mais de um: []
  telas do registro conferidas: 16 · declaradas nos módulos: 17 · sem módulo: [] · em mais de um: []
  módulos: 11 · embarcados: 4 · ações na restrita: 5 (2 de leitura) · telas na restrita: 7
  TOC_AMBIENTE='Teste'              → superfície restrita · identidade que nega tudo
  TOC_AMBIENTE=' teste '            → superfície restrita · identidade que nega tudo
  TOC_AMBIENTE='desenvolvimentoo'   → superfície restrita · identidade que nega tudo
  TOC_AMBIENTE='teste'              → superfície completa · identidade falsa
  TOC_AMBIENTE='desenvolvimento'    → superfície completa · identidade falsa
  TOC_AMBIENTE='producao'           → superfície restrita · identidade que nega tudo
  TOC_AMBIENTE=''                   → superfície restrita · identidade que nega tudo
  TOC_AMBIENTE=None                 → superfície restrita · identidade que nega tudo
23 passed in 0.68s
```

Sabotagens:

```text
$ S-30: toc.suggest_constraint sai do modulo focalizacao
E       AssertionError: ação sem módulo: ['toc.suggest_constraint']
2 failed, 21 passed
$ S-32: superficie_para(None) devolve a completa
FAILED …::test_superficie_de_producao_fora_dos_dois_valores_e_a_restrita[None]
FAILED …::test_predicado_de_ambiente_unico_superficie_e_identidade_concordam[''|None]
3 failed, 20 passed
$ S-44: .strip().lower() volta a falso.py
E           AssertionError: TOC_AMBIENTE='Teste': superfície restrita, identidade falsa — os dois lados divergem
E           AssertionError: TOC_AMBIENTE=' teste ': superfície restrita, identidade falsa — os dois lados divergem
2 failed, 6 passed, 15 deselected
```

**T-35 · a composição monta por superfície.** Vermelho (antes do código):

```text
  rotas excluídas conferidas: 0 · 404: 0 · 405: 0 · casos de uso invocados: 0
E       AssertionError: a restrita não excluiu quase nada — o recorte não aconteceu
E       AssertionError: assert ['AbrirProjetoARA'] == []      # GET /toc/ara/projetos/{id} na "restrita"
E       assert 422 == 404                                     # POST /toc/nc/derivacoes
E       assert 422 == 405                                     # POST /toc/projetos
E       assert 200 == 404                                     # GET /toc/projetos/lixeira
```

Verde: a tabela "módulo → roteadores" (`ROTEADORES_POR_MODULO`) em
`apps/api/src/toc_api/http/app.py`, `criar_app` montando só os módulos da superfície, a
superfície guardada na composição; a derivação em `roteador_de_derivacao` de
`apps/api/src/toc_api/http/roteadores/nuvem.py`; a escrita genérica em `roteador_generico` de
`apps/api/src/toc_api/http/roteadores/projetos.py`, com a leitura em `roteador_de_leitura`.

```text
  rotas excluídas conferidas: 96 · 404: 94 · 405: 2 · casos de uso invocados: 0
  rotas da completa: 144 · com módulo: 144 · sem módulo: 0 · em mais de um: 0
10 passed, 2 warnings in 10.63s
```

Suíte inteira no commit da T-35 (condição A6, com `test_saude.py` e
`test_arranque_e_admissao.py` declarando `TOC_AMBIENTE=teste`):
`6 failed, 1500 passed, 176 skipped, 13 warnings in 302.64s` — as 6 falhas são as mesmas 6 de
Windows da T-02, nominalmente. Sabotagens:

```text
$ S-31: roteador da ARA incluido fora da tabela, incondicionalmente
E       AssertionError: assert ['AbrirProjetoARA'] == []
FAILED …::test_rotas_excluidas_casos_nomeados[GET-/toc/ara/projetos/{projeto_id}-404]
1 failed, 9 passed
$ S-34: POST /toc/nc/derivacoes de volta ao roteador da nuvem
FAILED …::test_rotas_excluidas_casos_nomeados[POST-/toc/nc/derivacoes-404]
FAILED …::test_fabrica_de_producao_monta_superficie_restrita
2 failed, 8 passed
```

**T-36 · catálogo e despacho recortados.** Vermelho: importação de `catalogo_da_superficie`;
com as funções puras já escritas, o executor ainda executava a proposta gravada
(`AssertionError: assert 'executed' == 'failed'`) e tinha padrão
(`<Parameter "catalogo: 'Catalogo' = Catalogo(…)">.default`). Verde: `6 passed`, com
`catálogo de produção: 5 ações — ['toc.exportar_projeto', 'toc.generate_conflict_cloud',
'toc.listar_projetos', 'toc.suggest_assumptions', 'toc.suggest_injections']`. Sabotagens:

```text
$ S-33: o executor despacha pela tabela inteira, ignorando o catalogo recebido
E       AssertionError: assert 'executed' == 'failed'
FAILED …::test_catalogo_de_producao_proposta_gravada_de_acao_excluida_nao_executa
1 failed, 5 passed
$ S-45: catalogo: Catalogo = CATALOGO_TOC de volta ao executor
FAILED …::test_executor_sem_catalogo_padrao
1 failed, 5 passed
$ linha P-8 (sob a S-45)
src/toc_api/infra/federacao/composicao.py
src/toc_api/infra/federacao/executor.py
```

**A T-36 não fecha aqui**: o teste de ponta
`apps/api/tests/federacao/test_catalogo_de_producao_ponta.py` foi commitado vermelho (`33356b4`) e
continua vermelho até a T-47 passar o recorte à composição:

```text
E       AssertionError: ações de módulo excluído no catálogo de produção: ['toc.analisar_suficiencia', 'toc.atualizar_no', 'toc.criar_arestas', 'toc.criar_nos', 'toc.excluir_nos', 'toc.sugerir_udes', 'toc.suggest_causes', 'toc.suggest_constraint', 'toc.suggest_future_effects', 'toc.suggest_intermediate_objectives', 'toc.suggest_obstacles', 'toc.suggest_reformulation', 'toc.suggest_relations', 'toc.suggest_transition_steps', 'toc.suggest_udes']
```

A linha P-8 hoje lista `apps/api/src/toc_api/infra/federacao/composicao.py` (os três `CATALOGO_TOC` de
lá e o do executor, que a T-36 tornou explícito) — fica vazia na T-47. A metade da borda do
teste de ponta (`toc.suggest_udes` com `ghda_` trocada → 404) é da T-14.

**T-46 · a fábrica recusa a superfície completa.** Vermelho (o processo subia):

```text
E       assert 0 != 0      # test_arranque_recusa_superficie_completa[teste]
E       assert 0 != 0      # test_arranque_recusa_superficie_completa[desenvolvimento]
```

Verde: `18 passed` (arranque e rotas excluídas) e a linha P-7:

```text
$ pytest -q -k "predicado_de_ambiente_unico or arranque_recusa_superficie_completa" tests/federacao
11 passed, 495 deselected, 2 warnings in 27.10s
```

A ordem é testada: com o falso montado, a recusa continua `ARRANQUE_IDENTIDADE_FALSA`; com
`producao`, o processo sobe. Sabotagem **S-43**:

```text
$ S-43: sem a conferencia de superficie em aplicacao()
E       assert 0 != 0
FAILED …::test_arranque_recusa_superficie_completa[teste]
FAILED …::test_arranque_recusa_superficie_completa[desenvolvimento]
2 failed, 1 passed, 5 deselected
```

**T-50 · lista de referência das rotas da restrita.** Vermelho:
`AssertionError: lista de referência ausente: rotas_da_superficie_restrita.txt — … (52 rotas
na restrita hoje)`. Verde: o arquivo gerado uma vez, revisado contra a tabela do ADR 0022 —
federação (`/saude`, `/toc/embarque`, 8 rotas `/aph/*`, 2 de `/toc/propostas`), projetos de
leitura (2), nuvem (19, sem a derivação), S&T (15) e as 4 de documentação do framework:

```text
  rotas da restrita: 52 · na referência: 52 · a mais: [] · a menos: []
1 passed
$ S-51: GET /aph/sonda nova no roteador de aph.py
  rotas da restrita: 53 · na referência: 52 · a mais: ['GET /aph/sonda'] · a menos: []
E       AssertionError: rota na restrita que a referência não tem: ['GET /aph/sonda']
```

## 4 · Totais da suíte

| Momento | Comando | Resultado |
|---|---|---|
| antes (commit `5a017b8`) | `uv run pytest -q -rs` | `6 failed, 1433 passed, 176 skipped` |
| commit da T-35 (`6b792d6`) | `uv run pytest -q -rs` | `6 failed, 1500 passed, 176 skipped` |
| fim da Onda 2b (`413cc26`) | `uv run pytest -q -rs` | `7 failed, 1511 passed, 176 skipped, 13 warnings in 258.12s` |
| fim da Onda 2b (`413cc26`) | `cd apps/web && npx vitest run` | `Tests  307 passed (307)` — interface não tocada |

As 7 falhas do fim da Onda 2b são as 6 de Windows da T-02 (os mesmos nomes) e o teste de
ponta da T-36 (`test_catalogo_de_producao_ponta_aph_catalog_sem_acao_de_modulo_excluido`),
vermelho de propósito até a T-47. Os 176 pulos são os mesmos da T-02 (175 por banco, 1 pela
norma montada em `/home/user`); com `TOC_EXIGIR_POSTGRES=1` os 175 viram falha na CI.

## 5 · Desvios do `tasks.md`, declarados

1. **T-03** não rodou `scripts/record-decision.sh`: as linhas dos ADRs 0018–0022 já existiam
   (e esta execução foi instruída a não tocar `docs/records/decisoes.jsonl`).
2. **T-10**: o teste exige os métodos novos também dos adaptadores reais; a troca
   (`IntrospeccaoHttp.trocar_credencial_de_acao`) e o estimador real
   (`apps/api/src/toc_api/infra/federacao/estimador.py`) nascem com a forma e
   `NotImplementedError`, para o vermelho de comportamento continuar sendo da T-12 e da T-19.
   `IntrospeccaoAusente` (`apps/api/src/toc_api/infra/federacao/composicao.py:49`, fatia C)
   ainda não tem o método novo; ninguém a confere pela porta hoje, e a T-14 a liga.
3. **T-07**: a varredura de rotas desce recursivamente em `app.routes`
   (`apps/api/tests/federacao/rotas.py`), porque a leitura rasa no FastAPI 0.141.1 não vê
   os roteadores incluídos.

## Closing tail — the evidence
<!-- One entry per non-n/a TAIL token. What was OBSERVED, never the intention restated. -->
- TAIL:review — pendente: revisão em contexto fresco, por quem não executou.
- TAIL:security — pendente: passagem de segurança em contexto fresco.
- TAIL:mutation — em andamento: S-01, S-02, S-03, S-04 (as duas metades), S-05, S-30, S-31,
  S-32, S-33, S-34, S-43, S-44, S-45 e S-51 aplicadas e recusadas, cada uma revertida (§1–§3).
- TAIL:gate — pendente: `gate-merge-013` do painel delegado; deploy e migração com o dono.

## Requirement coverage
- RF-01..RF-06: §1 (T-04, T-05, T-06), com o push pendente.
- RF-07..RF-10: §2 (T-07, T-08, T-09).
- RF-62..RF-66, RF-74: §3 (T-34, T-35, T-36, T-46, T-50); RF-65 aberto até a T-47 e a T-14.

## Pending gate
- dev -> main promotion awaits human approval.
