# `tools/product-site` — o gerador do site de produto (vendorizado)

> Siglas deste documento: **TOC** — Teoria das Restrições; **ADR** — *Architecture Decision
> Record* (Registro de Decisão Arquitetural); **RF** — requisito funcional; **RI** —
> requisito de interface; **RNF** — requisito não funcional; **RN** — regra de negócio;
> **INT** — integração; **APH** — o padrão Aplicação ↔ Harness; **DDD** — *Domain-Driven
> Design* (Design Orientado a Domínio); **HTML** — *HyperText Markup Language*; **CSS** —
> *Cascading Style Sheets*; **JSON** — *JavaScript Object Notation*; **P1/P6** — princípios
> da constituição do projeto; **R1/R2** — regras herdadas de retrospectiva.

O site em `docs/product-site/` é **100% gerado** por estes dois scripts (ADR 0008). Nenhuma
página é escrita à mão: mudança no site é mudança no gerador ou nas specs que ele lê.

## Origem e atribuição

| | |
|---|---|
| Repositório de origem | `GHDaru/daruskills`, skill `spec-to-code-docs` |
| Commit lido | `da96a89c6a36fa58a33c6e7428ec780e08694d6d` (2026-09-03) |
| Arquivos vendorizados | `generate.py`, `render.py`, `templates/styles.css`, `templates/progress.html` |
| Licença | mesmo titular deste repositório (GHDaru); o clone de origem não carrega arquivo de licença próprio. Nota completa em `THIRD-PARTY-NOTICES.md`, §3 |

**A origem é leitura (P1).** Defeito encontrado nela **não se corrige lá**: relata-se em
`mensagens/`. Os sete achados desta vendorização estão em
`mensagens/001-para-daruskills-defeitos-do-gerador-de-site.md`, com evidência por
`arquivo:linha` e a saída executada colada.

## Como rodar

Duas etapas — descoberta e renderização —, com o mesmo par de comandos do gerador de origem:

```bash
python3 tools/product-site/generate.py . --output docs/product-site/data.json
python3 tools/product-site/render.py docs/product-site/data.json --output docs/product-site
```

Somente biblioteca padrão do Python; nenhuma dependência para instalar. Última regeneração
(ciclo 013, T-32, 2026-12-05), numa máquina Windows, com a saída colada:

```
$ python --version
Python 3.12.10

$ python tools/product-site/generate.py . --output docs/product-site/data.json
JSON escrito em docs/product-site/data.json
  módulos=8 specs=13 adrs=22 RF=429 RI=119 RNF=113 RN=77 INT=67 fontes=210 lacunas=74 ciclos=13
  código: arquivos=193 linhas=51760 testes=172 casos=1773 rotas=144 migrações=10 tabelas=36 portões=28 sabotagens=87 módulos com código=8/8 não atribuídos=13

$ python tools/product-site/render.py docs/product-site/data.json --output docs/product-site
  docs\product-site\styles.css (6307 bytes)
  docs\product-site\index.html (105391 bytes)
  docs\product-site\modules.html (108117 bytes)
  docs\product-site\traceability.html (467483 bytes)
  docs\product-site\roadmap.html (43654 bytes)
Site renderizado em docs/product-site/
```

No Windows o `write_text` grava CRLF, e o `render.py` imprime o tamanho com CRLF. O que o
git guarda (`core.autocrlf`) e o que o Linux mede é o arquivo com LF — são os tamanhos que o
portão confere por `stat -c %s` na CI. Medidos na mesma execução, sem o `\r`:

```
$ for f in styles.css index.html modules.html traceability.html roadmap.html; do printf "%s (%s bytes)\n" $f $(tr -d '\r' < docs/product-site/$f | wc -c); done
styles.css (6209 bytes)
index.html (105178 bytes)
modules.html (107378 bytes)
traceability.html (467091 bytes)
roadmap.html (43372 bytes)
```

A **segunda linha** de contagem é a adaptação 17, de 2026-09-06: o gerador nasceu num
repositório que era só specs e hoje enxerga `apps/api` e `apps/web`. Ela existe pelo motivo
da regra R2 — um comando que não diz quanto examinou não é evidência.

Regerar duas vezes seguidas produz bytes idênticos (`diff -r` vazio sobre os seis
arquivos) — é o que torna verificável o portão do ciclo 012: *"o site regenerado não diverge
do commitado"*.

> **Esta saída é derivada do repositório e envelhece com ele — e envelheceu.** A redação
> anterior colava `adrs=8`, `index.html (48126 bytes)` e `roadmap.html (36806 bytes)`:
> números de antes do ADR 0009 nascer e de antes de o `docs/roadmap.md` ganhar os portões
> escritos por extenso. O site commitado tinha ficado para trás junto, e a divergência
> passava despercebida porque ninguém re-executava o par de comandos. As **contagens** e
> os **tamanhos** acima são agora re-derivados pelo portão
> [`../../scripts/check-evidencia-colada.sh`](../../scripts/check-evidencia-colada.sh),
> que lê `ls docs/adr/[0-9]*.md | wc -l` e `stat -c %s` de cada arquivo do site e reprova
> se o que está colado aqui não bater. Mudou o corpus? Rode os dois comandos, regere o
> site e recole — nesta ordem.

## O que o gerador lê

| Insumo | O que sai dele |
|---|---|
| `specs/*/spec.md` | RF, RI, RNF, RN e INT com selo e fontes citadas; features pelos sub-cabeçalhos `###`; visão; lacunas L-NN; dúvidas do `## Clarify`; seção `## Fontes` (F-NN) |
| `specs/*/` (demais arquivos) | a cadeia *forward* do ciclo: `plan.md`, `tasks.md`, `data-model.md`, `contracts/`, `qa-report.md` |
| `docs/produto/modulos.md` | os oito módulos M1–M8, o *bounded context*, o job, os épicos e as specs que os entregam |
| `docs/roadmap.md` | os doze ciclos, com portões e o que cada um não pode começar sem |
| `docs/adr/*.md` | número, título, status, decisão e o campo "Princípios tocados" |
| `docs/governance/constitution.md` | os princípios P1–P7 e a tabela de decisões estruturais (a *stack*) |
| `skills/*/SKILL.md`, `scripts/*.sh`, `docs/jornadas/*.md` | a página de artefatos |

Isto faz do formato da spec uma **função forçante** (princípio VI do método): o gerador
depende dos cabeçalhos verbatim que o ADR 0004 fixou, e `scripts/check-specs.sh` os cobra.
Mudar um cabeçalho sem mudar o gerador quebra a página correspondente — de propósito.

## O que foi adaptado (e por quê)

O gerador de origem foi escrito para o PROJETO_ECS. Rodá-lo cru aqui produziria um site que
afirma o que não leu. As adaptações, todas na cópia — nunca no original:

1. **Requisitos de interface (RI-NN) como cidadãos de primeira classe.** A extração foi
   parametrizada por prefixo e cobre RF, RI, RNF, RN e INT, com a mesma família de expressão
   regular. Na rastreabilidade, RI é grupo próprio, com filtro. *(Sem isto, 114 requisitos de
   interface deste corpus ficariam invisíveis — achado A1 da mensagem 001.)*
2. **Extração por seção, e grupo pelo texto.** Cada tipo é lido da sua seção
   (`## Requisitos funcionais`, `## Requisitos de interface`, …) e cada requisito é atribuído
   ao **último sub-cabeçalho `###` que o precede** — não a uma fatia de tamanho médio, que na
   origem errava a fronteira de cinco das sete features da spec 004 (achado A3).
3. **Fontes de verdade, com selo.** As fontes vêm da seção `## Fontes` da spec (F-NN, com
   `arquivo:linha`, trecho e uso), e cada requisito herda as que cita entre colchetes. Fonte
   deste repositório vira link; fonte de repositório externo (linhagem, norma, fundação) vira
   marca com dica de contexto — nunca link quebrado.
4. **Vocabulário da TOC.** `DOMAIN_MAP` e `HIGH_SIGNAL_KEYWORDS` falam restrição, efeito
   indesejável, árvore, nuvem, conflito, injeção, premissa, obstáculo, objetivo intermediário,
   focalização, catálogo, proposta, manifesto, introspecção, snapshot e embarque.
5. **Workflow real, no lugar das fases de outro projeto.** As oito fases são as do Maestro
   instalado aqui — `spec → plan (Constitution Check) → tasks → implement → DoD → revisão em
   contexto fresco → gate humano → merge` —, cada uma com dono, métrica verificável, critérios
   de entrada, saídas e **aresta de falha** ("se gate vermelho → volta à fase N: ação").
6. **Taxonomia de 15 termos em 3 categorias**, escrita para este produto: Produto (o domínio
   da TOC), Engenharia (APH, DDD, hexagonal) e Metodologia (Maestro). Cada termo traz
   definição, mapeamento ao uso real com caminho, e analogia.
7. **Roadmap lido do roadmap.** Os doze ciclos, os portões e as condições de entrada saem de
   `docs/roadmap.md` como estão escritos. A origem os descartava e desenhava no lugar uma tira
   fixa `F0✓ … F5○` que ninguém executou (achado A6).
8. **Página de módulos M1–M8.** A origem só conhecia "specs" ou "módulos de código"; aqui o
   mapa de `docs/produto/modulos.md` é primeira classe, com épicos, dependências e as specs
   que o entregam — e declara quando uma spec conta em dois módulos, em vez de fingir precisão.
9. **Princípios P1–P7 fora da contagem por spec.** A origem copiava os sete princípios da
   constituição para dentro da lista de RNF de **cada** spec, inflando o total de 105 para 189
   (achado A2). Aqui eles têm página própria.
10. **Texto do repositório é escapado antes de virar HTML** (`_md()` em `render.py`), e só
    então recebe `<code>` e `<b>`. Sem isso, um requisito que cita `NNN-para-<repo>-<assunto>.md`
    perde `<repo>` no navegador (achado A5). Link markdown vira o caminho resolvido, em vez de
    chegar como `[texto](destino)` cru na página.
11. **Chamada "Barra:" em cada página**, dizendo contra o que aquela página está sendo medida.
12. **Nota de honestidade no rodapé do roadmap**, com o estado real — e ela é **derivada**,
    não digitada. Nasceu dizendo "ciclo 001 em curso, zero linha de código de produção,
    nenhuma jornada viva", o que era verdade em 2026-09-03 e virou falso sem ninguém mexer
    nela. Hoje o texto é montado das contagens (linhas, arquivos, casos de teste, rotas,
    migrações, jornadas) e do **estado que cada cabeçalho de ciclo declara** em
    `docs/roadmap.md`: `construção concluída`, `execução parcial`, `não executado`,
    `promovido`. Um parágrafo de honestidade que envelhece sozinho é a pior espécie de
    parágrafo de honestidade.
13. **Marca "TOC Federada"** na casca (nome, sigla, subtítulo, títulos das páginas).
14. **Os cinco tipos de requisito na rastreabilidade, não três.** A página iterava só
    `rfs`, `ris` e `rnfs` — e jogava fora, na renderização, o que o próprio `data.json` já
    carregava: 71 regras de negócio (RN) e 61 integrações (INT). São grupos próprios agora,
    com filtro, busca, cor e linha de fonte *backward* iguais aos outros três. Contado no
    navegador depois da correção, contra o JSON:

    ```
    RF   DOM=359  data.json=359  IGUAL
    RI   DOM=114  data.json=114  IGUAL
    RNF  DOM=105  data.json=105  IGUAL
    RN   DOM=71   data.json=71   IGUAL
    INT  DOM=61   data.json=61   IGUAL
    L    DOM=58   data.json=58   IGUAL
    ```
15. **As 58 lacunas declaradas têm lugar na rastreabilidade.** Eram o buraco mais grave:
    uma página cujo argumento inteiro é honestidade não mostrava nenhuma das lacunas que as
    specs declararam. Agora aparecem em três lugares: um painel na visão geral, com a
    distribuição por risco (4 alto · 24 médio · 30 baixo) e as **quatro de risco alto
    escritas por extenso**; um bloco vermelho ao pé de cada ciclo, junto dos requisitos que
    ele promete; e um filtro `L` que abre as 58 de uma vez. Cada linha traz o ciclo e o
    caminho da spec, o texto como a spec o escreveu, a fonte F-NN que ela cita e — quando
    houver — o comando executado ou a evidência `arquivo:linha` colada em destaque
    (1 comando e 2 evidências neste corpus; o resto é assunção declarada, e a página diz
    isso em vez de fingir medição). O nível de risco vem do texto da própria spec: quando
    não estiver escrito, a etiqueta diz "risco não declarado" — nunca um nível inventado.
16. **Lacuna deixou de ser truncada em 300 caracteres.** A origem cortava, e como a
    convenção do ADR 0004 escreve o risco no **fim** da linha, o corte apagava justamente
    o risco de 33 das 58 (30 chegavam ao JSON sem nível algum). A mais longa do corpus tem
    542 caracteres — não havia razão de tamanho para o corte. Corrigido em `generate.py`;
    `modules.html` também parou de exibir lacuna cortada no meio da palavra
    (`— risco m`, `referencian`). Junto, `generate.py` passou a imprimir `lacunas=` na
    linha de contagem, para o verde dizer quanto examinou (R2).

17. **O gerador enxerga o código** (2026-09-06). Ele nasceu para um repositório de specs e
    escrevia `["Linhas de código de produção", "0"]` como **constante** — uma afirmação que
    virou falsa no dia em que `apps/api` nasceu, e que continuava vestida de medição.
    `discover_codebase()` varre `apps/api` e `apps/web` e conta: arquivos e linhas de
    produção por camada (`dominio`, `aplicacao`, `infra`, `http`, `alembic`; `telas`,
    `componentes`, `federacao`, `i18n`, `documentacao`, `api`), casos de teste **escritos**
    por suíte, rotas publicadas com o prefixo do próprio `APIRouter`, migrações Alembic,
    tabelas do esquema, portões `check-*.sh` e sabotagens declaradas. Disso saem: uma página
    **Código** nova, o bloco de código por módulo na página de módulos, as métricas, os
    cartões da visão geral e a nota de honestidade do roadmap.

    Três decisões que valem estar escritas:

    - **A atribuição de arquivo a módulo é um mapa declarado** (`_MAPA_DE_CODIGO`), não
      adivinhação. Tentar deduzir pelo texto foi medido e reprovado: `grep -rl "\bM4\b"`
      devolve **47** arquivos para um módulo que tem 21, porque quase todo arquivo cita o
      módulo de que depende. O primeiro padrão que casa leva o arquivo; o M1 vem por último
      porque é o núcleo compartilhado. O que não casa padrão nenhum entra em "não
      atribuídos" e **aparece na página** — 9 arquivos de amarração em 2026-09-06
      (`__init__.py`, `vite-env.d.ts`, configuração de teste) e 13 em 2026-12-05: os quatro a
      mais são do ciclo 013 (`apps/api/ferramentas/produzir_manifesto.py`,
      `apps/web/scripts/conferir-moldura.mjs`, `apps/web/scripts/gerar-vercel-json.mjs` e
      `apps/web/src/telas/superficie.ts`), que o mapa ainda não atribui a módulo.
    - **A contagem de rotas foi conferida contra o serviço real.** O gerador é de biblioteca
      padrão e não sobe FastAPI: ele conta decoradores e resolve o prefixo pela variável do
      `APIRouter`. O resultado bate com o OpenAPI publicado:

      ```
      $ python -c "from toc_api.http.app import criar_app; ..."
      operações no OpenAPI: 144 caminhos: 128
      ```

      contra `rotas=144` na linha de contagem do gerador.
    - **A contagem de sabotagens é a da própria suíte** (76, as cabeças de tupla do array
      `SABOTAGENS`), e não a do `grep` do registro de evidência colada (67) — que perde as
      nove do `check-i18n.sh` porque o padrão `check-[a-z-]+\.sh` não casa dígito. Os dois
      números estão certos sobre coisas diferentes, e o do site é o que responde "quantas
      sabotagens existem".

18. **Passo de jornada contado pela convenção daqui** (2026-09-06). A origem procurava
    `## Passo N`; as jornadas deste repositório escrevem `### N · título` sob `## O
    percurso`. O efeito era a página de artefatos anunciar **"0 passos"** para uma jornada
    de treze — um número errado é pior que nenhum número. Agora o padrão daqui vem
    primeiro e o da origem fica como reserva; as sete jornadas contam 5, 13, 10, 4, 6, 7
    e 7 passos.

19. **Caminhos com `/` em qualquer sistema** (2026-12-05, ciclo 013). Sete pontos de
    `generate.py` gravavam `str(f.relative_to(project))`, que no Windows sai com `\`: a
    regeneração da T-32 numa máquina Windows pôs **335** caminhos `docs\adr\…` no
    `data.json`, contra **0** no commitado (gerado em Linux). Os sete passam a
    `.relative_to(project).as_posix()`, o mesmo das linhas da adaptação 17 — no Linux, nada
    muda. A mesma classe de defeito da T-30 (`as_posix()` nos testes). E a ordem: o
    `WindowsPath` compara sem caixa, e a lista de arquivos do M1 (29) saía na ordem do Windows;
    a varredura de código passa a ordenar por `p.parts` (cadeias, sensível a caixa), que é a
    ordem do `PosixPath` — idêntica no Linux.

## O que **não** foi adaptado — e a divergência que isso deixa

`templates/styles.css` é mantido **byte a byte idêntico** ao da origem: é a régua de design
validada, e trocá-la pelo gosto seria perder a régua.

```
$ md5sum tools/product-site/templates/styles.css /home/user/daruskills/spec-to-code-docs/templates/styles.css
f23215aa36c63563b60dfb8cd7cce005  tools/product-site/templates/styles.css
f23215aa36c63563b60dfb8cd7cce005  /home/user/daruskills/spec-to-code-docs/templates/styles.css
```

**Divergência conhecida, declarada em vez de escondida**: a terceira linha desse CSS diz
`Theme key: ecs-theme`, e o renderizador daqui grava a preferência de tema em
`tocfed-theme` (marca própria). O comentário fica desatualizado **porque o arquivo não é
tocado** — corrigi-lo exigiria editar a régua. Quem lê o CSS deve confiar no `render.py`.

O `templates/progress.html` também veio idêntico e **não é usado** por este renderizador;
fica como referência do formato da origem.

## Estrutura

```
tools/product-site/
├── README.md            ← este arquivo (origem, adaptações, como rodar)
├── generate.py          ← descoberta e extração → JSON
├── render.py            ← JSON → quatro páginas HTML + CSS
└── templates/
    ├── styles.css       ← régua de design, idêntica à origem
    └── progress.html    ← template da origem, não usado aqui
```

Saída, em `docs/product-site/`: `index.html` (visão geral, taxonomia, workflow, ADRs,
princípios, artefatos, **código** e métricas), `modules.html` (M1–M8 e as doze specs, cada
módulo com o que existe dele em código),
`traceability.html` (RF, RI, RNF, RN e INT com fontes e cadeia, mais as lacunas
declaradas), `roadmap.html` (os doze ciclos),
`styles.css` e `data.json` (o insumo intermediário, versionado para que o site seja
auditável sem rodar nada).

## Regras que este gerador obedece

- **R1 — verifique antes de afirmar**: todo número do site é **contado na geração**. Nenhum
  total é digitado. O comando imprime o que contou.
- **R2 — verde diz quanto examinou**: `generate.py` imprime módulos, specs, ADRs, requisitos
  por tipo, fontes e ciclos; `render.py` imprime cada arquivo escrito e o seu tamanho.
- **P6 — jornada viva**: o site **não** inventa jornada. Ele lista as que existem em
  `docs/jornadas/` (hoje sete, com os passos de cada uma contados do próprio documento); se
  um dia não houver nenhuma, a página de artefatos volta a dizer "zero — e é decisão, não
  atraso", com o motivo.
- **O gerador conta o que está escrito, nunca o que passou** (adaptação 17). Ele lê `def
  test_` e `it(`/`test(` e chama isso de *casos de teste escritos*; ele **não roda a
  suíte**. Quem prova execução é o `qa-report.md` do ciclo, com a saída colada e o código de
  saída. `it.each` conta como **uma** declaração aqui e vira N casos na execução, e a página
  Código diz isso — números que não têm de bater precisam explicar por quê, em vez de serem
  aproximados até baterem.
- **P1 — fronteira de escrita**: o gerador só lê este repositório. Caminho de fonte externa
  (linhagem, norma, fundação) aparece como dica de contexto, nunca como link que o navegador
  tentaria abrir.
