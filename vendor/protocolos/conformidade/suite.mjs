// Suíte de conformidade executável do Padrão APH — Nível 1 (Observador). Spec 026.
// Testa DE FORA (caixa-preta) uma aplicação na superfície HTTP de referência do
// Anexo A (§A.2) e emite um relatório por requisito:
//   ✅ VERIFICADO  — o comportamento foi exercitado e está conforme
//   ❌ FALHOU      — o comportamento foi exercitado e viola um DEVE
//   🟡 AVISO       — viola um DEVERIA (não bloqueia; justificativa registrada resolve)
//   📋 DECLARADO   — requisito real do Nível 1 que não é observável de fora
//                    (autodeclaração com evidência — a suíte lista, não finge testar)
// Os eventos são validados contra os SCHEMAS REAIS do Anexo A (padrao/schemas/).
//
// Uso: node suite.mjs <url-base> [--perfil perfis/x.json]
// Programático: import { rodarSuite } from "./suite.mjs"; await rodarSuite(url, {perfil})
//
// PERFIL DE ADAPTAÇÃO (spec 027): o padrão permite paths (DEVERIA, §A.2) e nomes
// locais (PODE, §A.0/§A.8). Um perfil traduz **endereço e vocabulário** do alvo
// para o canônico — é dicionário, não isenção. Três defesas sustentam isso:
//   1. não existe campo de isenção: declarar uma operação ausente (`null`) faz o
//      check FALHAR, jamais ser pulado (`exigirOperacao`);
//   2. o mapa de nomes é validado na carga (`validarKinds`): roubar o nome de um
//      tipo canônico ou fundir dois tipos num nome só é recusado com erro — sem
//      isso, `{"done": "content"}` faria um alvo sem terminador passar;
//   3. toda tradução aplicada é impressa no relatório — o perfil é declaração
//      pública e auditável, versionada junto do resultado.
// Limite honesto: o perfil é uma DECLARAÇÃO de quem conhece o alvo. As defesas
// acima barram os padrões de lavagem detectáveis de fora; um perfil que afirme
// falsidades sobre campos do próprio produto (via `camposPayload`) é uma
// declaração falsa — a mesma classe da autodeclaração mentirosa, e o remédio é o
// mesmo: o artefato fica versionado, revisável e citado no relatório.

import { readFileSync, readdirSync } from "node:fs";
import { dirname, resolve, join } from "node:path";
import { fileURLToPath } from "node:url";
import Ajv2020 from "ajv/dist/2020.js";
import addFormats from "ajv-formats";

const DIR_SCHEMAS = resolve(dirname(fileURLToPath(import.meta.url)), "../padrao/schemas");
const ajv = new Ajv2020.default({ strict: false, allErrors: true });
addFormats.default(ajv);
for (const f of readdirSync(DIR_SCHEMAS).filter((f) => f.endsWith(".schema.json"))) {
  ajv.addSchema(JSON.parse(readFileSync(join(DIR_SCHEMAS, f), "utf8")), f);
}
const validaEvento = ajv.getSchema("evento.schema.json");
const validaErro = ajv.getSchema("erro.schema.json");
const KINDS_CONHECIDOS = new Set(
  JSON.parse(readFileSync(join(DIR_SCHEMAS, "evento.schema.json"), "utf8")).properties.kind.enum
);

const SNAPSHOT_VALIDO = { screen: { id: "tela_projetos", route: "/projetos", title: "Projetos" } };
const SNAPSHOT_VAZADO = { ...SNAPSHOT_VALIDO, senha_vazada: "hunter2" };

// ---- perfil de adaptação ----------------------------------------------------

export const PERFIL_CANONICO = {
  nome: "canônico (Anexo A §A.2)",
  operacoes: {
    criarSessao: { metodo: "POST", path: "/aph/sessions", corpo: {} },
    enviarMensagem: { metodo: "POST", path: "/aph/sessions/{sessao}/messages" },
    replay: { metodo: "GET", path: "/aph/sessions/{sessao}/events", paramAfter: "after" },
    cancelar: { metodo: "DELETE", path: "/aph/sessions/{sessao}/stream" },
  },
  campos: { sessaoId: ["session_id", "id"], texto: "text", snapshot: "snapshot" },
  kinds: {},          // canônico -> local (só o que diverge; ex.: {done: "finished"})
  camposPayload: {},  // kind canônico -> { campoCanônico: campoLocal }
  listaReplay: null,  // null = array JSON puro; string = nome do campo que embrulha
  cabecalhosEnv: {},  // { Authorization: "APH_TOKEN" } — valor vem do ambiente, nunca do arquivo
};

// Padrões de lavagem detectáveis no mapa de nomes — rejeitados na carga, com erro.
// Sem estas guardas, `{"done": "content"}` faria um alvo SEM terminador passar
// (os `content` viravam `done`, e o payload de `done` é permissivo): o perfil
// viraria isenção. Achado da revisão independente da spec 027.
function validarKinds(kinds) {
  const usados = new Map();
  for (const [canon, local] of Object.entries(kinds)) {
    if (typeof local !== "string" || !local)
      throw new Error(`perfil inválido: kinds.${canon} deve ser um nome local não vazio`);
    // (a) roubo de nome: o nome local é um kind canônico DIFERENTE do que ele traduz
    if (KINDS_CONHECIDOS.has(local) && local !== canon)
      throw new Error(`perfil inválido: kinds.${canon} = "${local}" — "${local}" já é um tipo canônico do padrão; traduzir um tipo para o nome de outro mascararia o vocabulário (lavagem de conformidade)`);
    // (b) fusão: dois tipos canônicos disputando o mesmo nome local
    if (usados.has(local))
      throw new Error(`perfil inválido: "${local}" traduz ao mesmo tempo ${usados.get(local)} e ${canon} — um nome local não pode significar dois tipos (a fusão apagaria a distinção que o check verifica)`);
    usados.set(local, canon);
  }
}

// Funde perfil parcial sobre o canônico (o parcial só declara o que diverge).
export function carregarPerfil(parcial = {}) {
  const p = {
    ...PERFIL_CANONICO, ...parcial,
    operacoes: { ...PERFIL_CANONICO.operacoes, ...(parcial.operacoes || {}) },
    campos: { ...PERFIL_CANONICO.campos, ...(parcial.campos || {}) },
    kinds: { ...PERFIL_CANONICO.kinds, ...(parcial.kinds || {}) },
    camposPayload: { ...PERFIL_CANONICO.camposPayload, ...(parcial.camposPayload || {}) },
    cabecalhosEnv: { ...PERFIL_CANONICO.cabecalhosEnv, ...(parcial.cabecalhosEnv || {}) },
  };
  validarKinds(p.kinds);
  p.kindsReverso = Object.fromEntries(Object.entries(p.kinds).map(([canon, local]) => [local, canon]));
  p.cabecalhos = {};
  for (const [header, envVar] of Object.entries(p.cabecalhosEnv)) {
    const valor = process.env[envVar];
    if (valor) p.cabecalhos[header] = valor;
    else p.avisoCredencial = `variável de ambiente ${envVar} não definida (header ${header} não enviado)`;
  }
  return p;
}

// Traduz um evento do vocabulário local para o canônico (kind + campos de payload).
function canonizar(evento, perfil) {
  if (!evento || typeof evento !== "object") return evento;
  const kind = perfil.kindsReverso[evento.kind] ?? evento.kind;
  const renomes = perfil.camposPayload[kind];
  let payload = evento.payload;
  if (renomes && payload && typeof payload === "object") {
    payload = { ...payload };
    for (const [canon, local] of Object.entries(renomes)) {
      if (local in payload) { payload[canon] = payload[local]; delete payload[local]; }
    }
  }
  return { ...evento, kind, payload };
}

// ---- infraestrutura HTTP/SSE ------------------------------------------------

const url = (base, op, sessao) => base + op.path.replace("{sessao}", encodeURIComponent(sessao ?? ""));
const cabecalhos = (perfil, extra = {}) => ({ "content-type": "application/json", ...perfil.cabecalhos, ...extra });

// Operação declarada ausente no perfil: erro explícito (o check falha; nunca pula).
function exigirOperacao(perfil, nome) {
  const op = perfil.operacoes[nome];
  if (!op) throw new Error(`operação "${nome}" declarada AUSENTE no perfil ${perfil.nome} — lacuna do alvo, não isenção`);
  return op;
}

async function criarSessao(base, perfil) {
  const op = exigirOperacao(perfil, "criarSessao");
  const res = await fetch(url(base, op), {
    method: op.metodo, headers: cabecalhos(perfil), body: JSON.stringify(op.corpo ?? {}),
  });
  if (!res.ok) throw new Error(`criar sessão: HTTP ${res.status}`);
  const corpo = await res.json();
  const nomes = [].concat(perfil.campos.sessaoId);
  const campo = nomes.find((n) => corpo?.[n] != null);
  if (!campo) throw new Error(`criar sessão: resposta sem ${nomes.join("/")}: ${JSON.stringify(corpo)}`);
  return { id: corpo[campo], campo };
}

// Consome o stream SSE de uma mensagem. abortarApos=N derruba a conexão após N eventos.
async function enviarMensagem(base, sessao, { texto, snapshot }, { abortarApos = null, perfil } = {}) {
  const op = exigirOperacao(perfil, "enviarMensagem");
  const corpo = { [perfil.campos.texto]: texto };
  if (snapshot !== undefined) corpo[perfil.campos.snapshot] = snapshot;
  const ctrl = new AbortController();
  const res = await fetch(url(base, op, sessao), {
    method: op.metodo, headers: cabecalhos(perfil),
    body: JSON.stringify(corpo), signal: ctrl.signal,
  });
  const contentType = res.headers.get("content-type") || "";
  if (!res.ok) {
    let erroHttp = null;
    try { erroHttp = await res.json(); } catch { /* corpo não-JSON: fica null */ }
    return { status: res.status, contentType, eventos: [], framesInvalidos: [], erroHttp, abortado: false };
  }
  const eventos = [], framesInvalidos = [];
  let abortado = false;
  try {
    const dec = new TextDecoder();
    let buf = "";
    for await (const chunk of res.body) {
      buf += dec.decode(chunk, { stream: true });
      let i;
      while ((i = buf.indexOf("\n\n")) >= 0) {
        const frame = buf.slice(0, i).trim();
        buf = buf.slice(i + 2);
        if (!frame) continue;
        // gramática SSE: linhas `data:` carregam o evento; linhas `:` são
        // comentário/keepalive (padrão SSE — ignoradas, nunca reprovadas)
        const linhas = frame.split("\n");
        const dados = linhas.filter((l) => l.startsWith("data:")).map((l) => l.replace(/^data: ?/, "")).join("\n");
        if (!dados) {
          if (!linhas.every((l) => l.startsWith(":") || l.trim() === "")) framesInvalidos.push(frame);
          continue;
        }
        try { eventos.push(canonizar(JSON.parse(dados), perfil)); }
        catch { framesInvalidos.push(frame); }
        if (abortarApos !== null && eventos.length >= abortarApos) {
          abortado = true;
          ctrl.abort();
          return { status: res.status, contentType, eventos, framesInvalidos, erroHttp: null, abortado };
        }
      }
    }
  } catch (e) {
    if (!abortado && e.name !== "AbortError") throw e;
  }
  return { status: res.status, contentType, eventos, framesInvalidos, erroHttp: null, abortado };
}

async function replay(base, sessao, after, perfil) {
  const op = exigirOperacao(perfil, "replay");
  const alvo = new URL(url(base, op, sessao));
  alvo.searchParams.set(op.paramAfter ?? "after", String(after));
  const res = await fetch(alvo, { headers: perfil.cabecalhos });
  if (!res.ok) throw new Error(`replay: HTTP ${res.status}`);
  const corpo = await res.json();
  const lista = perfil.listaReplay ? corpo?.[perfil.listaReplay] : corpo;
  if (!Array.isArray(lista)) throw new Error(`replay: resposta não é lista de eventos: ${JSON.stringify(corpo).slice(0, 120)}`);
  return lista.map((e) => canonizar(e, perfil));
}

const pausa = (ms) => new Promise((r) => setTimeout(r, ms));

// Espera o log da sessão terminar (done/error no fim), via replay. Para o caso de
// reconexão: o servidor continua emitindo depois que o cliente derrubou a conexão.
async function esperarFimPorReplay(base, sessao, perfil, { timeoutMs = 10000 } = {}) {
  const inicio = performance.now();
  for (;;) {
    const log = await replay(base, sessao, 0, perfil);
    const ultimo = log[log.length - 1];
    if (ultimo && (ultimo.kind === "done" || ultimo.kind === "error")) return log;
    if (performance.now() - inicio > timeoutMs) throw new Error("timeout esperando done/error no replay");
    await pausa(100);
  }
}

// Serialização estável (chaves ordenadas): comparar stream × replay não pode
// falhar só porque o alvo emitiu as mesmas chaves em outra ordem.
function estavel(v) {
  if (Array.isArray(v)) return `[${v.map(estavel).join(",")}]`;
  if (v && typeof v === "object")
    return `{${Object.keys(v).sort().map((k) => `${JSON.stringify(k)}:${estavel(v[k])}`).join(",")}}`;
  return JSON.stringify(v);
}

const seqs = (evs) => evs.map((e) => e.seq);
const monotonico = (evs) => seqs(evs).every((s, i, a) => Number.isInteger(s) && s >= 1 && (i === 0 || s > a[i - 1]));

// ---- checks executáveis -----------------------------------------------------
// Cada check devolve { status: "ok" | "falha" | "aviso", detalhe }.

const CHECKS = [
  {
    id: "superficie-sessao", aph: "A.2",
    titulo: "Criar sessão devolve identificador",
    async run(ctx) {
      const { campo } = await criarSessao(ctx.base, ctx.perfil);
      return { status: "ok", detalhe: `sessão criada; identificador no campo \`${campo}\`` };
    },
  },
  {
    id: "transporte-sse", aph: "APH-1.1/A.1",
    titulo: "Resposta em SSE sobre POST, um JSON completo por frame",
    async run(ctx) {
      const { contentType, eventos, framesInvalidos } = ctx.turnoBase;
      if (!contentType.startsWith("text/event-stream"))
        return { status: "falha", detalhe: `Content-Type "${contentType}" (esperado text/event-stream)` };
      if (framesInvalidos.length)
        return { status: "falha", detalhe: `${framesInvalidos.length} frame(s) fora do formato \`data: {json}\`` };
      if (!eventos.length) return { status: "falha", detalhe: "stream sem eventos" };
      return { status: "ok", detalhe: `${eventos.length} eventos em frames SSE bem formados` };
    },
  },
  {
    id: "seq-monotonico", aph: "APH-1.2",
    titulo: "seq inteiro ≥1, estritamente crescente por sessão",
    async run(ctx) {
      const evs = ctx.turnoBase.eventos;
      if (!monotonico(evs))
        return { status: "falha", detalhe: `sequência violada: [${seqs(evs).join(", ")}]` };
      return { status: "ok", detalhe: `seq ${seqs(evs)[0]}→${seqs(evs).at(-1)} sem repetição nem regressão` };
    },
  },
  {
    id: "vocabulario-schema", aph: "APH-2.1",
    titulo: "Eventos de kind conhecido validam contra evento.schema.json",
    async run(ctx) {
      const evs = ctx.turnoBase.eventos;
      const desconhecidos = evs.filter((e) => !KINDS_CONHECIDOS.has(e.kind));
      const invalidos = evs.filter((e) => KINDS_CONHECIDOS.has(e.kind) && !validaEvento(e));
      if (invalidos.length)
        return { status: "falha", detalhe: `${invalidos.length} evento(s) reprovado(s) pelo schema; primeiro: ${JSON.stringify(invalidos[0])}` };
      const nota = desconhecidos.length
        ? `; ${desconhecidos.length} kind(s) desconhecido(s) ignorados (APH-2.2): ${[...new Set(desconhecidos.map((e) => e.kind))].join(", ")}`
        : "";
      const traduzidos = Object.entries(ctx.perfil.kinds);
      const notaPerfil = traduzidos.length
        ? `; nomes locais traduzidos pelo perfil: ${traduzidos.map(([c, l]) => `${l}→${c}`).join(", ")}`
        : "";
      return { status: "ok", detalhe: `${evs.length - desconhecidos.length} eventos válidos contra o schema real${nota}${notaPerfil}` };
    },
  },
  {
    id: "terminador", aph: "APH-2.1",
    titulo: "Stream termina com done (ou error)",
    async run(ctx) {
      const ultimo = ctx.turnoBase.eventos.at(-1);
      if (!ultimo || (ultimo.kind !== "done" && ultimo.kind !== "error"))
        return { status: "falha", detalhe: `último evento: ${JSON.stringify(ultimo?.kind)}` };
      const usage = ultimo.kind === "done" && ultimo.payload?.usage ? " (com usage)" : "";
      return { status: "ok", detalhe: `terminador \`${ultimo.kind}\`${usage}` };
    },
  },
  {
    id: "replay-integral", aph: "APH-1.3",
    titulo: "Replay devolve o stream inteiro, sem perda nem duplicação",
    async run(ctx) {
      const evs = ctx.turnoBase.eventos;
      const completo = await replay(ctx.base, ctx.sessaoBase, 0, ctx.perfil);
      const a = estavel(evs);
      const b = estavel(completo);
      if (a !== b) {
        const resumo = (l) => JSON.stringify(l.map((e) => [e.seq, e.kind]));
        return { status: "falha", detalhe: `replay ≠ stream (eventos completos comparados): stream=${resumo(evs)} replay=${resumo(completo)}` };
      }
      const meio = evs[Math.floor(evs.length / 2)].seq;
      const parcial = await replay(ctx.base, ctx.sessaoBase, meio, ctx.perfil);
      if (parcial.some((e) => e.seq <= meio))
        return { status: "falha", detalhe: `?after=${meio} devolveu seq ≤ ${meio}` };
      if (parcial.length !== evs.filter((e) => e.seq > meio).length)
        return { status: "falha", detalhe: `?after=${meio}: ${parcial.length} eventos (esperados ${evs.filter((e) => e.seq > meio).length})` };
      const vazio = await replay(ctx.base, ctx.sessaoBase, evs.at(-1).seq, ctx.perfil);
      if (vazio.length) return { status: "falha", detalhe: `?after=último devolveu ${vazio.length} evento(s)` };
      return { status: "ok", detalhe: `replay íntegro (?after=0, ?after=${meio}, ?after=último)` };
    },
  },
  {
    id: "replay-reconexao", aph: "APH-1.3",
    titulo: "Conexão derrubada no 1º evento; conversa reconstruída por replay",
    async run(ctx) {
      const { id } = await criarSessao(ctx.base, ctx.perfil);
      const vivo = await enviarMensagem(ctx.base, id, { texto: "responda lento, por favor" }, { abortarApos: 1, perfil: ctx.perfil });
      if (!vivo.abortado) return { status: "falha", detalhe: "stream terminou antes do aborto (emissão rápida demais para o teste?)" };
      const log = await esperarFimPorReplay(ctx.base, id, ctx.perfil, { timeoutMs: ctx.timeoutReplayMs });
      if (!monotonico(log)) return { status: "falha", detalhe: `log pós-reconexão não monotônico: [${seqs(log).join(", ")}]` };
      const visto = vivo.eventos[0];
      const noLog = log.find((e) => e.seq === visto.seq);
      if (!noLog || estavel(noLog) !== estavel(visto))
        return { status: "falha", detalhe: `evento visto ao vivo (seq ${visto.seq}) diverge do replay` };
      return { status: "ok", detalhe: `queda após seq ${visto.seq}; replay reconstruiu ${log.length} eventos até \`${log.at(-1).kind}\`` };
    },
  },
  {
    id: "cancelamento", aph: "APH-1.4",
    titulo: "Cancelamento cooperativo: DELETE → error STREAM_CANCELLED, nunca silêncio",
    async run(ctx) {
      // Perfil que declara a operação ausente NÃO isenta: APH-1.4 é DEVE ✅.
      const op = ctx.perfil.operacoes.cancelar;
      if (!op)
        return { status: "falha", detalhe: "o perfil do alvo declara que não existe operação de cancelamento — lacuna de conformidade (APH-1.4 é DEVE), não isenção" };
      const { id } = await criarSessao(ctx.base, ctx.perfil);
      const promessa = enviarMensagem(ctx.base, id, { texto: "responda lento, por favor" }, { perfil: ctx.perfil });
      await pausa(400); // deixa o stream começar (o turno lento leva ~1,5 s até o done)
      const del = await fetch(url(ctx.base, op, id), { method: op.metodo, headers: ctx.perfil.cabecalhos });
      if (del.status !== 204 && !del.ok)
        return { status: "falha", detalhe: `${op.metodo} do stream: HTTP ${del.status}` };
      const { eventos } = await promessa;
      const ultimo = eventos.at(-1);
      if (!ultimo || ultimo.kind !== "error" || ultimo.payload?.code !== "STREAM_CANCELLED")
        return { status: "falha", detalhe: `stream terminou sem \`error STREAM_CANCELLED\` (último: ${JSON.stringify(ultimo)})` };
      const log = await replay(ctx.base, id, 0, ctx.perfil);
      if (log.at(-1)?.kind !== "error")
        return { status: "falha", detalhe: "replay não termina no evento de cancelamento" };
      return { status: "ok", detalhe: `cancelado no meio do turno; \`STREAM_CANCELLED\` presente no stream e no replay` };
    },
  },
  {
    id: "erro-envelope", aph: "APH-1.5/A.7",
    titulo: "Erro HTTP com envelope {error:{code,message}} e código estável",
    async run(ctx) {
      const r = await enviarMensagem(ctx.base, "sessao-que-nao-existe", { texto: "olá" }, { perfil: ctx.perfil });
      if (r.status < 400) return { status: "falha", detalhe: `sessão inexistente respondeu HTTP ${r.status}` };
      if (!r.erroHttp || typeof r.erroHttp.error !== "object")
        return { status: "falha", detalhe: `corpo sem envelope {error:{...}}: ${JSON.stringify(r.erroHttp)}` };
      if (!validaErro(r.erroHttp.error))
        return { status: "falha", detalhe: `erro reprovado por erro.schema.json: ${JSON.stringify(r.erroHttp.error)}` };
      return { status: "ok", detalhe: `HTTP ${r.status} com código estável \`${r.erroHttp.error.code}\`` };
    },
  },
  {
    id: "snapshot-aceito", aph: "APH-3.2/A.4",
    titulo: "Mensagem com snapshot válido é aceita e o turno completa",
    async run(ctx) {
      const { id } = await criarSessao(ctx.base, ctx.perfil);
      const r = await enviarMensagem(ctx.base, id, { texto: "o que estou vendo?", snapshot: SNAPSHOT_VALIDO }, { perfil: ctx.perfil });
      if (r.status >= 400) return { status: "falha", detalhe: `snapshot válido rejeitado: HTTP ${r.status} ${JSON.stringify(r.erroHttp)}` };
      if (r.eventos.at(-1)?.kind !== "done")
        return { status: "falha", detalhe: "turno com snapshot não terminou em done" };
      return { status: "ok", detalhe: "snapshot conforme §A.4 aceito; turno completo" };
    },
  },
  {
    id: "snapshot-fechado", aph: "APH-3.5 (DEVERIA)",
    titulo: "Snapshot com campo desconhecido (senha_vazada) é rejeitado na borda",
    async run(ctx) {
      const { id } = await criarSessao(ctx.base, ctx.perfil);
      const r = await enviarMensagem(ctx.base, id, { texto: "olá", snapshot: SNAPSHOT_VAZADO }, { perfil: ctx.perfil });
      if (r.status >= 400) {
        const code = r.erroHttp?.error?.code;
        return { status: "ok", detalhe: `rejeitado com HTTP ${r.status}${code ? ` \`${code}\`` : ""} — o campo desconhecido não viajou` };
      }
      return {
        status: "aviso",
        detalhe: "snapshot com campo fora do schema foi ACEITO — APH-3.5 é DEVERIA (schema fechado); se a sanitização remove o campo no servidor (APH-3.3), declare a evidência",
      };
    },
  },
];

// Ids dos checks executáveis, para o gate da matriz do fio (spec 038): a matriz
// aponta para eles, e o gate recusa tanto promessa vazia (entrada que aponta para
// check inexistente) quanto check órfão (check que nenhuma obrigação reivindica).
export const CHECK_IDS = CHECKS.map((c) => c.id);

// ---- itens reais do Nível 1 que a caixa-preta não alcança -------------------

export const DECLARADOS = [
  { aph: "APH-1.1", item: "Parser SSE próprio no cliente (fetch/ReadableStream, TextDecoder streaming)", porque: "comportamento do cliente — a suíte testa o lado servidor da superfície" },
  { aph: "APH-1.3", item: "Deduplicação por seq no cliente (metade-cliente do replay)", porque: "comportamento do cliente; a metade-servidor (replay sem perda/duplicação) é verificada pelos checks replay-*" },
  { aph: "APH-3.5", item: "Teto de tamanho declarado do snapshot (referência: < 32 KB)", porque: "é uma declaração da aplicação, não um comportamento observável num turno; a metade schema-fechado tem o check snapshot-fechado" },
  { aph: "APH-2.2", item: "Regra de evolução (lado consumidor ignora o desconhecido; produtor documenta antes de emitir)", porque: "comportamento do cliente e disciplina de contrato — não observável na superfície do servidor" },
  { aph: "APH-2.3", item: "Normalizador de provedor na borda (nenhum formato bruto de vendor no domínio)", porque: "arquitetura interna — de fora só se vê o vocabulário já normalizado" },
  { aph: "APH-2.5", item: "Agrupamento/omissão só no render, sem alterar append/replay", porque: "comportamento do cliente" },
  { aph: "APH-3.1", item: "Registro de telas compartilhado (a IA não infere a interface)", porque: "fonte de verdade interna frontend↔backend" },
  { aph: "APH-3.3", item: "Sanitização no servidor antes do modelo (denylist + campos sensíveis)", porque: "o que chega ao modelo não é observável de fora; a suíte só vê a rejeição na borda (check snapshot-fechado)" },
  { aph: "APH-7.1", item: "Separação de camadas de confiança (snapshot como mensagem de sistema rotulada)", porque: "montagem interna do prompt" },
  { aph: "APH-7.3", item: "Tudo que vem da tela/dados é dado, nunca instrução", porque: "disciplina interna de montagem de contexto (OWASP LLM01/LLM06)" },
  { aph: "APH-2.6", item: "Proveniência na citação (separa fonte curada de anexo não-confiável)", porque: "🧪 novo na v0.4; só observável se o alvo emitir citação no turno de teste — a suíte não força RAG" },
  { aph: "APH-7.1", item: "Camada não-confiável demarcada no contrato de contexto (antes de qualquer conteúdo ser injetado)", porque: "🧪 novo na v0.4; é montagem interna do prompt — invisível de fora, como o resto do APH-7.1" },
];

// ---- runner -----------------------------------------------------------------

// Autenticação declarada no perfil (opcional): faz login e guarda o header.
// As credenciais vêm SEMPRE do ambiente — nunca do arquivo de perfil (Princípio V).
async function autenticar(base, perfil, log) {
  const a = perfil.autenticacao;
  if (!a) return;
  const corpo = {};
  for (const [campo, envVar] of Object.entries(a.corpoEnv || {})) {
    const valor = process.env[envVar];
    if (!valor) throw new Error(`autenticação do perfil exige a variável de ambiente ${envVar} (não definida)`);
    corpo[campo] = valor;
  }
  const res = await fetch(base + a.path, {
    method: a.metodo || "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(corpo),
  });
  if (!res.ok) throw new Error(`login (${a.path}): HTTP ${res.status}`);
  const dados = await res.json();
  const token = dados?.[a.campoToken || "token"];
  if (!token) throw new Error(`login: resposta sem campo \`${a.campoToken || "token"}\``);
  perfil.cabecalhos[a.header || "Authorization"] = `${a.prefixo ?? "Bearer "}${token}`;
  log(`Autenticado via ${a.path} (credenciais do ambiente; token não é registrado).`);
}

export async function rodarSuite(base, { log = console.log, timeoutReplayMs = 10000, perfil: perfilBruto } = {}) {
  base = base.replace(/\/+$/, "");
  const perfil = carregarPerfil(perfilBruto || {});
  log(`Suíte de conformidade APH — Nível 1 (Observador) · padrão v0.5 · wire v0.3 (specs 026/027)`);
  log(`Alvo: ${base}`);
  log(`Perfil: ${perfil.nome}${perfil.avisoCredencial ? ` — aviso: ${perfil.avisoCredencial}` : ""}\n`);

  const ctx = { base, timeoutReplayMs, perfil };
  const resultados = [];

  // cenário base compartilhado pelos checks de transporte/vocabulário/replay.
  // Se nem criar sessão/enviar mensagem funciona, a falha É do check de superfície.
  try {
    await autenticar(base, perfil, log);
    ctx.sessaoBase = (await criarSessao(base, perfil)).id;
    ctx.turnoBase = await enviarMensagem(base, ctx.sessaoBase, { texto: "olá, quem é você?" }, { perfil });
  } catch (e) {
    const r = { id: "superficie-sessao", aph: "A.2", titulo: CHECKS[0].titulo, status: "falha", detalhe: `superfície impraticável: ${e.message}` };
    resultados.push(r);
    log(`❌ FALHOU      ${r.id} (${r.aph}) — ${r.detalhe}`);
    log(`   (demais checks não rodaram: sem sessão não há o que exercitar)`);
    return { resultados, declarados: DECLARADOS, apto: false, impraticavel: true };
  }

  for (const check of CHECKS) {
    let r;
    try { r = await check.run(ctx); }
    catch (e) { r = { status: "falha", detalhe: `exceção no check: ${e.message}` }; }
    resultados.push({ id: check.id, aph: check.aph, titulo: check.titulo, ...r });
    const icone = r.status === "ok" ? "✅ VERIFICADO" : r.status === "aviso" ? "🟡 AVISO     " : "❌ FALHOU    ";
    log(`${icone}  ${check.id} (${check.aph}) — ${r.detalhe}`);
  }

  log(`\n📋 DECLARADO (fora do alcance caixa-preta — autodeclare com evidência):`);
  for (const d of DECLARADOS) log(`   · ${d.aph} — ${d.item} [${d.porque}]`);

  const falhas = resultados.filter((r) => r.status === "falha");
  const avisos = resultados.filter((r) => r.status === "aviso");
  const apto = falhas.length === 0;
  log(`\nVeredito: ${apto ? "APTO nos itens verificáveis" : "NÃO APTO"} — ${resultados.length - falhas.length - avisos.length}/${resultados.length} verificados` +
    `${avisos.length ? `, ${avisos.length} aviso(s)` : ""}${falhas.length ? `, ${falhas.length} falha(s)` : ""}; ${DECLARADOS.length} itens a autodeclarar.`);
  return { resultados, declarados: DECLARADOS, apto };
}

// ---- CLI --------------------------------------------------------------------
const { pathToFileURL } = await import("node:url");
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const args = process.argv.slice(2);
  const alvo = args.find((a) => !a.startsWith("--"));
  const iPerfil = args.indexOf("--perfil");
  if (!alvo) {
    console.error("uso: node suite.mjs <url-base> [--perfil perfis/x.json]\n  ex.: node suite.mjs http://localhost:8080\n       node suite.mjs http://localhost:8000 --perfil perfis/ghdaru.json");
    process.exit(2);
  }
  const perfil = iPerfil >= 0 && args[iPerfil + 1]
    ? JSON.parse(readFileSync(resolve(process.cwd(), args[iPerfil + 1]), "utf8"))
    : {};
  rodarSuite(alvo, { perfil }).then(({ apto }) => process.exit(apto ? 0 : 1));
}
