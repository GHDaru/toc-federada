# Suíte de conformidade executável — Nível 1 (Observador)

> Parte da infraestrutura do [Padrão APH v0.6](../padrao/padrao-aph.md) · 2026-08-05 · specs 026–027 · wire de referência: [Anexo A](../padrao/anexo-a-wire-format.md) (v0.3) · termos no [glossário](https://protocolos-livid.vercel.app/livro/glossario)

**O que é**: um programa que testa **de fora** (caixa-preta, contra uma URL) se uma aplicação cumpre os requisitos do **Nível 1 (Observador)** do Padrão APH — e responde com evidência, não com opinião. A diferença entre o checklist do padrão (§7, autoavaliação) e esta suíte é a mesma entre o manual do Detran e o examinador sentado no carro: aqui, ou a baliza entra, ou não entra.

## Como rodar contra a sua aplicação

```bash
cd conformidade && npm install
node suite.mjs https://sua-app.exemplo.com   # exit 0 = apto nos itens verificáveis
```

Sem perfil, a suíte fala o **canônico**: os paths de referência do [Anexo A §A.2](../padrao/anexo-a-wire-format.md) (`POST /aph/sessions`, `POST .../messages` → SSE, `GET .../events?after=N`, `DELETE .../stream`) e os nomes canônicos do vocabulário. Se o seu alvo usa paths ou nomes próprios — o que o padrão permite (paths são DEVERIA, §A.2; nomes locais são PODE, §A.0/§A.8) —, use um **perfil de adaptação** (adiante). Comentários SSE (linhas começando com `:`, ex.: keepalive) são gramática padrão do transporte e a suíte os ignora, como manda a boa prática.

## Perfis de adaptação (spec 027)

Um perfil é um **dicionário**, não uma isenção: ele traduz *endereço* e *vocabulário* do alvo para o canônico.

```bash
node suite.mjs http://localhost:8000 --perfil perfis/ghdaru.json
```

O que um perfil declara: as **operações** (método + path de cada uma, com `{sessao}` interpolado), os **campos** (nome do identificador de sessão na resposta, do texto e do snapshot no corpo), os **nomes de `kind`** que divergem do canônico (`{"thinking": "thought", "done": "finished"}`), o formato da lista de replay e, opcionalmente, a **autenticação** (login que devolve token). Exemplo real e comentado: [`perfis/ghdaru.json`](https://github.com/GHDaru/protocolos/blob/main/conformidade/perfis/ghdaru.json).

**Credenciais nunca entram no arquivo**: o perfil declara apenas os *nomes* das variáveis de ambiente (`"corpoEnv": {"email": "APH_GHDARU_EMAIL", ...}`); os valores vêm do ambiente e o token obtido não é impresso nem gravado.

### Por que o perfil não vira isenção

Três defesas, e um limite declarado com todas as letras.

1. **Não existe campo de isenção.** Declarar uma operação ausente (`"cancelar": null`) faz o check correspondente **falhar**, nunca ser pulado.
2. **O mapa de nomes é validado na carga.** Traduzir um tipo para o nome de outro tipo canônico (`{"done": "content"}`) ou fundir dois tipos num nome só (`{"done": "thought", "thinking": "thought"}`) é **recusado com erro**. Sem essa guarda — e é assim que ela nasceu, num achado da revisão independente desta spec — uma linha de perfil fazia um alvo *sem terminador* passar como apto: os `content` viravam `done`, e o payload de `done` é permissivo. A garantia era falsa até ser testada; agora o autoteste tenta os dois ataques a cada execução.
3. **Toda tradução aplicada aparece no relatório** (`nomes locais traduzidos pelo perfil: thought→thinking, …`). O perfil é declaração pública, versionada junto do resultado.

**O limite honesto**: um perfil é uma *declaração* de quem conhece o alvo. As defesas acima barram os padrões de lavagem detectáveis de fora, mas um perfil que minta sobre os campos do próprio produto (dizer que `foo` é o campo de risco, via `camposPayload`) é uma **declaração falsa** — mesma classe de mentir na autodeclaração, e sem remédio mecânico possível de fora. O remédio é o de sempre: o artefato fica versionado, revisável e citado no relatório.

O autoteste prova quatro propriedades da camada: que ela *traduz* (um alvo conforme em dialeto local passa 11/11 com o perfil), que ela é *necessária* (o mesmo alvo reprova sem o perfil), que ela *não isenta no eixo das operações* (perfil sem cancelamento derruba o check do APH-1.4) e que ela *não isenta no eixo do vocabulário* (os dois ataques acima são recusados na carga).

## Medições registradas

| Data | Alvo | Resultado |
|---|---|---|
| 2026-08-06 | [ghdaru (laboratório A)](execucoes/2026-08-06-ghdaru.md) | **NÃO APTO** — 8/11 verificados, 1 aviso, 2 falhas (cancelamento ausente; envelope de erro sem código) |

Para ver a suíte passando (e um exemplo executável do Nível 1), rode o **servidor de referência** deste diretório:

```bash
node servidor-referencia.mjs 8080   # Nível 1 em memória, sem LLM
node suite.mjs http://localhost:8080
```

## O que o relatório significa

| Marca | Significado |
|---|---|
| ✅ VERIFICADO | o comportamento foi **exercitado** e está conforme |
| ❌ FALHOU | o comportamento foi exercitado e viola um DEVE — bloqueia a autodeclaração |
| 🟡 AVISO | viola um DEVERIA (ex.: APH-3.5, schema fechado do snapshot) — não bloqueia; justificativa registrada resolve |
| 📋 DECLARADO | requisito real do Nível 1 que **não é observável de fora** — a suíte o lista com o porquê, e a aplicação o autodeclara com evidência (paths, testes próprios) |

A régua da separação é honestidade de método: a suíte **não finge testar** o que a caixa-preta não alcança (sanitização server-side, separação de camadas, registry, normalizador) — ela exercita o observável e nomeia o resto.

## Os 11 checks executáveis

| Check | Requisito | O que exercita |
|---|---|---|
| `superficie-sessao` | §A.2 | criar sessão devolve identificador (`session_id`, ou `id` — renomeação documentada) |
| `transporte-sse` | APH-1.1/A.1 | SSE sobre POST; um JSON completo por frame `data: {json}` |
| `seq-monotonico` | APH-1.2 | `seq` inteiro ≥1, estritamente crescente na sessão |
| `vocabulario-schema` | APH-2.1 | eventos de `kind` conhecido validados contra o **schema real** ([`evento.schema.json`](../padrao/anexo-a-wire-format.md)); `kind` desconhecido é ignorado e reportado — a suíte pratica o APH-2.2 que exige dos outros |
| `terminador` | APH-2.1 | o stream termina com `done` (ou `error`), nunca em silêncio |
| `replay-integral` | APH-1.3 | `?after=0` == stream inteiro; `?after=N` só o que falta; `?after=último` vazio — sem perda nem duplicação |
| `replay-reconexao` | APH-1.3 | derruba a conexão no 1º evento e reconstrói a conversa inteira pelo replay |
| `cancelamento` | APH-1.4 | `DELETE .../stream` no meio do turno → `204` + evento `error` com `STREAM_CANCELLED` no stream **e** no replay |
| `erro-envelope` | APH-1.5/A.7 | sessão inexistente → HTTP 4xx com `{"error":{code,message}}` válido pelo schema, código em maiúsculas estável |
| `snapshot-aceito` | APH-3.2/A.4 | mensagem com snapshot válido é aceita e o turno completa |
| `snapshot-fechado` | APH-3.5 | snapshot com campo `senha_vazada` → rejeição na borda (aceite = 🟡 AVISO, é DEVERIA) |

## Como a suíte prova que ela mesma funciona (autoteste)

O mesmo desenho do [gate de wire](../padrao/anexo-a-wire-format.md) — exemplos válidos aceitos, contraexemplos rejeitados — elevado de mensagens a **comportamento**:

1. A suíte roda contra o **servidor de referência íntegro**: os 11 checks devem passar.
2. Depois roda contra **11 sabotagens** dele — variantes com um defeito deliberado cada (`seq` duplicado, replay que perde evento, cancelamento silencioso, evento malformado, erro sem código, content-type errado, sessão sem identificador, stream sem terminador, servidor que esquece o turno quando o cliente cai, snapshot válido recusado, snapshot furado aceito) — e o autoteste exige que **cada defeito seja detectado pelo check certo, com o status certo**: todo check executável tem ao menos uma sabotagem que o derruba (um check que regredisse para "sempre passa" seria flagrado), e a sabotagem do snapshot furado exercita o caminho 🟡 AVISO de ponta a ponta (o veredito tem de permanecer APTO — DEVERIA não bloqueia).

```bash
node autoteste.mjs   # Gate 3 do CI: roda em todo push
```

Se uma sabotagem passar despercebida, o CI falha: a suíte não pode prometer detecção que não prova.

## Relatório de exemplo (servidor de referência, 2026-08-05)

Saída literal de `node suite.mjs` contra o servidor de referência (linhas DECLARADO omitidas por espaço — são as 12 da lista acima):

```
✅ VERIFICADO  superficie-sessao (A.2) — sessão criada; identificador no campo `session_id`
✅ VERIFICADO  transporte-sse (APH-1.1/A.1) — 4 eventos em frames SSE bem formados
✅ VERIFICADO  seq-monotonico (APH-1.2) — seq 1→4 sem repetição nem regressão
✅ VERIFICADO  vocabulario-schema (APH-2.1) — 4 eventos válidos contra o schema real
✅ VERIFICADO  terminador (APH-2.1) — terminador `done` (com usage)
✅ VERIFICADO  replay-integral (APH-1.3) — replay íntegro (?after=0, ?after=3, ?after=último)
✅ VERIFICADO  replay-reconexao (APH-1.3) — queda após seq 1; replay reconstruiu 7 eventos até `done`
✅ VERIFICADO  cancelamento (APH-1.4) — cancelado no meio do turno; `STREAM_CANCELLED` presente no stream e no replay
✅ VERIFICADO  erro-envelope (APH-1.5/A.7) — HTTP 404 com código estável `SESSION_NOT_FOUND`
✅ VERIFICADO  snapshot-aceito (APH-3.2/A.4) — snapshot conforme §A.4 aceito; turno completo
✅ VERIFICADO  snapshot-fechado (APH-3.5 (DEVERIA)) — rejeitado com HTTP 400 `INVALID_CONTEXT` — o campo desconhecido não viajou
Veredito: APTO nos itens verificáveis — 11/11 verificados; 12 itens a autodeclarar.
```

## Limites declarados (o que esta v1 não é)

- **Não cobre os Níveis 2 e 3** (ações governadas, comandos de UI, federação): exigem catálogo, FSM de proposta e gate humano — próxima fatia, spec própria.
- **Não substitui a autodeclaração**: os 12 itens DECLARADO seguem exigindo evidência da aplicação (o Nível 1 completo = 11 verificados + 12 declarados).
- **Testa o servidor, não o cliente**: metades-cliente do padrão (parser próprio, deduplicação por `seq`, agrupamento no render) estão entre os declarados.
