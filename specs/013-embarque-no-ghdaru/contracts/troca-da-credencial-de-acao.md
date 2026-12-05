# Contrato — a troca da credencial de ação em `{HOST_BASE_URL}/auth/introspect`, o lado da TOC (ciclo 013)

> Siglas: APH — Aplicação ↔ Harness · TOC — Teoria das Restrições · HTTP — HyperText
> Transfer Protocol · JSON — JavaScript Object Notation · ISO — International Organization
> for Standardization · ADR — Architecture Decision Record (Registro de Decisão Arquitetural)
> · RF/RNF — requisitos da spec 013

- **Spec**: 013 (RF-28..RF-33, RF-51, RNF-02, RNF-04; INT-01) · **Plano**: `plan.md`, D-07
- **Quem fala**: a TOC → o hospedeiro, servidor a servidor.
- **Fonte do outro lado** (somente leitura, P1):
  `ghdaru/specs/090-identidade-na-chamada-da-acao/contracts/troca-da-credencial-de-acao.md`,
  `ghdaru/docs/adr/0043-credencial-de-acao-ghda.md` e o §4.1 de
  `ghdaru/docs/integration/guia-desenvolvedor-app-federada.md`, no `ghdaru` em `dev@575dcde6`.
- **Mudar uma linha da tabela do §3 volta ao plano.**

## 1. A requisição

```
POST {HOST_BASE_URL}/auth/introspect
Authorization: Bearer <TOC_APP_CREDENTIAL>          # a nossa ghd_, emitida na admissão
Content-Type: application/json
Accept: application/json

{"token": "ghda_..."}
```

- A mesma rota, o mesmo corpo e a mesma autenticação da troca do grant do embarque. O
  adaptador é o mesmo (`apps/api/src/toc_api/infra/federacao/introspeccao.py`), com um método
  novo; `httpx` continua morando só nele (contrato P3-2 do `import-linter`).
- **Tempo-limite**: `TOC_TROCA_TEMPO_LIMITE_S`, padrão 1,5 s, passado **por chamada**. A troca
  do grant do embarque mantém o tempo-limite de hoje. A composição passa a repassar o valor
  configurado (hoje não repassa: `apps/api/src/toc_api/infra/federacao/composicao.py:102-105`).
- **Sem redirecionamento** e **sem retry**: um 3xx é resposta fora do contrato.
- `TOC_APP_CREDENTIAL` só no servidor (P7). Nunca em `VITE_*`, nunca em arquivo versionado,
  nunca em log (o `repr` do adaptador já a redige).

## 2. A resposta de sucesso aceita — a quarta forma

```json
{
  "active": true,
  "user": {"id": "<id>", "name": "<nome>", "email": "<e-mail>"},
  "tenant_id": "<tenant>",
  "capabilities": ["toc:read"],
  "app_id": "toc",
  "action_id": "toc.<acao>",
  "expires_at": "<ISO 8601 com fuso>"
}
```

É a forma do grant (§B.6.3, segunda linha) com `action_id` a mais: **desvio declarado do
hospedeiro** (ADR 0043 de lá, dívida `debt-090-credencial-de-acao-no-anexo-b`), fora do `oneOf`
do schema normativo em `04eca6d4`. A TOC **não** valida esta resposta pelo schema normativo
(ela seria recusada); valida pelas conferências do §3, que são mais estritas que o schema nos
campos que importam.

`name` e `email` não são usados nem guardados (ADR 0006: nada de dado de pessoa no traço).

## 3. As conferências, na ordem (função pura `conferir_resposta_da_troca`)

| # | Conferência | Falhou → código de domínio | Resposta da borda |
|---|---|---|---|
| 1 | status HTTP 401 | `CredencialRecusada` (sinal de rotação, sem retry) | 502 |
| 2 | status ≥ 500, rede, tempo esgotado | `FundacaoIndisponivel` | 503 |
| 3 | status 4xx fora de 401, ou corpo que não é objeto JSON | `FundacaoIndisponivel` (hospedeiro fora do contrato) | 503 |
| 4 | `active is True` | `GRANT_INATIVO` | 401 |
| 5 | **sem** a chave `role` (incondicional, com ou sem `app_id`) | `TROCA_COM_ROLE` | 401 |
| 6 | `action_id` presente e igual ao do caminho | `TROCA_ACAO_AUSENTE` / `TROCA_ACAO_DIVERGENTE` | 401 |
| 7 | `app_id` presente e igual ao `APP_ID` da admissão | `TROCA_APP_DIVERGENTE` | 401 |
| 8 | `user.id`, `tenant_id`, `capabilities` (lista) presentes | os códigos de hoje de `principal_de_introspeccao` | 401 |
| 9 | capabilities na forma `recurso:verbo`, sem curinga | a malformada não entra e vai para `capabilities_recusadas` (comportamento de hoje) | — |

Só depois das nove nasce o `Principal`, pela **mesma** `principal_de_introspeccao`. Os códigos
`TROCA_*` vivem em log e span; na resposta, todos os 401 são o mesmo `UNAUTHENTICATED`.

`{"active": false}` é tratado igual qualquer que seja o motivo do outro lado (vencida,
consumida, de outra audiência, troca desligada no hospedeiro): a TOC não tenta distinguir.

## 4. O que a TOC nunca faz com a credencial

- Não a guarda (nem em memória entre requisições), não a reapresenta, não abre sessão com
  ela, não a reenvia ao hospedeiro uma segunda vez (RN-02).
- Não a ecoa no `result`, em cabeçalho de resposta, em log, em span, no traço ou em mensagem
  de erro, nem trecho dela (RF-34).
- Não a aceita em outra rota.

## 5. Duplo de contrato para os testes

O teste usa um duplo do hospedeiro com transporte `httpx` falso (o padrão já usado no
adaptador, cliente injetável), com uma resposta por caso da tabela do §3, mais o caso
"tempo esgotado" com relógio controlado. O duplo **conta** as chamadas recebidas: é essa
contagem que prova "zero chamadas" para `ghdg_` (RF-37) e "teto, não rajada" para o limite
global (RNF-03). As respostas do duplo usam usuário e inquilino fictícios (ADR 0006).
