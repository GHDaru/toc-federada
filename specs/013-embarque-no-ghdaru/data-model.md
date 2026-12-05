# Modelo de dados 013 — Embarque no GHDARU App

> Siglas: TOC — Teoria das Restrições · APH — Aplicação ↔ Harness · ADR — Architecture
> Decision Record (Registro de Decisão Arquitetural) · FSM — máquina de estados finitos ·
> DDL — Data Definition Language · SQL — Structured Query Language · JSON — JavaScript Object
> Notation · SHA-256 — Secure Hash Algorithm de 256 bits · TTL — Time To Live (tempo de
> vida) · DoD — Definition of Done (Definição de Pronto) · RF/RNF/RN — requisito funcional /
> não funcional / regra de negócio da spec 013 · P1–P7 — princípios da constituição do projeto

- **Spec**: [`spec.md`](spec.md) (`ART:data-model=yes` é obrigatório pela condição 6 da
  `[DÚVIDA] 2`) · **Plano**: [`plan.md`](plan.md) · **ADRs**: 0018 (opção A), 0019 (403),
  0020 (arranque e descritores) · **Data**: 2026-12-04
- **O que este documento é**: o modelo do que **muda**. O modelo persistido do domínio TOC é
  o dos ciclos 004 a 010, e nenhum agregado de domínio TOC muda aqui. Muda a fronteira (o
  Principal e a troca) e o agregado da governança (`PropostaDeAcao` e o traço).
- **Linguagem**: os nomes vêm da tabela "Linguagem ubíqua" da spec 013 (credencial de ação,
  troca, via da decisão, gate duplo, ambiente explícito). Os três nomes novos deste modelo —
  **decisão humana**, **orçamento da borda** e **janela de repetição** — entram na mesma
  tabela "Termos da fronteira" de `docs/produto/visao.md` §5, no mesmo pull request (T-28 do
  `tasks.md`).

## 1. Objetos de valor e entidades

### 1.1 `Principal` (objeto de valor, existente — muda o modo de nascer, não a forma)

Arquivo: `apps/api/src/toc_api/dominio/federacao/principal.py`. Nenhum campo novo.

| Invariante | Antes | Depois |
|---|---|---|
| Um construtor só (RF-07 da spec 003) | `principal_de_introspeccao` | o mesmo. A troca da credencial de ação **não** ganha construtor próprio: uma guarda pura, `conferir_resposta_da_troca`, roda antes e só então chama `principal_de_introspeccao` |
| `role` em resposta de grant | recusado só quando a resposta traz `app_id` (`principal.py:171`) | no caminho `ghda_`, recusado **sempre** (RF-31), código `TROCA_COM_ROLE` |
| `action_id` | não existia | obrigatório e igual ao do caminho, senão `TROCA_ACAO_DIVERGENTE` / `TROCA_ACAO_AUSENTE` (RF-30) |
| `app_id` | opcional | obrigatório e igual ao `APP_ID` da admissão no caminho `ghda_`, senão `TROCA_APP_DIVERGENTE` (RF-51) |
| Vida | sessão do embarque guardada em `sessoes_de_aplicacao` | o principal da troca vale **só para a requisição**: não abre sessão, não é guardado, não é reaproveitado (RN-02) |

Os quatro códigos `TROCA_*` são **códigos de domínio** de `IntrospeccaoInvalida`, usados em
log, span e teste. Na resposta HTTP todos viram o mesmo `401 UNAUTHENTICATED`, sem motivo
(§B.6.5). Não entram no registro do §A.7.

### 1.2 `ConfirmacaoDoHospedeiro` (objeto de valor, **novo**)

Arquivo novo: apps/api/src/toc_api/dominio/federacao/decisao.py.

| Campo | Tipo | De onde vem |
|---|---|---|
| `decisor_id` | `str` | `user.id` da resposta da troca |
| `inquilino_id` | `str` | `tenant_id` da resposta da troca |
| `action_id` | `str` | o `action_id` conferido (igual ao do caminho) |

Invariantes:

1. **Existe só onde a troca existe.** O único lugar do serviço que o constrói é o caso de uso
   `TrocarCredencialDeAcao`. Uma aptidão conta os construtores por árvore sintática e exige
   **um** (sabotagem nomeada S-09 no `tasks.md`). É isto que faz a marca vir do **tipo do
   caminho**, e não do texto do token (RF-52, condição 5).
2. Imutável, sem `repr` com dado de pessoa (só identificadores opacos, ADR 0006).

### 1.3 `DecisaoHumana` e `ViaDaDecisao` (objetos de valor, **novos**)

Mesmo arquivo novo.

```text
ViaDaDecisao  = enum { HOSPEDEIRO = "hospedeiro", INTERFACE = "interface" }
DecisaoHumana = (decisor_id: str, via: ViaDaDecisao)
  DecisaoHumana.do_hospedeiro(c: ConfirmacaoDoHospedeiro) -> DecisaoHumana   # via = HOSPEDEIRO
  DecisaoHumana.na_interface(decisor_id: str)            -> DecisaoHumana   # via = INTERFACE
```

Invariantes:

1. `via = HOSPEDEIRO` só nasce de `do_hospedeiro`, que exige uma `ConfirmacaoDoHospedeiro`
   (verificação por tipo, `isinstance`); passar qualquer outra coisa levanta erro de domínio.
2. `decisor_id` nunca vazio.

### 1.4 `PropostaDeAcao` (agregado, existente — **ganha a decisão humana**)

Arquivo: `apps/api/src/toc_api/dominio/federacao/proposta.py`.

| Campo novo | Tipo | Regra |
|---|---|---|
| `decisao` | `DecisaoHumana \| None` | preenchido pela transição de decisão (`confirmar` ou `negar`) a partir de `awaiting_approval`; `None` em proposta de `risk: read` executada direto (APH-5.2) e em proposta ainda não decidida |

Mudanças de comportamento:

- `confirmar(...)` e `negar(...)` passam a receber `decisao: DecisaoHumana`. Quando o estado
  de partida é `awaiting_approval`, a decisão é **obrigatória**: sem ela, `TransicaoInvalida`
  (`INVALID_TRANSITION`). A guarda mora na transição, como a guarda do APH-5.2 que já está lá
  (`proposta.py:318-323`), para nenhuma rota nova a contornar.
- `DecidirProposta` (a decisão vinda da interface, ADR 0009, e do fio) constrói
  `DecisaoHumana.na_interface(principal.usuario_id)`. Nenhuma assinatura de rota muda.
- `ProporAcao` ganha o parâmetro opcional `confirmacao_do_hospedeiro`. Com ele, e só para ação
  `risk: confirm`: `apresentar` → conferência do orçamento (RF-56) → `confirmar(decisao =
  DecisaoHumana.do_hospedeiro(c), idempotency_key = chave derivada)` → `_executar` (com a
  reserva antes do efeito, ADR 0011). Sem ele, o comportamento de hoje: para em
  `awaiting_approval` (RF-39).
- A desistência por orçamento usa a transição existente `awaiting_approval → invalidar →
  cancelled`, com o motivo `orcamento_esgotado` no histórico e o desfecho
  `cancelled`. **Nenhuma transição nova na tabela**: `TABELA_DE_TRANSICOES` continua com as
  doze entradas de hoje, e o teste que percorre a tabela e o complemento não muda.
- A proposta da opção A nasce **sem** `context_hash` (decisão 8 do ADR 0018).

Invariantes novas do agregado:

| # | Invariante | Onde é imposta |
|---|---|---|
| I-1 | proposta de `risk: confirm` em `confirmed`, `executing`, `executed`, `failed` ou `denied` tem `decisao` | transição (domínio) e restrição de banco parcial (§3) |
| I-2 | `decisao.via = hospedeiro` ⇒ a decisão nasceu de uma `ConfirmacaoDoHospedeiro` | tipo (§1.3) e aptidão dos construtores |
| I-3 | `confirmed → executing` gravado antes do efeito | reserva do ADR 0011, sem mudança |
| I-4 | `decisao.decisor_id` = `usuario_id` do dono da linha quando `via = hospedeiro` | caso de uso (o principal e a confirmação vêm da mesma troca) e teste |

### 1.5 `TracoDeExecucao` (entidade somente-acréscimo, existente — **ganha três campos**)

Arquivo: `apps/api/src/toc_api/dominio/federacao/traco.py`.

| Campo novo | Tipo | Regra |
|---|---|---|
| `decisor_id` | `str` (vazio quando não houve decisão) | copiado de `proposta.decisao` |
| `via_da_decisao` | `str` (`hospedeiro`, `interface` ou vazio) | idem |
| `params_sha256` | `str` (64 hexadecimais, ou vazio) | SHA-256 do JSON canônico dos parâmetros **executados** |

**JSON canônico** (uma definição só, função pura no domínio): `json.dumps(args_sem_governanca,
sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`, onde
`args_sem_governanca` são os `args` da proposta sem as chaves `__…__` que a governança acrescenta
na execução (`__proposta__`, `__alvo__`, `__indice__`). O hash é o mesmo para o mesmo
conteúdo, qualquer que seja a ordem das chaves — testado.

O traço **não** guarda os parâmetros em claro: em produção eles serão texto real de usuário
(L-09), e o traço é o registro de leitura mais aberto do serviço (`GET /aph/traco`). Os
parâmetros já ficam na coluna `args` da proposta, escopada por inquilino.

Linha de traço por caso (RF-36):

| Caso | Linha de traço? | Com o quê |
|---|---|---|
| executada (200) | sim | usuário, inquilino, `action_id`, desfecho, decisor, via, `params_sha256` |
| 403 sem capability, 404 inexistente, 400 parâmetros | sim (o traço de recusa da spec 006) | usuário, inquilino, `action_id`, `denied`, motivo |
| 503 `ORCAMENTO_ESGOTADO` antes de mutar | sim | desfecho `cancelled`, motivo `orcamento_esgotado` |
| repetição deduplicada (ADR 0018, decisão 6) | não (como no ADR 0011: repetição não é execução) | o span registra a deduplicação e o `proposal_id` original |
| 401 (troca inativa, `action_id`/`app_id` divergente, `role`) | **não**: não há principal aceito | span e log estruturado com o código `TROCA_*` e o `action_id` do caminho, sem token |
| 429 e 5xx da troca | não | span e log |

### 1.6 `Configuracao` (objeto de valor, existente)

Arquivo: `apps/api/src/toc_api/infra/configuracao.py`.

| Campo | Antes | Depois |
|---|---|---|
| `ambiente` | `str = "desenvolvimento"`, e a leitura caía em `"desenvolvimento"` | `str \| None = None`; a leitura devolve `None` para ausente ou vazio. Sem padrão em lugar nenhum (RF-07) |
| `tempo_limite_da_troca_s` | não existia (a troca herdava 5 s) | `float`, de `TOC_TROCA_TEMPO_LIMITE_S`, padrão 1,5; recusa ≤ 0 e > 2,0 (RNF-02) |
| `prazo_da_borda_s` | não existia | `float`, de `TOC_BORDA_PRAZO_S`, padrão 4,0; recusa ≥ 5,0 (o orçamento do hospedeiro) |
| `p95_inicial_s` | não existia | `float`, de `TOC_BORDA_P95_INICIAL_S`, padrão 1,0 |
| `janela_de_repeticao_s` | não existia | `int`, de `TOC_BORDA_JANELA_DE_REPETICAO_S`, padrão 60 |
| `teto_global_de_trocas` | não existia | `int` por minuto, de `TOC_BORDA_TETO_GLOBAL_POR_MIN`, padrão 120 |

Os padrões numéricos são de operação, não de segurança: nenhum deles abre acesso. O único
padrão que abria acesso (`ambiente`) é o que deixa de existir.

### 1.7 Estado em memória da borda (adaptadores, não domínio)

| Peça | Onde | Por que em memória | Limite declarado |
|---|---|---|---|
| teto global e limite por chave | `apps/api/src/toc_api/infra/federacao/limitador.py` (ganha a janela global) | já era assim (RNF-08 da spec 006) | uma réplica (ADR 0020) |
| estimador de p95 por `action_id` | adaptador novo da porta `EstimadorDeLatencia`, janela das últimas 100 execuções | o p95 é do processo que executa | uma réplica; reinício volta ao p95 inicial |

## 2. Portas que mudam

Arquivo: `apps/api/src/toc_api/dominio/federacao/portas.py`.

```python
class PortaDeIntrospeccao(Protocol):
    def trocar_grant(self, grant: str) -> Principal: ...                       # inalterada
    def trocar_credencial_de_acao(                                             # NOVA
        self, credencial: str, *, action_id: str, app_id: str, tempo_limite: float
    ) -> Principal: ...
        # levanta IntrospeccaoInvalida (TROCA_* ou GRANT_INATIVO), CredencialRecusada,
        # FundacaoIndisponivel — as mesmas exceções de trocar_grant, nenhuma nova

class RepositorioDePropostas(Protocol):                                        # + 1 método
    def por_chave_de_idempotencia(
        self, inquilino_id: str, chave: str
    ) -> PropostaDeAcao | None: ...

class EstimadorDeLatencia(Protocol):                                           # NOVA
    def registrar(self, action_id: str, segundos: float) -> None: ...
    def p95(self, action_id: str) -> float: ...
```

`listar_pendentes` continua declarado e sem chamador: a opção B, que o usaria, foi
descartada. Removê-lo não é deste ciclo (mude o mínimo).

## 3. Migração Alembic 0010 — `0010_decisao_humana_e_hash_no_traco`

Arquivo novo: apps/api/src/toc_api/alembic/versions/0010_decisao_humana_e_hash_no_traco.py
(revisão `0010`, anterior `0009`). **Aditiva**: só acrescenta colunas anuláveis e restrições
que valem para as linhas existentes.

### 3.1 `upgrade`

```sql
-- proposta_de_acao
ALTER TABLE proposta_de_acao ADD COLUMN decisor_id     text NULL;
ALTER TABLE proposta_de_acao ADD COLUMN via_da_decisao text NULL;
ALTER TABLE proposta_de_acao ADD CONSTRAINT ck_proposta_de_acao_via_do_vocabulario
  CHECK (via_da_decisao IS NULL OR via_da_decisao IN ('hospedeiro','interface'));
ALTER TABLE proposta_de_acao ADD CONSTRAINT ck_proposta_de_acao_decisao_completa
  CHECK ((decisor_id IS NULL) = (via_da_decisao IS NULL));

-- traco_de_execucao
ALTER TABLE traco_de_execucao ADD COLUMN decisor_id     text NOT NULL DEFAULT '';
ALTER TABLE traco_de_execucao ADD COLUMN via_da_decisao text NOT NULL DEFAULT '';
ALTER TABLE traco_de_execucao ADD COLUMN params_sha256  text NOT NULL DEFAULT '';
ALTER TABLE traco_de_execucao ADD CONSTRAINT ck_traco_de_execucao_via_do_vocabulario
  CHECK (via_da_decisao IN ('', 'hospedeiro', 'interface'));
ALTER TABLE traco_de_execucao ADD CONSTRAINT ck_traco_de_execucao_hash_hexadecimal
  CHECK (params_sha256 = '' OR params_sha256 ~ '^[0-9a-f]{64}$');
```

Por que a invariante I-1 **não** vira restrição de banco nesta migração: as propostas de
`risk: confirm` já decididas antes do 013 (em bancos de desenvolvimento e de ensaio) não têm
decisor, e inventar um seria mentir na auditoria. A invariante vale no domínio para toda
decisão nova; a restrição de banco correspondente (I-1 sobre linhas com `decidida_em >=` a
data da migração) fica como dívida declarada, a decidir no ciclo infra de produção, quando
se souber se há linhas antigas lá — hoje não há banco de produção.

O traço usa `''` como ausência, e não `NULL`, pelo mesmo motivo de `motivo` e `trace_id` na
migração 0004: o traço é somente-acréscimo e lido por varredura, e uma coluna que mistura
vazio e nulo dá duas respostas para a mesma pergunta.

As restrições seguem o padrão de nomes da migração 0004 (`ck_<tabela>_<regra>`).

### 3.2 `downgrade`

A ordem inversa, sem resíduo: as quatro restrições, depois as cinco colunas.
**Perde dado**: decisor, via e hash das linhas gravadas depois do upgrade. Por isso o
downgrade em banco com dado real só acontece depois de exportar essas colunas (§3.4).

### 3.3 O que o ORM e a deriva de esquema conferem

`apps/api/src/toc_api/infra/persistencia/tabelas.py` ganha as mesmas colunas e restrições, e o
teste de deriva de esquema (`apps/api/tests/integracao/test_deriva_do_esquema.py`) compara a
tabela migrada com a declarada. O repositório SQL
(`apps/api/src/toc_api/infra/federacao/repositorio_sql.py`) grava e reidrata `decisao`, e o
teste de paridade do repositório (o duplo em memória contra o SQL) cobre os campos novos.

### 3.4 Bloco de reversibilidade (raia infra) — por ambiente

| Ambiente | Quem | Antes | Ensaio | Rollback | Aprovação |
|---|---|---|---|---|---|
| CI (PostgreSQL de serviço do job) | a CI | banco descartável | `alembic upgrade head` → `downgrade 0009` → `upgrade head`, num esquema limpo, com a deriva de esquema verde nos dois sentidos | descartar o contêiner | nenhuma (banco efêmero) |
| Desenvolvimento local | quem desenvolve | — | o mesmo ciclo | `alembic downgrade 0009` | nenhuma |
| **Produção (Neon)** | **só o dono, no ciclo infra posterior** | **branch do Neon** (cópia) criado antes; `scripts/ensaio-de-restauracao.sh` verde no mesmo dia | `upgrade head` no branch, com o `/saude` e a suíte de fumaça contra ele | trocar o banco de volta para o branch de antes **ou** exportar `decisor_id`, `via_da_decisao` e `params_sha256` e então `downgrade 0009` | **explícita, do dono** (classe "Financeiro/irreversível", §8 do modelo operacional; ADR 0017, item 4) |

Nenhum agente aplica esta migração fora da CI e do desenvolvimento local. O `checklist.md`
do ciclo registra o passo de produção como pendente do dono.

## 4. O que **não** muda no modelo

- A tabela de transições da FSM (doze entradas).
- O índice único parcial `(tenant_id, idempotency_key)` da migração 0007: a chave derivada da
  opção A usa o mesmo índice, com o prefixo `hospedeiro:` que nenhum cliente da interface
  produz.
- O vocabulário de `origem` (`humano` | `ia`): a ação vinda do chat do hospedeiro continua
  `origem = ia` (quem propôs foi o modelo), e a via da **decisão** é outro eixo.
- Nenhum evento de domínio novo: a recusa na borda já deixa traço pelo mecanismo da spec 006.
