# 009 — para `GHDaru/protocolos`: o §B.7.3 governa o catálogo que o modelo vê, não o status de uma execução já autenticada — nota de leitura

> Siglas deste documento: **APH** — Aplicação ↔ Harness (o padrão da fronteira) · **TOC** —
> Teoria das Restrições · **ADR** — *Architecture Decision Record* (Registro de Decisão
> Arquitetural) · **HTTP** — *Hypertext Transfer Protocol*. Da constituição deste projeto:
> **P1** — fronteira de escrita única (relatar e parar) · **P2** — federação por contrato.

- **Destino**: `GHDaru/protocolos` — a **norma** (Anexo B, Federação). Com cópia de
  interesse para `GHDaru/ghdaru`, cujo contrato da credencial de ação (spec 090) é o que pede
  o 403.
- **Commit lido**: `04eca6d4a267358be2e2a583f8ceef22deb137f5` (2026-08-14), clone local
  **somente leitura** (P1).
- **Commit deste lado**: `fe22c47` (ramo `claude/013-embarque-no-ghdaru`).
- **Origem**: spec 013 da `toc-federada`, RF-35 e RF-59; a leitura está decidida no ADR 0019
  daqui (`docs/adr/0019-leitura-do-b73-e-o-403-na-borda-federada.md`).
- **Natureza**: **nota de leitura**, não defeito. A TOC já opera com esta leitura; o pedido é
  que a norma diga o alcance por escrito, ou diga outro.
- **Estado**: **aberta**.

## O texto lido

> `protocolos/padrao/anexo-b-federacao.md:155` (em `04eca6d`)
>
> **B.7.3** Ação cuja capability o principal não tem **NÃO DEVE** entrar no catálogo que o
> modelo vê (APH-4.3): ausência é melhor fronteira que recusa.

E, duas linhas acima, a armadilha do §B.7.2 (`protocolos/padrao/anexo-b-federacao.md:151-153`):
a autorização é verificada nos casos de uso, não na camada de rota.

## A ambiguidade

O §B.7.3 fala do **catálogo que o modelo vê**. Ele não diz o que a aplicação responde quando
uma **chamada de execução** chega já autenticada para uma ação cuja capability falta. Duas
leituras cabem no texto:

1. **Só o catálogo.** O §B.7.3 compõe por ausência; a execução autenticada pode recusar com
   403, porque quem chama é o hospedeiro, servidor a servidor, que conhece as ações pelo
   manifesto admitido — a existência da ação não é segredo para ele.
2. **Também a execução.** "Ausência é melhor fronteira que recusa" se estende ao status:
   "existe e você não pode" e "não existe" respondem igual (404).

A TOC respondia pela leitura 2 até o ciclo 013 (o comentário de
`apps/api/src/toc_api/aplicacao/federacao/acoes.py:11-16` registra a indistinção). O contrato
da credencial de ação do hospedeiro **exige** 403 para recusa de permissão, e lê qualquer
outro status como "a aplicação está indisponível agora" — a frase errada para a pessoa.

## O que a TOC fez (ADR 0019 daqui, decisões 1 a 4)

- Leitura 1. O `GET /aph/catalog` e os caminhos do Anexo A (a sessão do embarque, o fio,
  `/toc/propostas`) continuam compondo por ausência e respondendo 404.
- Só a borda da credencial de ação (`POST /aph/actions/{action_id}`) responde 403, e só depois
  da troca autenticada e da conferência do `action_id`
  (`apps/api/src/toc_api/http/aph.py:519`). A decisão continua no caso de uso
  (`apps/api/src/toc_api/aplicacao/federacao/acoes.py:143`, `AcaoNaoPermitida`, subclasse de
  `AcaoDesconhecida`), não na rota — o §B.7.2 é respeitado.
- Prova: `apps/api/tests/federacao/test_borda_de_acao.py` (casos `borda_recusas`).

## Sugestão (separada da leitura)

Uma frase no §B.7.3 dizendo o alcance, por exemplo: *"Esta regra governa a composição do
catálogo. Uma chamada de execução autenticada para ação existente cuja capability o principal
não tem PODE ser recusada com 403; a decisão continua no caso de uso (§B.7.2)."* Se a norma
decidir pela leitura 2, o ADR 0019 daqui é sucedido e a borda volta ao 404 — e o hospedeiro
precisa então de outra forma de distinguir recusa de indisponibilidade.
