# 010 — para `GHDaru/ghdaru`: a TOC embarca pelo subconjunto sólido, e isso diverge da decisão 6 do ADR 0042 de lá — pede resposta expressa antes da admissão

> Siglas deste documento: **APH** — Aplicação ↔ Harness · **TOC** — Teoria das Restrições ·
> **ADR** — *Architecture Decision Record* (Registro de Decisão Arquitetural) · **ARA** —
> Árvore da Realidade Atual · **ARF**, **APR**, **AT** — Árvores da Realidade Futura, de
> Pré-Requisitos e de Transição · **NC** — Nuvem de Conflito · **S&T** — Estratégia e Táticas.
> Da constituição deste projeto: **P1** — fronteira de escrita única (relatar e parar).

- **Destino**: `GHDaru/ghdaru` — o hospedeiro que vai admitir a TOC.
- **Commit lido**: `40f4fcb80fc28b3ff1004ecb7f75db43cd00a4ac` (ramo `dev`, 2026-12-05), clone
  local **somente leitura** (P1). O ADR 0042 de lá mudou pela última vez em `111dfd9`
  (2026-12-03).
- **Commit deste lado**: `fe22c47` (ramo `claude/013-embarque-no-ghdaru`).
- **Origem**: spec 013 da `toc-federada`, RF-76 e RN-04; ADR 0022 daqui
  (`docs/adr/0022-embarque-pelo-subconjunto-solido.md`), aceito no `gate-plan-013`.
- **Pede**: **resposta expressa** do hospedeiro — aceite, recusa ou condição — **antes da
  admissão** da TOC em produção. É item bloqueante do dono no
  `specs/013-embarque-no-ghdaru/checklist.md` §5.
- **Estado**: **aberta**.

## O que o hospedeiro decidiu

> `ghdaru/docs/adr/0042-embarque-da-toc-base-escolhida-e-divisao-hospedeiro-aplicacao.md:64-66`
> (em `40f4fcb`)
>
> 6. **Nenhum ciclo da TOC vai a produção sem a Cauda** (revisão e segurança em contexto
> fresco, sabotagem, gate) **na ordem da promoção encadeada** do roadmap dela; o mínimo para
> embarcar é 003 (esqueleto federado) e 006 (ações governadas), com 004–005 que eles
> pressupõem.

E a política por papel foi decidida com este número à vista
(`ghdaru/docs/adr/0042-embarque-da-toc-base-escolhida-e-divisao-hospedeiro-aplicacao.md:91`):
**para o papel `user`, 4 das 20 ações são de leitura**; as 16 `confirm` só aparecem para
`admin`.

## O que a TOC fez, e onde diverge

A revisão em contexto fresco dos ciclos 003 a 012 **reprovou o 004 e o 005**. O dono da TOC
escolheu embarcar primeiro o **subconjunto sólido** — 003, 006, 007 e 010 — e corrigir os
reprovados num ciclo próprio (ADR 0022 daqui). A divergência, dita sem rodeio:

- a decisão 6 de lá supõe 004 e 005 promovidos antes do embarque; **eles não estão** e não
  vão a produção neste embarque;
- o subconjunto **usa o núcleo do 004 como biblioteca** (a S&T importa o `Projeto` do núcleo,
  `apps/api/src/toc_api/dominio/snt.py:1107`; a geração da nuvem exige o projeto ativo pelo
  núcleo, `apps/api/src/toc_api/dominio/nuvem.py:946`), mas **não expõe a superfície** do 004
  nem do 005 em produção: as rotas deles não são montadas (respondem 404), as ações deles não
  entram no catálogo e as telas deles não entram no manifesto.

A tabela de módulos do ADR 0022 (`docs/adr/0022-embarque-pelo-subconjunto-solido.md:91-103`):

| Módulo | Ciclo | Rotas | Ações do catálogo | Telas | Produção |
|---|---|---|---|---|---|
| `federacao` | 003, 006 | `/saude`, `/toc/embarque`, `/aph/*`, `/toc/propostas` | — | `toc.configuracao` | embarcado |
| `projetos_leitura` | 004 (só leitura) | listar e abrir projeto | `toc.listar_projetos`, `toc.exportar_projeto` | `toc.projetos` | embarcado |
| `nuvem` | 007 | `/toc/nc/*` menos a derivação | `toc.generate_conflict_cloud`, `toc.suggest_assumptions`, `toc.suggest_injections` | `toc.nuvem` | embarcado |
| `snt` | 010 | `/toc/snt/*` | — | as quatro `toc.snt_*` | embarcado |
| `nucleo_generico` | 004 | criar projeto genérico, nós, arestas, lixeira, excluir, restaurar | `toc.criar_nos`, `toc.criar_arestas`, `toc.atualizar_no`, `toc.excluir_nos` | `toc.lixeira` | excluído: 004 reprovado |
| `nuvem_derivacao` | 007 (rota), 008 (defeito) | `POST /toc/nc/derivacoes` | — | — | excluído: herda o achado do 008 |
| `ara` | 005 | `/toc/ara/*` | as seis ações da ARA | `toc.ara` | excluído: 005 reprovado |
| `arvores` | 008 | ARF, APR e AT | as quatro do M4 | as quatro telas do M4 | excluído: 008 reprovado |
| `cadeia` | 008 | `/toc/cadeia/*` | — | `toc.cadeia` | excluído: 008 reprovado |
| `focalizacao` | 009 | `/toc/focalizacao/*` | `toc.suggest_constraint` | as três `toc.foco_*` | excluído: 009 reprovado |
| `portabilidade` | 011 | `/toc/portabilidade/*` | — | — | excluído: 011 reprovado (S-01) |

## O número que muda para a política por papel

O catálogo de produção tem **5 ações, 2 de leitura** — e não as 20 (4 de leitura) que a
política por papel considerou. Lido do manifesto gerado da mesma superfície
(`deploy/manifesto/manifesto-de-teste.json`, campo `risk`):

| `action_id` | `risk` |
|---|---|
| `toc.listar_projetos` | `read` |
| `toc.exportar_projeto` | `read` |
| `toc.generate_conflict_cloud` | `confirm` |
| `toc.suggest_assumptions` | `confirm` |
| `toc.suggest_injections` | `confirm` |

A rota restrita inteira está em
`apps/api/tests/federacao/rotas_da_superficie_restrita.txt`. A TOC **não muda** a política
de lá (RN-01 daqui): o `user` continua com `toc:read`, agora sobre 2 ações; o `admin`, com as
3 mutadoras que restaram. A interface embarcada também não oferece navegação nem ação para os
módulos excluídos (RI-05; `apps/web/src/telas/superficie.ts`).

## O que se pede (separado do relato)

Uma resposta expressa, registrada do lado de lá, a uma destas perguntas:

1. O hospedeiro aceita admitir a TOC com a superfície acima, entendendo que a decisão 6 do
   ADR 0042 leu um mínimo (003 + 006 com 004–005 promovidos) que **não** é o que embarca?
2. Se não aceita como está: qual condição falta — por exemplo, a promoção do 004 e do 005
   antes de qualquer admissão, ou um ADR de lá sucedendo a decisão 6?

Sem resposta, a admissão em produção fica bloqueada do lado daqui
(`specs/013-embarque-no-ghdaru/checklist.md` §5, item do dono).
