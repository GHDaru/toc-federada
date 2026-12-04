# ADR 0017 — O painel de três especialistas decide os gates como delegado do dono, no embarque da TOC no GHDARU App

- **Status**: Aceita
- **Data**: 2026-12-04 · **Ciclo**: 013 (embarque no ghdaru), primeira tarefa, antes do gate do plano
- **Decisor**: o dono (Product Steward), por escrito, nas palavras citadas abaixo. Este registro
  de decisão arquitetural (ADR, do inglês *Architecture Decision Record*) só as registra aqui.
- **Sucede**: nenhum. É a mesma delegação que o hospedeiro registrou nos ADRs 0038 e 0042 de
  `GHDaru/ghdaru`, trazida para este repositório porque a regra de cada repositório vale nele.
- **Princípios tocados**: os **Princípios II e III do método Maestro**. O
  `docs/governance/operating-model.md:200-202` diz que os gates humanos (aprovar a spec, o plano,
  o merge e autorizar deploy ou migração) não são delegáveis a um agente, e o
  `docs/governance/artifacts.md:71` diz que o `TAIL:gate` é sempre do humano. Este ADR lê esses
  textos à luz do `docs/governance/principles.md:29-30`: o responsável humano responde **pela
  política, pelos gates e pelos critérios, não por cada item**. O dono fixou a política (quem
  decide, por qual regra, com que limites) e continua dono dela. Da constituição do projeto:
  nenhum princípio P1–P7 é alterado; o P1 (fronteira de escrita) é cumprido pela autorização
  explícita abaixo.

## Contexto

O dono pediu, em 2026-12-03, que a aplicação TOC fosse integrada ao GHDARU App, em execução
longa, com estas palavras:

> "Toda dúvida chama 3 especialistas, consolide registre em adr e prossiga. Entre em long run.
> integrar na ghdaru app."

Em 2026-12-04, perguntado se autorizava escrever neste repositório, respondeu "Sim, autorizo"
(registro `auth-escrita-toc-federada` em `GHDaru/ghdaru`, `docs/records/decisoes.jsonl`). O
hospedeiro já opera assim desde o ADR 0038 de lá, estendido ao embarque da TOC pelo ADR 0042.

Até aqui, os ciclos 003–012 deste repositório ficaram com construção fechada e **nenhum
promovido**, porque o gate humano não aconteceu. Sem uma regra escrita, o embarque esperaria
indefinidamente pelo mesmo gate.

## Decisão

1. **Os gates de spec, plano e merge dos ciclos deste repositório ligados ao embarque no
   GHDARU App são decididos por um painel de três especialistas em contexto fresco**: segurança,
   método (o guardião do processo) e arquitetura. Cada um vota aprova, aprova com condições ou
   reprova; **2 de 3 decide**. O voto vencido fica registrado junto da decisão.
2. **Quem executa não vota.** O agente que escreveu a spec, o plano ou o código não integra o
   painel do gate do que escreveu.
3. **Cada gate vira uma linha em `docs/records/decisoes.jsonl`** (por `scripts/record-decision.sh`),
   com o placar, os desvios aceitos e as condições.
4. **Ficam fora do painel, sempre com o dono**:
   - o valor concreto da origem de produção (o nome do projeto na Vercel);
   - o deploy, e qualquer ligar de serviço em produção;
   - a migração do banco de produção;
   - segredos, credenciais e permissões de conta;
   - qualquer coisa que custe dinheiro.
5. **O dono pode retomar qualquer gate a qualquer momento**, e a decisão dele prevalece sobre a
   do painel.

## Consequências

- Os ciclos do embarque andam sem esperar o dono a cada gate. Ele recebe as decisões registradas
  e pode reverter qualquer uma.
- O risco é o painel aprovar algo que o dono não aprovaria. Ele fica contido pelos limites do item
  4, pela regra de que quem executa não vota, e pelo registro de cada gate.
- A delegação não vale para ciclos fora do embarque no GHDARU App.
