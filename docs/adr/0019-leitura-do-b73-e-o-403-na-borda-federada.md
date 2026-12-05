# ADR 0019 — A borda federada responde 403 a quem trocou a credencial e não tem a capability: o §B.7.3 governa o catálogo, não o status da execução

> Siglas: ADR — Architecture Decision Record (Registro de Decisão Arquitetural) · APH —
> Aplicação ↔ Harness · HTTP — HyperText Transfer Protocol · TOC — Teoria das Restrições ·
> RF — requisito funcional da spec 013

- **Status**: Aceita (`gate-plan-013`, 2026-12-05, painel delegado 3x0 com condições)
- **Data**: 2026-12-04 · **Ciclo**: 013 (embarque no GHDARU App), escrito no plano
- **Decisor**: a regra 403 × 404 foi decidida pelo painel delegado no `gate-spec-013`
  (`[DÚVIDA] 5`, recomendação aceita; ADR 0017). Este ADR registra a **leitura da norma** que
  a sustenta e o mecanismo, e vai ao `gate-plan-013`. A mesma leitura segue ao `protocolos`
  como nota (RF-59), sem escrita lá (P1).
- **Sucede**: nenhum. Estreita, só para o caminho da credencial de ação, a resposta 404
  `ACTION_NOT_FOUND` que a spec 006 deu à ação fora do catálogo composto (RF-09 de lá). Não
  existe ADR anterior sobre esse status; os outros portadores continuam com o 404 de hoje.
- **Princípios tocados**: **P2 (INEGOCIÁVEL)**, item 3 ("autorização fora do modelo de
  linguagem … usa as capacidades devolvidas pela introspecção"): a decisão de acesso
  continua no caso de uso, sobre as `capabilities` da troca, e a borda HTTP só traduz o
  resultado em status. O alcance é estreito e declarado: o que muda é o **status** de uma
  recusa que já existia, num único caminho. Toca também o **P3** (a distinção nasce no caso
  de uso como tipo de exceção, e a borda não decide nada) e o **P4** (o teste que conta as
  chamadas que decidem acesso na camada HTTP continua exigindo zero).

## Contexto

O contrato do hospedeiro (ciclo 090, `chamada-de-acao-federada.md` §2, item 4) diz: "usuário
identificado sem permissão para a ação: responder **403**". O hospedeiro lê o 403 e mostra à
pessoa a frase "a aplicação {nome} recusou esta ação para você; ela não foi executada".

Hoje a TOC não responde 403 em caso nenhum dessa borda. O caso de uso levanta
`AcaoDesconhecida` também quando a ação existe e a capability falta, de propósito, com a
justificativa escrita em `apps/api/src/toc_api/aplicacao/federacao/acoes.py:11-13`: "'existe e
você não pode' e 'não existe' têm de ser indistinguíveis de fora (§B.7.3)". A borda traduz
isso em 404 (`apps/api/src/toc_api/http/aph.py:373-374`).

O texto do §B.7.3 (Anexo B, `protocolos/padrao/anexo-b-federacao.md:155`, commit `04eca6d`):

> Ação cuja capability o principal não tem **NÃO DEVE** entrar no **catálogo que o modelo
> vê** (APH-4.3): ausência é melhor fronteira que recusa.

## Decisão

**1. A leitura.** O §B.7.3 governa a **composição do catálogo** — o que o modelo vê e pode
escolher. Ele não fala do status HTTP de uma chamada de execução que já chegou autenticada.
Na borda `POST /aph/actions/{action_id}`, quem chama é o **hospedeiro**, servidor a
servidor, e não o modelo: o hospedeiro conhece as 20 ações pelo manifesto admitido, então a
existência da ação não é segredo para ele, e o 403 não lhe revela nada que ele já não tenha.
O que o §B.7.3 protege — o modelo não ver o que a pessoa não pode — continua protegido do
lado de cá pelo `GET /aph/catalog`, que segue compondo por **ausência**, e do lado de lá pela
política por papel do hospedeiro.

**2. A regra, com a ordem.**

1. Sem troca autenticada, não há 403 nem 404: a recusa é 401 (ou 429, ou 5xx), e o
   catálogo não é consultado.
2. A conferência do `action_id` devolvido pela troca vem **antes** da de capability: uma
   credencial de outra ação dá 401, mesmo que a pessoa também não tenha a capability.
3. Ação que existe no **catálogo base** e cuja capability o principal da troca não tem: 403.
4. Ação que não existe no catálogo base: 404.

**3. O mecanismo: a distinção nasce no caso de uso, como tipo.** `_autorizar` passa a
levantar `AcaoNaoPermitida`, **subclasse** de `AcaoDesconhecida`. Todo chamador que já
capturava `AcaoDesconhecida` continua capturando, e continua respondendo 404 — a sessão do
embarque, o fio do Anexo A e `/toc/propostas` não mudam. Só o caminho da credencial de ação
captura `AcaoNaoPermitida` primeiro e responde 403 com o código `UNAUTHORIZED` do registro
mínimo do §A.7, o mesmo que a borda REST já usa para 403. Nenhum código novo.

A camada HTTP não ganha `Depends`, nem chamada a `pode` ou `permite`:
`apps/api/tests/aplicacao/test_governanca_de_capacidades.py::test_a_camada_http_nao_decide_acesso_em_lugar_nenhum`
continua exigindo zero e continua verde.

**4. A recusa deixa traço.** O 403 e o 404 acontecem depois de existir principal, então o
traço de recusa que o caso de uso já grava (RF-21 da spec 006) leva usuário, inquilino e
`action_id` da troca (RF-36).

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| Manter 404 para tudo, lendo o §B.7.3 como regra também da execução | Contraria o "DEVE" do contrato do hospedeiro e faz a pessoa ler "a aplicação está indisponível agora" (a frase do hospedeiro para status fora de 401/403) quando o que houve foi uma recusa de permissão. A mensagem mente, e a pessoa tenta de novo |
| 403 para toda ação, existente ou não | Revela nada a mais ao hospedeiro, mas apaga a diferença entre ação que não existe (defeito de catálogo, a corrigir) e ação negada (decisão de política). O 404 continua dizendo algo útil |
| Decidir o 403 na rota, com uma consulta ao catálogo antes do caso de uso | É exatamente a armadilha registrada no §B.7.2: autorização na camada de rota, que a nossa aptidão proíbe |
| Mudar também a sessão do embarque e o fio para 403 | Fora do pedido e sem contrato que o exija. Mudar o mínimo (L-12 da spec 013) |

## Consequências

- O hospedeiro mostra à pessoa a frase certa: "recusou esta ação para você".
- O comentário de `apps/api/src/toc_api/aplicacao/federacao/acoes.py:11-13` passa a dizer o
  alcance real da indistinção (o catálogo e o fio), no mesmo commit do código.
- A leitura vai ao `protocolos` como nota, em `mensagens/`, para o anexo dizer o alcance do
  §B.7.3 por escrito. Se a norma decidir diferente, este ADR é sucedido.

## Verificação

| O que | Como |
|---|---|
| 403 e 404 na ordem certa, só depois da troca | `pytest -q -k borda_recusas` (DoD 19 da spec 013) |
| O catálogo continua compondo por ausência | o mesmo teste: `GET /aph/catalog` sem a ação |
| A camada HTTP não decide acesso | `test_a_camada_http_nao_decide_acesso_em_lugar_nenhum`, e a sabotagem que põe `Depends` na rota |
