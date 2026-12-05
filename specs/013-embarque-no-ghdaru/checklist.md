# Checklist 013 — Embarque no GHDARU App

> Siglas: TOC — Teoria das Restrições · APH — Aplicação ↔ Harness · ADR — Architecture
> Decision Record (Registro de Decisão Arquitetural) · CSP — Content Security Policy · CORS —
> Cross-Origin Resource Sharing · CI — integração contínua · DoD — Definition of Done
> (Definição de Pronto) · PSL — Public Suffix List · eTLD+1 — *effective Top-Level Domain plus
> one* · RF/RNF/RN — requisitos da spec 013 · S&T — Estratégia e Táticas · SSE — Server-Sent
> Events · TTL — Time To Live (tempo de vida)

- **Para que serve**: a lista que o **operador** (o dono) percorre antes de admitir e
  embarcar a TOC em produção, no ciclo infra posterior, e que o `TAIL:gate` deste ciclo lê
  para saber o que ficou pronto do nosso lado e o que é do dono. Não duplica a DoD: cada
  linha aponta para a linha da DoD (ou para o artefato) que a prova.
- **Como se lê**: "Lado" diz quem faz. "Prova" diz onde está a evidência. Nenhuma caixa se
  marca antes de a evidência existir no `qa-report.md` (regra R1).

## 1. As sete condições de segurança do ADR 0042 do hospedeiro

| # | Condição | Lado | Prova | Feito |
|---|---|---|---|---|
| C1 | `TOC_AMBIENTE` explícito; o arranque recusa o provedor falso **e** a superfície completa (D-27); 401 ao token fixo em produção | TOC | DoD 5, 6 e 7; a linha "Predicado único e arranque" da verificação do `plan.md` | ☑ lado TOC (`qa-report.md` §3i.4: DoD 5–7, P-7) |
| C2 | a `ghd_` só em `TOC_APP_CREDENTIAL`, nunca em `VITE_*`; reemitida a cada readmissão | TOC (varredura) + dono (reemissão) | DoD 25; a reemissão é operação do dono | ☑ lado TOC (DoD 25, §3i.4); ☐ reemissão: dono |
| C3 | escopos = `capabilities_required` (`toc:read`, `toc:write`) | TOC declara; o dono concede | DoD 13 | ☑ declarado (DoD 13, §3i.4); ☐ concessão: dono |
| C4 | todo `risk: confirm` nasce `action_proposal`; `permission="ask"` no hospedeiro; ações remotas só depois da 088b | TOC e hospedeiro | DoD 21 (o nosso lado); §3 abaixo (o do hospedeiro) | ☑ lado TOC (DoD 21, §3i.4); ☐ hospedeiro (§3) |
| C5 | CSP `frame-ancestors` com a origem do hospedeiro, em descritor versionado; nenhum CORS aberto | TOC | DoD 10 e 11 | ☑ (DoD 10 e 11, §3i.4) |
| C6 | réplica única dos dois lados enquanto grant e sessão viverem em memória | TOC (`railway.json`) + hospedeiro | DoD 9 | ☑ lado TOC (DoD 9, §3i.4); ☐ hospedeiro |
| C7 | A3 resolvido antes de snapshot federado no contexto | hospedeiro | fora deste ciclo (INT-06) | n/a: lado do hospedeiro |

## 2. As três obrigações da app no roteiro de admissão do hospedeiro (F-11)

Antes de ligar as ações remotas, o operador confere, do lado da TOC:

| # | Obrigação | Prova do nosso lado | Feito |
|---|---|---|---|
| O1 | a app **troca** a credencial antes de agir | DoD 16 (introspecção chamada antes de qualquer caso de uso; nenhum caso de uso nos 401) | ☑ (DoD 16, §3i.4) |
| O2 | a app recusa com **401** quando o `action_id` trocado difere do caminho | DoD 16 e 19 | ☑ (DoD 16 e 19, §3i.4) |
| O3 | a app responde **403** a quem não pode | DoD 19 | ☑ (DoD 19, §3i.4) |

## 3. Interruptores e passos que são do dono (fora do painel, ADR 0017 item 4)

- [ ] **`FEDERATION_REMOTE_ACTIONS_ENABLED` NÃO liga para a TOC no hospedeiro antes do
      aceite em produção do ciclo infra posterior** (RF-61). Ligar antes expõe ao chat uma
      aplicação cuja admissão e cujo deploy ainda não foram aceitos.
- [ ] O dono decide a origem de produção, reserva o nome do projeto na Vercel e muda
      deploy/producao.json de `estado: sugerido` para `estado: decidido-pelo-dono`, com linha
      em `docs/records/decisoes.jsonl` (ADR 0020, decisão 3). Só então o manifesto de admissão
      é produzido em modo `--admissao` e o `vercel.json` é regerado.
- [ ] O dono cria o serviço no Railway a partir do `railway.json` versionado e informa o
      domínio da API; o `vercel.json` é regerado com ele.
- [ ] O dono cadastra os segredos (`TOC_APP_CREDENTIAL`, `DATABASE_URL`) e
      `TOC_AMBIENTE=producao` no Railway, e `VITE_GHD_HOST_ORIGIN` na Vercel. Nenhum deles
      passa por agente. `TOC_AMBIENTE` com qualquer valor fora de exatamente `desenvolvimento`
      e `teste` (sem normalizar maiúsculas nem espaços, D-27) monta a superfície restrita do
      ADR 0022; a fábrica de produção recusa os dois e sai com o código 78.
- [ ] **Aceite pós-deploy, primeiro item do roteiro do ciclo infra** (G-3 do `plan.md`): a
      reescrita externa da Vercel preserva `Authorization` e o `has` de host casa; **e** o fluxo
      SSE (Server-Sent Events) de `GET /aph/sessions/{sessao_id}/events` atravessa a reescrita
      sem cortar por tempo-limite nem bufferizar: os eventos de um turno real chegam em ordem e
      antes do fim do turno (nota de arquitetura do `gate-plan-013`).

O leitor de `ai_actions` (A3) e as chaves `FEDERATION_*` são do hospedeiro: deste lado não
há nada a fazer, e escrever lá é proibido sem pedido explícito (P1).

## 4. Migração de produção (raia infra, `[DÚVIDA] 4`)

A migração `0010_decisao_humana_e_hash_no_traco` (aditiva; [`data-model.md`](data-model.md) §3)
no Neon de produção é **manual, do dono**, no ciclo infra posterior:

- [ ] **branch do Neon** criado antes (backup por cópia);
- [ ] `scripts/ensaio-de-restauracao.sh` verde no mesmo dia (L-09);
- [ ] `alembic upgrade head` aplicado **no branch** primeiro, com o `/saude` e a fumaça contra ele;
- [ ] rollback documentado e à mão: voltar ao branch anterior, **ou** exportar `decisor_id`,
      `via_da_decisao` e `params_sha256` e então `alembic downgrade 0009`;
- [ ] aprovação explícita do dono registrada em `docs/records/decisoes.jsonl`.

Nenhum agente aplica migração fora da CI e do desenvolvimento local.

## 5. Antes de o manifesto circular

- [ ] A superfície de produção do ADR 0022 é a que vai circular: o manifesto gerado tem as 7
      telas e as 5 ações dos módulos embarcados, e a lista de exclusão derivada tem as 10 telas
      dos módulos excluídos, cada uma com o motivo do módulo (DoD 31). Módulo que voltar a
      `embarcado` depois do ciclo de correção muda o manifesto e exige readmissão.
- [ ] As quatro telas da S&T entram no manifesto pela decisão do dono (caminho b), e só
      depois do `gate-merge-013` (RF-27).
- [ ] O manifesto gerado em modo `--admissao` passou em `scripts/check-manifesto.sh` **e** no
      validador do hospedeiro, com a saída e o commit lido colados (DoD 13 e 14).
- [ ] A origem do manifesto tem eTLD+1 distinto de `ghdaru.com.br` pela PSL completa (DoD 12).
- [ ] A `url` de embarque não está sob `/toc/` e carrega `?embarcado=1` (RF-58).
- [x] A mensagem ao `ghdaru` sobre o embarque pelo subconjunto (divergência com a decisão 6
      do ADR 0042 e catálogo de produção com 5 ações) está em `mensagens/` (RF-76):
      `mensagens/010-para-ghdaru-embarque-pelo-subconjunto.md`.
- [ ] **Bloqueante, do dono** (condição M3 do `gate-plan-013`): o hospedeiro **respondeu** à
  mensagem do RF-76 (`mensagens/010-para-ghdaru-embarque-pelo-subconjunto.md`) antes da
  admissão, e a resposta está registrada (o arquivo da resposta ou
  a linha em `docs/records/decisoes.jsonl`, com a data). Sem resposta, não há admissão: a
  divergência com a decisão 6 do ADR 0042 de lá é do hospedeiro decidir, não nossa.

## 6. Riscos residuais que o operador precisa conhecer

**Dívidas do caminho de produção — bloqueiam o deploy até o aceite do dono, por nome**
(condição S5 do `gate-plan-013`, D-32 do `plan.md`). O painel **não** as aceita: cada item
abaixo só se marca com o nome do dono e a data, depois de a T-52 colar o `arquivo:linha` no
`qa-report.md`. As descrições são os achados do painel; a medida da T-52 confirma cada uma ou
a tira da lista, dizendo por quê (R1).

Medidas na T-52 no commit `ab5a917` (`qa-report.md` §3g.2, com o comando que achou cada
uma):

- [x] **Sessões sem TTL nem teto**: as sessões de aplicação e de conversa vivem em memória
      sem expiração nem limite de quantidade
      (`apps/api/src/toc_api/infra/federacao/memoria.py:53`, `:57`, `:243`, `:246`).
      Aceito por: o dono (Darú), em 2026-12-05 ("Aceito por e pode copiar os schemas").
- **`POST /toc/embarque` sem limite de taxa** — **corrigida** pela Cauda (TAIL:security S-2,
  commit `6373255`; o teto global em `apps/api/src/toc_api/http/aph.py:211`). Sai da lista.
- [x] **Decisão não amarrada a quem propôs**: qualquer principal do inquilino com a
      capability decide a proposta de outro (`apps/api/src/toc_api/http/aph.py:356-382`,
      `apps/api/src/toc_api/aplicacao/federacao/acoes.py:662`,
      `apps/api/src/toc_api/infra/federacao/repositorio_sql.py:203-207`).
      Aceito por: o dono (Darú), em 2026-12-05 ("Aceito por e pode copiar os schemas").
- [x] **O limitador nunca poda as chaves vazias**: `_marcas`
      (`apps/api/src/toc_api/infra/federacao/limitador.py:28`, `:41`) cresce com cada chave de
      origem nova, e a memória só volta no reinício. Aceito por: o dono (Darú), em 2026-12-05 ("Aceito por e pode copiar os schemas").
- [x] **Limite por origem, na prática, global atrás do proxy**: a chave é
      `request.client.host` (`apps/api/src/toc_api/http/aph.py:449-450`), e o `uvicorn` sobe
      sem `--proxy-headers`/`--forwarded-allow-ips` (`apps/api/Dockerfile:30`,
      `railway.json:8`): todo pedido parece vir do proxy da plataforma, e o limite de uma
      origem vira o de todas. Aceito por: o dono (Darú), em 2026-12-05 ("Aceito por e pode copiar os schemas").
- [x] **`origem` escolhida pelo cliente em `/toc/propostas`**: `humano`/`ia` vem do corpo
      (`apps/api/src/toc_api/http/roteadores/propostas.py:100`,
      `apps/api/src/toc_api/http/esquemas.py:887`). Aceito por: o dono (Darú), em 2026-12-05 ("Aceito por e pode copiar os schemas").
- [x] **`/saude` expõe host e nome do banco**: `url_redigida` tira a credencial, não o host
      nem o nome (`apps/api/src/toc_api/http/app.py:156`). Aceito por: o dono (Darú), em 2026-12-05 ("Aceito por e pode copiar os schemas").
- [x] **A varredura do bundle só acha nomes `VITE_*CREDENTIAL` e formas `ghd_`/`ghda_`**:
      segredo de outra forma ou com outro nome passa (`.github/workflows/ci.yml:132-135`).
      Aceito por: o dono (Darú), em 2026-12-05 ("Aceito por e pode copiar os schemas").
- [x] **Imagem base e `uv` fixados por tag, não por digest**: `python:3.12-slim`
      (`apps/api/Dockerfile:11`) e `uv==0.10.9` por `pip`, sem hash (`apps/api/Dockerfile:18`).
      Aceito por: o dono (Darú), em 2026-12-05 ("Aceito por e pode copiar os schemas").

Os achados do 004 e do 005 que **atravessam** para o subconjunto (RF-75, T-45 (1); medida em
`qa-report.md` §3g.1) — riscos a aceitar por nome no `gate-merge-013`:

- [x] **403 sem traço nem log nas rotas HTTP da NC e da S&T** (004): a recusa de capability
      sai antes do span do caso de uso
      (`apps/api/src/toc_api/aplicacao/governanca.py:491`) e o tratador não loga
      (`apps/api/src/toc_api/http/erros.py:164-170`). Pela borda federada não atravessa.
      Aceito por: o dono (Darú), em 2026-12-05 ("Aceito por e pode copiar os schemas").
- [x] **Isolamento só por inquilino na NC e na S&T** (004): a leitura filtra `tenant_id`, não
      o usuário (`apps/api/src/toc_api/infra/persistencia/repositorio_projetos.py:535-541`).
      Aceito por: o dono (Darú), em 2026-12-05 ("Aceito por e pode copiar os schemas").
- [x] **Eventos de domínio da NC e da S&T não persistidos** (005): sem tabela de eventos, e o
      carregamento os zera (`apps/api/src/toc_api/infra/persistencia/repositorio_projetos.py:177`);
      a proveniência da geração fica só no traço da proposta. Aceito por: o dono (Darú), em 2026-12-05 ("Aceito por e pode copiar os schemas").
- [x] **Correções que viraram dívida pela ordem de corte** (se o apetite estourou depois do
      item (3) do "Sai primeiro": D-20, depois D-24, depois D-21), cada uma com o teste que a
      reproduz. `n/a: nenhuma saiu` — D-20 (T-39), D-24 (T-42, completada na Cauda R-4) e
      D-21 (T-40, PostgreSQL na CI 47558747853) entregues; `qa-report.md` §3i.6.

**Os demais riscos residuais**, que o operador conhece e não bloqueiam:

- [ ] **Parâmetros não amarrados pela credencial** (L-13, ADR 0018 decisão 5): o traço guarda
      o hash dos parâmetros executados; a sugestão de amarrar o hash na troca foi enviada ao
      `ghdaru` em `mensagens/`.
- [ ] **Domínio direto do Railway é público** (L-14): o que o protege é a autenticação da borda.
      O limite por origem de rede é fraco atrás da Vercel; valem o teto global e o limite por
      inquilino (ADR 0020, decisão 7).
- [ ] **Uma réplica e um worker** (L-10): qualquer escala é ciclo novo.
- [ ] **Texto real de usuários em produção** (L-09): a política de dado real em produção não
      nasce aqui.
- [ ] **O subconjunto usa o núcleo do ciclo 004 como biblioteca** (L-15, ADR 0022 decisão 7):
      os achados do 004 e do 005 que atravessam para a Nuvem de Conflito e a S&T estão medidos
      no `qa-report.md`, cada um corrigido ou aceito como risco no gate (DoD 38).
- [ ] **Proposta em `executing` depois de queda do processo** (RF-70): a correção cobre a
      exceção dentro do processo; a queda entre a reserva e o desfecho continua deixando a
      proposta em `executing`, e a reconciliação é do ciclo de correção.
