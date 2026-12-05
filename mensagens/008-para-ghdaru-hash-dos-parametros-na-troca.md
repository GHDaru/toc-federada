# 008 — para `GHDaru/ghdaru`: a credencial de ação amarra a ação e não os parâmetros; sugestão de amarrar o hash deles na troca

> Siglas deste documento: **APH** — Aplicação ↔ Harness · **TOC** — Teoria das Restrições ·
> **ADR** — *Architecture Decision Record* (Registro de Decisão Arquitetural) · **SHA** —
> *Secure Hash Algorithm* · **JSON** — *JavaScript Object Notation*. Da constituição deste
> projeto: **P1** — fronteira de escrita única (relatar e parar) · **P2** — federação por
> contrato · **R1** — verifique antes de afirmar.

- **Destino**: `GHDaru/ghdaru` — o hospedeiro, dono da credencial de ação `ghda_` (spec 090,
  ADR 0043 de lá).
- **Commit lido**: `40f4fcb80fc28b3ff1004ecb7f75db43cd00a4ac` (ramo `dev`, 2026-12-05), clone
  local **somente leitura** (P1). O arquivo da credencial mudou pela última vez em `ce516b8`
  (2026-12-03).
- **Commit deste lado**: `fe22c47` (ramo `claude/013-embarque-no-ghdaru`).
- **Origem**: spec 013 da `toc-federada`, RF-55 e RF-59; ADR 0018 daqui, decisão 5
  (`docs/adr/0018-confirmacao-no-hospedeiro-como-decisao-humana-da-proposta.md:87-96`).
- **Estado**: **aberta**.

## O achado

A credencial de ação do hospedeiro é amarrada a quem, onde e o quê — e não ao **com quê**:

> `apps/api/src/ghdaru_api/identity/domain/action_credential.py:32-41` (em `40f4fcb`)
>
> `class ActionCredential` — `token`, `user_id`, `tenant_id`, `app_id`, `app_record_id`,
> `action_id`, `capabilities`, `created_at`, `expires_at`. Nenhum campo deriva dos parâmetros
> confirmados.

O ADR 0043 de lá fixa o corpo da chamada como exatamente `{"params": ...}`
(`ghdaru/docs/adr/0043-credencial-de-acao-ghda.md:30-37`, decisão 1). A troca, deste lado, confere o
`action_id` e o `app_id` devolvidos pela introspecção
(`apps/api/src/toc_api/infra/federacao/introspeccao.py:105-127`, em `fe22c47`) e lê os
parâmetros do corpo, sem nada que os ligue à confirmação humana
(`apps/api/src/toc_api/http/aph.py:505-514`).

## A consequência, e para quem

**Risco residual, declarado no ADR 0018 daqui (decisão 5):** um hospedeiro comprometido — ou
um defeito entre a confirmação e a chamada — pode mandar, sob uma `ghda_` válida para a ação,
**parâmetros diferentes dos que a pessoa confirmou**. A TOC não tem como saber. O que ela faz
hoje é deixar a reconciliação possível depois: o traço grava o SHA-256 do JSON canônico dos
parâmetros executados (`apps/api/src/toc_api/dominio/federacao/traco.py:54` e `:91`), sem gravar
os parâmetros. Quem perde é a pessoa que confirmou: a decisão humana dela vale para a ação, e
não para o conteúdo.

## Sugestão (separada do achado)

1. **Amarrar o hash dos parâmetros na troca.** O hospedeiro calcula, na confirmação, o SHA-256
   do JSON canônico dos parâmetros (chaves ordenadas, sem as chaves de governança `__…__` — a
   mesma regra do traço daqui) e o guarda na `ActionCredential`; `POST /auth/introspect`
   devolve esse hash junto com o `action_id`. A aplicação recalcula sobre o corpo recebido e
   recusa com 401 se não bater — a mesma classe de recusa do `action_id` divergente.
2. **Alternativa: chave de idempotência no corpo.** Se mudar a introspecção for caro, uma
   chave de idempotência no corpo (ao lado de `params`) não fecha o risco do conteúdo, mas
   deixa a deduplicação da mutação tardia (ADR 0018 daqui, decisão 6) sem depender do
   `proposal_id` derivado. Mudaria o contrato do corpo do 090 — por isso é sugestão, não pedido.

Nenhuma das duas é bloqueante para o embarque: a TOC sobe com o risco declarado e o hash no
traço. A resposta esperada é "aceito", "recusado, porque…" ou "outro remédio".
