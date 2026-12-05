# `gate-merge-013` — veredito do painel delegado (ADR 0017)

> Siglas: CI — integração contínua · DoD — Definição de Pronto · APH — Aplicação ↔ Harness.

Data: 2026-12-05. Ponta avaliada: `b3cc897` da branch `claude/013-embarque-no-ghdaru`.
Insumo: [`dossie-gate-merge.md`](dossie-gate-merge.md) e o [`qa-report.md`](qa-report.md) §3i.
Três especialistas em contexto fresco. Quem executou o ciclo não votou.

## Placar: 3 × 0, aprova com condições

| Especialista | Voto | Escopo |
|---|---|---|
| Segurança | aprova com condições | caminho de produção do embarque, credenciais, cópia vendorizada |
| Guardião do processo | aprova com condições | ordem do método, Cauda, evidência das tarefas, destino |
| Arquitetura | aprova com condições | superfície restrita, camadas, subconjunto do ADR 0022 |

Não houve voto vencido.

## O que foi aprovado

- **Destino**: avanço rápido de `claude/toc-federada-roadmap-docs-rbtk5b` (a branch de
  integração, que faz o papel de `dev` — `docs/governance/como-fechar-um-ciclo.md:69-71`) até
  a ponta do 013.
- **Não autoriza a promoção para `main`.** A promoção é outro gate, do dono (`gate-main-<sha>`,
  `scripts/promote-main.sh`). Ela carregaria os ciclos 003–012, que nunca passaram por gate
  de promoção e dos quais seis foram reprovados na revisão (ADR 0022). A linha desse gate tem
  de listar 003–012 com o veredito da revisão e dizer se os leva sem a "Cauda em lote" prevista
  no `gate-spec-013`.
- **Deploy de produção** (Railway e Vercel) só sai da `main` promovida, ou de uma branch que o
  dono nomear expressamente. Sair da branch de integração contornaria o gate de promoção.

## Evidência conferida pelo painel

- CI da ponta `b3cc897` (run 47565561974): `servico`, `interface` e `imagem` verdes;
  `evidencia.sh` com `Portões executados: 21 · verdes: 20 · vermelhos: 1`; o vermelho é o
  `check-caminhos.sh` com `✗ 98 caminho(s)`, nenhuma linha em `specs/013-*`.
- Entre `ae881c1` (CI 47558747853) e `b3cc897` só mudaram documentos e registros.
- O avanço rápido: `git merge-base --is-ancestor origin/claude/toc-federada-roadmap-docs-rbtk5b HEAD` → 0.
- Segurança confirmou no código: comparação exata do ambiente (`ambiente.py:18,23`),
  arranque que sai com 78 (`arranque.py:34,104,122,138-141`), `HOST_BASE_URL` https
  (`admissao.py:172-178`), recusa da chave `hospedeiro:` (`decisao.py:154-165`,
  `acoes.py:660`), `frame-ancestors` único (`vercel.json:7-8`), e os 30 arquivos de
  `vendor/protocolos/` iguais ao `protocolos@04eca6d4`, ignorando o fim de linha.
- Processo conferiu a ordem pelo reflog: `gate-spec-013` → plano → `gate-plan-013` →
  primeiro código; o vermelho da T-27 antes do verde da T-14.

## Desvios aceitos por nome neste gate

1. **DoD 24, DoD 26 (parte) e P-2**: `check-caminhos.sh` vermelho por 98 citações
   `/home/user/<repositório irmão>` anteriores ao 013 (o 013 baixou de 187 para 98, sem
   afrouxar o portão). O painel aceita carregar o vermelho como dívida do ciclo de correção.
2. **P-4**: `check-conformance.sh 013` com os pisos 55 e 61 do método (dívida Dv-3).
3. **T-03**: os cinco portões rodaram depois do `gate-plan-013`, e o aceite era antes. A
   condição de tempo não se recupera; a caixa fica aberta com a anotação. Vai para a retro.
4. **T-17**: a saída do ensaio da 0010 não foi colada (capturada pelo pytest); a prova é por
   asserção e contagem.
5. **T-13, T-30, T-31** ficam abertas, cada uma com o que falta anotado em `tasks.md`.

## Condições

### Antes da promoção para `main` ou do fechamento do ciclo

- **P-C4**: rodar `MAESTRO_MIN_CYCLE_MUTATION=13 MAESTRO_MIN_CYCLE_ABSENCE=13 bash scripts/check-conformance.sh 013`
  depois de escrita a evidência do `TAIL:gate` e colar a saída no `qa-report.md`.
- **P-C5**: revisão fresca do delta `ab5a917..b3cc897` nos portões e na CI, com atenção ao
  `ffe2cc7` (`check-evidencia-colada.sh`), como adendo do `TAIL:review`. Resultado: §Adendo.
- **A-C2**: T-13 — a aptidão de `ConfirmacaoDoHospedeiro` entra no `scripts/evidencia.sh`, ou
  fica como dívida por nome.
- **P-C7**: retro registra o defeito de planejamento da T-03 e a Dv-3.

### Antes do deploy ou de ligar a admissão (não bloqueiam o merge)

- **S-C1**: o `/toc/embarque` (anônimo) e a borda `ghda_` gastam o mesmo contador
  `"global"` (`apps/api/src/toc_api/http/aph.py:211,446`, teto 120/min). Uma rajada anônima de ~2 pedidos/s
  bloqueia todas as ações federadas com 429. Separar os contadores, com teste, **ou** o dono
  aceitar por nome "rota anônima esgota o teto global e bloqueia a borda `ghda_` de todos".
  A dívida "limite por origem global" do checklist §6 descreve isso por baixo.
- **S-C2**: `/docs`, `/docs/oauth2-redirect` e `/redoc` sobem em produção
  (`apps/api/src/toc_api/http/app.py:232-240`). Desligar fora de dev/teste e atualizar
  `rotas_da_superficie_restrita.txt`, ou o dono aceitar por nome.
- **S-C3**: corrigir o `ORIGEM.md`: o fim de linha foi gravado como CRLF e o `SHA256SUMS` é
  dessa forma; a conferência é de integridade, não de procedência.
- **A-C1**: o checklist §3 ganha o item "branch de origem do deploy".
- **RF-61**: `FEDERATION_REMOTE_ACTIONS_ENABLED` não liga antes da resposta do hospedeiro sobre
  amarrar os parâmetros à confirmação humana (L-13, mensagem 008).

### Dívidas para o ciclo de correção (A-C3)

- (a) A aptidão de `ConfirmacaoDoHospedeiro` não pega importação com outro nome,
  `dataclasses.replace` nem `copy`; `DecisaoHumana.reidratada` (`decisao.py:104-107`) é uma
  segunda porta para a mesma prova, sem aptidão que restrinja o chamador.
- (b) A borda usa o pool padrão do anyio (40), o mesmo do `/saude`, healthcheck do Railway.
  Falta um `CapacityLimiter` próprio.
- (c) O executor instancia os casos de uso de módulos excluídos em qualquer superfície
  (`executor.py:100-206`); a defesa é uma guarda só (`:213`).

## Adendo do `TAIL:review`: revisão fresca do delta `ab5a917..b3cc897` (P-C5)

Revisor em contexto fresco, só leitura, sobre portões, scripts e CI. Veredito: **aprova com
ressalvas**. Nenhuma mudança deixa um portão verde sem medir o que media antes. Confirmado:

- número errado com insumo presente ainda reprova (`exit=1`);
- insumo dentro do repositório é recusado, relativo ou absoluto;
- a contagem de não mensuráveis aparece na linha que o `evidencia.sh` cola (CI: 28/33, 5 ∅);
- `sha256sum -c --strict` derruba a CI com um arquivo adulterado em `vendor/protocolos/`;
  `git archive 04eca6d4` do clone local dá 30 arquivos e 0 divergências;
- a conformidade APH mede contra o PostgreSQL, sem pular (`11/11 verificados`);
- `check-rounds.sh` não mudou; a dependência externa foi para prosa, legítimo.

Ressalvas:

- **R1 (média) — corrigida antes do merge.** O `check-evidencia-colada.sh` não ligava o
  insumo declarado ao `comando`: uma afirmação interna com `insumos: ["/nao-existe-xyz"]`
  saía "não mensurável" e o número errado passava (teste do revisor, `exit=0`). Agora um
  insumo ausente que não aparece no comando é recusado, com a sabotagem
  `insumo-ficticio-cala-afirmacao-interna` (81 mutações no README).
- **R2 (baixa, por raciocínio)**: `realpath` segue os symlinks versionados de `tools/aph/`,
  que apontam para fora; um insumo por eles seria tido como externo. Dívida.
- **R3 (baixa)**: `sha256sum -c` não acusa arquivo **a mais** em `vendor/protocolos/`, e o
  glob de `check-manifesto.sh:67` o carregaria. Dívida, junto com a S-C3.
- **R4 (baixa)**: `Depende de` do round 013 (`docs/produto/rounds.md:327`) omite o 004, que o
  ADR 0022 embarca como `projetos_leitura`. Dívida.
- As 5 afirmações da linhagem nunca são medidas na CI; antes também não mediam (devolviam 0
  sobre diretório inexistente). Só existem na máquina de quem mediu.
