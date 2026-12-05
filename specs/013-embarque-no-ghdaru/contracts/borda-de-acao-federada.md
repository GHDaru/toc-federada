# Contrato — a borda `POST /aph/actions/{action_id}` com a credencial de ação (ciclo 013)

> Siglas: APH — Aplicação ↔ Harness · TOC — Teoria das Restrições · HTTP — HyperText
> Transfer Protocol · JSON — JavaScript Object Notation · OTel — OpenTelemetry · IP —
> Internet Protocol · TTL — Time To Live (tempo de vida) · p95 — percentil 95 da latência ·
> ADR — Architecture Decision Record (Registro de Decisão Arquitetural) · RF/RNF/RI/RN —
> requisitos da spec 013

- **Spec**: 013 (RF-19, RF-28..RF-40, RF-51..RF-56, RNF-02..RNF-04, RNF-06, RI-03) ·
  **Plano**: `plan.md`, decisões D-06 a D-10 · **ADRs**: 0018, 0019, 0020
- **Quem fala**: o hospedeiro (`ghdaru`) → a TOC, pela origem admitida, reescrita pela Vercel
  para o serviço.
- **Fonte do outro lado** (somente leitura, P1):
  `ghdaru/specs/090-identidade-na-chamada-da-acao/contracts/chamada-de-acao-federada.md` no
  `ghdaru` em `dev@575dcde6`.
- **Mudar uma linha da tabela do §3, a ordem do §2 ou uma frase do §4 volta ao plano.**

## 1. A requisição que chega

```
POST {origem admitida}/aph/actions/{action_id}
Authorization: Bearer ghda_<opaco>
Content-Type: application/json

{"params": { ... }}
```

- O hospedeiro põe **só** `Authorization` com dado; corpo exatamente `{"params": …}`; sem
  consulta; timeout de 5 s; **não segue 3xx**.
- A Vercel reescreve para o serviço sem 3xx e preservando `Authorization` (contrato
  [`descritores-de-deploy.md`](descritores-de-deploy.md) §3).
- A TOC não depende do tamanho do token: o formato é opaco, e só a troca diz se vale.

## 2. A ordem do processamento (é contrato: cada passo só roda se o anterior passou)

O instante de chegada `t0` é lido do relógio **antes** do passo 1; o prazo da borda é
`t0 + TOC_BORDA_PRAZO_S` (padrão 4,0 s).

| # | Passo | Recusa | Chama o hospedeiro? | Roda caso de uso? |
|---|---|---|---|---|
| 1 | `Authorization` presente | anônimo → 401 | não | não |
| 2 | forma `Bearer <token>` | 401 | não | não |
| 3 | prefixo `ghdg_` (grant do embarque como portador) | 401 (RF-37) | **não** | não |
| 4 | `ghda_` **e** provedor montado do tipo `ProvedorDeIdentidadeFalso` **e** ele reconhece o token | segue o caminho do provedor falso, **sem marca** (RF-52); só existe em `desenvolvimento`/`teste` | não | sim, sem marca |
| 5 | outro prefixo que não `ghda_` | segue `resolver_principal`, exatamente como hoje (L-12) | — | sim, sem marca |
| 6 | `ghda_`: teto global de trocas na janela | 429 `RATE_LIMITED` (RNF-03) | **não** | não |
| 7 | `ghda_`: limite pela chave de origem de rede (§5) | 429 `RATE_LIMITED` | **não** | não |
| 8 | **troca** em `POST {HOST_BASE_URL}/auth/introspect`, com tempo-limite `TOC_TROCA_TEMPO_LIMITE_S` (padrão 1,5 s) | ver §3 | **sim, uma vez** | não |
| 9 | resposta `active: true`, sem `role`, com `user.id`, `tenant_id`, `capabilities` | 401 (RF-31) | — | não |
| 10 | `action_id` da troca **igual** ao do caminho (ausente conta como divergente) | 401 (RF-30) | — | não |
| 11 | `app_id` da troca **igual** ao `APP_ID` da admissão (ausente conta como divergente) | 401 (RF-51) | — | não |
| 12 | principal nasce de `user`, `tenant_id`, `capabilities` (RF-32) e, junto, a `ConfirmacaoDoHospedeiro` | — | — | — |
| 13 | limite por inquilino (o de hoje) | 429 `RATE_LIMITED` | — | não |
| 14 | corpo é `{"params": {…}}` | 400 `INVALID_ARGUMENT` | — | não |
| 15 | caso de uso `ProporAcao`: ação no catálogo base? capability? `input_schema`? | 404 / 403 / 400 (§3) | — | **sim** |
| 16 | `risk: read` → executa direto (APH-5.2) | — | — | — |
| 17 | `risk: confirm` → proposta, apresentação, **orçamento** (§6), decisão humana via hospedeiro, reserva no banco, efeito, traço (ADR 0018) | 503 `ORCAMENTO_ESGOTADO` | — | — |
| 18 | resposta `200 {"result": …}` (§4) | — | — | — |

A troca (passo 8) vem **antes** de validar `params`, antes do limite por inquilino e antes de
qualquer efeito (RF-28). A conferência de `action_id` (passo 10) vem antes da de capability
(passo 15): credencial de outra ação dá 401 mesmo sem capability (ADR 0019).

## 3. Tabela de respostas

| Situação | Status | Código (§A.7) | O hospedeiro mostra | Executa? | Traço? |
|---|---|---|---|---|---|
| sem `Authorization`, forma errada, `ghdg_` | 401 | `UNAUTHENTICATED` | "não aceitou a identidade enviada pela plataforma" | não | não |
| troca `{"active": false}` | 401 | `UNAUTHENTICATED` | idem | não | não (span e log) |
| troca com `role` (com ou sem `app_id`) | 401 | `UNAUTHENTICATED` | idem | não | não |
| troca sem `user.id`, `tenant_id` ou `capabilities` | 401 | `UNAUTHENTICATED` | idem | não | não |
| `action_id` da troca divergente ou ausente | 401 | `UNAUTHENTICATED` | idem | não | não |
| `app_id` da troca divergente ou ausente | 401 | `UNAUTHENTICATED` | idem | não | não |
| teto global ou limite por chave | 429 | `RATE_LIMITED` | "indisponível agora" | não | não |
| hospedeiro respondeu 401 à **nossa** `ghd_` | 502 | `CREDENCIAL_RECUSADA` | "indisponível agora" | não | não; log com sinal de rotação, **sem retry** |
| hospedeiro fora do ar, 5xx, 4xx fora do contrato, timeout da troca | 503 | `FUNDACAO_INDISPONIVEL` | "indisponível agora" | não | não |
| limite por inquilino | 429 | `RATE_LIMITED` | "indisponível agora" | não | não |
| corpo fora de `{"params": {…}}` | 400 | `INVALID_ARGUMENT` | "indisponível agora" | não | não |
| ação inexistente no catálogo base | 404 | `ACTION_NOT_FOUND` | "indisponível agora" | não | sim (recusa) |
| ação existente, sem a capability | **403** | `UNAUTHORIZED` | "recusou esta ação para você" | não | sim (recusa) |
| `params` reprovados pelo `input_schema` | 400 | `INVALID_ARGUMENT` | "indisponível agora" | não | sim (recusa) |
| orçamento não cobre o p95 antes de mutar | 503 | `ORCAMENTO_ESGOTADO` (novo, ADR 0018) | "indisponível agora" | não | sim (`cancelled`) |
| repetição dentro da janela, primeira ainda executando além do prazo | 503 | `ORCAMENTO_ESGOTADO` | "indisponível agora" | não (a primeira segue) | não |
| sumidouro de traço ausente | 503 | `UNAUTHORIZED` (como hoje, `aph.py:377-378`) | "indisponível agora" | não | — |
| executada (leitura, mutadora ou repetição deduplicada) | 200 | — | o texto do `result` | sim (uma vez) | sim |

Toda resposta não-2xx usa o corpo `{"error": <Erro §A.7>}` (§A.2); o hospedeiro não o lê.
Nenhuma recusa distingue o motivo **na resposta** (§B.6.5): os motivos vivem no log e no span.

## 4. O corpo de sucesso e as frases (RI-03, RF-40)

`{"result": "<texto>"}`, em português, **até 2 000 caracteres**, sem URL da introspecção, pilha
de erro, token, trecho de token nem nome de tabela. O texto começa pelo `status` do §A.3:

| Desfecho | Molde do `result` |
|---|---|
| leitura executada | `executed: <resumo da leitura, cortado para caber>` |
| mutadora executada | `executed: <mensagem do desfecho>` |
| mutadora em lote, algum alvo falhou | `failed: <n> de <m> alvos executados; <lista curta dos que falharam>` (nunca `executed`, APH-5.9) |
| mutadora falhou | `failed: <mensagem do desfecho>` |
| repetição deduplicada | `executed: <mensagem do desfecho original> (repetição dentro de <janela> s: a execução anterior desta mesma ação, com os mesmos parâmetros, é a que vale; nada foi executado de novo)` |

O corte em 2 000 caracteres é feito pela TOC, com reticências, e um teste o confere com um
desfecho de 5 000 caracteres.

## 5. Limite de taxa (RNF-03; ADR 0020, decisão 7)

| Camada | Chave | Onde | Antes da troca? |
|---|---|---|---|
| teto global | uma só (o processo) | `TOC_BORDA_TETO_GLOBAL_POR_MIN` | sim |
| por origem de rede | o endereço que o proxy da plataforma registra para quem abriu a conexão; **nunca** o `X-Forwarded-For` do cliente; `x-vercel-forwarded-for` e `x-real-ip` **não** são aceitos neste ciclo | o limitador de hoje | sim |
| por inquilino | `tenant_id` da troca | o limitador de hoje | não (depois) |

A recusa por limite é 429 e **não** chama o hospedeiro. Um teste dispara uma rajada de
`ghda_` inválidas e imprime quantas chamadas chegaram ao duplo do hospedeiro: o número é o
teto, não o tamanho da rajada. Outro forja `X-Forwarded-For` e mostra que a chave não muda.

## 6. Orçamento, prazos e mutação tardia (RNF-02, RF-56; ADR 0018, decisão 6)

- `TOC_TROCA_TEMPO_LIMITE_S` (padrão 1,5 s): tempo-limite da troca. Esgotado → 503, nada
  executado.
- `TOC_BORDA_PRAZO_S` (padrão 4,0 s): prazo total, contado de `t0`.
- **Antes de mutar**: `restante = t0 + prazo − agora`. Se `restante < p95(action_id)`, a borda
  desiste (proposta `cancelled`, traço, 503 `ORCAMENTO_ESGOTADO`).
- **p95**: do estimador em memória (últimas 100 execuções por `action_id`); com menos de 20
  amostras, `TOC_BORDA_P95_INICIAL_S` (padrão 1,0 s).
- **Chave derivada**: `hospedeiro:` + SHA-256 hexadecimal de
  `inquilino|usuário|action_id|JSON canônico dos params|⌊agora ÷ janela⌋`, com a janela
  `TOC_BORDA_JANELA_DE_REPETICAO_S` (padrão 60 s). A borda procura a chave da janela corrente e
  a da anterior. Achou proposta terminal → devolve o desfecho dela (200). Achou em
  `executing` → espera até o prazo; terminou → 200 com o desfecho; não terminou → 503.
  Corrida na gravação → o índice único do ADR 0011 recusa a segunda, e ela cai no mesmo
  caminho.

## 7. Observabilidade (P5, RNF-04)

- Um span por chamada da borda, com **dois filhos separados**: `toc.troca_da_credencial` e
  `toc.execucao` (é do segundo que sai a duração que alimenta o p95).
- Atributos permitidos: `toc.action_id` (do caminho), `toc.inquilino_id` e `toc.usuario_id`
  (depois da troca), `toc.recusa` (o código de domínio `TROCA_*`, `RATE_LIMITED`…),
  `toc.via_da_decisao`, `toc.deduplicada`. **Nunca**: o token, trecho dele, os `params`,
  nome ou e-mail.
- Log estruturado com o `trace_id`, as mesmas chaves e as mesmas proibições.
- O teste da DoD 17 captura logs, spans e corpos de resposta de todos os casos do §3 e conta
  as ocorrências de `ghda_`: zero.

## 8. O que **não** muda

- `GET /aph/catalog` continua compondo por ausência (§B.7.3), provado por teste.
- A sessão do embarque como portador, o fio do Anexo A e `/toc/propostas`: o mesmo
  comportamento de hoje, inclusive o 404 para ação sem capability e o `awaiting_approval`
  para ação mutadora (RF-39).
- Nenhuma outra rota troca `ghda_`. Em produção, uma `ghda_` em qualquer outra rota cai no
  `resolver_principal`, que não a reconhece: 401.
