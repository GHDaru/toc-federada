# QA report 013 — Embarque no GHDARU App

> Siglas: QA — *Quality Assurance* (garantia de qualidade) · DoD — Definition of Done
> (Definição de Pronto) · CI — integração contínua · APH — Aplicação ↔ Harness · ADR —
> Architecture Decision Record (Registro de Decisão Arquitetural) · RF/RI/RNF — requisitos da
> spec 013 · R1–R5 — regras herdadas (`CLAUDE.md`) · ARA — Árvore da Realidade Atual · NC —
> Nuvem de Conflito · S&T — Estratégia e Táticas · SHA — Secure Hash Algorithm.

- **Date**: 2026-12-05 · **Lane**: infra · **Verdict**: em andamento — Ondas 0, 1, 2, 2b, 3,
  3b e 4 executadas por quem implementou; a Onda 5 em parte (§3f); a Cauda e o gate
  pendentes. O primeiro push foi feito (§3e): `interface` e `imagem` (com o `jq`) verdes na
  CI 47504202395; `servico` (PostgreSQL) e `portoes` esperam o segredo de leitura do
  `protocolos`, que é do dono. **Atualização (fechamento, §3i)**: na CI 47558747853 os jobs
  `servico`, `imagem` e `interface` estão verdes e o `portoes` cai só no `check-caminhos.sh`
  (decisão `caminhos-home-user-pendente-013`); Cauda feita, `TAIL:gate` com o painel.
- **Branch**: `claude/013-embarque-no-ghdaru`. Ambiente desta bateria: Windows 11, Git Bash,
  Python 3.13 do `uv`, sem PostgreSQL local (os testes de integração pulam aqui; o juiz é o
  job `servico` da CI Linux, D-01). O `protocolos` lido em `04eca6d4`.

> **R1 e R2.** As saídas abaixo são coladas da execução, com o comando ao lado. Onde a
> evidência só existe na CI (o primeiro push do workflow, o tempo total, o bloco no resumo do
> job), as seções §0 a §3d dizem **pendente** e o porquê: foram escritas **antes** do
> primeiro push. Os pushes e as execuções da CI que vieram depois estão em §3e, e a Cauda,
> com as correções dela, em §3g; onde uma seção anterior diz "pendente de push", vale o
> estado de §3e e §3g.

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

## 3b · Onda 3 — fatias D, C, E, F e H

Mesma bateria (Windows 11, Git Bash, sem PostgreSQL, sem `docker` e sem `jq`). Cada tarefa
tem o vermelho colado antes do código, o verde e as sabotagens aplicadas e revertidas
(restauração byte a byte do arquivo, `git status` limpo conferido depois de cada uma). O que
só a CI prova — o PostgreSQL real, a imagem, o `jq` — está escrito e marcado **pendente de
push**. Commits desta onda: `07ed5f7` a `3d2eb0c` (25 commits).

### Fatia D · governança da proposta

**T-51 · `AcaoNaoPermitida`** (`07ed5f7`). Vermelho: `ImportError: cannot import name
'AcaoNaoPermitida' from 'toc_api.dominio.federacao.catalogo'`. Verde: `3 passed`; com
`test_casos_de_uso_da_federacao.py` e `tests/contrato`: `273 passed, 1 skipped in 127.66s`.
A S-15 é da T-15 (abaixo) e morde esta peça.

**T-16 · domínio da decisão humana** (`bcfd5a7`). Vermelho (com `decisao.py` criado e
`proposta.py`/`traco.py` intocados):

```text
E       Failed: DID NOT RAISE TransicaoInvalida          (×3: confirmar/negar sem decisão)
E       TypeError: PropostaDeAcao.confirmar() got an unexpected keyword argument 'decisao'
E       AttributeError: 'TracoDeExecucao' object has no attribute 'decisor_id'
7 failed, 12 passed in 0.50s
```

Verde: `19 passed`; a tabela continua com 12 entradas (teste próprio). Os testes que decidiam
proposta de `awaiting_approval` sem decisão passam a declarar a decisão (a regra mudou).
Suíte federação + aplicação + contrato no commit: `7 failed, 895 passed, 1 skipped` — as 6 de
Windows e o teste de ponta, ainda vermelho de propósito. **S-17** (guarda trocada por
`if False:`): `3 failed, 16 passed` (`sair_de_awaiting_approval_sem_decisao[confirmar|negar]`,
`confirmar_sem_decisao_pelo_metodo`).

**T-17 · migração 0010** (`4d2da6b`). Vermelho, sem banco: `AssertionError:
proposta_de_acao.decisor_id não está em tabelas.py` e `FAILED: Can't locate revision identified
by '0010'`. Verde: `7 passed` (o SQL offline do Alembic e a cadeia), com
`0010 offline: 9 objetos conferidos na subida e na descida`; o SQL gerado tem as cinco
`ADD COLUMN` e as quatro `ADD CONSTRAINT … CHECK` com os nomes do `data-model.md` §3.1.
**S-18** (`downgrade` sem `params_sha256`): `AssertionError: resíduo: o downgrade não remove
traco_de_execucao.params_sha256` · `1 failed, 1 passed`. **Pendente da CI** (o job `servico`
roda toda a integração com `TOC_EXIGIR_POSTGRES=1`, sem passo novo): o ensaio `upgrade head →
downgrade 0009 → upgrade head` com a deriva
(`apps/api/tests/integracao/test_migracao_0010_no_postgres.py`), os quatro nomes novos em
`apps/api/tests/integracao/test_deriva_do_esquema.py` e a paridade SQL da decisão e do hash.

**T-18 · a opção A no caso de uso** (`8c49430`). Vermelho: `9× TypeError:
ProporAcao.executar() got an unexpected keyword argument 'confirmacao_do_hospedeiro'` ·
`9 failed, 2 passed`. Verde: `41 passed` (gate duplo + casos de uso). **S-19** (reserva depois
do efeito): `✗ a reserva acontece DEPOIS do efeito (linha 253 contra 215)` no
`scripts/check-trava-da-proposta.sh` e `AssertionError: assert ['<sem linha>'] ==
['executing']`. **S-20** (booleano vira via `hospedeiro`): `Failed: DID NOT RAISE
ErroDeDominio` em `[booleano]`. O teste de integração que lê `executing` de dentro do efeito
(`apps/api/tests/integracao/test_gate_duplo_no_postgres.py`) é da CI. O
`check-trava-da-proposta.sh` no Windows dá `27 de 28` por `bc: command not found` (anterior);
o item da reserva fica verde.

**T-19 · orçamento, janela e `ORCAMENTO_ESGOTADO`** (`4fd6853`). Vermelho:
`6× TypeError: _ComGovernanca.__init__() got an unexpected keyword argument 'estimador'`,
`2× TypeError: EstimadorDeLatenciaEmMemoria() takes no arguments` · `8 failed, 2 passed`.
Verde: `51 passed`. Contagens do registro: `grep -cE '^    "[A-Z][A-Z0-9_]*": ' wire.py` →
`43`; o registro inteiro → `50`, os números que o ADR 0018 declara; no mesmo commit as duas
entradas de `scripts/evidencia-colada.json` passam ao ADR 0018, e o
`scripts/check-evidencia-colada.sh` cai de 15 para 13 problemas (os 13 restantes são
anteriores: `bc` ausente no Windows, caminhos em `/home/user`, e o site de produto da T-32).
**S-21** (sem a conferência do orçamento): `Failed: DID NOT RAISE OrcamentoEsgotado`.

**T-39 · reconfirmar terminal** (`265c7c6`). Vermelho: `assert 2 == 1` (vencida e negada) ·
`2 failed, 1 passed`. Verde: `33 passed`. **S-36**: `2 failed, 1 passed`.

**T-40 · proposta presa em `executing`** (`96a9dbc`). Vermelho: a `RuntimeError` e o erro de
banco simulado atravessam o caso de uso · `4 failed`. Verde: `55 passed`; em lote, os alvos
depois da exceção ficam `skipped`. **S-37**: `4 failed`. O estado gravado no PostgreSQL é da CI
(`apps/api/tests/integracao/test_execucao_com_excecao_no_postgres.py`).

**T-41 · `context_hash` omitido** (`ee93bad`). Medida primeiro: o único chamador de
`cliente.propostas.criar` na interface é `apps/web/src/telas/TelaDaNuvem.tsx:254`, sem hash;
`grep -rn contexto_hash apps/web/src` → 2 linhas (`cliente.ts:386`, `tipos.ts:368`). Logo a
interface não cria proposta com hash hoje, e a D-22 não invalida decisão dela. Vermelho:
`assert ('confirmed', None) == ('cancelled', 'PROPOSAL_CONTEXT_STALE')`, e as duas rotas
devolvem 200 · `3 failed, 2 passed`. Verde: `100 passed`. Ajuste de desenho medido: o omitido
só conta em `awaiting_approval` (a primeira versão quebrava a ação `read`, que confirma de
`proposed` sem decisão: 7 vermelhos em `test_proposta.py`). **S-38**: `3 failed, 2 passed`.
**S-50** (a rota do APH completa o hash): `1 failed, 4 passed`.

### Fatia C · troca e borda

**T-11** (`22f56f7`). Vermelho: `ImportError` de `conferir_resposta_da_troca`; caracterização:
`principal_de_introspeccao({role, sem app_id})` devolve `Principal(usuario_id='u', …)` hoje.
Verde: `30 passed`. **S-06**: `2 failed, 11 passed`; **S-07**: `1 failed, 12 passed`
(`role-sem-app_id`).

**T-12 e T-13** (`8ba0f4b`). Vermelho da T-12: `12× NotImplementedError: trocar_credencial_de_acao`
e `AttributeError: 'Configuracao' object has no attribute 'tempo_limite_da_troca_s'` ·
`13 failed`. Verde: `13 passed`. Vermelho da T-13: `ModuleNotFoundError: No module named
'toc_api.aplicacao.federacao.troca'`. Verde: `arquivos do serviço examinados: 112 ·
construtores de ConfirmacaoDoHospedeiro: ['aplicacao/federacao/troca.py:58']`.
**S-08** (a composição passa 1,5 fixo): `assert 1.5 == 0.7`. **S-09** (construtor em
`apps/api/src/toc_api/http/aph.py`): `construtores: ['aplicacao/federacao/troca.py:58', 'http/aph.py:32']`.
`scripts/check-arquitetura.sh` → `✓ os 3 contratos de arquitetura estão mantidos.`

**T-47** (`85d6628`). Vermelho: `TypeError: compor_federacao() got an unexpected keyword
argument 'catalogo'`; `campos da toc.ara no contexto · restrita: ['nos_visiveis'] · completa:
['nos_visiveis']`. Verde: `catálogo da composição: 5 ações, o mesmo objeto nos cinco lugares`;
`restrita: [] · completa: ['nos_visiveis']`; `11 passed`. Linha P-8:
`grep -rln --include=*.py "CATALOGO_TOC" apps/api/src | grep -vE
"dominio/federacao/(catalogo|superficie)\.py$"` → vazio (sem `--include`, o `grep` acha um
`.pyc` velho do `__pycache__`, ignorado pelo git e ausente na CI). **S-46**: o teste por `is`, o
teste de ponta e a P-8 ficam vermelhos. **S-47**: `assert ['nos_visiveis'] == []`.
Suíte federação + aplicação + contrato no commit: `6 failed, 967 passed, 1 skipped` — só as
6 de Windows; o teste de ponta da T-36 fica verde.

**T-27 · vermelho antes da T-14** (`5a3b120`, condição M6). Os cenários estão escritos uma vez
(`apps/api/tests/federacao/ponta_a_ponta_013.py`) e rodam em memória e no PostgreSQL. No commit
`5a3b120`, antes de qualquer commit de código da T-14:

```text
FAILED …test_ponta_a_ponta_013_em_memoria[leitura_pela_credencial_de_acao]   → SESSAO_EXPIRADA 401 (US-08)
FAILED …test_ponta_a_ponta_013_em_memoria[mutadora_pela_opcao_a]             → idem (US-11)
FAILED …test_ponta_a_ponta_013_em_memoria[restrita_recusa_ara_e_derivacao]   → 401 em vez de 404 (US-15)
3 failed, 3 passed, 6 skipped (os 6 no PostgreSQL, sem banco aqui)
```

Já passavam: RF-39, US-10 e US-09 (esta por não trocar nada; quem prova que ela morde é a T-14,
`credencial_de_acao_recusada[action_id-divergente]`). Verde em memória depois da T-14:
`6 passed`. **O verde no PostgreSQL é da CI** (Onda 4).

**T-14 · a borda** (`07226ba`). Vermelho: `19 failed, 2 passed` (passavam a forma errada do
cabeçalho e a chave do provedor falso). Verde, com as contagens:

```text
  ghdg_ na borda: 401 · chamadas ao duplo: 0
  rajada: 12 pedidos · chamadas ao duplo: 5 · 429: 7
  X-Forwarded-For variando: 63 pedidos · chamadas ao duplo: 60
  eco: 7 corpos, 26 logs, 20 spans · 'ghda_' = 0
58 passed, 9 warnings in 38.60s     (borda + ponta + superfície APH + ponta do catálogo)
```

`pytest -q -k catalogo_de_producao tests/federacao` → `8 passed` (a DoD 30 inteira, com a
metade da borda: `toc.suggest_udes` com a `ghda_` trocada → 404 `ACTION_NOT_FOUND`).
Sabotagens: **S-10** `assert 'aguardando confirmação' in 'failed: 0 de 1 alvos executados;
UDE 1'`; **S-11** os dois `grant_como_portador` vermelhos; **S-12** `x_forwarded_for_forjado`
vermelho; **S-13** `rajada_de_invalidas` vermelho; **S-14** `eco_zero_ghda` vermelho.

**T-49 · troca fora do laço** (`381362f`). Escolha: `anyio.to_thread.run_sync`, as rotas
continuam `async def`. A primeira medida (borda 695 ms, embarque 829 ms) era do teste: a
primeira construção de um cliente `httpx` no Windows custou 817 ms num `/saude` sozinho, 43 ms
nos seguintes; o teste aquece o cliente antes de medir. Vermelho (a borda já nasceu fora do
laço na T-14): `/saude durante a troca da borda: 4 ms` · `/saude durante a introspecção do
embarque: 750 ms` → `assert 0.75 < 0.2`. Verde: `borda 4 ms · embarque 9 ms · 2 passed`.
**S-49**: `/saude durante a troca da borda: 758 ms` · `1 failed, 1 passed`.

**T-48** (`2b3d8c1`). Vermelho: com o duplo, as quatro rotas já davam `401 · chamadas ao duplo:
0` (caracterização); com `ghda_teste` em `teste`: `/aph/traco 200`, `/aph/catalog 200`,
`POST /toc/propostas 201`, `GET /toc/projetos 200` · `4 failed, 4 passed`. Verde: as quatro →
401; `29 passed`. **S-48**: `4 failed, 4 passed`.

**T-15** (`0c0d4bb`). Vermelho: `assert 404 == 403` · `1 failed, 7 passed` (o resto já
passava). Verde: `26 passed`. **S-15**: o 403 e `test_autorizar_distingue_acao_existente_*`
vermelhos. **S-16** com um `Depends(lambda: politica.permite(...))` na rota:
`chamadas que decidem acesso: {'http\\aph.py': {'permite': 1}}` · `1 failed`. Limite medido: um
`Depends` sem chamada nomeada `exigir_capacidade`/`permite`/`pode` não é visto pela aptidão.

**T-37** (`1c216a8`). Vermelho: `assert 200 == 403` (sem `toc:read`) e `assert ['prop-0',
'prop-1', 'prop-2'] == ['prop-0']` (só `toc:read`) · `2 failed, 3 passed`. Verde: `35 passed`;
`arquivos de http examinados: 17; chamadas que decidem acesso: nenhuma`. **S-35**: `2 failed`.

**T-38** (`8c0c3ca`). Vermelho: `assert 201 == 401` (`app_id` `outra` e ausente) · `2 failed,
1 passed`. Verde: `65 passed`. **S-39**: `2 failed, 1 passed`.

### Fatia E · descritores

**T-20 e T-21** (`2279706`). Vermelho estrutural: `5× FileNotFoundError` (Dockerfile,
`.dockerignore`, `railway.json`). Verde: `5 passed in 0.10s`. **S-22** (`COPY .env.example`):
`1 failed`; **S-23** (`numReplicas: 2`): `1 failed`; (`startCommand` com `criar_app`):
`2 failed`. **Pendente da CI** (sem `docker` nem `jq` aqui): o job `imagem` com o build, o run
vazio (78 e `ADMISSAO_`), o run com o falso (`ARRANQUE_IDENTIDADE_FALSA`), a varredura e o
`jq` do `railway.json`.

**T-22** (`c3346ab`). Vermelho: `-k reescrita` · `11 failed, 1 passed` (o de CORS já passava:
o serviço não tem middleware de CORS). Verde: `12 passed`. **S-24**, uma de cada vez: XFO →
V-2 e V-8; segunda origem → V-1 e V-8; `/aph/` depois do fallback → V-4 e V-8; `has` removido
→ V-4/V-5 e V-8.

**T-23** (`f8cd93c`). Vermelho: `VITE_GHD_HOST_ORIGIN=https://outro.exemplo npm run build` →
`exit=0`. Verde: `4 passed` (Vitest do script); build com a origem do `vercel.json` → `exit=0`;
`dist`: `ocorrências: 0 em 10 arquivos`; `grep -rn "VITE_.*CREDENTIAL"` (sem `node_modules` e
`dist`) → vazio. **S-25**: `exit=1`, `conferir-moldura: VITE_GHD_HOST_ORIGIN=https://outro.exemplo
difere do frame-ancestors do vercel.json (https://app.ghdaru.com.br)`. **S-26**: `ocorrências: 1`;
revertido → 0.

### Fatia F · manifesto e telas

**T-24** (`486a577`). Vermelho: `ModuleNotFoundError` do gerador; com a lista criada e a nuvem
ausente: `telas no serviço: 16 · na interface: 17 · no manifesto: 6 · excluídas com motivo:
10` → `só na interface: ['toc.nuvem']`. Verde: `telas no serviço: 17 · na interface: 17 · no
manifesto: 7 · excluídas com motivo: 10`; `46 passed`. **S-27**: sem `toc.nuvem` → `2 failed`;
`toc.ara` em dois módulos → `ValueError: toc.ara declarado em dois módulos: snt e ara`.

**T-25 e T-43** (`2858971`). Vermelho: `ImportError: cannot import name 'ManifestoRecusado'`;
depois, os versionados ausentes e `GET /aph/openapi.json → 404`. Verde: `16 passed`; `manifesto
gerado: 7 telas · 5 ações`; `PSL: tldextract 5.4.0 (lista embarcada, domínios privados
incluídos)`.

```text
$ scripts/check-manifesto.sh
  telas declaradas: 7  ações declaradas: 5
  ✓ manifesto aceito pelo schema normativo — 0 erro
  ✓ conferências nossas: capabilities exatas, prefixo toc., sem Rascunho, sem .example
  sabotagens aplicadas: 11; repelidas: 11
✓ manifesto gerado válido e as 11 sabotagens recusadas.
exit=0
```

L-08, no clone somente leitura do `ghdaru` em `dev@40f4fcb8` (`python -B`, nada escrito lá):
`validate_manifest erros: 0 []` · `namespace violations: []`. **S-28**: `sabotagem [PASSOU]
capability extra` · `repelidas: 10` · `exit=1`. **S-29**: `3 failed, 13 passed`. **S-41**:
`MANIFESTO_SEM_MODULO: sem módulo na superfície: toc.ara`.

**T-26** (`4e49c40`). Vermelho: `url-de-embarque.test.ts` · `2 failed`. Verde: Vitest
`Test Files 30 passed (30)` · `Tests 314 passed (314)`; `node --test canal.test.mjs` →
`pass 21 · fail 0`. G-5 já medido na T-02: o hospedeiro não reescreve a consulta.

### Fatia H · Nuvem de Conflito

**T-42** (`3d2eb0c`). Vermelho: `AssertionError: 'Sustentabilidade da Instituição Horizonte'
== 'Uma Instituição Horizonte que se sustente…'` (a entidade A sobrescrita), `AttributeError`
dos preservados e `KeyError: 'toc.entidades_preservadas'` · `3 failed, 1 passed`. Verde:
`59 passed`. **S-40**: `2 failed, 2 passed`.

## 3c · Onda 3b — fatia I · interface da superfície

Mesma bateria (Windows 11, Git Bash). Commit `2c8bd06`.

**T-44 (2) · o hash da proposta vai na decisão (D-22).** Medido antes (a T-41 já tinha medido):
a interface só cria proposta em `apps/web/src/telas/TelaDaNuvem.tsx`, sem hash, e decidia
mandando só `aprovado`. Vermelho, em `apps/web/src/api/cliente.test.ts`:

```text
$ npx vitest run src/api/cliente.test.ts
     × fluxo feliz: criada com hash, a decisão leva o mesmo hash; criada sem, leva só o aprovado
     × fluxo de erro: hash divergente → 409 PROPOSAL_CONTEXT_STALE, pelo código
-       "context_hash": "ctx-da-tela",
-     "context_hash": "ctx-velho",
      Tests  2 failed | 11 passed (13)
```

Verde: o cliente guarda o `contexto_hash` com que **ele** criou cada proposta e o manda como
`context_hash` (o nome do campo em `DecisaoIn`, `apps/api/src/toc_api/http/esquemas.py`) na
decisão; proposta criada sem hash decide só com `aprovado`, como antes. A assinatura de
`propostas.decidir` não muda, e a tela não muda. O fluxo de erro na tela
(`apps/web/src/telas/TelaDaNuvem.test.tsx`, "o 409 do hash divergente na decisão vira a frase
de gerar de novo") **já passava**: é caracterização — o `PROPOSAL_CONTEXT_STALE` já tinha texto
próprio no dicionário. `Tests  28 passed (28)` nos dois arquivos.

**T-44 (1) · RI-05, a navegação de produção sem os módulos excluídos.** Vermelho, em
`apps/web/src/App.test.tsx` (o `ADMISSAO` do teste ganha `MODE: "test"`, que é o que o Vitest
entrega ao `import.meta.env` que o `main.tsx` repassa):

```text
$ npx vitest run src/App.test.tsx
     × no build de produção: sem focalização nem lixeira na casca, e só NC e S&T abrem
     × MODE=undefined fora de desenvolvimento e teste também é produção (falha fechada)
     × MODE="" fora de desenvolvimento e teste também é produção (falha fechada)
     × MODE="staging" fora de desenvolvimento e teste também é produção (falha fechada)
     × MODE="Production" fora de desenvolvimento e teste também é produção (falha fechada)
AssertionError: expected <button type="button" …(1)></button> to be null
      Tests  5 failed | 15 passed (20)
```

O caso de desenvolvimento ("tudo oferecido, e a ARA aberta mostra o botão de derivar a nuvem")
passou no vermelho: é caracterização do que já existia. Verde: `apps/web/src/telas/superficie.ts`
lê `apps/web/src/telas/superficie-de-producao.json` (o gerado da T-43) e declara só a ponte
destino da casca → `id` do registro; a casca (`apps/web/src/App.tsx`) esconde focalização e
lixeira e não navega para destino fora da superfície; a lista de projetos
(`apps/web/src/telas/TelaDeProjetos.tsx`) não dá o botão "Abrir" a projeto de ARA, genérico
(abre como ARA), ARF, APR, AT ou focalização. A cadeia só se abre de dentro da ARF, da APR e da
AT, e o botão de derivar a nuvem só existe dentro da ARA: os dois deixam de ser alcançáveis.
Falha fechada, como o predicado do serviço (D-27): só `MODE` exatamente `development` ou
`test` oferece tudo. `apps/web/src/telas/superficie.test.ts` confere que todo destino aponta para
uma tela do registro e que, em produção, os oferecidos são exatamente `projetos`, `nuvem` e `snt`.

```text
$ npx vitest run src/App.test.tsx src/telas/superficie.test.ts
      Tests  23 passed (23)
$ VITE_GHD_HOST_ORIGIN=https://app.ghdaru.com.br npm run build   → ✓ built in 862ms
$ grep -oE 'telas:\[[^]]*\]' dist/assets/index-*.js
telas:[`toc.configuracao`,`toc.nuvem`,`toc.projetos`,`toc.snt_acompanhamento`,`toc.snt_arvore`,`toc.snt_passo`,`toc.snt_tabela`]
$ grep -oE 'MODE.{0,40}' dist/assets/index-*.js | head -1
MODE:`production`,PROD:!0,SSR:!1,VITE_GHD_HO
```

O build de produção leva a lista gerada no pacote e entrega `MODE` `production` ao `ambiente`.

**S-42** (o arquivo da superfície ignorado: `|| true` na condição de `destinosOferecidos`):

```text
$ S-42: o arquivo da superficie ignorado no build de producao
     × em produção, oferece exatamente projetos, nuvem e S&T
     × no build de produção: sem focalização nem lixeira na casca, e só NC e S&T abrem
     × MODE=undefined|""|"staging"|"Production" … (falha fechada)   (4 casos)
AssertionError: expected [ 'projetos', 'lixeira', 'ara', …(8) ] to deeply equal [ 'projetos', 'nuvem', 'snt' ]
      Tests  6 failed | 17 passed (23)
restaurado (cmp byte a byte com a cópia)  →  Tests  23 passed (23)
```

**Resíduo da RI-05, para o dono decidir (não resolvido aqui, sem mudança silenciosa de
escopo):** a RI-05 fala de **navegação**, e é o que se fez. Na lista de projetos de produção
continuam duas **ações** cujas rotas a restrita não monta (conferido em
`apps/api/tests/federacao/rotas_da_superficie_restrita.txt`, que só tem `GET` em
`/toc/projetos`): o formulário de criação oferece as ferramentas ARA e genérico
(`POST /toc/ara/projetos` e `POST /toc/projetos` → 404/405) e o botão "Excluir"
(`DELETE /toc/projetos/{id}` → 404/405). A recusa vira frase na tela, sem efeito; esconder as
duas é um ciclo de correção ou uma linha da T-44 a mais, se o dono quiser.

## 3d · Onda 4 — integração e T-30

**Integração (T-27 composta).** Depois de T-14, T-18, T-35, T-47 e T-44, em memória:

```text
$ uv run pytest -q -rs -k "ponta_a_ponta_013 or catalogo_de_producao or manifesto_de_admissao" tests
SKIPPED [6] tests\integracao\test_ponta_a_ponta_013_no_postgres.py:22: PostgreSQL indisponível em …
30 passed, 6 skipped, 1853 deselected, 2 warnings in 19.44s
```

**Pendente da CI:** os 6 cenários da T-27 no PostgreSQL (job `servico`, com
`TOC_EXIGIR_POSTGRES=1`). Por isso a T-27 continua sem caixa.

**T-30 · as falhas só de Windows.** O vermelho é o da T-02 (as 6 falhas de sempre), medido de
novo antes da correção:

```text
$ uv run pytest -q tests/aplicacao/test_governanca_de_capacidades.py tests/federacao/test_arranque_e_admissao.py tests/federacao/test_portas_da_federacao.py
E       AssertionError: assert None == {'exigir_capacidade': 1, 'permite': 1}
E        +    where … = {'aplicacao\\federacao\\acoes.py': {'permite': 1}, … 'aplicacao\\governanca.py': {'permite': 1, 'exigir_capacidade': 1}, …}.get
E       AssertionError: assert 1 == 78
E       TypeError: can only concatenate str (not "NoneType") to str
E                                    OSError: [WinError 193] %1 não é um aplicativo Win32 válido   (×3)
6 failed, 49 passed, 4 warnings in 17.03s
```

Correções, todas locais ao teste ou ao script (commits `e477c19` e `256e643`):

| Falha | Causa | Correção |
|---|---|---|
| `test_a_decisao_do_nucleo_acontece_num_ponto_so_e_os_casos_de_uso_nao_decidem` | chave do dicionário com `\`; a conferência de `MODULOS_QUE_NAO_DECIDEM` também ficava vazia no Windows | `relative_to(RAIZ).as_posix()` em `apps/api/tests/aplicacao/test_governanca_de_capacidades.py` |
| `test_o_processo_de_verdade_morre_sem_abrir_porta` (`1 == 78`) e `…_aceita_o_ambiente_completo` (`stderr` `None`) | sem `SYSTEMROOT` o filho não inicia; o log acentuado sai na página de código do console e a leitura UTF-8 do pai perde o `stderr` | `_ambiente_do_filho` em `apps/api/tests/federacao/test_arranque_e_admissao.py`, o mesmo de `test_arranque_de_producao.py` |
| os três `test_o_portao_*` de `test_portas_da_federacao.py` | `.sh` chamado como executável (`WinError 193`) | `_portao(nome)`: `shutil.which("bash")` + o caminho com `/` (no Linux, o mesmo que o shebang) |
| `test_o_portao_do_canal_roda_os_testes_do_ghd`, escondida atrás da anterior | **não é de Windows**: o Node local é `v24.13.0`, cujo relator padrão é o spec (`ℹ fail 0`); a CI usa o Node 22, com TAP (`# fail 0`) | a asserção aceita as duas formas por expressão regular de linha inteira |

```text
$ uv run pytest -q tests/aplicacao/test_governanca_de_capacidades.py tests/federacao/test_arranque_e_admissao.py tests/federacao/test_portas_da_federacao.py
55 passed, 2 warnings in 32.52s
```

Os portões com o mesmo defeito de separador, corrigidos por uma linha cada
(`.replace(os.sep, "/")`, sem efeito no Linux):

```text
$ scripts/check-vazamento.sh
  arquivos varridos: 805  ·  linhas varridas: 187331  ·  registros JSON inspecionados: 3875
  elenco fictício declarado: 4  ·  isenções de sabotagem declaradas: 3
✓ nenhum nome próprio em campo de pessoa, nenhum registro no formato da base real
exit=0                                   (antes: 3 achados em scripts\tests\run-sabotagem.sh)
$ scripts/check-caminhos.sh
✗ 104 caminho(s) citado(s) que não existem:     (antes: 186)
  arquivos varridos: 158
  caminhos conferidos: 2203  ·  isentos declarados: 305  ·  entregas futuras declaradas: 108  ·  moldes ignorados: 63
# fora de /home/user: 0
```

A suíte de sabotagem confere que os dois portões continuam mordendo depois da mudança:
`caminho-nosso-inexistente`, `isencao-nao-declarada`, `caminho-da-aplicacao-inexistente` →
`check-caminhos.sh saiu 1 pelo motivo declarado`; as quatro `vazamento-*` →
`check-vazamento.sh saiu 1 pelo motivo declarado`. A execução de `scripts/tests/run-sabotagem.sh` nesta bateria foi **cortada pelo `timeout 900` desta execução** depois de 42 das 78 sabotagens declaradas: `53 ✓` e `4 ✗`, os quatro em portões que esta execução não tocou (`check-jornadas.sh`, `check-trava-da-proposta.sh` — `bc` —, `check-i18n.sh` reprovando a própria base válida, e `fora-do-indice` do `check-adrs-sucessao.sh` por outro motivo). Não medi se esses quatro já falhavam antes; o juiz é o job `portoes` da CI.

**A lista do que fica, com a causa** (nenhum é corrigível sem sair do teste ou do script):

| O quê | Saída | Causa | Só de Windows? |
|---|---|---|---|
| `scripts/check-caminhos.sh` | `✗ 104 caminho(s)`, todos `/home/user/…` | caminhos absolutos do ambiente de origem dos ciclos antigos (irmã, `protocolos`) | **não**: no runner Linux também não existem; a CI dirá |
| `scripts/check-trava-da-proposta.sh` | `bc: command not found` · `27 de 28` | `bc` ausente no Git Bash | sim (ambiente) |
| `scripts/check-evidencia-colada.sh` | `achados-das-jornadas` e `conformes-das-jornadas` saem 127 (`bc`); 13 problemas | `bc` ausente; os outros são caminhos em `/home/user` e o site de produto da T-32 | em parte |
| `apps/api/tests/contrato/test_http_autorizacao.py:295` (1 pulo) | `repositório da norma não montado em /home/user/protocolos` | o caminho da norma é fixo em `/home/user`; a CI faz o checkout em `protocolos/` | **não**: é do ambiente |
| 186 pulos de integração | `PostgreSQL indisponível` | sem banco local (D-01) | não: na CI, com `TOC_EXIGIR_POSTGRES=1`, viram falha se faltar banco |

**Pendente:** "CI Linux verde no mesmo commit" (o aceite da T-30) exige o push; por isso a
caixa da T-30 fica aberta.

## 3e · Os defeitos que o primeiro push expôs (CI 47497171399 → 47504202395)

O primeiro push do workflow pôs no ar o que só a CI prova. Três defeitos reais, e um
mascarando o seguinte; cada um diagnosticado pela causa, reproduzido localmente antes da
correção, e conferido de novo na CI.

**(1) A imagem sem `httpx`.** Job `imagem`, passo "run sem variáveis → 78": `código: 1 ·
última linha: ModuleNotFoundError: No module named 'httpx'`. Causa:
`apps/api/src/toc_api/infra/federacao/introspeccao.py:27` importa `httpx` no carregamento,
mas ele estava só no grupo `dev` (`apps/api/pyproject.toml:21` antes da correção), e o
Dockerfile instala com `uv sync --frozen --no-dev`. Reprodução sem `docker`, num ambiente
virtual isolado instalado como a imagem instala:

```text
$ UV_PROJECT_ENVIRONMENT=<rascunho>/venv-old uv sync --frozen --no-dev   # árvore de 65e2605
$ <venv-old>/python -c "from uvicorn.main import main; main(['--factory','toc_api.http.arranque:aplicacao'])"
exit=1   ModuleNotFoundError: No module named 'httpx'
$ (o mesmo na árvore corrigida)
exit=78  {"nivel": "critical", "evento": "admissao_recusada", "codigo": "ADMISSAO_HOST_ORIGIN_AUSENTE", …}
$ <venv-new>/python -c "import pytest"   → ModuleNotFoundError (o grupo dev de fato não entrou)
```

Guarda local nova, vermelha antes da correção:
`test_todo_import_de_terceiro_do_servico_esta_no_grupo_de_producao`
(`apps/api/tests/contrato/test_descritores_de_deploy.py`) lê cada import absoluto de `apps/api/src/`
e exige uma distribuição no fecho de produção do `uv.lock`:

```text
E   AssertionError: import de terceiro fora do grupo de produção: {'httpx': 'src\\toc_api\\infra\\federacao\\introspeccao.py'}
1 failed, 5 passed            →  (httpx em [project].dependencies, uv lock)  →  6 passed
```

Commit `325e447`.

**(2) O passo "segredo fora do bundle" caía justo no bundle limpo.** Job `interface`. O log
**não** trazia a saída `credencial em variável VITE_`: aquela linha era o eco do script; não
há `dist:` nem `::error::` impressos. Causa: `.github/workflows/ci.yml:129`,
`achados="$(grep -rEo 'ghda?_…' dist | wc -l)"` — o `grep` sai 1 quando não acha nada, e com
`set -o pipefail` mais o `-e` do shell do Actions a atribuição derruba o passo antes do
primeiro `echo`. `grep -rn "VITE_.*CREDENTIAL" apps/web` (fora de `node_modules` e `dist`):
nenhum achado. Não houve falso positivo da verificação; houve falso **negativo do passo**
(vermelho sem achado). Reprodução local com o corpo do passo, sob `bash -e -o pipefail`:

```text
antigo, dist limpo:            exit=1 (sem saída)
novo,   dist limpo:            dist: 10 arquivo(s) varrido(s) · formas de credencial: 0   exit=0
novo,   ghd_ plantado no dist: formas de credencial: 1                                   exit=1
novo,   dist vazio:            exit=1      novo, sem dist: exit=1 (grep 2 continua fatal)
novo,   VITE_TOC_APP_CREDENTIAL num .env: ::error::credencial em variável VITE_ (P7)       exit=1
```

A correção aceita **só** o status 1 do `grep` (`{ grep … || test $? -eq 1; }`) e passa a
recusar `dist` vazio; a guarda RF-05 do workflow (sem `|| true`) continua com 0 achados.
Commit `5ae321f`.

**(3) A varredura da imagem, o mesmo defeito, e atrás dele um achado real.** Destravado o
(1), a CI 47503510945 caiu no passo seguinte, `varredura do sistema de arquivos da imagem`,
sem saída: `.github/workflows/ci.yml:204-205`, as duas contagens `grep -rIlE … | wc -l`,
mesma causa do (2) (reprodução local: `antiga, /app limpo: exit=1`). Corrigido do mesmo
jeito (commit `0c83ad9`; local: limpo 0, `ghd_` plantado 1, cadeia plantada 1, sem `/app` 1).
A CI 47503758601 então **imprimiu** o achado: `arquivos na imagem: 8076 · .env* em /app: 0
· credenciais: 0 · cadeias com senha: 1` — a docstring de `_sem_credencial` em
`apps/api/src/toc_api/infra/configuracao.py:42`, com o exemplo
`postgresql+psycopg://usuario:senha@host/base`. Não é segredo, e a varredura **não** foi
afrouxada: o exemplo foi reescrito sem a forma recusada. Guarda local nova, vermelha antes:
`test_nada_do_que_a_imagem_copia_tem_forma_de_segredo` (as duas expressões da CI sobre
`pyproject.toml`, `uv.lock` e `apps/api/src/`):

```text
E   AssertionError: ['cadeia com senha: src/toc_api/infra/configuracao.py']
1 failed, 6 passed   →   7 passed
```

Commit `3f8f05d`.

**Na CI, depois das três correções — execução 47504202395 (commit `3f8f05d`):**

| Job | Resultado |
|---|---|
| `interface` (vitest + build) | ✓ todos os passos, inclusive "segredo fora do bundle" e a sabotagem S-25 |
| `imagem` (docker build, sem publicar) | ✓ todos os passos: run sem variáveis → 78 e `ADMISSAO_`; provedor falso → `ARRANQUE_IDENTIDADE_FALSA`; varredura da imagem; `railway.json` por `jq` |
| `servico` | ✗ só em `checkout protocolos` (`repository 'https://github.com/GHDaru/protocolos/' not found`: o segredo de leitura é do dono); os passos seguintes não rodaram |
| `portoes` | ✗ só em `checkout protocolos`, mesma causa |

**Pendente:** o `pytest` no PostgreSQL, o `import-linter` da CI e os portões dependem do
segredo de leitura do `protocolos` (dono).

**(4) O resíduo da RI-05, fechado.** O que §3c deixou para o dono (criar ARA/genérico e
"Excluir" oferecidos na produção, cujas rotas a restrita não monta —
`apps/api/tests/federacao/rotas_da_superficie_restrita.txt` só cria por `POST /toc/nc/projetos`
e `POST /toc/snt/projetos`, e não tem `POST /toc/projetos`, `POST /toc/ara/projetos` nem
`DELETE /toc/projetos/{projeto_id}`) foi pedido nesta rodada. Derivado da **mesma**
superfície, sem segunda lista: a ferramenta nasce só se `destinoDaFerramenta(ferramenta)` é
oferecido (nc → nuvem, snt → snt; ara e genérico → ara, fora), e "Excluir" (exclusão suave,
para a lixeira) só existe onde a lixeira é oferecida. Objeto semântico: nenhum item novo de
tela — só se deixam de oferecer itens existentes; `toc.projetos` em
`apps/web/src/telas/registro.ts` não declara essas ações, e o `registro-exportado.json` não muda.

Vermelho (`apps/web/src/App.test.tsx`, `apps/web/src/telas/TelaDeProjetos.test.tsx`):

```text
$ npx vitest run src/App.test.tsx src/telas/TelaDeProjetos.test.tsx
     × só oferece criar as ferramentas permitidas, e a primeira delas vem escolhida
     × sem exclusão permitida, nenhuma linha ganha Excluir
     × sem ferramenta alguma permitida, o formulário de criação não aparece
     × no build de produção: cria só NC e S&T, e nenhum projeto ganha Excluir
AssertionError: expected [ 'ara', 'nc', 'snt', 'generico' ] to deeply equal [ 'nc', 'snt' ]
      Tests  4 failed | 31 passed (35)
```

Verde: `podeCriar` e `podeExcluir` em `apps/web/src/telas/TelaDeProjetos.tsx` (o mesmo
desenho do `podeAbrir`), ligados em `apps/web/src/App.tsx` a `oferece`. O caso de
desenvolvimento ganhou as duas conferências ao contrário (as quatro ferramentas; "Excluir" em
todas as linhas).

```text
$ npx tsc --noEmit                → 0
$ npx vitest run                  → Test Files  31 passed (31) · Tests  330 passed (330)
```

Sabotagens (cada uma aplicada em `apps/web/src/App.tsx`, rodada e restaurada; `cmp` byte a
byte com a cópia):

```text
S-RI05a podeExcluir={true}        → × no build de produção: cria só NC e S&T, e nenhum projeto ganha Excluir   Tests 1 failed | 20 passed (21)
S-RI05b podeCriar={() => true}    → × (o mesmo)  AssertionError: expected [ 'ara', 'nc', 'snt', 'generico' ] to deeply equal [ 'nc', 'snt' ]
restaurado (cmp)                  → Tests  21 passed (21)
```

**Não feito, declarado (P6):** a captura da jornada viva da lista de projetos no modo de
produção não foi regerada nesta rodada.

## 3f · Onda 5 — registros e documentos (parcial)

Executadas nesta rodada: T-28, T-29, a parte (2) da T-45 e T-32. **Não executadas**: T-30
(a caixa espera a CI Linux verde no mesmo commit, e os jobs `servico` e `portoes` param no
`checkout protocolos`), T-31 (jornada viva sob os cabeçalhos do `vercel.json`, item (1) do
"Sai primeiro"), a parte (1) da T-45 (os achados transversais do 004 e do 005), T-52 e T-33.

**T-28 · linguagem ubíqua e matriz** (commit `ee608b5`). `docs/produto/visao.md` §5 ganha a
tabela "Termos da fronteira": os nove termos da spec § "Linguagem ubíqua" e os cinco do plano
(confirmação do hospedeiro, decisão humana, orçamento da borda, janela de repetição,
parâmetros de produção), cada um com o `arquivo:linha` que o carrega, conferido aberto.
`docs/integracao/aderencia-aph.md` re-verificada nas linhas da spec § "Itens APH": APH-3.1
`◑ → ●`; doze linhas com evidência nova; a nota do §4.9 sobre a fatia "sem credencial"
reescrita; a quarta forma da introspecção marcada como desvio declarado do hospedeiro, sem
contar como aderência. Contador, antes e depois:

```text
$ python scripts/contar-aderencia-aph.py      # antes (65e2605)
TOTAL     linhas=60  ● atendido=46  ◑ parcial=2  ○ planejado=3  ○ não emitido=1  ✦ delegado=4  ✗ fora do alvo=4
$ python scripts/contar-aderencia-aph.py      # depois (ee608b5)
Nível 1   linhas=17  ● atendido=14  ✦ delegado=2  ✗ fora do alvo=1
Nível 2   linhas=23  ● atendido=15  ◑ parcial=1  ○ planejado=2  ✦ delegado=2  ✗ fora do alvo=3
Anexo B   linhas=20  ● atendido=18  ○ planejado=1  ○ não emitido=1
TOTAL     linhas=60  ● atendido=47  ◑ parcial=1  ○ planejado=3  ○ não emitido=1  ✦ delegado=4  ✗ fora do alvo=4
exit=0
```

**T-29 e T-45 (2) · mensagens** (commit `77c41dc`), lidas no `ghdaru` em `40f4fcb` e no
`protocolos` em `04eca6d4`, sem escrita fora daqui:

| Arquivo | Destino | Conteúdo | Requisito |
|---|---|---|---|
| `mensagens/008-para-ghdaru-hash-dos-parametros-na-troca.md` | `ghdaru` | a `ActionCredential` (`action_credential.py:32-41` de lá) não tem campo derivado dos parâmetros; sugere o hash deles na troca, ou chave de idempotência no corpo; risco residual por `arquivo:linha` daqui | RF-55, RF-59 |
| `mensagens/009-para-protocolos-alcance-do-b73.md` | `protocolos` | a leitura do §B.7.3 (`anexo-b-federacao.md:155`) do ADR 0019 | RF-59 |
| `mensagens/010-para-ghdaru-embarque-pelo-subconjunto.md` | `ghdaru` | a tabela de módulos do ADR 0022; a divergência com a decisão 6 do ADR 0042 de lá (`:64-66`); 5 ações (2 de leitura, do `deploy/manifesto/manifesto-de-teste.json`) contra 20 (4, `:91` de lá); pede resposta expressa antes da admissão | RF-76 |

O `checklist.md` §5 marca a mensagem do RF-76 como presente e o item bloqueante do dono
(condição M3) aponta para o arquivo; continua aberto, à espera da resposta do hospedeiro.
Portões: `scripts/check-caminhos.sh` volta aos 104 de base (nenhum caminho novo quebrado);
`scripts/check-links.sh` → `checked: 694 · ✓ every relative link resolves.`;
`scripts/check-vazamento.sh` → `✓`.

**T-32 · CHANGELOG, site, contagens, rounds** (commit `0c9fccd`).

- *Site de produto* regerado pelo gerador versionado (ADR 0008). **Defeito encontrado e
  diagnosticado antes**: no Windows o `generate.py` gravava **335** caminhos com `\` no
  `data.json` (0 no commitado, gerado em Linux) — sete `str(f.relative_to(project))` em
  `tools/product-site/generate.py:296,301,453,475,593,634,673` — e a lista de 29 arquivos do
  M1 saía na ordem sem caixa do `WindowsPath` (`sorted(raiz.rglob("*"))` em
  `_varrer_codigo`). Correção no mesmo padrão da adaptação 17 (`.as_posix()`; ordem por
  `p.parts`), registrada como adaptação 19; no Linux nada muda. Depois: 0 caminhos com `\`, 0
  listas na ordem só do Windows; regerar duas vezes dá `sha256sum -c` → `OK` nos seis
  arquivos. Saída: `specs=13 adrs=22 RF=429 … casos=1773 migrações=10`. Os tamanhos colados
  no README são os com LF — os mesmos do blob commitado (`git cat-file -s HEAD:…` →
  `index.html 105178`, `modules.html 107378`, `traceability.html 467091`, `roadmap.html 43372`,
  `styles.css 6209`).
- *Contagens das sabotagens* (G-9): `scripts/tests/sabotagem/README.md` já bate com a suíte —
  `check-evidencia-colada.sh` não acusa `sabotagens-declaradas` nem `bases-de-sabotagem`. As
  sabotagens desta rodada (S-RI05a/b, §3e) são de bancada, não entram em `run-sabotagem.sh`.
- *Rounds*: o "Sai primeiro" do round 013 em `docs/produto/rounds.md` tem a mesma ordem (0)
  a (6) e o mesmo "Nunca sai" da spec (diferença só de redação: números D- no lugar de RF-).
  `scripts/check-rounds.sh` → `rounds examinados: 12 … ciclos encontrados: 0`, exit 0.
- *CHANGELOG*: entrada do ciclo 013, das correções do primeiro push e dos registros.

```text
$ scripts/check-evidencia-colada.sh            # antes: 13 problemas; depois:
  ✗ achados-das-jornadas / conformes-das-jornadas: o comando saiu 127 (bc ausente no Git Bash)
  ✗ instrumentacao-, testes-, localstorage-, focalizacao-, dbr-na-linhagem: cd /home/user: No such file or directory
✗ 7 problema(s)
```

O aceite da T-32 ("`check-evidencia-colada.sh` verde") **não** está cumprido nesta máquina:
os 7 restantes são de ambiente (`bc`, `/home/user`) e não deste ciclo; o juiz é o job
`portoes`, que hoje não passa do `checkout protocolos`. A caixa da T-32 fica aberta.

## 3g · A Cauda em contexto fresco, as correções e as medidas da T-45 (1) e da T-52

A revisão em contexto fresco (quem a fez não executou o ciclo) devolveu:

- **TAIL:review** — veredito **aprova com ressalvas**;
- **TAIL:security** — veredito **aprova com ressalvas**.

Cada achado e o que foi feito dele. "Corrigido" quer dizer: o teste que o reproduz foi escrito
primeiro, falhou (a saída vermelha está na coluna), e o conserto o pôs verde no commit citado.

| # | Origem · gravidade | Achado | Vermelho antes (colado) | Disposição |
|---|---|---|---|---|
| S-1 | security · MÉDIA | chave `hospedeiro:` plantada: a decisão do cliente aceitava `idempotency_key` com o prefixo reservado, e `_repeticao` devolvia qualquer proposta achada pela chave no inquilino. B calcula a chave da próxima ação de A, confirma a SUA proposta com ela, e a ação de A pela borda é deduplicada para o desfecho de B, `executed` sem executar | sonda da revisão virada teste: `Failed: DID NOT RAISE ArgumentosInvalidos`; `AssertionError: assert not True` (`deduplicada=True`, a proposta devolvida era a do atacante) | **corrigido** em `6373255`: `exigir_chave_do_cliente` (`apps/api/src/toc_api/dominio/federacao/decisao.py`) recusa o prefixo nas duas rotas de decisão (400 `INVALID_ARGUMENT`); `_repeticao` só deduplica para a mesma ação, decidida via `hospedeiro` pelo mesmo usuário, com o mesmo hash de parâmetros. Teste: `apps/api/tests/federacao/test_chave_plantada.py` (5 casos, incluindo a repetição legítima que continua deduplicada) |
| S-2 | security · MÉDIA | `POST /toc/embarque` sem limite de taxa: anônimo amplifica introspecções no hospedeiro e esgota threads | `assert 12 == 5` (12 pedidos, 12 chamadas ao duplo do hospedeiro) | **corrigido** em `6373255`: o mesmo teto global da borda `ghda_` (mesmo limitador, mesma chave) antes da introspecção. Teste: `test_orcamento_do_embarque_rajada_anonima_para_no_teto_global` — 12 pedidos, 5 chamadas, 7 respostas 429 |
| S-3 | security · BAIXA | `HOST_BASE_URL` aceitava `http://` em qualquer ambiente | `4 failed, 18 passed` (ausente, `producao`, `Teste`, `" teste "` admitiam `http://`) | **corrigido** em `60fe2b0`: `https://` exigido salvo quando o predicado único `e_ambiente_de_mentira` (`apps/api/src/toc_api/dominio/federacao/ambiente.py`) responde `desenvolvimento`/`teste`. Testes em `test_admissao.py` (6 casos, os dois lados) |
| R-4 | review · MÉDIA | RF-73/D-24 pela metade: o desfecho da geração da nuvem não dizia os preservados | `AssertionError: assert '1 entidade preservados' in '4 entidade(s), 7 premissa(s) e 1 injeção(ões) aplicadas'` | **corrigido** em `e219f90`: o desfecho acrescenta `AplicacaoDaGeracao.preservados`. Depois: `'4 entidade(s), 7 premissa(s) e 1 injeção(ões) aplicadas; 1 entidade preservados'`. Teste em `test_catalogo_m3.py`; §5 item 15 atualizado |
| R-5 | review · BAIXA | RF-70: `trace_id` sempre `""` no log da exceção | `3 failed, 7 passed` (o log com `trace_id` vazio; o adaptador OTel sem o método) | **corrigido** em `487c2d5`: `Rastreador.trace_id_corrente()`; o OTel devolve os 32 hex do span corrente, o nulo devolve `""`. O teste exige valor não vazio e igual ao do span do caso de uso; outro mede o adaptador OTel com o SDK real. §5 item 8 atualizado |
| R-6 | review · BAIXA | `ProporAcao.rodar` síncrono dentro do `async def` de `/aph/actions`; a espera da repetição (`time.sleep`) congelava o laço, `/saude` inclusive | `/saude durante a espera da repetição: 1255 ms (limite 200 ms)` | **corrigido** em `ab5a917`: o caso de uso roda em `anyio.to_thread.run_sync`, como a troca (D-30); o span pai propaga (anyio copia o contexto). Depois: `4 ms`. Teste: `apps/api/tests/federacao/test_espera_fora_do_laco.py` |
| R-7a | review · obrigatório | RF-75 / T-45 (1) aberto | — | **medido** abaixo (§3g.1) |
| R-7b | review · obrigatório | T-52 (condição S5) aberta | — | **medido** abaixo (§3g.2); as dívidas vão ao `checklist.md` §6 para o dono |
| R-8 | review | contradição neste relatório: o cabeçalho dizia "nenhum push foi feito" e §3e descreve pushes e CI | — | **corrigido**: o cabeçalho agora data o "pendente" (escrito antes do primeiro push) e aponta §3e e §3g |

### 3g.1 · T-45 (1) — os achados do 004 e do 005 contra o caminho do subconjunto (RF-75, D-26)

Medido por leitura no commit `ab5a917`. O subconjunto tem **dois caminhos**: as rotas HTTP da
NC e da S&T (`apps/api/src/toc_api/http/roteadores/nuvem.py`, `apps/api/src/toc_api/http/roteadores/snt.py`, todas por
`Executor.rodar`) e as ações federadas da borda (`ProporAcao`/`DecidirProposta`).

| Achado (ciclo) | Caminho | Veredito | Evidência (`arquivo:linha`) | Vai ao gate como |
|---|---|---|---|---|
| 403 sem traço nem log (004) | rotas HTTP da NC e da S&T | **atravessa** | `apps/api/src/toc_api/aplicacao/governanca.py:491` recusa (`AutorizacaoNegada`) **antes** de montar o caso de uso, logo antes do span que `apps/api/src/toc_api/aplicacao/casos_de_uso.py:31` abriria; o tratador `apps/api/src/toc_api/http/erros.py:164-170` responde 403 sem log. As rotas: `apps/api/src/toc_api/http/roteadores/nuvem.py:136`, `apps/api/src/toc_api/http/roteadores/snt.py:93` | risco a aceitar com nome (`checklist.md` §6) |
| 403 sem traço nem log (004) | ações federadas (borda e propostas) | **não atravessa** | a recusa de política (`AcaoNaoPermitida`, `apps/api/src/toc_api/aplicacao/federacao/acoes.py:146`) é capturada em `acoes.py:365` e vira `_traco_de_recusa` (`acoes.py:173`), linha `denied` no traço | — |
| isolamento só por inquilino (004) | NC e S&T, os dois caminhos | **atravessa** | `apps/api/src/toc_api/infra/persistencia/repositorio_projetos.py:535-541` (`obter` filtra `id` e `tenant_id`, não o usuário); `obter_nuvem` (`:816`) e `obter_snt` (`:1808`) passam por ele. Qualquer pessoa do inquilino com a capability lê e escreve a NC e a S&T de outra | risco a aceitar com nome (`checklist.md` §6) |
| eventos de domínio não persistidos (005) | NC e S&T | **atravessa** | não há tabela de eventos em `apps/api/src/toc_api/infra/persistencia/tabelas.py` (`grep -c "= Table("` → `36`; nenhuma de evento); `salvar_nuvem` (`repositorio_projetos.py:722-728`) grava estado, não eventos; o carregamento os zera (`repositorio_projetos.py:177`). A proveniência da geração (`GeracaoAplicada.proposta_id`, RF-25 do 007) não sobrevive ao processo: `nc_premissa`/`nc_injecao` não têm coluna de proposta (`tabelas.py:398-460`, zero ocorrências de `proposta`). Atenuante medido: o traço da proposta (`traco_de_execucao`, `tabelas.py:319`) grava ação, proposta, decisor e hash dos parâmetros | risco a aceitar com nome (`checklist.md` §6) |

Três achados atravessam; nenhum foi corrigido aqui (seria mudança de escopo do 013: cada um é
correção do núcleo do 004/005). Vão ao `gate-merge-013` como risco a aceitar por nome.

### 3g.2 · T-52 — as dívidas do caminho de produção, medidas (condição S5, D-32)

Lidas no commit `ab5a917`, com o comando que as achou:

```text
$ grep -n "itens: dict\[str, tuple\[SessaoDeConversa\|itens: dict\[str, SessaoDeAplicacao\]\|self.itens\[token\] = \|self.itens\[sessao.id\] = " apps/api/src/toc_api/infra/federacao/memoria.py
53:    itens: dict[str, tuple[SessaoDeConversa, str | None, str | None]] = field(default_factory=dict)
57:        self.itens[sessao.id] = (sessao, inquilino_id, usuario_id)
76:            self.itens[sessao.id] = (sessao, achado[1], achado[2])
243:    itens: dict[str, SessaoDeAplicacao] = field(default_factory=dict)
246:        self.itens[token] = SessaoDeAplicacao(principal=principal)
$ grep -n "async def decidir\|fed.decidir_proposta.rodar" apps/api/src/toc_api/http/aph.py
356:    async def decidir(
382:            resultado = fed.decidir_proposta.rodar(
$ grep -n "proposta = self._propostas.obter(inquilino, proposal_id)" apps/api/src/toc_api/aplicacao/federacao/acoes.py
662:        proposta = self._propostas.obter(inquilino, proposal_id)
$ grep -n "def obter" -A8 apps/api/src/toc_api/infra/federacao/repositorio_sql.py | grep -n "def obter\|tenant_id =="
1:203:    def obter(self, inquilino_id: str, proposal_id: str) -> PropostaDeAcao | None:
5:207-                    proposta_de_acao.c.tenant_id == inquilino_id,
$ grep -n "_marcas: dict\|marcas = self._marcas.setdefault" apps/api/src/toc_api/infra/federacao/limitador.py
28:    _marcas: dict[str, Deque[float]] = field(default_factory=dict)
41:        marcas = self._marcas.setdefault(chave, deque())
$ grep -n "origem = request.client.host\|limitador_por_origem.permitir" apps/api/src/toc_api/http/aph.py
449:        origem = request.client.host if request.client is not None else "desconhecida"
450:        if not fed.limitador_por_origem.permitir(f"origem:{origem}"):
$ grep -n "CMD\|ENTRYPOINT\|uvicorn\|forwarded" apps/api/Dockerfile railway.json
apps/api/Dockerfile:30:CMD ["sh", "-c", "exec uvicorn --factory toc_api.http.arranque:aplicacao --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
railway.json:8:    "startCommand": "sh -c \"exec uvicorn --factory toc_api.http.arranque:aplicacao --host 0.0.0.0 --port ${PORT:-8000} --workers 1\"",
$ grep -n "origem=Origem(corpo.origem)" apps/api/src/toc_api/http/roteadores/propostas.py
100:            origem=Origem(corpo.origem),
$ grep -n '"banco": composicao.config.url_redigida' apps/api/src/toc_api/http/app.py
156:            "banco": composicao.config.url_redigida,
$ grep -rn "CREDENTIAL" .github/workflows/ci.yml | grep -i vite
.github/workflows/ci.yml:135:          if grep -rn "VITE_.*CREDENTIAL" . --exclude-dir=node_modules --exclude-dir=dist; then
$ grep -n "^FROM\|uv==" apps/api/Dockerfile
11:FROM python:3.12-slim
18:RUN pip install --no-cache-dir uv==0.10.9
$ grep -n 'fed.limitador_global.permitir("global")' apps/api/src/toc_api/http/aph.py
211:        if not fed.limitador_global.permitir("global"):
446:        if not fed.limitador_global.permitir("global"):
```

| Dívida | `arquivo:linha` | Estado |
|---|---|---|
| sessões de aplicação e de conversa em memória, sem TTL nem teto | `apps/api/src/toc_api/infra/federacao/memoria.py:53`, `:57`, `:243`, `:246` (dicionários que só crescem; nada poda) | aberta → `checklist.md` §6 |
| `POST /toc/embarque` sem limite de taxa | `apps/api/src/toc_api/http/aph.py:211` | **corrigida** pela Cauda (S-2, `6373255`); sai da lista |
| decisão não amarrada a quem propôs | `apps/api/src/toc_api/http/aph.py:356-382`, `apps/api/src/toc_api/aplicacao/federacao/acoes.py:662`, `apps/api/src/toc_api/infra/federacao/repositorio_sql.py:203-207` (a proposta é lida por inquilino; o decisor não é conferido contra o proponente) | aberta → `checklist.md` §6 |
| as chaves do limitador nunca são podadas | `apps/api/src/toc_api/infra/federacao/limitador.py:28`, `:41` (a fila esvazia, a chave fica) | aberta → `checklist.md` §6 |
| limite por origem, na prática, global atrás do proxy | `apps/api/src/toc_api/http/aph.py:449-450` (a chave é `request.client.host`); `apps/api/Dockerfile:30` e `railway.json:8` sobem o `uvicorn` sem `--proxy-headers`/`--forwarded-allow-ips`, logo o host visto é o do proxy da plataforma | aberta → `checklist.md` §6 |
| `origem` (`humano`/`ia`) vem do corpo do cliente em `/toc/propostas` | `apps/api/src/toc_api/http/roteadores/propostas.py:100`, `apps/api/src/toc_api/http/esquemas.py:887` | aberta → `checklist.md` §6 |
| `/saude` expõe host e nome do banco | `apps/api/src/toc_api/http/app.py:156` (`url_redigida` tira a credencial, não o host nem o nome) | aberta → `checklist.md` §6 |
| a varredura do bundle só acha nomes `VITE_*CREDENTIAL` e formas `ghd_`/`ghda_` | `.github/workflows/ci.yml:132-135` (o `grep` de formas de credencial e o de nomes; segredo de outra forma ou outro nome passa) | aberta → `checklist.md` §6 |
| imagem base e `uv` fixados por tag, não por digest | `apps/api/Dockerfile:11` (`python:3.12-slim`), `:18` (`uv==0.10.9` por `pip`, sem hash) | aberta → `checklist.md` §6 |

## 3h · Os quatro portões vermelhos do `portoes` (CI 47552904398 → 47557375967)

Na CI 47552904398 (commit `b98527a`) os jobs `servico`, `imagem` e `interface` estavam verdes e
o `portoes` caía só no último passo, `scripts/evidencia.sh`, com quatro portões vermelhos. Cada
um foi reproduzido, diagnosticado e corrigido no menor passo honesto, ou declarado como o que
não passa aqui. Nenhum portão foi afrouxado: nenhum padrão mudou, nenhuma asserção saiu,
nenhum `skip`. Commits: `33ee790` (rounds), `5b4353b` (CI), `ffe2cc7` (evidência colada).

**1 · `check-rounds.sh` (saía 1) → verde.** Reproduzido localmente: três falhas, todas do round
013. Causa: o campo estava escrito `- **Sai primeiro**, nesta ordem:`, e o portão só reconhece
`- **X**:` (`RE_CAMPO` em `scripts/check-rounds.sh`). O campo `Defeitos` não existia. E
`Depende de` citava o ciclo 090 **do hospedeiro**, que o portão lê como round local. O portão
não tem a ideia de dependência externa, e não ganhou uma. A correção fica no documento:

- o cabeçalho vira `- **Sai primeiro**: nesta ordem, (0) …`, sem mudar o conteúdo;
- `Defeitos` declara que nenhum dos D-01 a D-12 de `docs/produto/visao.md` §6 é deste round.
  Os D-19 a D-24 citados no corte são ressalvas numeradas no plano, não lições da linhagem;
- `Depende de` nomeia os rounds locais dos módulos que o embarque leva (003, 006, 007 e 010,
  o subconjunto do ADR 0022);
- o contrato do 090 e o schema em `04eca6d4` vão para um parágrafo depois dos campos, fora do
  grafo.

```text
$ scripts/check-rounds.sh            # CI 47557375967, job portoes
── Rounds: campos, dependências e alocação de defeitos ──
  rounds examinados: 12 (002, 003, 004, 005, 006, 007, 008, 009, 010, 011, 012, 013)
  campos obrigatórios por round: 7  ·  conferências de campo: 84
  arestas de dependência: 19  ·  ciclos encontrados: 0
  defeitos medidos em docs/produto/visao.md: 12  ·  alocados a round: 10  ·  declarados sem round: 2

✓ todo round declara os sete campos, as dependências não formam ciclo,
  e cada defeito medido tem exatamente um destino.
$ echo $?
0
```

Nota para o gate: a seção "Round 013" da spec (`specs/013-embarque-no-ghdaru/spec.md:146`) tem
o mesmo `**Sai primeiro**, nesta ordem:` e fala em "seis campos", enquanto o portão exige sete.
A spec aprovada não foi tocada. Só a transcrição em `docs/produto/rounds.md` mudou.

**2 · `check-conformidade-aph.sh` (saía 3) → verde, 11/11 contra PostgreSQL.** Causa: o job
`portoes` não tinha banco. A sondagem do portão falhava, e ele recusava medir em memória, como
deve. Correção em `.github/workflows/ci.yml`:

- o job ganha o mesmo serviço `postgres:16` do job `servico`;
- ganha também o passo `uv run alembic upgrade head`;
- a `DATABASE_URL` entra só nesse passo e no passo do `evidencia.sh`.

A célula "não imprimiu denominador" da CI 47552904398 vinha da saída antecipada. O portão só
imprime o bloco "O QUE ESTE PORTÃO MEDIU" depois que a sondagem passa. Com o banco de pé, o
denominador aparece. **Não é defeito de R2.**

```text
$ scripts/check-conformidade-aph.sh  # CI 47557375967, job portoes (recorte da saída de 62 linhas)
  · persistência ......... postgres            (exigida: postgres)
  · banco ................ postgresql+psycopg://***@localhost:5432/toc_federada
  · cadeia ............... DATABASE_URL do ambiente
  · servidor ............. PostgreSQL 16.16 (Debian 16.16-1.pgdg13+1)
  · migração (alembic) ... 0010
Veredito: APTO nos itens verificáveis — 11/11 verificados; 12 itens a autodeclarar.
✓ APTO nos 11 checks executáveis, sem perfil de adaptação —
  contra alvo com persistencia=postgres, banco=postgresql+psycopg://***@localhost:5432/toc_federada, migração 0010,
  identidade=ProvedorQueNegaTudo, turno enlatado e determinístico (sem provedor de modelo).
$ echo $?
0
```

**3 · `check-evidencia-colada.sh` (saía 1) → verde, com 5 afirmações declaradas não
mensuráveis.**

*O que a CI mostrava.* As cinco afirmações `*-na-linhagem` fazem `cd /home/user && grep … TOC-Builder … tocbuilderv3`.
Na CI, `/home/user` existe, porque o próprio job o cria para o link do `protocolos`, mas a
linhagem não existe. O `grep` reclamava no stderr e o `| wc -l` devolvia `0` com saída 0. A CI
47552904398 imprimiu `comandos executados com sucesso: 33/33`. Daí dois erros:

- o `16` do `localStorage` aparecia como "número que saiu do lugar";
- as quatro afirmações de valor `0` passavam **verdes sobre diretório nenhum**.

O segundo é o pior dos dois, porque era um falso verde silencioso. Insumo ausente não é número
errado, e muito menos número certo.

*A correção.* A afirmação que lê fora do repositório declara `insumos`, os caminhos absolutos
que ela lê. As regras:

- insumo ausente → a afirmação não roda e sai `∅ … NÃO conferida`, contada na linha do
  denominador (`não mensuráveis aqui`);
- insumo presente → a afirmação é conferida como qualquer outra;
- insumo dentro do repositório → recusado, porque arquivo nosso ausente é falha, não ausência.

A afirmação não foi apagada, e nenhum número mudou.

*TDD.* A base da sabotagem ganhou uma afirmação com insumo inexistente. Ela ficou **vermelha
antes do conserto**, por um motivo errado:

```text
  ✗ contagem-num-repositorio-irmao: o comando saiu 1 — `cd /caminho-que-nao-existe-em-maquina-alguma && ls repositorio-irmao | wc -l`
✗ 1 problema(s): saída colada que o comando não reproduz mais.
```

Depois do conserto, a base aceita a afirmação e duas sabotagens novas mostram que a declaração
não abre porta dos fundos:

```text
  ✓ check-evidencia-colada.sh aceita a base evidencia-colada/ (saída 0)
  ✓ insumo-externo-presente-e-numero-errado → check-evidencia-colada.sh saiu 1 pelo motivo declarado
  ✓ insumo-declarado-dentro-do-repositorio → check-evidencia-colada.sh saiu 1 pelo motivo declarado
  sabotagens declaradas: 89  ·  reprovadas pelo motivo certo: 89/89
```

*Os cinco valores, medidos onde existem.* Medidos nos clones irmãos desta máquina, só por
leitura (P1): `TOC-Builder@cff9a0a`, `TOC-Builder-APP@04c5006`, `TOC-Builder-V2@5e8bf5c` e
`tocbuilderv3@5ed05d9`. Os comandos são os do registro, rodados a partir do diretório que
contém os quatro clones:

| afirmação | colado em `docs/produto/visao.md` | medido |
|---|---|---|
| `instrumentacao-na-linhagem` | `0` | `0` |
| `testes-na-linhagem` | `0` | `0` |
| `localstorage-na-linhagem` | `16` · "16 ocorrências em 5 arquivos" | `16` · `grep -rln` → `5` |
| `focalizacao-na-linhagem` | `0` | `0` |
| `dbr-na-linhagem` | `0` | `0` |

```text
$ scripts/check-evidencia-colada.sh  # CI 47557375967, job portoes
  afirmações registradas: 33  ·  comandos executados com sucesso: 28/33  ·  não mensuráveis aqui (insumo externo ausente): 5
  ocorrências conferidas: 31  ·  arquivos alcançados: 9
  ∅ instrumentacao-na-linhagem: NÃO conferida — insumo ausente nesta máquina: /home/user/TOC-Builder
  ∅ testes-na-linhagem: NÃO conferida — insumo ausente nesta máquina: /home/user/TOC-Builder
  ∅ localstorage-na-linhagem: NÃO conferida — insumo ausente nesta máquina: /home/user/tocbuilderv3
  ∅ focalizacao-na-linhagem: NÃO conferida — insumo ausente nesta máquina: /home/user/TOC-Builder
  ∅ dbr-na-linhagem: NÃO conferida — insumo ausente nesta máquina: /home/user/TOC-Builder
✓ as 28 afirmações mensuráveis aqui foram re-executadas e as 31
  ocorrências coladas nos documentos batem com o que os comandos devolvem hoje.
  5 afirmação(ões) NÃO foram conferidas (insumo externo ausente, listadas acima) — este verde não fala por elas.
$ echo $?
0
```

Limite declarado: na CI, este verde **não fala** pelas cinco afirmações da linhagem. Quem as
confere é uma máquina que tenha a linhagem em `/home/user`, ou a medição manual acima.
`scripts/tests/sabotagem/README.md` foi atualizado com as contagens: 80 pelo `grep` do
registro e 89 pela suíte, colados da CI.

**4 · `check-caminhos.sh` (sai 1) → continua vermelho.** Na CI são 98 caminhos quebrados.
Nesta máquina são 104: os 6 a mais são citações de `/home/user/protocolos/conformidade/…` e
`/home/user/protocolos/padrao/schemas/…`, que na CI resolvem pelo link para
`vendor/protocolos/`.

*Quantos vêm do 013: zero.* Medido de dois jeitos:

- `git blame` de cada `arquivo:linha` da lista da CI no commit `b98527a`: as 98 linhas vêm de
  commits **fora** de `ece976d..b98527a`;
- `git diff ece976d b98527a -- '*.md'`: as 10 linhas novas com `` `/home/user`` são
  `qa-report.md`, `tasks.md` e `vendor/protocolos/ORIGEM.md`, e citam `/home/user` ou
  `/home/user/…`. Nenhuma tem extensão nem barra final, então o portão não as classifica como
  caminho.

*Classificação das 98.* As 98 são **caminhos para a máquina de origem**: absolutos
`/home/user/<repositório irmão>/…`. Nenhuma é arquivo renomeado e nenhuma é entrega futura.
Para medir isso, troquei `/home/user/<repo>` pelo clone local de leitura:

| repositório citado | citações | o arquivo existe no clone local? |
|---|---|---|
| `protocolos` | 45 | 45 de 45 (`TOC-REPOS/protocolos`) |
| `tocbuilderv3` | 20 | 20 de 20 (`TOC-REPOS/tocbuilderv3`) |
| `ghdaru` | 18 | 18 de 18 (clone do hospedeiro) |
| `gestaodeprioridades` | 13 | 13 de 13 (clone da irmã) |
| `ECS` | 2 | sem clone local, não medido |

Arquivos que citam: corpos de ADR, 11 (0001, 0002 ×4, 0004, 0006 ×2, 0008, 0010, 0016);
`docs/integracao/aderencia-aph.md`, 3; specs 001, 002, 003, 006, 011 e 012, 84.

*Por que não corrigi.* Nenhuma correção mecânica é pequena e certa ao mesmo tempo:

- os 11 de ADR estão em **corpo de ADR**, que o método não deixa reescrever;
- os 84 de spec estão em specs de ciclos já aprovados;
- trocar o prefixo /home/user pelo nome do repositório faria as citações caírem nas
  ISENÇÕES (`protocolos/`, `tocbuilderv3/` e outras), que **nunca** são conferidas. Isso troca
  um vermelho verdadeiro por um verde que não olhou.

O caminho honesto é decisão do dono, num ciclo de correção. Uma opção é o portão tratar
`/home/user/<repositório isento>/…` como "não conferível aqui", no mesmo desenho da afirmação
com `insumos`: contado e listado, sem passar em silêncio. **Este portão não passa na CI deste
ciclo**, e a causa é anterior a ele.

```text
$ scripts/check-caminhos.sh          # CI 47557375967, job portoes
✗ 98 caminho(s) citado(s) que não existem:
    docs/adr/0001-constituicao-propria-e-heranca-das-regras.md:110  /home/user/gestaodeprioridades/docs/governance/constitution.md
    …
    specs/012-jornadas-e-autodeclaracao/spec.md:591  /home/user/protocolos/padrao/anexo-b-federacao.md
── Caminhos citados entre crases (regra R4) ──
  arquivos varridos: 161
  caminhos conferidos: 2353  ·  isentos declarados: 312  ·  entregas futuras declaradas: 108  ·  moldes ignorados: 68
$ echo $?
1
```

**O agregador na CI 47557375967.** Jobs: `servico` success, `interface` success, `imagem`
success, `portoes` failure. O `portoes` falha só no passo `evidencia.sh`, e só pelo
`check-caminhos.sh`.

```text
Portões executados: **21** · verdes: **20** · vermelhos: **1**.
| `check-caminhos.sh` | `scripts/check-caminhos.sh` | `1` | ✗ vermelho | arquivos varridos: 161 caminhos conferidos: 2353 · isentos declarados: 312 · entregas futuras declaradas: 108 · moldes ignorados: 68 <br>· saída completa: 105 linhas (contadas por este script) |
| `check-rounds.sh` | `scripts/check-rounds.sh` | `0` | ✓ verde | rounds examinados: 12 (002, 003, 004, 005, 006, 007, 008, 009, 010, 011, 012, 013) campos obrigatórios por round: 7 · conferências de campo: 84 defeitos medidos em docs/produto/visao.md: 12 · alocados a round: 10 · declarados sem round: 2 <br>· saída completa: 8 linhas (contadas por este script) |
| `check-evidencia-colada.sh` | `scripts/check-evidencia-colada.sh` | `0` | ✓ verde | afirmações registradas: 33 · comandos executados com sucesso: 28/33 · não mensuráveis aqui (insumo externo ausente): 5 ocorrências conferidas: 31 · arquivos alcançados: 9 <br>· saída completa: 13 linhas (contadas por este script) |
| `check-conformidade-aph.sh` | `scripts/check-conformidade-aph.sh` | `0` | ✓ verde | · persistência ......... postgres (exigida: postgres) · migração (alembic) ... 0010 · natureza do turno .... ENLATADO E DETERMINÍSTICO — não há provedor de modelo Veredito: APTO nos itens verificáveis — 11/11 verificados; 12 itens a autodeclarar. <br>· saída completa: 62 linhas (contadas por este script) |
```

*As caixas.*

- **T-32: marcada.** O aceite ("`check-evidencia-colada.sh` verde") está cumprido na CI
  47557375967, com o limite das 5 afirmações declarado acima. O resto da T-32 já estava feito
  no `0c9fccd` (§3f).
- **T-30: continua aberta.** O aceite pede "CI Linux verde no mesmo commit", e o job `portoes`
  está vermelho.
- **T-33: continua aberta.** O `evidencia.sh` está vermelho pelo `check-caminhos.sh`, e as 39
  linhas da DoD ainda não foram coladas.

## 3i · Fechamento — o QA em contexto fresco, antes do `gate-merge-013`

Quem escreve esta seção não executou o ciclo. O que está aqui foi colado de duas fontes:

- **a CI 47558747853**, sobre o commit `ae881c1`
  (<https://github.com/GHDaru/toc-federada/actions/runs/47558747853>). O commit seguinte,
  `3e3e608`, só acrescenta três linhas a `docs/records/decisoes.jsonl`: `git diff --stat
  ae881c1 3e3e608` → `1 file changed, 3 insertions(+)`;
- **comandos rodados agora**, nesta máquina (Windows 11, Git Bash, sem PostgreSQL de pé,
  sem `docker`, sem `jq`), na ponta `3e3e608`.

A duração total da execução é `7m 11s`, conforme a página de resumo da execução.

### 3i.1 · A CI 47558747853, job a job

| Job | Conclusão | Linhas que o próprio job imprimiu |
|---|---|---|
| `servico` | ✓ (7m8s) | `1905 passed, 1 skipped, 17 warnings in 394.45s (0:06:34)` · guarda: `pulos por banco: 0` · `Contracts: 3 kept, 0 broken.` |
| `interface` | ✓ (43s) | `Test Files 31 passed (31)` · `Tests 330 passed (330)` · `dist: 10 arquivo(s) varrido(s) · formas de credencial: 0` · S-25: `build com a moldura divergente saiu 1` |
| `imagem` | ✓ (28s) | `código: 78 · última linha: {… "codigo": "ADMISSAO_HOST_ORIGIN_AUSENTE" …}` · `código: 78 · última linha: {… "codigo": "ARRANQUE_IDENTIDADE_FALSA" …}` · `arquivos na imagem: 8076 · .env* em /app: 0 · credenciais: 0 · cadeias com senha: 0` · `jq` → `true` |
| `portoes` | ✗ (1m0s) | `guardas: 0 ocorrências em .github e em apps/api/tests` · `check-canal.sh` `# pass 21 # fail 0` · `check-manifesto.sh` `sabotagens aplicadas: 11; repelidas: 11` · `run-sabotagem.sh` `reprovadas pelo motivo certo: 89/89` · `evidencia.sh` **`Portões executados: 21 · verdes: 20 · vermelhos: 1`** → `##[error]Process completed with exit code 1.` |

O único pulo do `servico` é este:
`SKIPPED [1] tests/contrato/test_http_autorizacao.py:295: repositório da norma não montado
em /home/user/protocolos`. O job `servico` não cria o link `/home/user/protocolos` que o
`portoes` cria. Não é pulo por banco, e a guarda do RF-02 não o conta.

**Quais testes os `1905 passed` contêm, medido e não suposto.** A saída `-q` da CI não lista
nomes. Então coletei a suíte na mesma árvore de `apps/api`, que é idêntica entre `ae881c1` e
`3e3e608`:

```text
$ cd apps/api && uv run pytest --collect-only -q -p no:cacheprovider | tail -1
1906 tests collected in 21.37s
$ uv run pytest --collect-only -q tests/integracao/test_migracao_0010_no_postgres.py tests/integracao/test_deriva_do_esquema.py tests/integracao/test_gate_duplo_no_postgres.py tests/integracao/test_ponta_a_ponta_013_no_postgres.py tests/integracao/test_execucao_com_excecao_no_postgres.py
tests/integracao/test_gate_duplo_no_postgres.py::test_gate_duplo_executing_no_banco_antes_do_efeito
tests/integracao/test_ponta_a_ponta_013_no_postgres.py::test_ponta_a_ponta_013_no_postgres[leitura_pela_credencial_de_acao]
tests/integracao/test_ponta_a_ponta_013_no_postgres.py::test_ponta_a_ponta_013_no_postgres[mutadora_pela_opcao_a]
tests/integracao/test_ponta_a_ponta_013_no_postgres.py::test_ponta_a_ponta_013_no_postgres[mutadora_pela_sessao_do_embarque_espera]
tests/integracao/test_ponta_a_ponta_013_no_postgres.py::test_ponta_a_ponta_013_no_postgres[credencial_de_outra_acao_e_401]
tests/integracao/test_ponta_a_ponta_013_no_postgres.py::test_ponta_a_ponta_013_no_postgres[grant_na_borda_e_401_sem_chamar_o_hospedeiro]
tests/integracao/test_ponta_a_ponta_013_no_postgres.py::test_ponta_a_ponta_013_no_postgres[restrita_recusa_ara_e_derivacao]
tests/integracao/test_execucao_com_excecao_no_postgres.py::test_execucao_com_excecao_fora_do_dominio_grava_failed_no_postgres
11 tests collected in 4.67s
```

O raciocínio tem três passos:

1. A CI terminou com 1905 passados e 1 pulado, e 1905 + 1 = **1906**, o número coletado
   aqui.
2. O único pulado não é de nenhum desses arquivos.
3. A fixture `url_postgres` chama `pytest.fail` quando `TOC_EXIGIR_POSTGRES=1`
   (`apps/api/tests/integracao/conftest.py:47-48`).

Logo os 11 testes rodaram **no PostgreSQL 16 do job e passaram**. Fica um limite: a linha que
o ensaio da 0010 imprime (`ensaio 0010: upgrade head → downgrade 0009 → upgrade head · …`,
`apps/api/tests/integracao/test_migracao_0010_no_postgres.py:97-100`) foi capturada pelo
pytest e não está no log. A prova do ensaio são as asserções que passaram:
`deriva == []` depois de cada `upgrade` e `residuo == set()` depois do `downgrade 0009`
(`:86`, `:91`, `:96`).

### 3i.2 · As caixas marcadas nesta rodada, com a evidência

| Tarefa | O aceite | Evidência |
|---|---|---|
| T-05 | DoD 1 a 4; tempo total < 10 min | DoD 1: `ls .github/workflows/` → `ci.yml`, e a execução com o link acima. Ela saiu vermelha, pelo `portoes`, e o código está colado. DoD 2: `1905 passed, 1 skipped` e `pulos por banco: 0`. DoD 3: Vitest, `check-canal.sh`, `check-arquitetura.sh`, `run-sabotagem.sh` e `evidencia.sh` rodaram nos jobs (§3i.1). DoD 4: a guarda imprime `guardas: 0 ocorrências`, e a S-02 está em §1. `permissions:` / `contents: read` em `.github/workflows/ci.yml:24-25`. Duração `7m 11s`. **Desvio declarado**: o vermelho previsto do primeiro push ("pulos por banco virando falha") não aconteceu, porque a T-04 entrou antes do primeiro push. O vermelho do primeiro push foi outro (§3e) |
| T-06 | o link e o bloco colados | O passo `evidencia.sh (resumo do job e log)` roda `set -o pipefail` e `scripts/evidencia.sh \| tee -a "$GITHUB_STEP_SUMMARY"`. O bloco está no log e colado em §3i.10. O código sobrevive ao cano: o agregador saiu 1, e o passo termina `##[error]Process completed with exit code 1.`, quando o `tee` sozinho daria 0. **Limite**: o resumo renderizado não sai pela API: `gh api …/check-runs/145794890113` → `summary_len: 0`, e as páginas parciais públicas não o trazem. Quem quiser vê-lo abre o link acima |
| T-09 | `check-vazamento.sh` verde; `.env.example` fora da imagem | CI, `evidencia.sh`: `check-vazamento.sh` saiu `0`, com `arquivos varridos: 827`. `imagem`: `.env* em /app: 0`. `.dockerignore:3-4` (`.env`, `.env.*`). As 13 variáveis do contrato de descritores §1 aparecem no `.env.example`, conferidas por `grep` uma a uma: `ok` em todas. O único valor preenchido é `TOC_AMBIENTE=desenvolvimento`. `apps/api/README.md:123` aponta para o arquivo |
| T-17 | a saída do ensaio colada | O ensaio e a deriva passaram no PostgreSQL da CI (§3i.1). Limite: a linha impressa está capturada; a prova são as asserções. A S-18 está em §3b |
| T-18 | DoD 21 | `test_gate_duplo_executing_no_banco_antes_do_efeito` passou no PostgreSQL da CI (§3i.1). Local: `pytest -q -k gate_duplo` → `11 passed, 1 skipped`; o pulado é o de PostgreSQL |
| T-19 | DoD 20 e 23; `check-evidencia-colada.sh` verde | CI: `check-evidencia-colada.sh` saiu `0`, com `comandos executados com sucesso: 28/33 · não mensuráveis aqui (insumo externo ausente): 5`. Local: `-k orcamento_da_borda` → `2 passed`, e `-k mutacao_tardia` → `10 passed` |
| T-20 | DoD 8 e 9 (parte) | job `imagem` (§3i.1): 78 e `ADMISSAO_`; o falso dá `ARRANQUE_IDENTIDADE_FALSA`; a varredura dá 0/0/0 |
| T-21 | DoD 9 | job `imagem`, passo `railway.json por jq (DoD 9)` → `true`. O filtro exige `numReplicas == 1`, `healthcheckPath == "/saude"`, `arranque:aplicacao`, `--workers 1` e nenhum `criar_app` |
| T-27 | o vermelho antes da T-14; o verde no job `servico` | O vermelho está em §3b, com o commit `5a3b120`. Os 6 cenários `test_ponta_a_ponta_013_no_postgres[…]` passaram no PostgreSQL da CI (§3i.1) |
| T-40 | DoD 34 | `test_execucao_com_excecao_fora_do_dominio_grava_failed_no_postgres` passou no PostgreSQL da CI (§3i.1). Local: `-k execucao_com_excecao_fora_do_dominio` → `4 passed, 1 skipped`, e o pulado é o de PostgreSQL |
| T-33 | nenhum `✓` transcrito sem a linha que o script imprimiu | §3i.4 traz a DoD, §3i.5 a cobertura dos RF, §3i.6 o checklist, §3i.9 a conformidade e §3i.10 o agregador. A caixa diz que **a evidência está colada**, e não que a DoD está toda verde: as linhas 24, 26 (parte), P-2 e P-4 estão vermelhas, com a decisão que carrega cada uma |
| TAIL:security | resultado por item | §3i.7 |
| TAIL:mutation | S-01 a S-51 aplicadas, com o comando e a recusa | §3i.8 |

### 3i.3 · As caixas que continuam abertas, e o que falta em cada uma

- **T-03.** O aceite pede os cinco portões com código 0 **antes do `gate-plan-013`**. Dois
  deles saem 1 hoje: o `check-caminhos.sh` (§3i.10) e o `check-conformance.sh --ticked-only 013`
  (§3i.9). A condição de tempo já não se cumpre: o `gate-plan-013` passou.
- **T-13.** O aceite é "a aptidão no agregador". A aptidão (`arquivos do serviço examinados: …
  · construtores de ConfirmacaoDoHospedeiro: [...]`) vive em
  `apps/api/tests/federacao/test_troca_caso_de_uso.py` e passa no pytest. O array `PORTOES`
  de `scripts/evidencia.sh:34-102` **não** a lista, e o bloco do agregador colado em §3i.10 tem
  21 portões, nenhum deles ela. Falta uma entrada no agregador, com o denominador.
- **T-30.** O aceite pede "CI Linux verde no mesmo commit". A parte de testes está verde: o
  `servico` passou com 0 falhas. A CI 47558747853, porém, está vermelha no `portoes`, só pelo
  `check-caminhos.sh`. Este é o quarto item do "Sai primeiro": a lista fica (§3d), e a caixa
  espera a CI verde.
- **T-31.** A jornada J-01 não foi regenerada. Tentei, e três coisas medidas impedem:
  1. o script versionado sobe a interface com `npx vite --port … --strictPort`
     (`docs/jornadas/scripts/capturar-telas.mjs:204-207`), o **servidor de desenvolvimento**,
     e não um build servido com os cabeçalhos do `apps/web/vercel.json`. Cumprir a T-31 exige
     mudar o script, o que é implementação e não QA;
  2. o script trunca o banco por `psql -h /var/run/postgresql -p 5433`
     (`capturar-telas.mjs:348`), um soquete Unix que não existe no Windows. O PostgreSQL desta
     máquina (`pg_ctl (PostgreSQL) 18.6`, do `scoop`) não tem cluster de pé;
  3. o pacote `playwright` não está em `apps/web/node_modules` nem em `npm root -g`.

  Como manda o "Sai primeiro" (item (1) da spec), fica o teste de cabeçalho: a DoD 10 e a 11,
  em §3i.4. O resíduo de P6 já declarado em §3e (4) continua: a captura da lista de projetos
  no modo de produção não foi regerada.
- **TAIL:gate.** É do painel. O dossiê é o
  [`dossie-gate-merge.md`](dossie-gate-merge.md).

### 3i.4 · As 39 linhas da DoD e as da verificação do plano

"CI" é a execução 47558747853 e "local" é a bancada de agora: `uv run pytest -q -p
no:cacheprovider -p no:warnings -k "<expressão>" tests`, em `apps/api`. Nos testes de
integração, "1 skipped" local é o PostgreSQL, que a CI julgou (§3i.1).

| # | Saída colada | Código | Veredito |
|---|---|---|---|
| 1 | `ls .github/workflows/` → `ci.yml`; a CI 47558747853 (link acima) | CI `1` (portoes) | evidência colada |
| 2 | `1905 passed, 1 skipped, 17 warnings in 394.45s` · `pulos por banco: 0` | `0` | ✓ |
| 3 | `npx vitest run` `330 passed`, `check-canal.sh` `# fail 0`, `check-arquitetura.sh` `3 kept, 0 broken`, `run-sabotagem.sh` `89/89` e `evidencia.sh` com o bloco no log | `0` (o `evidencia.sh` dá `1`) | ✓ |
| 4 | `guardas: 0 ocorrências em .github e em apps/api/tests`; a S-02 em §1, `exit=2` | `0` | ✓ |
| 5 | local `-k ambiente_ausente` → `5 passed, 1901 deselected in 41.41s` | `0` | ✓ |
| 6 | local `-k arranque_recusa_falso` → `3 passed`; na CI, a imagem dá `ARRANQUE_IDENTIDADE_FALSA` | `0` | ✓ |
| 7 | local `-k token_fixo_em_producao` → `rotas autenticadas conferidas com o token fixo: 46 · fora do 401: 0` · `1 passed` | `0` | ✓ |
| 8 | CI `imagem`: `código: 78 · última linha: {… "ADMISSAO_HOST_ORIGIN_AUSENTE" …}` | `0` | ✓ |
| 9 | CI `imagem`: `jq` → `true`; `arquivos na imagem: 8076 · .env* em /app: 0 · credenciais: 0 · cadeias com senha: 0` | `0` | ✓ |
| 10 | local, `json` sobre `apps/web/vercel.json` (sem `jq` aqui): `frame-ancestors: 1 · X-Frame-Options: 0 · Access-Control-*: 0 · reescritas para a API com has de host: 3 de 3`; o build sabotado na CI (S-25) `saiu 1`; o CORS está em `-k reescrita` (linha 11) | `0` | ✓ |
| 11 | local `-k reescrita` → `12 passed` | `0` | ✓ |
| 12 | local `-k manifesto_de_admissao` → `16 passed` | `0` | ✓ |
| 13 | CI `check-manifesto.sh`: `telas declaradas: 7  ações declaradas: 5` · `sabotagens aplicadas: 11; repelidas: 11` | `0` | ✓ |
| 14 | `validate_manifest erros: 0 []`, no clone somente leitura do `ghdaru` em `dev@40f4fcb8` (§3b) | — | ✓ medido no §3b, não refeito aqui |
| 15 | local `-k paridade_de_telas` → `3 passed`; a S-27 em §3b | `0` | ✓ |
| 16 | local `-k credencial_de_acao` → `17 passed, 1 skipped`, e o pulado é de PostgreSQL | `0` | ✓ |
| 17 | o mesmo, e o `eco_zero_ghda` (S-14 refeita em §3i.8: `assert 3 == 0` sob sabotagem) | `0` | ✓ |
| 18 | local `-k credencial_de_acao_hospedeiro` → `4 passed` | `0` | ✓ |
| 19 | local `-k borda_recusas` → `8 passed` | `0` | ✓ |
| 20 | local `-k orcamento_da_borda` → `2 passed` | `0` | ✓ |
| 21 | local `-k gate_duplo` → `11 passed, 1 skipped`; o PostgreSQL na CI (§3i.1) | `0` | ✓ |
| 22 | `scripts/check-adr.sh` → `✓ 22 ADR(s)`; CI `check-adrs-sucessao.sh` `0` (`ADRs examinados: 22`); `grep -c adr-0017 docs/records/decisoes.jsonl` → `1` | `0` | ✓ |
| 23 | local `-k mutacao_tardia` → `10 passed` | `0` | ✓ |
| 24 | a lista de Windows (§3d); `grep -rn "skipif" apps/api/tests \| wc -l` → `0`; **CI não verde** | `1` | ✗ vermelho: só pelo `check-caminhos.sh` (decisão `caminhos-home-user-pendente-013`) |
| 25 | CI `interface`: `formas de credencial: 0`; local `grep -rn "VITE_.*CREDENTIAL" apps/web --exclude-dir=node_modules --exclude-dir=dist \| wc -l` → `0` | `0` | ✓ |
| 26 | `python scripts/contar-aderencia-aph.py` → `TOTAL linhas=60 ● atendido=47 ◑ parcial=1 ○ planejado=3 ○ não emitido=1 ✦ delegado=4 ✗ fora do alvo=4`, `exit=0`; `scripts/check-links.sh` → `checked: 697 · ✓ every relative link resolves.`; CI `check-specs.sh` `0`; CI `check-caminhos.sh` **`1`** (`✗ 98 caminho(s)`) | `1` | ✗ na parte do `check-caminhos.sh`, pela decisão `caminhos-home-user-pendente-013`; o resto ✓ |
| 27 | `ls mensagens/` → `008-…`, `009-…`, `010-…` entre 11 arquivos; `grep -n "Round 013" docs/produto/rounds.md` → `311:## Round 013 — Embarque no GHDARU App`; `grep -c FEDERATION_REMOTE_ACTIONS_ENABLED …/checklist.md` → `1` | `0` | ✓ |
| 28 | local `-k superficie_de_producao` → `módulos: 11 · embarcados: 4 · ações na restrita: 5 (2 de leitura) · telas na restrita: 7` · `24 passed` | `0` | ✓ |
| 29 | local `-k rotas_excluidas` → `rotas excluídas conferidas: 96 · 404: 94 · 405: 2 · casos de uso invocados: 0` · `10 passed` | `0` | ✓ |
| 30 | local `-k catalogo_de_producao` → `catálogo de produção: 5 ações — [...]` · `8 passed` | `0` | ✓ |
| 31 | local `-k manifesto_de_admissao` → `16 passed` (o mesmo da 12) | `0` | ✓ |
| 32 | local `-k traco_por_capability` → `5 passed` | `0` | ✓ |
| 33 | local `-k reconfirmar_terminal` → `3 passed` | `0` | ✓ |
| 34 | local `-k execucao_com_excecao_fora_do_dominio` → `4 passed, 1 skipped`; o PostgreSQL na CI | `0` | ✓ |
| 35 | local `-k contexto_omitido` → `5 passed`; CI Vitest `330 passed` | `0` | ✓ |
| 36 | local `-k grant_app_id` → `3 passed` | `0` | ✓ |
| 37 | local `-k geracao_preserva_texto_humano` → `4 passed` | `0` | ✓ |
| 38 | `grep -c "atravessa" specs/013-embarque-no-ghdaru/qa-report.md` → `7` antes desta seção, `8` com ela, porque esta linha cita a palavra (≥ 3) | `0` | ✓ |
| 39 | CI `npx vitest run` → `Tests 330 passed (330)` | `0` | ✓ |
| P-1 | CI `check-specs.sh` `0` · `ciclos examinados: 13` | `0` | ✓ |
| P-2 | CI `check-caminhos.sh` `✗ 98 caminho(s) citado(s) que não existem` | `1` | ✗ `caminhos-home-user-pendente-013` |
| P-3 | `check-adr.sh` `✓ 22 ADR(s)`; CI `check-adrs-sucessao.sh` `0` | `0` | ✓ |
| P-4 | `bash scripts/check-conformance.sh 013` (§3i.9) | `1` | ✗ pelos dois pisos do método, anteriores a este ciclo |
| P-5 | o ensaio da 0010 passou no PostgreSQL da CI (§3i.1) | `0` | ✓, com o limite da linha capturada |
| P-6 | as linhas 28, 29 e 30 | `0` | ✓ |
| P-7 | local `-k "predicado_de_ambiente_unico or arranque_recusa_superficie_completa"` → `11 passed` | `0` | ✓ |
| P-8 | local `-k "executor_sem_catalogo_padrao or composicao_usa_o_mesmo_catalogo_recortado or snapshot_de_tela_excluida"` → `3 passed`; o `grep` de `CATALOGO_TOC` está vazio desde a T-47 (§3b) | `0` | ✓ |
| P-9 | local `-k ghda_fora_da_borda` → `8 passed` | `0` | ✓ |
| P-10 | local `-k troca_fora_do_laco_de_eventos` → `2 passed` | `0` | ✓ |
| P-11 | local `-k rotas_da_restrita_iguais_a_referencia` → `rotas da restrita: 52 · na referência: 52 · a mais: [] · a menos: []` | `0` | ✓ |
| P-12 | local `-k contexto_omitido_nas_duas_rotas` → `2 passed` | `0` | ✓ |

### 3i.5 · Cobertura RF-01..RF-76, linha a linha

Gerada por um script que lê cada item `- [ ]`/`- [x]` do `tasks.md` e os `RF-NN` que ele cita,
contra os `RF-NN:` definidos na spec: `RF definidos: 70 RF-01 RF-76`. O que saiu do ciclo:

- RF-41, que a spec explica em `spec.md:672`;
- RF-44 a RF-48: "saíram deste ciclo", em `spec.md:698`.

"✓" quer dizer tarefa marcada, com evidência neste relatório; "☐" quer dizer aberta.

| RF | Tarefas | RF | Tarefas |
|---|---|---|---|
| 01 | T-05 ✓ · T-33 ✓ | 39 | T-18 ✓ · T-27 ✓ |
| 02 | T-04 ✓ | 40 | T-18 ✓ |
| 03 | T-05 ✓ | 42 | T-03 ☐ (os registros existem; §0 T-03) |
| 04 | T-05 ✓ | 43 | T-03 ☐ (`check-adr.sh` e `check-adrs-sucessao.sh` verdes) |
| 05 | T-04 ✓ · T-05 ✓ | 49 | T-30 ☐ |
| 06 | T-06 ✓ | 50 | T-30 ☐ |
| 07 | T-07 ✓ | 51 | T-11 ✓ · T-38 ✓ |
| 08 | T-08 ✓ · T-46 ✓ | 52 | T-13 ☐ · T-18 ✓ |
| 09 | T-07 ✓ | 53 | T-16 ✓ · T-17 ✓ · T-18 ✓ |
| 10 | T-07 ✓ · T-09 ✓ | 54 | T-18 ✓ |
| 11 | T-20 ✓ | 55 | T-16 ✓ · T-17 ✓ · T-18 ✓ · T-29 ✓ |
| 12 | T-21 ✓ | 56 | T-10 ✓ · T-19 ✓ |
| 13 | T-20 ✓ | 57 | T-22 ✓ |
| 14 | T-20 ✓ | 58 | T-22 ✓ · T-26 ✓ |
| 15 | T-22 ✓ | 59 | T-29 ✓ |
| 16 | T-23 ✓ | 60 | T-03 ☐ (CI `check-rounds.sh` `0`) |
| 17 | T-22 ✓ | 61 | T-33 ✓ (`checklist.md` §3, linha 1) |
| 18 | T-22 ✓ | 62 | T-02 ✓ · T-34 ✓ · T-50 ✓ |
| 19 | T-14 ✓ · T-22 ✓ | 63 | T-09 ✓ · T-34 ✓ · T-35 ✓ · T-46 ✓ |
| 20–24 | T-25 ✓ | 64 | T-27 ✓ · T-35 ✓ · T-50 ✓ |
| 25, 26 | T-24 ✓ | 65 | T-14 ✓ · T-15 ✓ · T-27 ✓ · T-36 ✓ · T-47 ✓ |
| 27 | T-24 ✓ · T-43 ✓ · TAIL:gate ☐ | 66 | T-35 ✓ |
| 28 | T-10 ✓ · T-12 ✓ · T-14 ✓ · T-27 ✓ | 67 | T-43 ✓ · T-47 ✓ |
| 29 | T-14 ✓ · T-48 ✓ | 68 | T-37 ✓ |
| 30, 31 | T-11 ✓ | 69 | T-39 ✓ |
| 32 | T-11 ✓ · T-13 ☐ | 70 | T-40 ✓ |
| 33 | T-12 ✓ · T-14 ✓ | 71 | T-41 ✓ · T-44 ✓ |
| 34 | T-14 ✓ | 72 | T-38 ✓ |
| 35 | T-15 ✓ · T-51 ✓ | 73 | T-42 ✓ |
| 36, 37 | T-14 ✓ · T-27 ✓ / T-48 ✓ | 74 | T-35 ✓ |
| 38 | T-16 ✓ · T-18 ✓ · T-27 ✓ | 75 | T-45 ✓ |
| | | 76 | T-33 ✓ · T-45 ✓ |

Quatro RF têm alguma tarefa aberta:

- **RF-52 e RF-32**: a aptidão da T-13 está fora do agregador;
- **RF-49 e RF-50**: a T-30 espera a CI verde.

Os RF-42, RF-43 e RF-60 têm o artefato pronto, verificado na linha 22 e no `check-rounds.sh`.
A caixa da T-03 fica aberta pela condição de tempo e pelos dois portões vermelhos.

### 3i.6 · `checklist.md`: o que é nosso, marcado; o que é do dono, pendente

Marquei no `checklist.md` §1 e §2 só o lado TOC das linhas, cada uma com a linha da DoD
acima. C1 vem das DoD 5–7 e P-7; C3 da 13; C5 da 10 e 11; C6 da 9 (`railway.json`). As
obrigações O1 a O3 vêm das DoD 16 e 19.

As linhas mistas foram marcadas só do nosso lado, e a célula diz o que falta:

- **C2**: a varredura é nossa (DoD 25); a reemissão é do dono;
- **C4**: o nosso lado é a DoD 21; `permission="ask"` e a 088b são do hospedeiro.

No §6, a linha "Correções que viraram dívida pela ordem de corte" vira
`n/a: nenhuma saiu`. As três correções da ordem de corte foram entregues: D-20 na T-39 (`[x]`),
D-24 na T-42 (`[x]`, completada na Cauda R-4) e D-21 na T-40 (`[x]` nesta rodada). Os §3, §4 e
§5 (menos a linha da mensagem, que já estava marcada) e os riscos não bloqueantes do §6 **não
foram tocados**: são do dono ou do hospedeiro.

### 3i.7 · TAIL:security — resultado por item

O veredito da passagem em contexto fresco é **aprova com ressalvas**, e os achados estão em §3g.
A tabela abaixo é o resultado **por item** da lista do `tasks.md`. Montei-a lendo o código na
linha citada, na ponta `3e3e608`, e o teste que a prova (verde na CI 47558747853 e, quando
indicado, aqui). "Confirmado" quer dizer que li o código e o teste passa. Nenhum item ficou sem
confirmação.

| # | Item | Código lido | Teste / execução | Resultado |
|---|---|---|---|---|
| 1 | token público em produção | `apps/api/src/toc_api/dominio/federacao/ambiente.py:18-23`: o falso só para `desenvolvimento`/`teste` exatos | `-k token_fixo_em_producao` → `46 · fora do 401: 0` | confirmado |
| 2 | despacho do portador (`ghdg_`, `ghda_`, falso) | `apps/api/src/toc_api/http/aph.py:423-426` (`ghdg_` → 401 antes de qualquer chamada), `:427-435` (falso só pelo tipo montado), `:436-437` (resto → `principal_de`) | `borda_recusas_grant_como_portador_*`; a S-11 refeita mostra que morde (§3i.8) | confirmado |
| 3 | conferências da troca e do grant (`app_id`) | `apps/api/src/toc_api/dominio/federacao/principal.py:203-213` (`app_id` ausente = divergente), `:216-244` (`active`, `role` sempre recusado, `action_id` do caminho, `app_id`) | `-k grant_app_id` → `3 passed`; `-k credencial_de_acao` → `17 passed` | confirmado |
| 4 | eco do token | os 401 da troca devolvem texto fixo (`aph.py:467`) | `eco_zero_ghda` (7 corpos, 26 logs, 20 spans, `'ghda_' = 0`, §3b); a S-14 refeita → `assert 3 == 0` | confirmado |
| 5 | 403/404 como oráculo | `aph.py:534-543`: o 403 só existe quando há `ConfirmacaoDoHospedeiro`, e nos outros portadores a ação proibida cai no mesmo 404 da inexistente (ADR 0019) | `-k borda_recusas` → `8 passed` | confirmado |
| 6 | limite de taxa e amplificação contra a introspecção | `aph.py:446-452` (teto global e origem **antes** da troca); `aph.py:211` (o mesmo teto no `POST /toc/embarque`, Cauda S-2) | `rajada_de_invalidas` (12 → 5 chamadas); `orcamento_do_embarque_rajada_anonima_*`; S-12 e S-13 refeitas | confirmado; ressalva aceita pelo dono: o limite por origem vira global atrás do proxy (checklist §6) |
| 7 | a marca da via | `apps/api/src/toc_api/dominio/federacao/decisao.py:77-81` (via `hospedeiro` só com o selo), `:93-98` (`do_hospedeiro` exige o objeto); `apps/api/src/toc_api/aplicacao/federacao/acoes.py:574` | `gate_duplo_a_via_hospedeiro_nao_nasce_de_outra_coisa`; S-10 e S-20 (§3b) | confirmado |
| 8 | parâmetros não amarrados (risco residual) | a credencial do hospedeiro não carrega hash dos parâmetros. O traço grava `params_sha256`, e `_e_a_mesma_acao` (`acoes.py:513-522`) só deduplica com o mesmo hash | a mensagem `mensagens/008-para-ghdaru-hash-dos-parametros-na-troca.md`; checklist §6 | confirmado **como risco residual declarado**, não corrigível deste lado |
| 9 | traço por capability e escopo por usuário | `apps/api/src/toc_api/aplicacao/federacao/consultar_traco.py:48-54`: sem `toc:read` → 403; só `toc:read` → as linhas do próprio `usuario_id`; `toc:write` → o inquilino | `-k traco_por_capability` → `5 passed` | confirmado |
| 10 | restrita sem `TOC_AMBIENTE` e com valor inesperado | `apps/api/src/toc_api/dominio/federacao/superficie.py:204-208` | CI: `TOC_AMBIENTE=None`, `''`, `'Teste'`, `' teste '`, `'desenvolvimentoo'`, `'producao'` → `superfície restrita · identidade que nega tudo` | confirmado |
| 11 | predicado único e recusa da completa no arranque (D-27) | `superficie.py:206` e o falso usam o mesmo `e_ambiente_de_mentira`; `apps/api/src/toc_api/http/arranque.py:97-129` (recusa do falso pelo tipo, depois da completa) | P-7 `11 passed`; S-43 e S-44 (§3) | confirmado |
| 12 | `ghda_` fora da borda (D-29) | `apps/api/src/toc_api/http/dependencias.py:76-80` → `None` (401) sem perguntar a ninguém | P-9 `8 passed`; S-48 | confirmado |
| 13 | a troca fora do laço de eventos (D-30) | `aph.py:217` (embarque), `:458` (troca), `:533` (caso de uso, Cauda R-6) com `anyio.to_thread.run_sync` | P-10 `2 passed`; S-49 | confirmado |
| 14 | hash omitido nos dois caminhos (D-22) | `apps/api/src/toc_api/dominio/federacao/proposta.py:408` (omitido em `awaiting_approval` → `PROPOSAL_CONTEXT_STALE`) | P-12 `2 passed`; S-38 e S-50 | confirmado |
| 15 | proposta gravada de ação excluída | `apps/api/src/toc_api/infra/federacao/executor.py:213` e `:233-238` (fora do catálogo recortado → `failed`) | `catalogo_de_producao_proposta_gravada_de_acao_excluida_nao_executa`; S-33 | confirmado |
| 16 | importação do 011 inalcançável | `superficie.py:163-168` (`portabilidade` excluído); a lista de referência da restrita não tem a rota | `test_rotas_excluidas_casos_nomeados[POST-/toc/portabilidade/importacoes-404]`; P-11 | confirmado |
| 17 | CSP, XFO, CORS e reescrita em pré-visualização | `apps/web/vercel.json`: um `frame-ancestors`, nenhum XFO, nenhum `Access-Control-*`, e as 3 reescritas para a API com `has` do host de produção. Na pré-visualização, cujo host é outro, nada é reescrito para a API | DoD 10 e `-k reescrita` `12 passed` (V-1 a V-8 e CORS) | confirmado |
| 18 | segredo na imagem e no bundle | `apps/api/.dockerignore:3-4`; `apps/api/Dockerfile:21-22` (só `pyproject.toml`, `uv.lock` e `src`) | CI `imagem` 0/0/0; CI `interface` `formas de credencial: 0`; S-22 em bancada (§3i.8) | confirmado; ressalva aceita pelo dono: varredura estreita, imagem sem digest |
| 19 | dado real em fixture e captura | — | CI `check-vazamento.sh` `0`, `arquivos varridos: 827 · linhas varridas: 196910` | confirmado |

### 3i.8 · TAIL:mutation — cada S-xx e a sabotagem que o executou

**Quatro refeitas agora, porque a recusa estava colada só pelo nome do teste.** São as S-11 a
S-14, em §3b. Cada sabotagem é uma troca de texto exata em
`apps/api/src/toc_api/http/aph.py`, por um script de bancada fora do repositório, seguida do
pytest e da **restauração byte a byte**, conferida com `filecmp`:

```text
$ S-11: ghdg_ mandada à introspecção (o retorno antecipado do grant some)  (-k grant_como_portador)
  E       AssertionError: assert 'SESSAO_EXPIRADA' == 'UNAUTHENTICATED'
  exit=1 · restaurado byte a byte: True
$ S-12: X-Forwarded-For do cliente como chave do limite por origem  (-k x_forwarded_for_forjado)
  E       AssertionError: assert 63 == 60
  FAILED tests/federacao/test_borda_de_acao.py::test_orcamento_da_borda_x_forwarded_for_forjado_nao_muda_a_chave
  1 failed, 26 deselected in 17.78s
  exit=1 · restaurado byte a byte: True
$ S-13: teto global desligado na borda ghda_  (-k rajada_de_invalidas)
  E       AssertionError: o número de chamadas ao hospedeiro é o teto, não a rajada
  E       assert 12 == 5
  FAILED tests/federacao/test_borda_de_acao.py::test_orcamento_da_borda_rajada_de_invalidas_para_no_teto_global
  1 failed, 26 deselected in 18.86s
  exit=1 · restaurado byte a byte: True
$ S-14: token ecoado no corpo do 401 da troca  (-k eco_zero_ghda)
  E       assert 3 == 0
  FAILED tests/federacao/test_borda_de_acao.py::test_credencial_de_acao_eco_zero_ghda_em_logs_spans_e_corpos
  1 failed, 26 deselected in 18.31s
  exit=1 · restaurado byte a byte: True
$ restaurado: pytest -q tests/federacao/test_borda_de_acao.py
  27 passed in 16.52s  exit=0
$ git status --short apps/        → (vazio)
```

**S-22, a metade da varredura da imagem**, que §3b só tinha provado na parte estrutural. Usei
o corpo do passo da CI (`.github/workflows/ci.yml:193-209`, sem as três linhas de `docker`)
sobre uma árvore montada como o Dockerfile monta (`pyproject.toml`, `uv.lock`, `src`). A
árvore limpa passa. A sabotada recebe o `.env.example`:

```text
$ RUNNER_TEMP=<bancada>/limpo bash -e -o pipefail scan.sh
arquivos na imagem: 117 · .env* em /app: 0 · credenciais: 0 · cadeias com senha: 0
exit=0
$ RUNNER_TEMP=<bancada>/sabotado bash -e -o pipefail scan.sh
arquivos na imagem: 118 · .env* em /app: 1 · credenciais: 0 · cadeias com senha: 0
exit=1
```

A metade de conteúdo da mesma varredura já tinha mordido sozinha na CI 47503758601 (§3e (3)):
`cadeias com senha: 1`.

**O mapa.** As colunas dizem onde a sabotagem rodou: bancada, com a seção onde a recusa está
colada, ou permanente na CI.

| S | Tarefa | Bancada (recusa colada) | Permanente na CI 47558747853 |
|---|---|---|---|
| S-01 | T-05 | §1: `::error::saída por fora num workflow (RF-05)` · `passo de guarda exit=1` | a guarda roda em todo push; a sabotagem, não |
| S-02 | T-05 | §1: `✗ schema normativo ausente` · `exit=2` | — |
| S-03 | T-04 | §1: `::error::teste pulado por falta de banco` · `exit=1` | a guarda roda em todo push; a sabotagem, não |
| S-04 | T-07 | §2: `1 failed, 17 passed` / `4 failed, 14 passed` | — |
| S-05 | T-08 | §2: `3 failed, 1 passed` | — |
| S-06, S-07 | T-11 | §3b: `2 failed, 11 passed`; `1 failed, 12 passed` | — |
| S-08 | T-12 | §3b: `assert 1.5 == 0.7` | — |
| S-09 | T-13 | §3b: `construtores: [..., 'http/aph.py:32']` | — |
| S-10 | T-14 | §3b: `assert 'aguardando confirmação' in 'failed: 0 de 1 …'` | — |
| S-11 a S-14 | T-14 | §3i.8 (acima) | — |
| S-15, S-16 | T-15 | §3b: o 403 vermelho; `{'http\\aph.py': {'permite': 1}}` · `1 failed` (limite declarado: `Depends` sem chamada nomeada não é visto) | — |
| S-17 | T-16 | §3b: `3 failed, 16 passed` | — |
| S-18 | T-17 | §3b: `resíduo: o downgrade não remove traco_de_execucao.params_sha256` (ensaio pelo SQL offline) | **não**: a metade no PostgreSQL não foi sabotada |
| S-19 | T-18 | §3b: `✗ a reserva acontece DEPOIS do efeito (linha 253 contra 215)` | sim: `efeito-antes-da-reserva → check-trava-da-proposta.sh saiu 1 pelo motivo declarado` |
| S-20, S-21 | T-18, T-19 | §3b: `DID NOT RAISE ErroDeDominio`; `DID NOT RAISE OrcamentoEsgotado` | — |
| S-22 | T-20 | §3b (estrutural) `1 failed` · §3i.8 (varredura) `.env* em /app: 1` `exit=1` | — |
| S-23 | T-21 | §3b: `1 failed`; `2 failed` | **não**: o `jq` da CI não foi sabotado |
| S-24 | T-22 | §3b: V-2/V-8, V-1/V-8, V-4/V-8, V-4/V-5/V-8 | — |
| S-25 | T-23 | §3b: `exit=1` · `conferir-moldura: … difere do frame-ancestors` | sim: passo `sabotagem S-25` → `build com a moldura divergente saiu 1` |
| S-26 | T-23 | §3b: `ocorrências: 1` | — |
| S-27 | T-24 | §3b: `2 failed`; `ValueError: toc.ara declarado em dois módulos` | — |
| S-28 | T-25 | §3b: `sabotagem [PASSOU] capability extra` · `exit=1` | sim: `check-manifesto.sh` → `sabotagem [repelida] capability extra em capabilities_required` |
| S-29 | T-25 | §3b: `3 failed, 13 passed` | a irmã do portão (`.example na origem`) é repelida no `check-manifesto.sh` |
| S-30, S-32, S-44 | T-34 | §3: `ação sem módulo: ['toc.suggest_constraint']`; `3 failed`; `os dois lados divergem` | — |
| S-31, S-34 | T-35 | §3: `assert ['AbrirProjetoARA'] == []`; `2 failed` | — |
| S-33, S-45 | T-36 | §3: `assert 'executed' == 'failed'`; `test_executor_sem_catalogo_padrao` vermelho | — |
| S-35 a S-40 | T-37, T-39, T-40, T-41, T-38, T-42 | §3b: `2 failed`; `2 failed`; `4 failed`; `3 failed`; `2 failed`; `2 failed` | — |
| S-41 | T-43 | §3b: `MANIFESTO_SEM_MODULO: sem módulo na superfície: toc.ara` | — |
| S-42 | T-44 | §3c: `Tests 6 failed \| 17 passed (23)` | — |
| S-43 | T-46 | §3: `assert 0 != 0` · `2 failed` | — |
| S-46, S-47 | T-47 | §3b: o teste por `is`, o de ponta e a P-8 vermelhos; `assert ['nos_visiveis'] == []` | — |
| S-48, S-49 | T-48, T-49 | §3b: `4 failed, 4 passed`; `758 ms` · `1 failed` | — |
| S-50 | T-41 | §3b: `1 failed, 4 passed` | — |
| S-51 | T-50 | §3: `a mais: ['GET /aph/sonda']` | — |

**S-xx sem sabotagem executada: nenhuma.** Três foram executadas só em parte, e isso fica
declarado:

- a **S-18**, no SQL offline e não no PostgreSQL;
- a **S-23**, no pytest e não no `jq`;
- a **S-16**, com o limite que §3b mede.

As três permanentes da CI (S-19, S-25 e S-28) rodam em todo push. O README da suíte foi
atualizado para 89 em §3h.

### 3i.9 · `scripts/check-conformance.sh 013`, sem `--ticked-only`

```text
$ bash scripts/check-conformance.sh 013
── Conformance: did the method survive into the artifacts? ──
   (floor: cycle 42; older cycles carry declared debt — see the roadmap)
• 013-embarque-no-ghdaru
    ✓ Constitution Check complete (8/8)
    · acceptance-criteria checkboxes: not checked below cycle 45
    ✓ data-model: declared and present
    ✓ contracts: declared and present
    ✓ checklist: declared and present
    ✓ all 5 conditional artifacts declared with a reason
    ✓ TAIL:review evidence: veredito **aprova com ressalvas**;
    ✓ TAIL:security evidence: veredito **aprova com ressalvas**.
    ✓ TAIL:gate evidence: pendente: `gate-merge-013` do painel delegado; deploy e mi
──
cycles checked: 1
✗ mutation floor 55 is above the newest cycle 013 — TAIL:mutation was charged to nobody.
✗ declared-absence floor 61 is above the newest cycle 013 — 'pendente' would pass as evidence everywhere.
✗ the method did not survive into the artifacts of at least one cycle.
exit=1
```

Saiu antes das caixas desta rodada.

Os três `✗` vêm de uma só causa, e ela é **anterior ao 013**. Os pisos padrão do
`check-conformance.sh` são números de ciclo **do repositório do método**:

- `MUT_FLOOR` = 55 (`scripts/check-conformance.sh:91`);
- `ABSENCE_FLOOR` = 61 (`:77-78`).

O script foi instalado pela via oficial em `e8afd8d` (2026-09-03) e não mudou desde então:
`git log -- scripts/check-conformance.sh` → um commit só. Este repositório numera os ciclos a
partir de 001. O mais novo é o 013, abaixo dos dois pisos. O script recusa um piso acima do
ciclo mais novo (`:468-474`) e por isso sai 1 em **qualquer** ciclo daqui. A mesma saída
aparece em §0 (T-03), antes de qualquer código do 013. A lacuna já foi relatada ao método em
`mensagens/002-para-maestro-pisos-absolutos-de-ciclo.md`, no ciclo 001.

O efeito prático dos pisos no 013 tem dois lados:

- o `TAIL:mutation` **não** é conferido pelo script;
- um `pendente` passa como evidência: veja o `✓ TAIL:gate evidence: pendente` acima.

Por isso este fechamento não toma o `✓` do script como prova da Cauda. A prova é §3g, §3i.7 e
§3i.8.

### 3i.10 · `scripts/evidencia.sh`, da CI

CI 47558747853, job `portoes`, passo `evidencia.sh (resumo do job e log)`. É a tabela que o
agregador imprimiu, sem cortes. A coluna do denominador foi encurtada só onde passava de uma
linha, e o texto inteiro está no log da execução.

```text
Portões executados: **21** · verdes: **20** · vermelhos: **1**.
| `check-caminhos.sh` | `1` | ✗ vermelho | arquivos varridos: 161 caminhos conferidos: 2368 · isentos declarados: 314 · entregas futuras declaradas: 108 · moldes ignorados: 68 |
| `check-adrs-sucessao.sh` | `0` | ✓ verde | ADRs examinados: 22 · linhas de tabela no índice: 23 · linhas em docs/records/decisoes.jsonl: 37 verificações executadas: 88 |
| `check-rounds.sh` | `0` | ✓ verde | rounds examinados: 12 … conferências de campo: 84 |
| `check-specs.sh` | `0` | ✓ verde | ciclos examinados: 13 … = 681 |
| `check-links.sh` | `0` | ✓ verde | checked: 697 |
| `check-install.sh` | `0` | ✓ verde | ok: skills … ok: operating model |
| `check-vazamento.sh` | `0` | ✓ verde | arquivos varridos: 827 · linhas varridas: 196910 · registros JSON inspecionados: 4819 |
| `check-jornadas.sh` | `0` | ✓ verde | jornadas examinadas: 7 … capturas em disco: 81 |
| `check-arquitetura.sh` | `0` | ✓ verde | contratos declarados no pyproject.toml: 3 Analyzed 134 files, 813 dependencies. |
| `check-raiz-do-agregado.sh` | `0` | ✓ verde | arquivos Python varridos: 278 guardas `_exigir_raiz` encontradas: 8 de 8 |
| `check-acao-de-catalogo.sh` | `0` | ✓ verde | ações lidas do catálogo: 20 (mutadoras: 16) entradas no despacho do executor: 20 |
| `check-trava-otimista.sh` | `0` | ✓ verde | caminhos de escrita conferidos: 9 declarados · 9 encontrados |
| `check-trava-da-proposta.sh` | `0` | ✓ verde | caminhos de escrita classificados: 12 |
| `check-versao-do-agregado.sh` | `0` | ✓ verde | métodos classificados: 264 · raízes casadas com caminho de escrita condicionado: 7 de 7 |
| `check-evidencia-colada.sh` | `0` | ✓ verde | afirmações registradas: 33 · comandos executados com sucesso: 28/33 · não mensuráveis aqui (insumo externo ausente): 5 |
| `check-i18n.sh` | `0` | ✓ verde | arquivos .tsx varridos: 48 … pendências de tradução (só em pt): 0 |
| `check-documentacao.sh` | `0` | ✓ verde | ferramentas registradas pelo serviço: 7 … verbetes no acervo: 7 |
| `check-manifesto.sh` | `0` | ✓ verde | telas declaradas: 7 ações declaradas: 5 sabotagens aplicadas: 11; repelidas: 11 |
| `check-politica.sh` | `0` | ✓ verde | arquivos de produção varridos: 114 |
| `check-canal.sh` | `0` | ✓ verde | # tests 21 # pass 21 # fail 0 |
| `check-conformidade-aph.sh` | `0` | ✓ verde | persistência postgres · migração 0010 · Veredito: APTO nos itens verificáveis — 11/11 verificados |
> **1 portão(ões) vermelho(s).** O bloco acima é a evidência do vermelho,
> não um relatório de fechamento: ciclo não fecha com portão vermelho.
✗ 98 caminho(s) citado(s) que não existem:
    docs/adr/0001-constituicao-propria-e-heranca-das-regras.md:110  /home/user/gestaodeprioridades/docs/governance/constitution.md
    …
##[error]Process completed with exit code 1.
```

O vermelho é o `check-caminhos.sh`: 98 citações `/home/user/<repositório irmão>/…`, **0**
introduzidas pelo 013 (medido em §3h, item 4). Fica vermelho, registrado na decisão
`caminhos-home-user-pendente-013` de `docs/records/decisoes.jsonl`, à espera de um ciclo de
correção. Não foi afrouxado.

## 4 · Totais da suíte

| Momento | Comando | Resultado |
|---|---|---|
| antes (commit `5a017b8`) | `uv run pytest -q -rs` | `6 failed, 1433 passed, 176 skipped` |
| commit da T-35 (`6b792d6`) | `uv run pytest -q -rs` | `6 failed, 1500 passed, 176 skipped` |
| fim da Onda 2b (`413cc26`) | `uv run pytest -q -rs` | `7 failed, 1511 passed, 176 skipped, 13 warnings in 258.12s` |
| fim da Onda 2b (`413cc26`) | `cd apps/web && npx vitest run` | `Tests  307 passed (307)` — interface não tocada |
| fim da fatia C (`8c0c3ca`) | `uv run pytest -q` | `6 failed, 1656 passed, 187 skipped, 13 warnings in 377.73s` |
| fim da Onda 3 (`3d2eb0c`) | `uv run pytest -q -rs` | `6 failed, 1696 passed, 187 skipped, 13 warnings in 351.21s (0:05:51)` |
| fim da Onda 3 (`3d2eb0c`) | `cd apps/web && npx vitest run` | `Test Files  30 passed (30)` · `Tests  314 passed (314)` |
| fim da Onda 3b (`2c8bd06`) | `cd apps/web && npx vitest run` | `Test Files  31 passed (31)` · `Tests  326 passed (326)` |
| depois da T-30 (`e477c19`) | `uv run pytest -q -rs` | `1702 passed, 187 skipped, 11 warnings in 401.93s (0:06:41)` — **0 falhas** |
| depois do `httpx` (árvore de `325e447`) | `uv run pytest -q -p no:warnings` | `1703 passed, 187 skipped in 379.98s (0:06:19)`; `lint-imports` → `Contracts: 3 kept, 0 broken` |
| resíduo da RI-05 (§3e) | `cd apps/web && npx vitest run` | `Test Files  31 passed (31)` · `Tests  330 passed (330)` |
| depois da Cauda (`ab5a917`, §3g) | `uv run pytest -q -p no:warnings` | `1719 passed, 187 skipped in 489.16s (0:08:09)`; `lint-imports` → `Contracts: 3 kept, 0 broken.` |
| depois da Cauda (`ab5a917`, §3g) | `cd apps/web && npx vitest run` | `Test Files  31 passed (31)` · `Tests  330 passed (330)` — interface não tocada |

As 7 falhas do fim da Onda 2b são as 6 de Windows da T-02 (os mesmos nomes) e o teste de
ponta da T-36 (`test_catalogo_de_producao_ponta_aph_catalog_sem_acao_de_modulo_excluido`),
vermelho de propósito até a T-47. Os 176 pulos são os mesmos da T-02 (175 por banco, 1 pela
norma montada em `/home/user`); com `TOC_EXIGIR_POSTGRES=1` os 175 viram falha na CI.

No fim da Onda 3 as 6 falhas são, nominalmente, as 6 de Windows da T-02 (conferidas rodando os
três arquivos delas: `6 failed, 49 passed`), e o teste de ponta da T-36 está verde. Os 187 pulos
são 186 por banco (175 de antes e 11 dos testes de integração novos desta onda) e 1 pela norma
em `/home/user`: o número de testes que só a CI julga cresceu, e é por isso que o push é o
próximo passo.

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
4. **T-27** (US-09): o vermelho de US-09 não aparece antes da T-14 — hoje toda `ghda_` é 401,
   por não ser trocada. A prova de que US-09 morde é a T-14
   (`credencial_de_acao_recusada[action_id-divergente]`).
5. **T-47**: o snapshot entra por `POST /aph/sessions/{sessao_id}/messages` (a sanitização de
   `apps/api/src/toc_api/http/aph.py`), e não por `POST /toc/embarque`, que não recebe snapshot.
   Os dois casos de `TypeError` sem recorte já passavam antes (o argumento a mais também dava
   `TypeError`): caracterização, não prova; a prova é o teste por `is` e a S-46.
6. **T-49**: o caso da borda foi escrito depois do código da T-14, que já nasceu com
   `anyio.to_thread.run_sync`; quem prova que ele morde é a S-49. O teste aquece o cliente
   `httpx` antes de medir (o primeiro cliente no Windows custa ~0,8 s, medido).
7. **T-38**: a guarda `conferir_app_id` roda sobre o `Principal` já construído
   (`principal.app_id`), e não antes de `principal_de_introspeccao`, porque a porta
   `trocar_grant` devolve `Principal`; o efeito é o mesmo (401, nenhuma sessão).
8. **T-40**: o log da exceção levava `trace_id` vazio — nenhum caminho do serviço preenchia
   `trace_id`. **Fechado na Cauda** (§3g, R-5, commit `487c2d5`): a porta `Rastreador` ganhou
   `trace_id_corrente()`, e o log leva o do span do caso de uso; o teste exige valor não
   vazio.
9. **T-39**: a proposta executada confirmada de novo devolve o desfecho original (RF-16 da
   spec 006), não 409; o 409 da executada é conferido com `aprovado=false`.
10. **T-41**: o hash omitido só conta em `awaiting_approval`; a ação `read` confirma de
    `proposed` sem decisão e não pode ser cancelada por isso.
11. **T-22**: o "mesmo site" do gerador do `vercel.json` é a conferência estreita contra
    `ghdaru.com.br` (o hospedeiro deste ciclo é fixo); a PSL completa fica no gerador do
    manifesto. As regras V-1 a V-8 são conferidas em Python (`json`), não por `jq` (ausente
    aqui); o `jq` do `railway.json` está no job `imagem`.
12. **T-20**: a varredura de conteúdo da imagem exclui `/app/.venv` (docstring de biblioteca
    traz cadeia de conexão de exemplo com senha); `.env*` é procurado na imagem inteira. Risco
    para o dono, a conferir no aceite pós-deploy (G-4): o Dockerfile assume o contexto
    `apps/api` (o do job `imagem`), e o `railway.json` aponta `apps/api/Dockerfile`; no Railway,
    o diretório raiz do serviço precisa casar com isso.
13. **T-24** (G-10): o JSON exportado da interface é versionado
    (`apps/web/src/telas/registro-exportado.json`), e o Vitest falha quando ele deixa de ser a
    projeção do `registro.ts`; assim o pytest do job `servico` não depende do job `interface`.
    O `registro.ts` muda uma linha (o `projeto_id` da `toc.nuvem` passa a `aiVisivel`); as
    `ai_actions` da `toc.nuvem` na interface continuam vazias (a paridade do contrato §6 é de
    `id` e de campos `ai_visible`).
14. **T-25**: o OpenAPI passa a ser servido em `/aph/openapi.json` (o `openapi_url` do FastAPI
    em `apps/api/src/toc_api/http/app.py`), porque `/openapi.json` cairia no fallback da
    interface; a lista de referência das rotas da restrita troca `GET /openapi.json` por
    `GET /aph/openapi.json`. Os versionados do manifesto ficam em `deploy/manifesto/`. O
    `scripts/check-manifesto.sh` ganha o caminho do Python do Windows
    (`.venv/Scripts/python.exe`) como alternativa, e `test_portas_da_federacao.py` passa a
    esperar 11 sabotagens.
15. **T-42**: o evento `GeracaoAplicada` (`apps/api/src/toc_api/dominio/eventos.py`, fora da
    fatia H) não muda; os preservados vêm no objeto de valor novo `AplicacaoDaGeracao`, em
    `apps/api/src/toc_api/dominio/nuvem.py`, e no span. A frase do desfecho do executor
    (`apps/api/src/toc_api/infra/federacao/executor.py`, fatia G) dizia só as entidades
    **aplicadas**, sem os preservados — RF-73/D-24 entregue pela metade. **Fechado na Cauda**
    (§3g, R-4, commit `e219f90`): o desfecho acrescenta `AplicacaoDaGeracao.preservados`
    (`… 1 injeção(ões) aplicadas; 1 entidade preservados`), com teste sobre o texto.
16. **Configuração** (T-12, T-14): `apps/api/src/toc_api/infra/configuracao.py` (fatia B) ganhou
    os cinco valores de operação do `data-model.md` §1.6, porque a composição os repassa; nenhum
    abre acesso.
17. **T-44 (2)**: o hash que a interface "tem para a proposta" é o que **o mesmo cliente** mandou
    na criação (guardado por `proposal_id` dentro de `criarCliente`), e não um campo novo da
    tela; hoje nenhuma tela cria com hash, então o comportamento visível não muda. Recarregar a
    página perde a memória: a decisão de uma proposta criada com hash antes do recarregamento
    sai sem hash e é cancelada com `PROPOSAL_CONTEXT_STALE` (falha fechada, D-22).
18. **T-44 (1)**: a produção é decidida por `MODE` do `ambiente` (o `import.meta.env` que o
    `main.tsx` já repassa), com falha fechada: só `development` e `test` oferecem tudo. O
    `ADMISSAO` de `apps/web/src/App.test.tsx` passou a declarar `MODE: "test"`. O resíduo das
    ações sem rota na restrita (criar ARA/genérico, excluir) está em §3c, para o dono —
    e foi fechado a pedido, em §3e (4).
19. **T-30**: além das 6 falhas, dois portões com o mesmo separador (`check-vazamento.sh`,
    `check-caminhos.sh`) foram corrigidos por uma linha cada; a falha do relator do
    `node --test` não é de Windows (Node 24 local × Node 22 da CI) e foi corrigida no teste.

## Closing tail — the evidence
<!-- One entry per non-n/a TAIL token. What was OBSERVED, never the intention restated. -->
- TAIL:review — feita em contexto fresco, por quem não executou: veredito **aprova com
  ressalvas**. Achados R-4 (MÉDIA, RF-73/D-24 pela metade), R-5 (BAIXA, `trace_id` vazio),
  R-6 (BAIXA, caso de uso síncrono no laço de eventos) corrigidos com teste vermelho antes
  (`e219f90`, `487c2d5`, `ab5a917`); R-7 (T-45 (1) e T-52) medidos em §3g.1 e §3g.2; R-8
  (contradição no cabeçalho deste relatório) corrigido. Tabela completa em §3g.
- TAIL:security — feita em contexto fresco: veredito **aprova com ressalvas**; resultado por
  item (19 itens da lista do `tasks.md`, todos confirmados no código e no teste) em §3i.7. S-1 (MÉDIA,
  chave `hospedeiro:` plantada) e S-2 (MÉDIA, embarque sem limite) corrigidos em `6373255`;
  S-3 (BAIXA, `HOST_BASE_URL` em `http://`) em `60fe2b0`; cada um com o teste que o reproduz,
  vermelho colado em §3g. As dívidas de produção que a passagem listou e não foram corrigidas
  estão medidas em §3g.2 e abertas no `checklist.md` §6, à espera do aceite do dono.
- TAIL:mutation — S-01 a S-51, cada uma com sabotagem executada e a recusa colada; o mapa
  S-xx → bancada/CI em §3i.8, com S-11 a S-14 refeitas com a saída impressa e a varredura da
  S-22 sabotada em bancada; executadas só em parte, declaradas: S-18 (SQL offline, não no
  PostgreSQL), S-23 (pytest, não o `jq`), S-16 (limite medido). Permanentes na CI: S-19, S-25,
  S-28. Histórico: S-01, S-02, S-03, S-04 (as duas metades), S-05, S-30, S-31,
  S-32, S-33, S-34, S-43, S-44, S-45 e S-51 aplicadas e recusadas, cada uma revertida (§1–§3);
  na Onda 3 (§3b), S-06 a S-29, S-35 a S-41 e S-46 a S-50, cada uma aplicada por troca de
  texto, com a recusa colada e o arquivo restaurado byte a byte; na Onda 3b (§3c), a S-42.
  As da imagem e do `jq` (S-22 e S-23 na CI) dependiam do push — ver §3i.8.
- TAIL:gate — pendente: `gate-merge-013` do painel delegado; deploy e migração com o dono.
  Dossiê para o painel: [`dossie-gate-merge.md`](dossie-gate-merge.md).

## Requirement coverage
- RF-01..RF-06: §1 (T-04, T-05, T-06), com o push pendente.
- RF-07..RF-10: §2 (T-07, T-08, T-09).
- RF-62..RF-66, RF-74: §3 (T-34, T-35, T-36, T-46, T-50); RF-65 fechado pela T-47 e pela T-14 (§3b).
- RF-11..RF-19, RF-57, RF-58: §3b, fatia E e T-26 (a imagem e o `jq` pendentes de push).
- RF-20..RF-27, RF-67: §3b, fatia F.
- RF-28..RF-40, RF-51..RF-56, RNF-02..RNF-04: §3b, fatias C e D (o PostgreSQL pendente de push).
- RF-68..RF-73: §3b (T-37, T-39, T-40, T-41, T-38, T-42); RF-70 e RF-73 completados na Cauda (§3g).
- RF-75: §3g.1 (T-45 (1)); RF-76: §3f (T-45 (2)).
- Cobertura RF-01..RF-76 linha a linha, no fechamento: §3i.5.

## Pending gate
- dev -> main promotion awaits human approval.
