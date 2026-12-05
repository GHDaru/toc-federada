# Tasks 013 — Embarque no GHDARU App

> Siglas: TOC — Teoria das Restrições · APH — Aplicação ↔ Harness · ADR — Architecture
> Decision Record (Registro de Decisão Arquitetural) · CI — integração contínua · CSP —
> Content Security Policy · CORS — Cross-Origin Resource Sharing · XFO — o cabeçalho
> `X-Frame-Options` · PSL — Public Suffix List · eTLD+1 — *effective Top-Level Domain plus
> one* · FSM — máquina de estados finitos · OTel — OpenTelemetry · DoD — Definition of Done
> (Definição de Pronto) · TDD — desenvolvimento guiado por teste · JSON — JavaScript Object
> Notation · SHA — Secure Hash Algorithm · p95 — percentil 95 da latência · RF/RI/RNF/RN —
> requisitos da spec 013 · R1–R5 — regras herdadas (`CLAUDE.md`) · ARA — Árvore da Realidade
> Atual · NC — Nuvem de Conflito · S&T — Estratégia e Táticas

> **Como ler.** Ondas em ordem; dentro de uma onda, as tarefas de fatias diferentes (A a I,
> ver o corte por fronteira do [`plan.md`](plan.md)) rodam em paralelo. Em toda tarefa de
> código, **Vermelho** é o teste que tem de falhar **antes** do código de produção (P4), com
> a saída da falha colada no `qa-report.md`; **Verde** é o que o faz passar; **Sabotagem** é o
> portão quebrado de propósito no `TAIL:mutation` (S-01 a S-51). Nenhuma caixa se marca antes
> da evidência existir (R1), e todo verde diz quanto examinou (R2).
>
> Personas e inquilinos de todo teste e duplo são fictícios (ADR 0006): "Facilitadora TOC",
> "Gestora", "Instituição Horizonte".
>
> **Emenda do caminho (b)** (ADR 0022): as tarefas T-34 a T-45 e as sabotagens S-30 a S-42
> nasceram da decisão do dono de embarcar o subconjunto sólido. Elas entram nas ondas abaixo
> pela dependência, e não pela ordem do número.
>
> **Condições do `gate-plan-013`** (3x0, aprova com condições; tabela condição → decisão →
> tarefa → teste → sabotagem no [`plan.md`](plan.md)): as tarefas T-46 a T-52 e as sabotagens
> S-43 a S-51 nasceram delas, e as T-02, T-06, T-07, T-14, T-15, T-27, T-30, T-31, T-34, T-35,
> T-36 e T-41 foram emendadas. Também entram pela dependência.
>
> **Sai primeiro**, se o apetite estourar, nesta ordem (a da spec): (0) a navegação da T-44,
> menos a parte (2); (1) a jornada da T-31; (2) o resumo do job da T-06; (3) a correção de
> Windows da T-30. Depois do item (3), e só nesta ordem, viram dívida declarada: a D-20
> (T-39), a D-24 (T-42) e, por último, a D-21 (T-40). **Nunca saem** as D-19 (T-37), D-22
> (T-41 e a parte (2) da T-44) e D-23 (T-38), nem as tarefas das condições do gate.

## Onda 0 — verificação primeiro

- [x] T-01 — Fixar a DoD executável: as 39 linhas da spec e as linhas da verificação do plano
  (as das condições do `gate-plan-013` inclusive), cada uma com o comando real no
  repositório e o valor esperado, e a lista S-01 a S-51 com o comando que aplica cada
  sabotagem e a recusa esperada. · Ref: spec § Critérios de aceite · Aceite: nenhuma linha
  sem comando; o mapeamento linha → tarefa está no `qa-report.md`.
- [x] T-02 — Medir o ponto de partida, com a saída colada (R1): `pytest -q -rs` no Windows
  (o número de pulados por banco, L-01); a recontagem das telas nos três registros (F-16);
  `grep -cE` dos códigos de `wire.py` (42 e 49); se o serviço serve `/aph/openapi.json`;
  e, no clone somente leitura do `ghdaru`, se o hospedeiro monta a `url` do manifesto sem
  reescrever a consulta (G-5), com o commit lido. Para a emenda: o número de rotas da
  aplicação completa por roteador (a varredura de `app.routes`), e a conta 20 ações / 16 telas
  do registro de hoje contra a tabela do ADR 0022. Para a condição A6 do `gate-plan-013`:
  quais dos arquivos de teste que chamam `criar_app(` não declaram `TOC_AMBIENTE` (com a
  restrita por padrão, eles passam a montar a superfície restrita), por
  `grep -rln "criar_app(" apps/api/tests` contra `grep -rL "TOC_AMBIENTE"` sobre a mesma
  lista, com os nomes colados; a correção deles vai no mesmo commit da T-35. · Ref: L-01,
  L-07, F-16, RF-62, D-16 · Aceite: cada número com o comando que o produziu.
- [ ] T-03 — Registrar os ADRs 0018, 0019, 0020, 0021 e 0022 em `docs/records/decisoes.jsonl`,
  um `scripts/record-decision.sh` por ADR (nunca o editor), e conferir que o ADR 0017 está
  registrado e citado (RF-42, RF-43). Rodar `scripts/check-adr.sh`,
  `scripts/check-adrs-sucessao.sh`, `scripts/check-specs.sh`, `scripts/check-caminhos.sh` e
  `scripts/check-conformance.sh --ticked-only 013`. · Ref: RF-42, RF-43, RF-60, R5 · Aceite:
  os cinco com código 0 e o denominador colado, **antes** do `gate-plan-013`.
  *Aberta (2026-12-05, §3i.3): o `check-caminhos.sh` e o `check-conformance.sh --ticked-only 013` saem 1, e o aceite era antes do `gate-plan-013`.*

## Onda 1 — fatia A · CI

- [x] T-04 — Pulo por banco vira falha. **Vermelho**: teste com `pytester` que roda a fixture
  `url_postgres` com `DATABASE_URL` inalcançável e `TOC_EXIGIR_POSTGRES=1` e espera **falha**
  (hoje pula). **Verde**: a fixture de `apps/api/tests/integracao/conftest.py` chama
  `pytest.fail` com a mesma mensagem quando a variável está ligada. **Sabotagem S-03**: um
  teste novo de integração com pulo próprio "sem DATABASE_URL" no job `servico` → job
  vermelho. · Ref: RF-02, RF-05 · Aceite: o teste; nenhum `skipif` novo (DoD 24).
- [x] T-05 — Workflow da CI (contrato de descritores §4): jobs `servico`, `interface`,
  `imagem` (completado na T-20) e `portoes`; `permissions: contents: read`; ações fixadas por
  SHA; PostgreSQL 16 de serviço; `protocolos` somente leitura em `04eca6d4` num subdiretório
  irmão; `scripts/check-canal.sh`, `scripts/check-arquitetura.sh`, `scripts/check-manifesto.sh`,
  `scripts/tests/run-sabotagem.sh`, `npx vitest run`. **Vermelho**: o primeiro push da
  branch com o workflow roda contra o código de hoje e o job `servico` mostra os pulados por
  banco virando falha (até a T-04 entrar); a saída vai ao `qa-report.md`. **Sabotagens**:
  **S-01** `continue-on-error: true` num passo → o passo de guarda (`grep -rnE
  "continue-on-error|\|\| true" .github`) sai 1; **S-02** checkout do `protocolos` removido →
  `scripts/check-manifesto.sh` sai 2 e o job fica vermelho. · Ref: RF-01, RF-03, RF-04,
  RF-05, RNF-01 · Aceite: DoD 1, 2, 3 e 4; o tempo total medido < 10 min.
  *Fechado (2026-12-05, `qa-report.md` §3i.2): CI 47558747853, duração `7m 11s`; DoD 1–4 colados; desvio do vermelho do primeiro push declarado.*
- [x] T-06 — Publicar o bloco de `scripts/evidencia.sh` no resumo do job **e** no log, com o
  código de saída preservado (`set -o pipefail`). · Ref: RF-06 · Aceite: o link da execução
  e o bloco colado no `qa-report.md`. **Terceiro item do "Sai primeiro"** (o item (2) da
  spec): se sair, fica a saída integral no log.
  *Fechado (2026-12-05, §3i.2 e §3i.10): o bloco no log da CI 47558747853 e o código 1 preservado pelo `pipefail`; o resumo renderizado não sai pela API (limite declarado).*

## Onda 2 — fatia B · identidade que falha fechada, e fatia P · portas

- [x] T-07 — Ambiente explícito. **Vermelho**: `test_ambiente_ausente_*` — `Configuracao()`
  sem argumentos e `Configuracao.do_ambiente({})` não montam `ProvedorDeIdentidadeFalso`
  (hoje montam, `configuracao.py:39` e `:58`); `test_token_fixo_em_producao_*` — com
  `TOC_AMBIENTE=producao`, o token `tok-desenvolvimento-facilitadora` recebe 401 em **toda**
  rota autenticada registrada (`/toc/*` e `/aph/*`, varridas de `app.routes`), e o teste
  imprime quantas conferiu; `test_ambiente_exato_*` — `TOC_AMBIENTE` igual a `Teste` ou a
  ` teste ` monta `ProvedorQueNegaTudo` (hoje monta o falso, pela normalização de
  `apps/api/src/toc_api/infra/identidade/falso.py:127`). **Verde**: D-02 e a primeira metade
  da D-27 — o predicado `e_ambiente_de_mentira` em
  apps/api/src/toc_api/dominio/federacao/ambiente.py (novo), com comparação exata, e
  `criar_provedor_de_identidade` chamando-o no lugar da normalização. **Sabotagem S-04**: devolver o padrão
  `"desenvolvimento"` ao campo **ou** à leitura → os testes ficam vermelhos (as duas metades,
  uma de cada vez). · Ref: RF-07, RF-09, RF-10, RI-02, D-27 · Aceite: DoD 5 e 7; o aviso de modo
  de desenvolvimento da casca continua (o teste da interface que o cobre, verde).
- [x] T-08 — A fábrica de produção recusa o falso pelo tipo. **Vermelho**:
  `test_arranque_recusa_falso` — subprocesso com os seis parâmetros de admissão (valores
  fictícios) e `TOC_AMBIENTE=desenvolvimento` sai com código ≠ 0 e
  `ARRANQUE_IDENTIDADE_FALSA` na última linha; o teste afirma o **tipo** montado, não a
  variável. **Verde**: D-03. **Sabotagem S-05**: trocar a conferência de tipo por uma
  conferência do valor de `TOC_AMBIENTE` → o teste que monta o falso por outro caminho
  (registro `TOC_IDENTIDADES_FALSAS` com `TOC_AMBIENTE=teste`) fica vermelho. · Ref: RF-08 ·
  Aceite: DoD 6.
- [x] T-09 — Exemplo de ambiente do serviço (apps/api/.env.example) com as variáveis do
  contrato de descritores §1, sem valor secreto, e `TOC_AMBIENTE=desenvolvimento` como a
  declaração que quem desenvolve faz. `apps/api/README.md` ou o README da raiz aponta para
  ele, e diz que qualquer outro valor monta a superfície restrita do ADR 0022. · Ref: RF-10,
  RF-63 · Aceite: `scripts/check-vazamento.sh` verde; `.env.example` fora da imagem (T-20).
  *Fechado (2026-12-05, §3i.2): `check-vazamento.sh` `0` na CI; `.env* em /app: 0` no job `imagem`; 13 de 13 variáveis do contrato §1 no `.env.example`.*
- [x] T-10 — Portas, numa tarefa só, antes das fatias C e D: `trocar_credencial_de_acao` em
  `PortaDeIntrospeccao`, `por_chave_de_idempotencia` em `RepositorioDePropostas`, a porta
  nova `EstimadorDeLatencia`, e os duplos de teste que conformam pela forma. **Vermelho**: o
  teste de portas (`test_portas_da_federacao.py`) passa a exigir os métodos novos dos duplos
  e dos adaptadores reais. **Verde**: as assinaturas do `data-model.md` §2. · Ref: RF-28,
  RF-56 · Aceite: `scripts/check-arquitetura.sh` verde.

## Onda 2b — fatia G · superfície de produção (depois de B, antes de C e F)

- [x] T-34 — A superfície como dado puro. **Vermelho**: `test_superficie_de_producao_*` —
  (a) toda ação de `CATALOGO_TOC` pertence a exatamente um módulo; (b) toda tela do registro
  pertence a exatamente um módulo; (c) `superficie_para(None)`, `superficie_para("")`,
  `superficie_para("producao")` e `superficie_para("desenvolvimentoo")` são a **restrita**, e só
  `desenvolvimento` e `teste` dão a completa; (d) a restrita tem 5 ações e 7 telas (com
  `toc.nuvem`, que a T-24 acrescenta ao registro), e o teste imprime as contagens. Hoje o
  módulo não existe, e o teste falha na importação. **Verde**: D-16, o arquivo
  apps/api/src/toc_api/dominio/federacao/superficie.py com os onze módulos da tabela do ADR
  0022, e `superficie_para` decidindo pelo predicado da T-07 (D-27). Junto, a segunda metade
  da condição S1/A3: `test_predicado_de_ambiente_unico_*`, parametrizado com `Teste`,
  ` teste `, `desenvolvimentoo`, `teste`, `desenvolvimento`, `producao`, vazio e ausente,
  exige que `superficie_para(v)` seja a completa **se e somente se**
  `criar_provedor_de_identidade` monta o falso para o mesmo `v`, e imprime a tabela dos oito
  valores. **Sabotagens**: **S-30** tirar `toc.suggest_constraint` do módulo `focalizacao` → a
  invariante (a) fica vermelha nomeando a ação; **S-32** fazer `superficie_para(None)`
  devolver a completa → o caso (c) fica vermelho; **S-44** devolver o `.strip().lower()` a
  `apps/api/src/toc_api/infra/identidade/falso.py` (ou a `superficie.py`) → os casos `Teste` e
  ` teste ` divergem entre os dois e o teste do predicado fica vermelho. · Ref: RF-62, RF-63,
  D-27 · Aceite: DoD 28 (a parte das invariantes de ação, tela e ambiente) e a linha
  "Predicado único e arranque" da verificação do plano.
- [x] T-35 — A composição monta por superfície, e os dois roteadores são recortados.
  **Vermelho**: `test_rotas_excluidas_*` — monta a aplicação completa (`TOC_AMBIENTE=teste`) e
  a restrita (`TOC_AMBIENTE=producao`), toma de `app.routes` da completa o que a restrita não
  tem e, com um portador válido do duplo, chama cada rota excluída: espera `404`, ou `405` quando
  o caminho é compartilhado com uma leitura montada, e **zero** casos de uso invocados (contador
  no executor de casos de uso); imprime "rotas excluídas conferidas: N · 404: X · 405: Y". Casos
  nomeados, cada um com asserção própria: `POST /toc/nc/derivacoes` → 404;
  `POST /toc/portabilidade/importacoes` → 404 (a importação da S&T, RF-74); `GET /toc/ara/...`
  → 404; `POST /toc/projetos` → 405. Também: toda rota da aplicação completa pertence a
  exatamente um módulo da tabela HTTP; a fábrica de produção monta a restrita
  (`test_fabrica_de_producao_monta_superficie_restrita`, com admissão fictícia e
  `TOC_AMBIENTE=producao`). Hoje todas as rotas respondem, e o teste falha. **Verde**: D-16
  (a tabela "módulo → roteadores" em `apps/api/src/toc_api/http/app.py`) e D-17 (o roteador
  da derivação separado em `apps/api/src/toc_api/http/roteadores/nuvem.py`; o roteador da
  escrita genérica separado em `apps/api/src/toc_api/http/roteadores/projetos.py`).
  **Sabotagens**: **S-31** incluir o roteador da ARA fora da tabela, incondicionalmente → a
  rota da ARA responde na restrita e o teste fica vermelho; **S-34** devolver
  `POST /toc/nc/derivacoes` ao roteador da nuvem → o caso nomeado fica vermelho. **No mesmo
  commit** (condição A6 do `gate-plan-013`): os arquivos de teste que a T-02 listou como
  chamando `criar_app(` sem `TOC_AMBIENTE` passam a declarar `TOC_AMBIENTE=teste` (ou
  `producao`, quando o teste é da restrita), e a suíte inteira roda verde no commit, com a
  linha de resumo colada. · Ref: RF-63, RF-64, RF-66, RF-74, D-16 · Aceite: DoD 28 (a parte
  das rotas sem módulo) e DoD 29.
- [x] T-36 — Catálogo e despacho recortados. **Vermelho**: `test_catalogo_de_producao_*` —
  `catalogo_da_superficie(CATALOGO_TOC, restrita)` tem exatamente as 5 ações; o executor
  composto com ele devolve `failed`, **sem** chamar caso de uso, para `toc.suggest_udes`
  vindo de uma proposta gravada antes (o duplo do repositório de propostas a devolve); hoje
  ele executa. `test_executor_sem_catalogo_padrao` (condição S2) — o parâmetro `catalogo` do
  `ExecutorDoCatalogo` não tem padrão (`inspect.signature(...).parameters["catalogo"].default
  is inspect.Parameter.empty`); hoje o padrão é `CATALOGO_TOC`
  (`apps/api/src/toc_api/infra/federacao/executor.py:91`). O teste de ponta — `GET /aph/catalog` na restrita sem nenhuma ação de módulo
  excluído, e `POST /aph/actions/toc.suggest_udes` com `ghda_` trocada → 404
  `ACTION_NOT_FOUND` — fica vermelho até a T-47 compor, e esta tarefa só fecha quando ele
  estiver verde. **Verde**: D-18 e a parte do executor da D-28 (as funções
  `catalogo_da_superficie` e `registro_da_superficie` em `superficie.py`; o despacho restrito
  e o parâmetro sem padrão em `apps/api/src/toc_api/infra/federacao/executor.py`; a composição
  passa a recebê-los na T-47). **Sabotagens**: **S-33** o executor despachar pela tabela
  inteira, ignorando o catálogo recebido → o caso da proposta gravada fica vermelho; **S-45**
  devolver `catalogo: Catalogo = CATALOGO_TOC` ao executor → `test_executor_sem_catalogo_padrao`
  e a linha "Sem catálogo inteiro na composição" da verificação do plano ficam vermelhos. ·
  Ref: RF-65, D-28 · Aceite: DoD 30.
- [x] T-46 — A fábrica de produção recusa a superfície completa (condição S1 do
  `gate-plan-013`; fatia B, depois da T-34). **Vermelho**:
  `test_arranque_recusa_superficie_completa` — subprocesso com os seis parâmetros de admissão
  (valores fictícios), `TOC_AMBIENTE=teste` e `TOC_IDENTIDADES_FALSAS='{inválido'` (o registro
  inválido faz a fábrica de identidade montar `ProvedorQueNegaTudo`, logo a conferência de
  tipo da T-08 passa) sai com código ≠ 0 e `ARRANQUE_SUPERFICIE_COMPLETA` na última linha;
  hoje sobe. O mesmo com `TOC_AMBIENTE=desenvolvimento` e o registro inválido. A ordem é
  declarada e testada: a conferência de tipo vem primeiro (a T-08 continua vendo
  `ARRANQUE_IDENTIDADE_FALSA`), a de superfície depois. **Verde**: D-27 em
  `apps/api/src/toc_api/http/arranque.py`. **Sabotagem S-43**: remover a conferência de
  superfície de `aplicacao()` → o subprocesso sai 0 e o teste fica vermelho. · Ref: RF-08,
  RF-63, D-27 · Aceite: a linha "Predicado único e arranque" da verificação do plano; DoD 6
  continua verde.
- [x] T-50 — Lista de referência das rotas da restrita (condição A4; fatia G, depois da
  T-35). **Vermelho**: `test_rotas_da_restrita_iguais_a_referencia` — monta a restrita
  (`TOC_AMBIENTE=producao`), varre `app.routes` em linhas `MÉTODO caminho` ordenadas e compara
  com apps/api/tests/federacao/rotas_da_superficie_restrita.txt (novo); hoje o arquivo não
  existe e o teste falha nomeando-o. A falha diz cada rota a mais e a menos. **Verde**: D-31,
  o arquivo gerado uma vez pela varredura, revisado linha a linha contra a tabela de módulos
  do ADR 0022 e versionado. **Sabotagem S-51**: uma rota `GET /aph/sonda` nova no roteador de
  `apps/api/src/toc_api/http/aph.py` → o teste fica vermelho nomeando `GET /aph/sonda`. · Ref:
  RF-62, RF-64, D-31 · Aceite: a linha "Rotas da restrita" da verificação do plano, com o
  número de rotas impresso.

## Onda 3 — fatias C, D, E, F e H em paralelo

### Fatia C · troca e borda

- [x] T-11 — Conferências puras da troca. **Vermelho**: tabela de casos de
  `conferir_resposta_da_troca` (contrato da troca §3): ativa válida → passa; `role` **sem**
  `app_id` → `TROCA_COM_ROLE` (hoje passaria, `principal.py:171`); `role` com `app_id` →
  idem; `action_id` divergente; `action_id` ausente; `app_id` divergente; `app_id` ausente;
  sem `user.id`, `tenant_id` ou `capabilities`. **Verde**: a guarda em
  `apps/api/src/toc_api/dominio/federacao/principal.py`, chamando depois a mesma
  `principal_de_introspeccao`. **Sabotagens**: **S-06** remover a comparação de `action_id`;
  **S-07** recusar `role` só quando há `app_id` → os casos correspondentes ficam vermelhos. ·
  Ref: RF-30, RF-31, RF-32, RF-51 · Aceite: parte da DoD 16.
- [x] T-12 — Adaptador da troca. **Vermelho**: com transporte `httpx` falso, a troca manda
  `Authorization: Bearer <credencial da app>` e `{"token": …}` no corpo; usa o tempo-limite
  passado (1,5 s por padrão, não os 5 s de `introspeccao.py:32`); 401 → `CredencialRecusada`
  sem retry; 5xx, rede e tempo esgotado → `FundacaoIndisponivel`; corpo que não é objeto →
  `FundacaoIndisponivel`; a composição repassa o valor configurado (hoje não repassa,
  `composicao.py:102-105`). **Verde**: D-07. **Sabotagem S-08**: não repassar o tempo-limite
  → o teste de tempo-limite fica vermelho. · Ref: RF-28, RF-33, RNF-02 · Aceite: DoD 18.
- [ ] T-13 — Caso de uso `TrocarCredencialDeAcao` e o objeto de valor
  `ConfirmacaoDoHospedeiro`. **Vermelho**: a troca bem-sucedida devolve principal e
  confirmação com o mesmo `user.id`, `tenant_id` e `action_id`; o principal não entra em
  `sessoes_de_aplicacao`; aptidão por árvore sintática que conta os lugares do serviço que
  constroem `ConfirmacaoDoHospedeiro` e exige **um**, imprimindo o número de arquivos
  examinados. **Verde**: D-07, `data-model.md` §1.2. **Sabotagem S-09**: construir
  `ConfirmacaoDoHospedeiro` dentro de `apps/api/src/toc_api/http/aph.py` → a aptidão fica
  vermelha. · Ref: RF-32, RF-52, RN-02 · Aceite: a aptidão no agregador.
  *Pendente (Onda 3, 2026-12-05): o teste e a aptidão estão verdes no pytest (`qa-report.md` §3b); a entrada da aptidão no agregador `scripts/evidencia.sh` (fatia A) não foi feita.*
  *Aberta (2026-12-05, §3i.3): a aptidão continua fora do array `PORTOES` de `scripts/evidencia.sh`.*
- [x] T-47 — A composição recebe o catálogo e o registro recortados, sem padrão (condições S2,
  A1 e A2 do `gate-plan-013`; depois da T-36 e da T-35). **Vermelho**:
  `test_composicao_usa_o_mesmo_catalogo_recortado` — compõe a federação com a restrita e
  afirma, por `is`, que o catálogo do executor, o de `ComporCatalogo`, o de `ProporAcao` e o de
  `DecidirProposta` são **o mesmo objeto** que `catalogo_da_superficie(restrita)` devolveu à
  composição (hoje são `CATALOGO_TOC`, em
  `apps/api/src/toc_api/infra/federacao/composicao.py:142`, `:152` e `:163`); `compor_federacao`
  sem `catalogo` ou sem `registro_de_telas` levanta `TypeError` (hoje tem padrão implícito);
  `test_snapshot_de_tela_excluida_sanitizado` — na restrita, `POST /toc/embarque` com snapshot
  da tela `toc.ara` e um campo que o registro completo declara `ai_visible` chega ao contexto
  **sem** o campo (a tela é desconhecida no registro recortado e cai na allowlist de
  `apps/api/src/toc_api/dominio/federacao/snapshot.py:200`), enquanto na completa o campo
  passa; hoje passa nas duas, porque o registro injetado é o inteiro
  (`apps/api/src/toc_api/infra/federacao/composicao.py:153`, usado em
  `apps/api/src/toc_api/http/aph.py:218`). **Verde**: D-28 em
  `apps/api/src/toc_api/infra/federacao/composicao.py` e a chamada de
  `apps/api/src/toc_api/http/app.py:98` passando os dois recortes (a única linha de `app.py`
  que a fatia C toca). **Sabotagens**: **S-46** `ComporCatalogo` voltar a receber
  `CATALOGO_TOC` → o teste por `is` e a linha "Sem catálogo inteiro na composição" da
  verificação do plano ficam vermelhos; **S-47** a composição injetar `REGISTRO_DE_TELAS`
  inteiro → o campo da `toc.ara` volta a passar na restrita e o teste fica vermelho. · Ref:
  RF-65, RF-67, D-28 · Aceite: a linha "Sem catálogo inteiro na composição" da verificação do
  plano, com a saída vazia do `grep` colada; o teste de ponta da DoD 30.
- [x] T-27 — Ponta a ponta no PostgreSQL real, com o duplo do hospedeiro (condição M6 do
  `gate-plan-013`: o vermelho é escrito **aqui**, antes da T-14). Leitura pelo chat →
  200 escopado ao `tenant_id` da troca e traço com o `user.id` dela (US-08); mutadora pela
  opção A → executada uma vez, decisor e via gravados (US-11); a mesma mutadora pela sessão do
  embarque → `awaiting_approval` (RF-39); credencial de outra ação → 401 (US-09); `ghdg_` → 401
  (US-10); na superfície restrita, a ação da ARA → 404 e a rota da derivação → 404 (US-15).
  **Vermelho**: o teste é escrito e rodado antes do primeiro commit de código da T-14, e a
  falha (hoje a `ghda_` não é trocada: os casos de US-08, US-09 e US-11 falham) vai colada ao
  `qa-report.md` com o hash do commit em que rodou. **Verde**: quando T-14, T-18, T-35 e T-47
  estiverem compostas, na Onda 4. · Ref: RF-28, RF-36, RF-38, RF-39, RF-64, RF-65 · Aceite: o
  vermelho colado com commit anterior ao da T-14; o verde no job `servico`.
  *Pendente (Onda 3, 2026-12-05): o vermelho está colado com o commit `5a3b120`, anterior ao da T-14; em memória ficou verde; o verde no PostgreSQL é do job `servico` (sem push).*
  *Fechado (2026-12-05, §3i.1): os 6 cenários no PostgreSQL passaram na CI 47558747853.*
- [x] T-14 — A borda: despacho, limite, recusas, eco e traço (contrato da borda §2 a §7).
  **Vermelho**, um teste por linha da tabela do §3 do contrato da borda, com o duplo do
  hospedeiro que conta chamadas: `credencial_de_acao` (ativa → 200; inativa, `action_id`
  divergente e ausente, `app_id` divergente, `role` com e sem `app_id` → 401; nenhum caso de
  uso invocado nos 401); `credencial_de_acao_hospedeiro` (nossa credencial recusada → 502 e
  sinal de rotação no log; 5xx e tempo esgotado → 503; nada executado); `borda_recusas`
  (`ghdg_` → 401 com **zero** chamadas ao duplo); `orcamento_da_borda` (rajada de `ghda_`
  inválidas → 429 pelo teto global, com a contagem de chamadas ao duplo impressa;
  `X-Forwarded-For` forjado não muda a chave); eco (os logs capturados, os spans e os corpos
  de todos os casos têm **zero** `ghda_`); traço com usuário, inquilino e `action_id` da
  troca; span com os dois filhos separados; o `result` cortado em 2 000 caracteres. A chave
  `ghda_teste` do provedor falso em `desenvolvimento` segue o caminho falso. **Verde**: D-06,
  D-11, D-15 em `apps/api/src/toc_api/http/aph.py`, `apps/api/src/toc_api/infra/federacao/limitador.py`
  e `apps/api/src/toc_api/infra/federacao/composicao.py` (o catálogo e o registro recortados
  chegam pela T-47, D-28). **Sabotagens**:
  **S-10** dar a marca pelo prefixo do texto (`token.startswith("ghda_")` → confirmação) → o
  teste da chave `ghda_teste` (que tem de parar em `awaiting_approval`) fica vermelho; **S-11**
  mandar `ghdg_` à introspecção → contagem ≠ 0, vermelho; **S-12** usar o `X-Forwarded-For` do
  cliente como chave → vermelho; **S-13** desligar o teto global → vermelho; **S-14** ecoar
  o token no `result` de erro → contagem ≠ 0, vermelho. · Ref: RF-19, RF-28, RF-29, RF-33,
  RF-34, RF-36, RF-37, RF-65, RNF-03, RNF-04, RNF-06, RI-03 · Aceite: DoD 16, 17, 18, 19
  (parte), 20 e o teste de ponta da DoD 30.
- [x] T-48 — `ghda_` fora da borda é 401 sem introspecção (condição S3 do `gate-plan-013`).
  **Vermelho**: `test_ghda_fora_da_borda_*` — com um portador `ghda_` que o duplo do
  hospedeiro trocaria como ativo, `GET /aph/traco`, `GET /aph/catalog`,
  `POST /toc/propostas` e uma rota `/toc/*` de leitura (`GET /toc/projetos`) respondem **401**
  com **zero** chamadas ao duplo (o contador impresso); em `TOC_AMBIENTE=teste`, a chave
  `ghda_teste` do provedor falso nas mesmas quatro rotas → 401. O caso do provedor falso é o
  vermelho esperado (hoje o `resolver_principal` de
  `apps/api/src/toc_api/http/dependencias.py:44` consulta o provedor e a reconheceria); os
  casos com o duplo do hospedeiro rodam contra o código de hoje primeiro, com o resultado
  colado (R1): o que já passar fica como caracterização, e quem prova que o portão morde é a
  S-48. **Verde**: D-29 em `apps/api/src/toc_api/http/dependencias.py`. **Sabotagem S-48**:
  tirar a recusa da `ghda_` do `resolver_principal` → `ghda_teste` volta a passar e o teste
  fica vermelho. · Ref: RF-29, RF-37, D-29 · Aceite: a linha "`ghda_` fora da borda" da
  verificação do plano.
- [x] T-49 — A troca não bloqueia o laço de eventos (condição S4). **Vermelho**:
  `test_troca_fora_do_laco_de_eventos` — com um transporte `httpx` falso que dorme 1 s dentro
  da chamada síncrona, dispara `POST /aph/actions/<ação de leitura>` com `ghda_` e, em
  paralelo, `GET /saude`, num servidor real (uvicorn em thread, porque o cliente de teste do
  Starlette serializa); exige o `/saude` em < 200 ms e imprime o tempo medido; o mesmo com
  `POST /toc/embarque` e a introspecção do grant. O caso do embarque é o vermelho de hoje (o
  cliente síncrono roda dentro do `async def` de `apps/api/src/toc_api/http/aph.py:147`, e o
  número medido vai colado); o caso da borda (`:341`) é escrito antes da troca da T-12/T-14
  entrar, para ela já nascer fora do laço. **Verde**: D-30 — a chamada ao adaptador por `anyio.to_thread.run_sync`, ou a rota
  como `def` síncrona; a escolha e a medida vão ao `qa-report.md`. **Sabotagem S-49**: voltar a
  chamar a troca direto dentro do `async def` → o `/saude` passa de 200 ms e o teste fica
  vermelho. · Ref: RNF-02, D-30 · Aceite: a linha "Troca fora do laço" da verificação do
  plano.
- [x] T-15 — 403 × 404 (a parte da borda; depende da T-51 da fatia D). **Vermelho**: `borda_recusas` — `ghda_` trocada sem a capability de
  uma ação que existe no catálogo base → **403** (hoje 404); ação inexistente → 404;
  ação de módulo excluído → 404 (é inexistente no catálogo base de produção, D-08);
  `action_id` divergente → 401 mesmo sem capability; `GET /aph/catalog` sem a ação
  (ausência); a sessão do embarque sem capability continua 404.
  **Verde**: D-08, só a tradução de `AcaoNaoPermitida` em 403 no caminho `ghda_` de
  `apps/api/src/toc_api/http/aph.py`; a classe e o `_autorizar` são da T-51 (condição A5 do
  `gate-plan-013`), e esta tarefa não edita `acoes.py` nem `catalogo.py`.
  **Sabotagens**: **S-15** `_autorizar` volta a levantar `AcaoDesconhecida` → o 403 fica
  vermelho; **S-16** um `Depends` de autorização na rota →
  `test_a_camada_http_nao_decide_acesso_em_lugar_nenhum` fica vermelho. · Ref: RF-35, RF-65 ·
  Aceite: DoD 19.
- [x] T-37 — O traço lido por caso de uso com capability (B1 do 006). **Vermelho**:
  `test_traco_por_capability_*` — com dois usuários fictícios do mesmo inquilino, cada um com
  linhas de traço: principal sem `toc:read` → **403** (hoje 200 com as linhas do inquilino,
  `apps/api/src/toc_api/http/aph.py:396-404`); com só `toc:read` → só as próprias linhas
  (hoje vê as do outro); com `toc:write` → as do inquilino; anônimo → 401; outro inquilino →
  nenhuma linha. A aptidão `test_a_camada_http_nao_decide_acesso_em_lugar_nenhum` continua
  verde. **Verde**: D-19, o caso de uso `ConsultarTraco` em
  `apps/api/src/toc_api/aplicacao/federacao/` e a rota chamando-o. **Sabotagem S-35**: a rota
  volta a ler `fed.tracos.listar` direto → o caso "só `toc:read` vê só as próprias" fica
  vermelho. · Ref: RF-68 · Aceite: DoD 32.
- [x] T-38 — O grant confere o `app_id` (ressalva do 003). **Vermelho**:
  `test_grant_app_id_*` — `POST /toc/embarque` com a introspecção falsa devolvendo grant ativo
  com `app_id` `outra` → 401 e nenhuma sessão aberta (hoje 201); `app_id` ausente → 401;
  `app_id` `toc` → 201. **Verde**: D-23 — a conferência de `app_id` da T-11 vira guarda
  compartilhada, chamada por `EstabelecerIdentidade` em
  `apps/api/src/toc_api/aplicacao/federacao/identidade.py` com o `APP_ID` da admissão.
  **Sabotagem S-39**: remover a chamada da guarda no `EstabelecerIdentidade` → o caso
  `outra` fica vermelho. · Ref: RF-72, RF-51 · Aceite: DoD 36.

### Fatia D · governança da proposta (a opção A)

- [x] T-51 — `AcaoNaoPermitida` no domínio e no `_autorizar` (condição A5 do `gate-plan-013`:
  a parte da T-15 que tocava arquivos da D). **Vermelho**: `test_autorizar_distingue_*` — no
  caso de uso, ação existente no catálogo recebido sem a capability do principal levanta
  `AcaoNaoPermitida`, que é subclasse de `AcaoDesconhecida` (os caminhos que só conhecem a mãe
  continuam com 404); ação ausente do catálogo levanta `AcaoDesconhecida`, e não a filha.
  Hoje a classe não existe e o teste falha na importação. **Verde**: D-08 — a classe ao lado de
  `AcaoDesconhecida` em `apps/api/src/toc_api/dominio/federacao/catalogo.py` (a única escrita
  em `catalogo.py` no ciclo), o `_autorizar` e o comentário de
  `apps/api/src/toc_api/aplicacao/federacao/acoes.py:11-13` ao alcance real (ADR 0019). A
  sabotagem S-15 da T-15 cobre esta peça. · Ref: RF-35, D-08 · Aceite: o teste verde antes de
  a T-15 abrir.

- [x] T-16 — Domínio da decisão humana. **Vermelho**: `DecisaoHumana.do_hospedeiro` recusa o
  que não é `ConfirmacaoDoHospedeiro`; `awaiting_approval → confirmed` e `→ denied` **sem**
  decisão → `INVALID_TRANSITION`; a tabela de transições e o complemento continuam com as
  mesmas doze entradas; o JSON canônico dá o mesmo SHA-256 para as mesmas chaves em ordem
  diferente e exclui as chaves `__…__`; o traço carrega decisor, via e `params_sha256`.
  **Verde**: `data-model.md` §1.3 a §1.5 (objeto de valor novo da decisão;
  `apps/api/src/toc_api/dominio/federacao/proposta.py`; `apps/api/src/toc_api/dominio/federacao/traco.py`).
  **Sabotagem S-17**: aceitar a confirmação a partir de `awaiting_approval` sem decisão → o
  teste fica vermelho. · Ref: RF-38, RF-53, RF-55, RN-03 · Aceite: parte da DoD 21.
- [x] T-17 — Migração 0010 e persistência. **Vermelho**: o teste de deriva de esquema contra
  a tabela declarada com as colunas novas (falha antes da migração); o teste de paridade do
  repositório (duplo em memória × SQL) grava e reidrata a decisão e os campos do traço; o
  ensaio `alembic upgrade head` → `downgrade 0009` → `upgrade head` num esquema limpo.
  **Verde**: a migração do `data-model.md` §3, `apps/api/src/toc_api/infra/persistencia/tabelas.py`,
  `apps/api/src/toc_api/infra/federacao/repositorio_sql.py` e
  `apps/api/src/toc_api/infra/federacao/memoria.py`. **Sabotagem S-18**: um `downgrade` que
  esquece uma coluna → o ensaio deixa resíduo e a deriva fica vermelha. · Ref: RF-53, RF-55;
  bloco de reversibilidade · Aceite: a saída do ensaio colada (raia infra).
  *Pendente (Onda 3, 2026-12-05): a migração, o ORM, o repositório e o SQL offline estão verdes; o ensaio upgrade → downgrade → upgrade e a deriva rodam só no PostgreSQL do job `servico` (sem push).*
  *Fechado (2026-12-05, §3i.1): o ensaio e a deriva passaram no PostgreSQL 16 da CI 47558747853 (1905 + 1 = 1906 coletados); a linha impressa do ensaio ficou capturada.*
- [x] T-18 — A opção A no caso de uso. **Vermelho**: `gate_duplo` — com
  `ConfirmacaoDoHospedeiro`, ação `risk: confirm` executa **na mesma chamada**, com decisor =
  `user.id` da troca e via = `hospedeiro` gravados no agregado; `executing` está no banco
  antes do efeito (teste de integração no PostgreSQL real, que observa a linha de dentro do
  executor falso); o traço tem o hash dos parâmetros; o `result` diz o desfecho real, e em
  lote nunca `executed` com alvo falho; **sem** confirmação (sessão do embarque, chave
  `ghda_teste` do provedor falso) a proposta para em `awaiting_approval`; `DecidirProposta`
  grava via = `interface`. **Verde**: D-09 em `apps/api/src/toc_api/aplicacao/federacao/acoes.py`.
  **Sabotagens**: **S-19** mover a reserva para depois do efeito → `scripts/check-trava-da-proposta.sh`
  e o teste de integração ficam vermelhos; **S-20** aceitar a via `hospedeiro` a partir de um
  booleano em vez do objeto → o teste de tipo fica vermelho. · Ref: RF-38, RF-39, RF-40,
  RF-52, RF-53, RF-54, RF-55 · Aceite: DoD 21.
  *Pendente (Onda 3, 2026-12-05): o caso de uso e as sabotagens estão verdes; o teste de integração que lê `executing` do banco de dentro do efeito é do job `servico` (sem push).*
  *Fechado (2026-12-05, §3i.1): `test_gate_duplo_executing_no_banco_antes_do_efeito` passou no PostgreSQL da CI 47558747853.*
- [x] T-19 — Orçamento, janela de repetição e o código novo. **Vermelho**: `mutacao_tardia` —
  restante menor que o p95 → desistência antes de mutar, proposta `cancelled`, traço, 503
  `ORCAMENTO_ESGOTADO`, nada gravado no domínio; execução lenta que termina depois do prazo,
  seguida da repetição com os mesmos parâmetros na janela → **uma** execução só, e a
  repetição devolve o desfecho original; repetição que atravessa a fronteira da janela →
  ainda deduplicada; mesmos parâmetros depois de duas janelas → executa de novo; o
  estimador usa o p95 inicial com menos de 20 amostras. **Verde**: D-10; o código
  `ORCAMENTO_ESGOTADO` em `apps/api/src/toc_api/dominio/federacao/wire.py`; no **mesmo
  commit**, as entradas `codigos-proprios-do-a7` e `registro-a7-inteiro` de
  `scripts/evidencia-colada.json` reapontadas do ADR 0014 para o ADR 0018 (CT-6).
  **Sabotagem S-21**: remover a conferência do orçamento → o teste da desistência fica
  vermelho. · Ref: RF-56, RNF-02 · Aceite: DoD 20 (prazos) e 23;
  `scripts/check-evidencia-colada.sh` verde.
  *Pendente (Onda 3, 2026-12-05): os testes e as duas entradas reapontadas conferem; o `scripts/check-evidencia-colada.sh` continua com 13 problemas anteriores a este ciclo (`bc` no Windows, `/home/user`, site de produto da T-32).*
  *Fechado (2026-12-05, §3i.2): `check-evidencia-colada.sh` `0` na CI 47558747853 (28/33 conferidas, 5 não mensuráveis declaradas).*
- [x] T-39 — Confirmar de novo uma proposta terminal não duplica o traço. **Vermelho**:
  `test_reconfirmar_terminal_*` — uma proposta que venceu (TTL) e já tem a linha de traço do
  vencimento; confirmar de novo → `409 INVALID_TRANSITION` e a contagem de linhas de traço
  dela continua **1** (hoje vira 2, `apps/api/src/toc_api/aplicacao/federacao/acoes.py:450-464`);
  o mesmo para uma proposta negada e para uma executada; a primeira confirmação de uma
  proposta que vence **nesta** chamada continua gravando a linha. **Verde**: D-20. **Sabotagem
  S-36**: voltar a gravar o traço sempre que `proposta.terminal` → a contagem vira 2 e o teste
  fica vermelho. · Ref: RF-69 · Aceite: DoD 33.
- [x] T-40 — A proposta não fica presa em `executing`. **Vermelho**:
  `test_execucao_com_excecao_fora_do_dominio_*` — o executor falso levanta `RuntimeError`
  depois da reserva (e, em outro caso, um erro de banco simulado): a proposta termina
  `failed` no repositório (hoje fica `executing`), com uma linha de traço, o desfecho sem a
  mensagem da exceção nem pilha (RI-03), e o log com o `trace_id`; uma segunda decisão sobre
  ela devolve o desfecho `failed`, sem reexecutar. Teste de integração no PostgreSQL real
  para o estado gravado. **Verde**: D-21 em `apps/api/src/toc_api/aplicacao/federacao/acoes.py`.
  **Sabotagem S-37**: remover a captura em `_executar` → a proposta fica em `executing` e o
  teste fica vermelho. · Ref: RF-70 · Aceite: DoD 34.
  *Pendente (Onda 3, 2026-12-05): verde em memória; o estado gravado no PostgreSQL é do job `servico` (sem push).*
  *Fechado (2026-12-05, §3i.1): `test_execucao_com_excecao_fora_do_dominio_grava_failed_no_postgres` passou na CI 47558747853.*
- [x] T-41 — `context_hash` omitido falha fechado. Primeiro, a medida (R1): de onde vem o
  `contexto_hash` que a interface manda na criação (`apps/web/src/api/cliente.ts:386`), e se
  alguma proposta criada pela interface hoje nasce com hash; a saída vai ao `qa-report.md` e
  decide o tamanho da T-44. **Vermelho**: `test_contexto_omitido_*` — proposta com hash e
  decisão sem hash → o mesmo desfecho e o mesmo código do hash divergente (hoje confirma,
  `apps/api/src/toc_api/dominio/federacao/proposta.py:364-368`); proposta sem hash e decisão
  sem hash → confirma, como hoje (a borda federada, condição 10 do ADR 0018); hash igual →
  confirma. Pelas duas rotas (condição S6 do `gate-plan-013`):
  `test_contexto_omitido_nas_duas_rotas_*` — proposta criada com hash e decidida sem hash por
  `POST /toc/propostas/{id}/decisao` (`apps/api/src/toc_api/http/roteadores/propostas.py:115`)
  e pelo `decidir` do APH (`POST /aph/sessions/{sessao_id}/proposals/{proposal_id}`,
  `apps/api/src/toc_api/http/aph.py:291`) → a proposta termina `cancelled` no repositório, nas
  duas, e nenhum efeito é executado. **Verde**: D-22 no agregado, e nenhuma das duas rotas
  completa o hash ausente. **Sabotagens**: **S-38** devolver a condição
  `contexto_hash is not None and` → o caso omitido confirma e o teste fica vermelho; **S-50** a
  rota do APH completar o hash ausente com o da proposta antes de chamar o caso de uso → o
  caso do APH confirma e o teste fica vermelho. · Ref: RF-71, D-22 · Aceite: DoD 35 (a parte
  do serviço) e a linha "Hash omitido nos dois caminhos" da verificação do plano.

### Fatia E · descritores de deploy

- [x] T-20 — Serviço: Dockerfile e `.dockerignore` (contrato de descritores §2.1), e o job
  `imagem` da CI. **Vermelho**: o job, escrito antes do Dockerfile, falha no `docker build`.
  **Verde**: a imagem; `docker run` sem variáveis → `78` e `ADMISSAO_` na última linha;
  com admissão fictícia e `TOC_AMBIENTE=desenvolvimento` → `ARRANQUE_IDENTIDADE_FALSA`;
  varredura do sistema de arquivos → zero `.env*`, zero `ghd_` com corpo, zero cadeia de
  conexão com senha. **Sabotagem S-22**: copiar `.env.example` para a imagem → a varredura
  fica vermelha. · Ref: RF-11, RF-13, RF-14 · Aceite: DoD 8 e 9 (parte).
  *Pendente (Onda 3, 2026-12-05): a parte estrutural (pytest) e a S-22 estrutural estão verdes; build, runs e varredura da imagem são do job `imagem` (sem `docker` nesta máquina, sem push).*
  *Fechado (2026-12-05, §3i.1): job `imagem` da CI 47558747853 — 78 e `ADMISSAO_`, `ARRANQUE_IDENTIDADE_FALSA`, varredura 0/0/0.*
- [x] T-21 — `railway.json` (contrato de descritores §2.2). **Vermelho**: teste `jq`/pytest
  sobre o arquivo ausente. **Verde**: o arquivo. **Sabotagem S-23**: `numReplicas: 2` **ou**
  `startCommand` com `criar_app` → vermelho (as duas, uma de cada vez). · Ref: RF-12 ·
  Aceite: DoD 9.
  *Pendente (Onda 3, 2026-12-05): o `railway.json` e as duas S-23 estão verdes no pytest; o `jq` da DoD 9 roda no job `imagem` (sem push).*
  *Fechado (2026-12-05, §3i.2): o `jq` do job `imagem` → `true`.*
- [x] T-22 — Parâmetros de produção e `vercel.json` gerado (contrato §3.1 e §3.2), e o teste
  de CORS do serviço. **Vermelho**: `pytest -q -k reescrita` com as regras V-1 a V-8 sobre o
  arquivo ausente; teste do gerador (parâmetro ausente, não `https`, com caminho, mesmo
  site → recusa nomeando o motivo); pedido ao serviço de teste com
  `Origin: https://evil.example` volta **sem** `Access-Control-Allow-Origin`. **Verde**:
  deploy/producao.json com `estado: sugerido`, o gerador e o `vercel.json` versionado já
  gerado. **Sabotagem S-24**: editar o `vercel.json` à mão (um XFO; uma segunda origem em
  `frame-ancestors`; a reescrita de `/aph/` depois do fallback; o `has` removido) → V-1,
  V-2, V-4, V-5 ou V-8 vermelho, uma de cada vez. · Ref: RF-15, RF-17, RF-18, RF-19, RF-57,
  RF-58 · Aceite: DoD 10 e 11.
- [x] T-23 — Moldura no build e segredo fora do bundle. **Vermelho**: o `npm run build` com
  `VITE_GHD_HOST_ORIGIN` divergente **passa** hoje. **Verde**: apps/web/scripts/conferir-moldura.mjs
  como `prebuild`; varredura do `dist` com `grep -rEc "ghda?_[A-Za-z0-9_-]{20,}"` → 0 e
  `grep -rn "VITE_.*CREDENTIAL" apps/web` vazio. **Sabotagens**: **S-25**
  `VITE_GHD_HOST_ORIGIN=https://outro.exemplo` → build sai 1; **S-26** uma string com forma de
  credencial (fictícia) num módulo da interface → a varredura acha 1. · Ref: RF-16, RNF-05 ·
  Aceite: DoD 10 (portão de divergência) e 25.

### Fatia F · manifesto e telas (depois de G)

- [x] T-24 — Telas: o serviço como fonte única. **Vermelho**: `paridade_de_telas` — o serviço
  não tem `toc.nuvem` (hoje 16 contra 17); a lista de exclusão derivada da superfície não
  existe. **Verde**: `toc.nuvem` com campos `ai_visible` em
  `apps/api/src/toc_api/dominio/federacao/telas.py`; a lista de exclusão projetada da
  superfície da T-34 (as 10 telas dos módulos excluídos, com o motivo do módulo); o teste
  exportador do Vitest; a saída das quatro contagens (serviço 17, interface 17, manifesto 7,
  excluídas 10). **Sabotagem S-27**: tirar `toc.nuvem` do serviço **ou** atribuir uma tela a
  dois módulos → vermelho. · Ref: RF-25, RF-26, RF-27 · Aceite: DoD 15 (ou o desvio declarado
  da G-10).
- [x] T-25 — Manifesto de admissão gerado. **Vermelho**: `manifesto_de_admissao` — sem
  parâmetro falha nomeando-o; `https://toc.ghdaru.com.br` → recusa citando `ghdaru.com.br`;
  `https://ghdaru-toc.vercel.app` → aceito; `grep -c "Rascunho"` e `grep -c ".example"` no
  gerado → 0; `capabilities_required` exatamente os dois; todo id com `toc.`; o modo
  `--admissao` recusa `estado: sugerido`. **Verde**: D-12 (`tldextract` no grupo de
  desenvolvimento, lista embarcada, domínios privados); `scripts/check-manifesto.sh` passa a
  validar o gerado e ganha as quatro sabotagens do contrato do manifesto §7. Depois, no clone
  somente leitura do `ghdaru`, `validate_manifest` e a checagem de namespace sobre o gerado,
  com o commit lido colado (L-08). **Sabotagens**: **S-28** remover de
  `scripts/check-manifesto.sh` a conferência de igualdade de `capabilities_required` → a
  sabotagem "capability extra" passa e o portão sai 1; **S-29** dar ao gerador um padrão de
  origem com `.example` → `manifesto_de_admissao` fica vermelho. · Ref: RF-20, RF-21, RF-22,
  RF-23, RF-24, RNF-08 · Aceite: DoD 12, 13 e 14.
- [x] T-43 — O manifesto sai da superfície. **Vermelho**: `manifesto_de_admissao` ganha os
  casos da emenda — o gerado tem exatamente as 7 telas e as 5 ações dos módulos embarcados,
  com as quatro `toc.snt_*` presentes; nenhuma tela nem ação de módulo excluído; a lista de
  exclusão impressa pela ferramenta é igual, byte a byte, à versionada ao lado do manifesto de
  teste; uma tela sem módulo → `MANIFESTO_SEM_MODULO` nomeando o `id`. **Verde**: D-12 com a
  superfície como entrada (contrato do manifesto §1, §4 e §5); a ferramenta também escreve
  apps/web/src/telas/superficie-de-producao.json para a T-44. **Sabotagem S-41**: tirar
  `toc.ara` de todo módulo → `MANIFESTO_SEM_MODULO` e o teste fica vermelho. · Ref: RF-67,
  RF-27 · Aceite: DoD 31.
- [x] T-26 — A URL de embarque sai de `/toc/`. **Vermelho**: o teste de reescrita (V-6) e um
  teste da interface que afirma que nenhuma URL de embarque de exemplo está sob `/toc/`.
  **Verde**: `/embarcado?embarcado=1` em `apps/web/.env.example`, nos testes da interface e da
  admissão que citam `/toc/embarcado`, e no gerador do manifesto. Se a T-02 tiver medido que
  o hospedeiro reescreve a consulta, a tarefa para e vira mensagem (G-5). · Ref: RF-58, L-07 ·
  Aceite: DoD 11 (a parte das rotas da interface).

### Fatia H · Nuvem de Conflito

- [x] T-42 — A geração preserva o texto humano (ressalva do 007). **Vermelho**:
  `test_geracao_preserva_texto_humano_*` — uma nuvem com a entidade A e o racional escritos
  por pessoa e as outras quatro entidades vazias; aplicar uma geração com as cinco entidades
  e um racional → A e o racional ficam **byte a byte** como estavam (hoje são sobrescritos,
  `apps/api/src/toc_api/dominio/nuvem.py:951-958`), as quatro vazias são preenchidas com a
  origem de geração, as premissas e injeções acumulam como hoje, e o resultado diz "1
  entidade e o racional preservados"; nuvem toda vazia → tudo preenchido, como hoje.
  **Verde**: D-24 em `apps/api/src/toc_api/dominio/nuvem.py` e o atributo do span em
  `apps/api/src/toc_api/aplicacao/nuvem.py`. **Sabotagem S-40**: `aplicar_geracao` voltar a
  chamar `editar_entidade` sem conferir o texto atual → o caso de A fica vermelho. · Ref:
  RF-73 · Aceite: DoD 37.

## Onda 3b — fatia I · interface da superfície (depois de F e D)

- [x] T-44 — A interface acompanha a superfície. **Vermelho**, no Vitest: (1) no build de
  produção, com apps/web/src/telas/superficie-de-producao.json da T-43, a navegação não
  oferece ARA, ARF, APR, AT, cadeia, focalização, lixeira nem o botão de derivar a nuvem da
  ARA (hoje oferece); em desenvolvimento, oferece tudo; (2) a decisão por `/toc/propostas`
  envia o `context_hash` que a interface tem para a proposta, quando ela tem um (hoje envia só
  `aprovado`, `apps/web/src/api/cliente.ts:389-392`); o fluxo feliz (criar com hash e decidir)
  e o de erro (hash divergente → a mensagem do 409) cobertos. **Verde**: D-22 (a parte da
  interface) e RI-05, em `apps/web/src/api/cliente.ts` e no componente de navegação.
  **Sabotagem S-42**: ignorar o arquivo da superfície no build de produção → a navegação para
  a ARA aparece e o teste fica vermelho. · Ref: RI-05, RF-71 · Aceite: DoD 35 (a parte da
  interface) e DoD 39. **Primeiro a sair** se o apetite estourar (G-11), menos a parte (2),
  que nunca sai enquanto a T-41 entrar.

## Onda 4 — integração

A T-27 (ponta a ponta) mora na fatia C da Onda 3, antes da T-14, desde o `gate-plan-013`
(condição M6): o vermelho é escrito lá, e o verde dela fecha aqui, no job `servico`, depois
de T-14, T-18, T-35 e T-47 compostas.

## Onda 5 — registros e documentos (um contexto só)

- [x] T-28 — Linguagem ubíqua e matriz: a tabela "Termos da fronteira" em
  `docs/produto/visao.md` §5, com os termos da spec (inclusive superfície de produção, módulo
  embarcado e módulo excluído) e os cinco propostos pelo plano; a matriz
  `docs/integracao/aderencia-aph.md` re-verificada nas linhas da spec § "Itens APH", com a
  saída de `scripts/contar-aderencia-aph.py` colada e a quarta forma marcada como desvio
  declarado do hospedeiro. · Ref: spec § Linguagem ubíqua e § Itens APH · Aceite: DoD 26 (a
  parte da matriz).
- [x] T-29 — Mensagens (P1, `mensagens/README.md`): uma ao `ghdaru` sugerindo amarrar o hash
  dos parâmetros na troca (e, na mesma mensagem, uma chave de idempotência no corpo como
  alternativa), com o risco residual por `arquivo:linha`; uma ao `protocolos` com a leitura do
  §B.7.3 do ADR 0019, citando `anexo-b-federacao.md:155` em `04eca6d`. Os números seguem a
  sequência de `mensagens/` no momento do commit. · Ref: RF-55, RF-59 · Aceite: DoD 27 (a
  parte das mensagens); nenhuma escrita fora daqui.
- [ ] T-30 — Falhas só de Windows: a lista no `qa-report.md` com a saída e a causa (o
  separador `\`, os scripts bash chamados direto, o código 78); a correção local de
  `apps/api/tests/aplicacao/test_governanca_de_capacidades.py:319` com `as_posix()` se couber
  no apetite; CI Linux verde no mesmo commit. · Ref: RF-49, RF-50 · Aceite: DoD 24.
  **Quarto item do "Sai primeiro"** (o item (3) da spec: a correção sai; a lista fica).
  *Aberta (2026-12-05, §3i.3): CI 47558747853 vermelha só pelo `check-caminhos.sh` no `portoes`; os testes estão verdes.*
- [ ] T-31 — Jornada viva J-01 regenerada sobre um build servido com os cabeçalhos do
  `vercel.json` e a URL de embarque nova, pelo script versionado
  (`docs/jornadas/scripts/capturar-telas.mjs`), com a heurística datada. · Ref: RI-04, P6 ·
  Aceite: capturas regeneradas e `scripts/check-jornadas.sh` verde. **Segundo item do "Sai
  primeiro"** (o item (1) da spec; o primeiro é a navegação da T-44): se sair, fica o teste de
  cabeçalho por `jq` e o motivo vai ao `qa-report.md`.
  *Aberta (2026-12-05, §3i.3): o script sobe `vite` de desenvolvimento, não o build com os cabeçalhos; soquete Unix do PostgreSQL e `playwright` ausentes nesta máquina. Fica o teste de cabeçalho (DoD 10 e 11).*
- [x] T-32 — `CHANGELOG.md`; o site de produto regenerado pelo gerador versionado (ADR 0008),
  para `tools/product-site/README.md` colar a contagem real de specs e ADRs (G-8); as
  contagens de `scripts/tests/sabotagem/README.md` com as sabotagens novas (G-9); conferir que
  o "Sai primeiro" do round 013 em `docs/produto/rounds.md` continua igual ao da spec (o RI-05
  à frente e a ordem de corte das correções entraram no `gate-plan-013`, condição M5). ·
  Aceite: `scripts/check-evidencia-colada.sh` verde.
- [x] T-45 — Os achados transversais e a mensagem do subconjunto. (1) Para o 403 sem traço nem
  log e o isolamento só por inquilino (004) e os eventos de domínio não persistidos (005): uma
  linha cada no `qa-report.md`, com o caminho da NC e da S&T por `arquivo:linha` e o veredito
  "atravessa" ou "não atravessa", medido por leitura e por teste quando couber; o que
  atravessar vai ao `gate-merge-013` como correção ou risco aceito com nome. (2) Uma
  `mensagens/NNN-para-ghdaru-<assunto>.md` dizendo que a TOC embarca pelo subconjunto, com a
  tabela de módulos do ADR 0022, a divergência com a decisão 6 do ADR 0042 de lá e o catálogo
  de produção com 5 ações (2 de leitura) contra as 20 (4 de leitura) que a política por papel
  considerou. A mensagem pede resposta expressa do hospedeiro, e o `checklist.md` §5 ganha o
  item bloqueante do dono "o hospedeiro respondeu à mensagem do RF-76 antes da admissão"
  (condição M3 do `gate-plan-013`), apontando para o arquivo da mensagem. · Ref: RF-75, RF-76 ·
  Aceite: DoD 38; nenhuma escrita fora daqui.
- [x] T-52 — As dívidas do caminho de produção, medidas para o dono aceitar por nome
  (condição S5 do `gate-plan-013`, D-32). Para cada uma, o `arquivo:linha` do código que a
  carrega, lido no commit do fechamento e colado no `qa-report.md` com o comando que o achou:
  (1) as sessões de aplicação e de conversa em memória sem TTL nem teto; (2) `POST /toc/embarque`
  sem limite de taxa; (3) a decisão da proposta não amarrada a quem a propôs; (4) o `_marcas`
  do limitador, que nunca poda as chaves vazias
  (`apps/api/src/toc_api/infra/federacao/limitador.py:28` e `:41`). O `checklist.md` §6 traz as
  quatro como itens que bloqueiam o deploy até o aceite do dono, por nome, com a data; o
  painel não as aceita. Se alguma estiver corrigida no fechamento, a linha diz qual tarefa a
  corrigiu e sai da lista. · Ref: D-32 · Aceite: as quatro linhas com `arquivo:linha` no
  `qa-report.md`; o item do `checklist.md` §6 aberto, à espera do dono.
- [x] T-33 — Evidência final: `scripts/evidencia.sh` e as 39 linhas da DoD com a saída e o
  código de saída colados no `qa-report.md`; a cobertura RF-01..RF-76 (menos os que saíram)
  linha a linha; o `checklist.md` com o que é nosso marcado e o que é do dono pendente;
  `scripts/check-conformance.sh 013` sem `--ticked-only`. · Ref: RF-61, DoD 26 e 27 · Aceite:
  nenhum `✓` transcrito sem a linha que o script imprimiu (R1).
  *Fechado (2026-12-05, §3i.4 a §3i.10): evidência colada; a DoD **não** está toda verde — 24, 26 (parte), P-2 e P-4 vermelhas, com a decisão de cada uma.*

## Closing tail — MANDATORY, one line each, never delete

<!-- TICK ONLY WHILE WRITING THE EVIDENCE, never in advance: the box records what happened.
     Do not delete a line to say it does not apply: write `n/a: <reason>` on it.
     check-conformance.sh requires the evidence of every non-n/a step in qa-report.md. -->
- [x] TAIL:review — revisão independente em contexto fresco, por quem não executou: spec ×
  plano × código × DoD, com instrução explícita de conferir que a capability é decidida no
  caso de uso e não na rota (a armadilha do §B.7.2, inclusive no traço), que nenhum caminho
  executa mutação fora da FSM, que a via `hospedeiro` só nasce da troca, que a reserva vem
  antes do efeito, que rotas, catálogo, despacho e manifesto saem da **mesma** superfície e
  que nenhuma rota de módulo excluído é alcançável em produção, que nenhum `CATALOGO_TOC` nem
  registro de telas inteiro chega à composição (D-28), e as Fontes da spec por
  amostragem; achados e o que se fez com eles no `qa-report.md`.
- [x] TAIL:security — passagem de segurança em contexto fresco, obrigatória pela classe de
  risco alta, sobre as frentes 2, 3, 5 e 6 e a emenda do ADR 0022: token público em produção;
  despacho do portador (`ghdg_`, `ghda_`, falso); conferências da troca e do grant (`app_id`);
  eco do token; 403/404 como oráculo; limite de taxa e amplificação contra a introspecção; a
  marca da via; parâmetros não amarrados (risco residual); o traço por capability e o escopo
  por usuário; a superfície restrita sem `TOC_AMBIENTE` e com valor inesperado; o predicado
  único de ambiente e a recusa da completa no arranque (D-27); a `ghda_` fora da borda (D-29);
  a troca fora do laço de eventos (D-30); o hash omitido nos dois caminhos (D-22); proposta
  gravada de ação excluída; importação do 011 inalcançável; CSP, XFO, CORS e reescrita em
  pré-visualização; segredo na imagem e no bundle; dado real em fixture e captura
  (`scripts/check-vazamento.sh`). Resultado por item no `qa-report.md`.
- [x] TAIL:mutation — as sabotagens S-01 a S-51, cada uma aplicada, com o comando e a recusa
  impressa colados no `qa-report.md`; as que viram mutação permanente entram em
  `scripts/tests/run-sabotagem.sh`, com a contagem do README da sabotagem atualizada.
- [x] TAIL:gate — DoD verde → veredito do guardião do processo → `gate-merge-013` do painel
  delegado (ADR 0017), registrado por `scripts/record-decision.sh`; o deploy, a migração de
  produção e a troca de deploy/producao.json para `decidido-pelo-dono` ficam com o dono e
  não fazem parte deste gate. As quatro telas da S&T só circulam no manifesto depois deste
  gate (RF-27).
  *Fechada (2026-12-05): `gate-merge-013` 3x0, aprova com condições, em `docs/records/decisoes.jsonl`; a DoD não está toda verde e os desvios foram aceitos por nome no [veredito](gate-merge-013.md).*
