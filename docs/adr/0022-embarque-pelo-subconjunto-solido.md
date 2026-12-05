# ADR 0022 — O embarque vai pelo subconjunto sólido: a superfície de produção é uma lista declarada de módulos, e o que ficou de fora não é montado

> Siglas: ADR — Architecture Decision Record (Registro de Decisão Arquitetural) · APH —
> Aplicação ↔ Harness · TOC — Teoria das Restrições · API — interface de programação de
> aplicações (o serviço FastAPI) · HTTP — HyperText Transfer Protocol · CI — integração
> contínua · ARA — Árvore da Realidade Atual · ARF — Árvore da Realidade Futura · APR — Árvore
> de Pré-Requisitos · AT — Árvore de Transição · NC — Nuvem de Conflito · S&T — Estratégia e
> Táticas · FSM — máquina de estados finitos · JSON — JavaScript Object Notation · RF/RI/RN —
> requisitos da spec 013 · P1–P7 — princípios da constituição do projeto

- **Status**: Aceita (`gate-plan-013`, 2026-12-05, painel delegado 3x0 com condições)
- **Data**: 2026-12-04 · **Ciclo**: 013 (embarque no GHDARU App), escrito como emenda do plano
- **Decisor**: o **caminho (b)** é do dono, com as palavras "vai pela (b), siga" (registro
  `dono-caminho-b-embarque` em `docs/records/decisoes.jsonl`), depois da revisão em contexto
  fresco dos ciclos 003–012
  ([`../../specs/013-embarque-no-ghdaru/revisao-dos-ciclos-003-012.md`](../../specs/013-embarque-no-ghdaru/revisao-dos-ciclos-003-012.md)).
  O **mecanismo** (a lista de módulos, o ambiente que a escolhe, o recorte das rotas) e a
  escolha, ressalva a ressalva, entre corrigir no 013 e fechar vão ao `gate-plan-013` do
  painel delegado (ADR 0017). O que é do dono continua com o dono.
- **Sucede**: nenhum. **Emenda**, sem suceder, a decisão 3 do ADR 0021 (a lista de exclusão
  deixa de ser um arquivo à parte e passa a ser derivada da superfície; as quatro telas da S&T
  entram no manifesto) e a leitura que a spec 013 fazia da decisão 6 do ADR 0042 do `ghdaru`
  no RN-04. As duas emendas estão declaradas na seção "O que esta decisão contradiz".
- **Princípios tocados**: **P2 (INEGOCIÁVEL)**, itens 3 e 5: o catálogo continua a única
  superfície executável, agora recortada pela mesma fonte que recorta as rotas e o manifesto; a
  leitura do traço passa a ser decidida por capability num caso de uso. **P1 (INEGOCIÁVEL)**:
  a divergência com a decisão 6 do ADR 0042 do hospedeiro é relatada por mensagem, nunca
  escrita lá. **Maestro I**: a spec aprovada ganha requisitos novos, e a emenda volta ao gate
  com o plano. **Maestro III (INEGOCIÁVEL)**: a superfície falha fechada, e o que não foi
  revisto como sólido não é exposto. **P3** e **P4**: a lista é dado puro de domínio, e cada
  correção nasce de um teste que reproduz o defeito.

## Contexto

A revisão em contexto fresco dos ciclos 003 a 012 aprovou com ressalvas quatro ciclos (003
esqueleto federado, 006 ações governadas, 007 nuvem de conflito, 010 Estratégia e Táticas) e
reprovou seis (004 núcleo de diagramas, 005 ARA, 008 árvores de futuro, 009 focalização, 011
fundações, 012 autodeclaração). O dono escolheu embarcar primeiro o subconjunto sólido e
corrigir os reprovados num ciclo próprio.

A revisão diz também por que isso não pode ser só cosmético: tirar uma tela do manifesto não
fecha a rota dela. Hoje a composição monta todos os roteadores sem condição nenhuma
(`apps/api/src/toc_api/http/app.py:136-164`), o catálogo é uma tupla única de 20 ações
(`apps/api/src/toc_api/dominio/federacao/catalogo.py:310-888`) e o executor despacha as 20
(`apps/api/src/toc_api/infra/federacao/executor.py:177-204`). Uma tela fora do manifesto
continuaria com a rota aberta, e a importação do 011 continuaria podendo sobrescrever dados
entre inquilinos.

Lido no código para esta decisão (R1), e não deduzido da revisão:

- **O roteador de projetos é do ciclo 004, que foi reprovado.** `/toc/projetos` é "a
  superfície HTTP do M1 (spec 004)" (`apps/api/src/toc_api/http/roteadores/projetos.py:1`), com
  nós, arestas, lixeira, exclusão e restauração. O subconjunto precisa da **leitura** de
  projetos (listar e abrir) e não precisa da escrita genérica.
- **A NC e a S&T usam o núcleo do 004 como biblioteca.** A S&T importada é um `Projeto` do
  núcleo (`apps/api/src/toc_api/dominio/snt.py:1107`), e a aplicação da geração da nuvem exige
  o projeto ativo pelo núcleo (`apps/api/src/toc_api/dominio/nuvem.py:946`). Excluir o roteador
  do 004 não exclui o código do 004. Por isso os achados do 004 que podem ser transversais
  (403 sem traço nem log; isolamento só por inquilino) precisam ser medidos contra o caminho
  do subconjunto, e não supostos restritos ao módulo excluído.
- **A derivação da nuvem lê a ARA.** `POST /toc/nc/derivacoes` chama `DerivarNuvemDeUdes`,
  que obtém a ARA pelo repositório (`apps/api/src/toc_api/aplicacao/nuvem.py:206`). A interface
  a chama (`apps/web/src/api/cliente.ts:404`), e é o achado do 008: pula a validação do Efeito
  Indesejável e a referência cruzada.
- **O executor da federação é composto com o mesmo adaptador servindo as portas de todas as
  ferramentas** (`apps/api/src/toc_api/http/app.py:102`;
  `apps/api/src/toc_api/infra/federacao/composicao.py:125-136`), e instancia os casos de uso
  da ARA, do M4 e do M6 sempre que o adaptador existe
  (`apps/api/src/toc_api/infra/federacao/executor.py:104-174`). Tirar uma ação do catálogo
  sem restringir o despacho deixaria o caso de uso alcançável por proposta já gravada.
- **A importação da S&T não tem rota própria.** O roteador da S&T só exporta
  (`apps/api/src/toc_api/http/roteadores/snt.py:319-322`). A única entrada é a importação
  consolidada do 011: `POST /toc/portabilidade/importacoes`
  (`apps/api/src/toc_api/http/roteadores/portabilidade.py:52-79`) → `ImportarConsolidado`
  (`apps/api/src/toc_api/aplicacao/portabilidade.py:241`) → `importar_consolidado`
  (`apps/api/src/toc_api/dominio/exportacao.py:937`) → `importar_arvore_snt`
  (`apps/api/src/toc_api/dominio/snt.py:1070-1124`), que converte `pai` com `int()` e indexa a
  lista sem conferir faixa nem ciclo (`apps/api/src/toc_api/dominio/snt.py:1101-1102`).

## Decisão

**1. A superfície de produção é uma lista declarada de módulos, numa fonte única versionada.**
Um módulo puro de domínio (apps/api/src/toc_api/dominio/federacao/superficie.py, novo) declara
cada módulo com nome, ciclo de origem, estado (`embarcado` ou `excluido`), motivo, as ações do
catálogo e as telas do registro que pertencem a ele. A camada HTTP declara, numa tabela ao lado
da composição, quais roteadores pertencem a cada módulo. Três consumidores leem a mesma fonte:
`criar_app` monta só os roteadores dos módulos da superfície escolhida; a composição da
federação recebe o catálogo recortado, e o executor despacha só o que está nele; o gerador do
manifesto tira dela as telas, as ações e a lista de exclusão.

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

Conta, conferida contra o código: 2 + 3 + 4 + 6 + 4 + 1 = 20 ações; 1 + 1 + 1 + 4 + 1 + 1 + 4
+ 1 + 3 = 17 telas, as 16 do registro de hoje mais `toc.nuvem` (RF-26). Em produção ficam 5
ações (2 de leitura, 3 mutadoras) e 7 telas.

**2. Invariantes da lista, cada uma com teste.** (a) Toda ação do catálogo pertence a
exatamente um módulo. (b) Toda tela do registro pertence a exatamente um módulo. (c) Toda rota
da aplicação completa pertence a exatamente um módulo, e rota sem módulo derruba o teste, não o
arranque. (d) A aplicação restrita expõe exatamente as rotas dos módulos embarcados. (e) O
catálogo restrito tem exatamente as ações dos módulos embarcados, e o executor recusa, sem
executar, `action_id` fora dele, inclusive o de proposta já gravada. O 012 é método e
documentação, sem rota nem ação, e por isso não aparece na tabela. Condições do
`gate-plan-013` (D-28 e D-31 do plano 013): nem o executor nem a composição têm catálogo
padrão, e o mesmo objeto recortado chega ao executor e aos casos de uso; o registro de telas
que sanitiza o snapshot também é o recortado; e a invariante (d) tem uma lista de referência
versionada das rotas da restrita, para rota nova num módulo embarcado não entrar em silêncio.

**3. O ambiente escolhe a superfície, e a ausência escolhe a restrita.** A superfície
**completa** só existe quando `TOC_AMBIENTE` vale exatamente `desenvolvimento` ou `teste`.
Ausente, vazio, `producao` ou qualquer outro valor, inclusive erro de digitação, monta a
**restrita**. A fábrica de produção já recusa subir com o provedor falso, que só existe nesses
dois ambientes (D-03 do plano); um teste prova que ela monta a restrita, para o acoplamento
ficar escrito e não implícito. Não existe variável que ligue a completa em produção.
Condições do `gate-plan-013` (D-27 do plano 013): "exatamente" é um predicado só, de
comparação exata (sem normalizar maiúsculas nem espaços), usado pela superfície **e** pela
fábrica de identidade, para as duas nunca divergirem; e a fábrica de produção sai com o
código 78 sempre que a superfície for a completa, qualquer que seja o provedor montado.

**Por que desenvolvimento e teste mantêm tudo.** As suítes dos ciclos 004, 005, 008, 009 e 011
e as jornadas vivas exercitam os módulos excluídos. Desmontá-los fora de produção apagaria a
evidência de que o ciclo de correção precisa para partir, e transformaria "fora do ar" em
"fora do teste". O custo é declarado: a CI prova a superfície restrita por um teste próprio
(RF-64), e não pela suíte inteira.

**4. Rotas do subconjunto que herdam defeito de módulo reprovado ficam fechadas.** Duas, e
ambas viram módulo próprio para poderem ficar de fora sem tirar o resto:
- `POST /toc/nc/derivacoes` sai do roteador da nuvem para um roteador próprio. A interface
  deixa de oferecer o botão em produção (RI-05).
- a escrita genérica do núcleo (`POST /toc/projetos`, nós, arestas, lixeira, excluir e
  restaurar) sai do roteador de projetos para um roteador próprio. Em produção fica só listar e
  abrir.

**5. O status de rota excluída é 404, com uma exceção nomeada.** Rota cujo caminho não existe
na aplicação restrita responde 404. Quando o caminho é compartilhado com uma rota de leitura
que ficou (`POST /toc/projetos` ao lado de `GET /toc/projetos`; `DELETE /toc/projetos/{id}` ao
lado de `GET /toc/projetos/{id}`), o FastAPI responde 405, e é o que fica. O teste aceita
`{404, 405}`, imprime as duas contagens e exige zero casos de uso invocados. Ação excluída
chamada em `POST /aph/actions/{action_id}` responde 404 `ACTION_NOT_FOUND` depois da troca,
porque o catálogo base de produção é o recortado (ADR 0019).

**6. As ressalvas dos ciclos sólidos: o que se corrige no 013 e o que fica fechado.** A
proposta abaixo vai ao `gate-plan-013`, que decide item a item.

| Ressalva | Ciclo | Proposta | Requisito |
|---|---|---|---|
| B1: `GET /aph/traco` sem capability e sem caso de uso (`apps/api/src/toc_api/http/aph.py:396-404`) | 006 | **corrigir**: caso de uso de consulta; sem `toc:read` → 403; com `toc:read` só as linhas do próprio usuário; com `toc:write` as do inquilino | RF-68 |
| Confirmar de novo uma proposta terminal duplica o traço (`apps/api/src/toc_api/aplicacao/federacao/acoes.py:450-464`) | 006 | **corrigir**: o traço só sai quando a proposta **se tornou** terminal nesta chamada | RF-69 |
| Exceção fora do domínio deixa a proposta em `executing` (`apps/api/src/toc_api/aplicacao/federacao/acoes.py:198-241`; o executor só captura erro de domínio e três tipos, `apps/api/src/toc_api/infra/federacao/executor.py:215-225`) | 006 | **corrigir**: a proposta conclui `failed`, gravada e com traço, sem detalhe interno no desfecho | RF-70 |
| `context_hash` omitido passa (`apps/api/src/toc_api/dominio/federacao/proposta.py:364-368`) | 006 | **corrigir**: proposta com hash e decisão sem hash tem o mesmo desfecho do hash divergente | RF-71 |
| O grant de embarque não confere o `app_id` (`apps/api/src/toc_api/dominio/federacao/principal.py:137-175`) | 003 | **corrigir**: a mesma conferência de `app_id` da troca (RF-51) vale para o grant | RF-72 |
| Gerar sobrescreve os textos humanos (`apps/api/src/toc_api/dominio/nuvem.py:951-958`: as cinco entidades **e** o racional) | 007 | **corrigir**: a geração só preenche texto vazio, e o resultado diz quantos foram preservados | RF-73 |
| A importação da S&T aceita ciclo e `pai` fora de faixa (`apps/api/src/toc_api/dominio/snt.py:1101-1102`) | 010 | **fechar**: a única entrada é a portabilidade do 011, que não é montada; a validação vai para o ciclo de correção | RF-74 |
| Sessões sem validade nem teto; limite de taxa só em `/aph/actions`; `httpx` bloqueante em rota assíncrona; estados da interface fundidos | 003 | **fora do 013**, declarado: dívida do ciclo de correção | — |
| Validade preguiçosa; decisão não amarrada a quem propôs; `origem` escolhida pelo cliente | 006 | **fora do 013**, declarado | — |
| Autoria de status não persistida; tabela só leitura; reordenar impossível pela interface | 010 | **fora do 013**, declarado: limitação de produto, não caminho de ataque | — |

**7. Os achados do 004 e do 005 que podem atravessar para o subconjunto são medidos, não
supostos.** O 403 sem traço nem log, o isolamento só por inquilino (004) e os eventos de
domínio nunca persistidos (005) são conferidos contra o caminho da NC e da S&T, com
`arquivo:linha` no `qa-report.md`. O que atravessar vai ao gate como risco aceito ou correção,
e não some com o roteador excluído.

**8. Os reprovados ganham um ciclo de correção próprio**, depois do embarque, com a lista da
revisão e as dívidas da tabela acima como entrada. A volta de um módulo a `embarcado` é uma
linha na fonte única, uma tela a mais no manifesto (logo um `manifest_sha256` novo e uma
readmissão) e um ADR que sucede este na parte daquele módulo.

## O que esta decisão contradiz (R5)

- **ADR 0021, decisão 3.** Lá, a lista de exclusão era um arquivo JSON à parte com as quatro
  `toc.snt_*` e o motivo "ciclo 010 não promovido (RN-04)". Aqui, a lista é **derivada** da
  superfície, e as quatro telas da S&T **entram** no manifesto pela decisão do dono,
  condicionadas ao `gate-merge-013`. Os dois ADRs foram ao mesmo gate, o `gate-plan-013`,
  que aceitou o 0021 lido com esta emenda. Enquanto Proposta, o corpo do 0021 ainda podia
  mudar, e mudou no que era preciso para os dois arquivos não se contradizerem: o cabeçalho
  ganhou "Emendado por: ADR 0022 (decisão 1)", e a sabotagem da verificação dele passou a
  ser a da lista derivada. A decisão 3 de lá fica com o texto original, lida com esta emenda.
- **RN-04 da spec 013 e a decisão 6 do ADR 0042 do `ghdaru`** ("o mínimo para embarcar é 003,
  004, 005 e 006"). O subconjunto embarca sem o 004 e o 005 promovidos, e usa o núcleo do 004
  como biblioteca. A divergência é relatada ao hospedeiro por mensagem (P1), com o recorte e a
  contagem nova do catálogo: 5 ações, 2 de leitura, contra as "4 das 20" que o ADR 0042 usou
  para decidir a política por papel. Nada é escrito lá.

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| (a) Corrigir tudo antes de embarcar | Decisão do dono: caminho (b) |
| Tirar só as telas do manifesto | A rota continua aberta; é exatamente o "só cosmético" que a revisão recusou |
| Interruptor por variável, por módulo | Cada variável é uma forma de ligar em produção o que foi reprovado, e o padrão silencioso de `TOC_AMBIENTE` já mostrou o custo (frente 2) |
| Filtrar rotas por um middleware que devolve 404 | A rota continua registrada, aparece no OpenAPI e depende de um filtro que pode ser contornado por ordem de montagem; não montar é mais barato e mais forte |
| Desmontar os módulos excluídos também em desenvolvimento e teste | Apaga a evidência que o ciclo de correção usa (decisão 3) |
| Corrigir a validação da importação da S&T no 013 | A rota só existe pela portabilidade reprovada; corrigir um formato de um importador fechado não reduz risco nenhum em produção |

## Consequências

- O que vai ao ar é o que foi revisto como sólido, e a fronteira é a mesma em três lugares
  (rotas, catálogo, manifesto), por construção e com teste.
- A interface embarcada em produção perde a derivação da nuvem a partir da ARA, a escrita no
  diagrama genérico e as ferramentas reprovadas. O RI-05 esconde a navegação para elas.
- A política por papel do hospedeiro foi decidida olhando 4 ações de leitura em 20; em produção
  serão 2 em 5. A mensagem ao `ghdaru` entrega o número novo.
- O manifesto muda a cada módulo que volta, e cada volta é readmissão.
- Os achados transversais do 004 e do 005 podem pesar no subconjunto; a decisão 7 obriga a
  medida antes do gate de merge.

## Verificação

| O que | Como |
|---|---|
| Invariantes da lista | `pytest -q -k superficie_de_producao` (DoD 28 da spec 013) |
| Rotas excluídas fechadas em produção | `pytest -q -k rotas_excluidas` (DoD 29) |
| Catálogo e despacho recortados | `pytest -q -k catalogo_de_producao` (DoD 30) |
| Manifesto e lista de exclusão derivados | `pytest -q -k manifesto_de_admissao` e `pytest -q -k paridade_de_telas` (DoD 15 e 31) |
| Correções das ressalvas | DoD 32 a 37 da spec 013 |
