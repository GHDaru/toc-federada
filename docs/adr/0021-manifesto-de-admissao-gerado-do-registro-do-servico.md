# ADR 0021 — O manifesto de admissão é gerado do registro de telas do serviço, com a origem como parâmetro sem padrão e o site distinto calculado pela lista de sufixos públicos completa

> Siglas: ADR — Architecture Decision Record (Registro de Decisão Arquitetural) · APH —
> Aplicação ↔ Harness · PSL — Public Suffix List (lista de sufixos públicos) · eTLD+1 —
> *effective Top-Level Domain plus one*, o "site" no sentido do navegador · CI — integração
> contínua · JSON — JavaScript Object Notation · TOC — Teoria das Restrições · RF/RNF/RN —
> requisito funcional / não funcional / regra de negócio da spec 013

- **Status**: Aceita (`gate-plan-013`, 2026-12-05, painel delegado 3x0 com condições), lida com a emenda do ADR 0022
- **Emendado por**: ADR 0022 (decisão 1), na decisão 3 deste ADR: a lista de exclusão deixa
  de ser um arquivo à parte e passa a ser derivada da superfície de produção, e as quatro
  `toc.snt_*` entram no manifesto, condicionadas ao `gate-merge-013`. Onde o texto abaixo
  fala de lista à parte ou de `toc.snt_*` excluídas, vale o 0022
- **Data**: 2026-12-04 · **Ciclo**: 013 (embarque no GHDARU App), escrito no plano
- **Decisor**: "o serviço é a fonte única das telas" e "as `toc.snt_*` só entram com a
  promoção do ciclo delas" foram decididos no `gate-spec-013` (L-03). O mecanismo e a
  dependência nova são decisão de plano e vão ao `gate-plan-013`. O **valor** da origem de
  produção é gate do dono (ADR 0017, item 4).
- **Sucede**: nenhum. O manifesto de `specs/006-acoes-governadas-e-snapshot/contracts/manifesto.json`
  fica como está, registro histórico do rascunho do ciclo 001; o manifesto que circula passa a
  ser o gerado.
- **Princípios tocados**: **P2 (INEGOCIÁVEL)**, item 5 ("a aplicação se declara por manifesto
  validável"): o manifesto passa a sair do código que serve as telas, e não de um arquivo
  mantido ao lado dele. **P1 (INEGOCIÁVEL)**: o validador do hospedeiro é executado só para
  leitura, no clone do `ghdaru`, como evidência local; nada é escrito lá. **P4**: o gerador e a
  paridade nascem dos testes de recusa.

## Contexto

As telas divergem entre três registros: a interface declara 17, o serviço 16 (sem
`toc.nuvem`) e o manifesto que circula 12 (sem `toc.nuvem` nem as quatro `toc.snt_*`), medido
em 2026-12-04 (F-16 da spec 013). O manifesto ainda diz "Rascunho do ciclo 001" e usa o
domínio reservado `.example`. A impressão (`manifest_sha256`) que a administradora aprova no
hospedeiro tem de ser a do conteúdo que vai circular, e hoje nenhum código garante isso.

## Decisão

**1. Uma fonte, três projeções.** O registro de telas do serviço
(`apps/api/src/toc_api/dominio/federacao/telas.py`) é a fonte. O manifesto de admissão é uma
**função pura** do registro de telas, do catálogo de ações, da lista de exclusão e de **um**
parâmetro, a origem de produção da interface. A interface é conferida contra o serviço por
um teste de paridade na CI, que imprime as três contagens (serviço, interface, manifesto) e
falha em qualquer divergência de `id` ou de campo `ai_visible`.

**2. `toc.nuvem` entra no serviço** com os seus campos `ai_visible`, e a tela deixa de chegar
ao modelo com zero campos (A-01 do ciclo 012).

**3. Lista de exclusão versionada, com motivo por linha.** Toda tela do registro que não entra
no manifesto está numa lista versionada com o motivo. Neste ciclo ela tem as quatro
`toc.snt_*`, com o motivo "ciclo 010 não promovido (RN-04)". Tela ausente do manifesto e
ausente da lista é divergência, e a CI fica vermelha. A lista é revista no ciclo infra de
admissão, depois que o ciclo da Cauda em lote tiver promovido os ciclos 003 a 012 (RN-04).

**4. A origem é parâmetro sem padrão, e o gerador recusa nomeando o motivo.** Sem o
parâmetro, o gerador falha nomeando-o, e não existe caminho que escreva `.example`. Recusa
também origem que não seja `https`, que traga caminho, consulta ou fragmento, e origem do
mesmo site do hospedeiro. O parâmetro preenche `origin`, `url` (a URL de embarque, agora
fora de `/toc/`, com o sinal explícito `?embarcado=1` do §B.8.2) e `endpoints.openapi`. O
manifesto declara `capabilities_required` exatamente `["toc:read", "toc:write"]`, e todo
`screens[].id` e todo `action_id` começam por `toc.`.

**5. O site é calculado pela PSL completa, domínios privados incluídos.** O eTLD+1 do
hospedeiro é `ghdaru.com.br`. O cálculo usa a biblioteca `tldextract` com a lista **embarcada
no pacote**, sem busca de rede (`suffix_list_urls` vazio), e **com** a seção de domínios
privados da PSL. Sem a seção privada, `vercel.app` não seria sufixo público, e todo projeto
da Vercel seria "o mesmo site" para o nosso cálculo, embora seja site distinto para o
navegador, que usa a lista inteira. Com ela, `ghdaru-toc.vercel.app` tem eTLD+1 próprio e é
aceito, e `toc.ghdaru.com.br` é recusado.

**6. A dependência fica fora da imagem.** `tldextract` entra no grupo de dependências de
desenvolvimento do serviço (o mesmo onde já está `jsonschema`): é usada pelo gerador e pela
CI, nunca em tempo de execução. A lista é atualizada pela atualização da versão da
biblioteca, que entra por pull request com o teste de site distinto rodando. É a
justificativa que o RNF-08 pede.

**7. Dois validadores.** O gerado passa por `scripts/check-manifesto.sh` (schema normativo do
`protocolos` em `04eca6d4`, com as sabotagens antigas e as novas: id sem `toc.`, capability
extra, "Rascunho", `.example`) e, localmente, pelo `validate_manifest` do hospedeiro mais a
checagem de namespace, executados no clone somente leitura do `ghdaru`, com a saída e o
commit lido colados no `qa-report.md` (L-08).

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| A interface como fonte das telas | É ela quem tem mais telas hoje, mas quem serve o snapshot e sanitiza é o serviço (APH-3.3): a fonte tem de ser o lado que aplica a regra |
| Editar o manifesto do ciclo 006 | É artefato de outro ciclo, em revisão pela Cauda em lote, e manter um terceiro arquivo à mão é a origem da divergência |
| Lista de sufixos copiada para o repositório | Um arquivo de 200 KB que ninguém atualiza; a biblioteca resolve a atualização pela versão |
| Comparar só o final do domínio com `ghdaru.com.br` | Não é o cálculo do navegador, e erra em sufixos de mais de um rótulo e em domínios privados |
| `publicsuffix2` | Equivalente, com manutenção menos ativa; a escolha não muda a interface do gerador, que recebe a função de eTLD+1 injetada |

## Consequências

- O manifesto que a administradora aprova é reproduzível a partir do código e de um
  parâmetro, e a CI prova a paridade a cada pull request.
- A interface fica impedida de declarar tela que o serviço não declara, e vice-versa.
- A lista de exclusão precisa ser revista quando os ciclos forem promovidos. O `checklist.md`
  do ciclo cobra isso antes da admissão real.

## Verificação

| O que | Como |
|---|---|
| Sem parâmetro, mesmo site, `.example`, "Rascunho" | `pytest -q -k manifesto_de_admissao` (DoD 12 da spec 013) |
| Schema normativo e sabotagens | `scripts/check-manifesto.sh` (DoD 13) |
| Validador do hospedeiro | saída colada no `qa-report.md` com o commit do `ghdaru` (DoD 14) |
| Paridade das telas | `pytest -q -k paridade_de_telas`, com as sabotagens que tiram `toc.nuvem` do serviço e que atribuem uma tela a dois módulos da superfície, de onde a lista de exclusão é derivada (DoD 15; emenda do ADR 0022, decisão 1) |
