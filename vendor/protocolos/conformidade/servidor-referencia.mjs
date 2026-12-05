// Servidor de referência do Padrão APH — Nível 1 (Observador), em memória, sem LLM.
// Existe para provar que a suíte de conformidade funciona (autoteste.mjs) e como
// exemplo executável da superfície de referência do Anexo A (§A.2).
//
// Sabotagens (defeito deliberado, um por variante — o autoteste exige que cada
// uma derrube exatamente o check alvo da suíte):
//   seq-duplicado           -> repete o seq do 1º evento no 2º (viola APH-1.2)
//   replay-perde-evento     -> replay omite o evento de seq 2 (viola APH-1.3)
//   cancelamento-silencioso -> cancela sem emitir error STREAM_CANCELLED (viola APH-1.4)
//   evento-malformado       -> content sem payload.text (viola o schema do evento, APH-2.1)
//   erro-sem-codigo         -> envelope de erro sem `code` (viola APH-1.5)
//   content-type-errado     -> stream com text/plain (viola APH-1.1/A.1)
//   sessao-sem-id           -> criar sessão devolve {} (viola §A.2)
//   terminador-ausente      -> stream acaba sem done/error (viola APH-2.1)
//   esquece-apos-queda      -> cliente caiu -> servidor para de emitir (viola APH-1.3)
//   snapshot-recusado       -> rejeita snapshot VÁLIDO (viola APH-3.2)
//   snapshot-aberto         -> aceita snapshot com campo desconhecido (DEVERIA
//                              APH-3.5 -> o check vira AVISO, não FALHA: é o
//                              caminho 🟡 sendo exercitado pelo autoteste)
//
// Uso: import { iniciar } from "./servidor-referencia.mjs"
//      const srv = await iniciar({ porta: 0, sabotagem: null }); ... await srv.fechar();
// Ou:  node servidor-referencia.mjs [porta] [sabotagem]

import { createServer } from "node:http";

const CHAVES_SNAPSHOT = new Set([
  "screen", "fields", "selected_entity", "domain", "conversation", "context_hash", "captured_at",
]);

export const SABOTAGENS = [
  "seq-duplicado", "replay-perde-evento", "cancelamento-silencioso",
  "evento-malformado", "erro-sem-codigo", "content-type-errado",
  "sessao-sem-id", "terminador-ausente", "esquece-apos-queda",
  "snapshot-recusado", "snapshot-aberto",
];

// Dialeto "local": variante CONFORME (não é defeito) que usa prefixo e nomes
// próprios — como o padrão permite (§A.0/§A.8: paths DEVERIA, nomes PODE).
// Serve para provar que a camada de perfis (spec 027) traduz sem afrouxar nada.
const DIALETO_LOCAL = { prefixo: "chat", campoSessao: "id", kinds: { thinking: "thought", done: "finished" } };

export function iniciar({ porta = 0, sabotagem = null, dialeto = null } = {}) {
  if (sabotagem && !SABOTAGENS.includes(sabotagem)) throw new Error(`sabotagem desconhecida: ${sabotagem}`);
  const dial = dialeto === "local" ? DIALETO_LOCAL : null;
  const PREFIXO = dial?.prefixo ?? "aph";
  const CAMPO_SESSAO = dial?.campoSessao ?? "session_id";
  const localKind = (k) => dial?.kinds?.[k] ?? k;
  const sessoes = new Map(); // id -> { eventos: [], proxSeq, res, timers, encerrada }
  let contador = 0;

  const erroHttp = (res, status, code, message) => {
    const corpo = sabotagem === "erro-sem-codigo" ? { message } : { code, message };
    res.writeHead(status, { "content-type": "application/json" });
    res.end(JSON.stringify({ error: corpo }));
  };

  function emitir(s, kind, payload) {
    if (s.encerrada) return;
    let seq = s.proxSeq++;
    if (sabotagem === "seq-duplicado" && s.eventos.length === 1) seq = s.eventos[0].seq;
    const evento = { seq, kind: localKind(kind), payload };
    s.eventos.push(evento);
    if (s.res && !s.res.writableEnded && !s.res.destroyed) s.res.write(`data: ${JSON.stringify(evento)}\n\n`);
  }

  function encerrarStream(s) {
    s.encerrada = true;
    for (const t of s.timers) clearTimeout(t);
    s.timers = [];
    if (s.res && !s.res.writableEnded) s.res.end();
    s.res = null;
  }

  function responderMensagem(s, res, texto) {
    s.res = res;
    s.encerrada = false;
    const ct = sabotagem === "content-type-errado" ? "text/plain" : "text/event-stream";
    res.writeHead(200, { "content-type": ct, "cache-control": "no-store", connection: "keep-alive" });
    res.write(`: servidor de referência APH — comentário SSE, ignorado por parser conforme\n\n`);
    // a sessão continua emitindo (para o log) mesmo se o cliente cair: o caminho
    // normativo de recuperação da conversa é o replay (APH-1.3)
    res.on("close", () => {
      if (sabotagem === "esquece-apos-queda" && !s.encerrada) encerrarStream(s); // defeito: esquece o turno
    });
    const conteudoPayload = (t) => (sabotagem === "evento-malformado" ? {} : { text: t });
    const lento = texto.includes("lento");
    const partes = lento
      ? ["Devagar ", "e ", "sempre: ", "cinco ", "pedaços."]
      : ["Olá! ", "Sou o servidor de referência do Nível 1."];
    const passo = lento ? 200 : 0;
    partes.forEach((t, i) => {
      s.timers.push(setTimeout(() => emitir(s, "content", conteudoPayload(t)), passo * (i + 1)));
    });
    s.timers.push(setTimeout(() => {
      emitir(s, "thinking", conteudoPayload("Sem LLM aqui: raciocínio de mentira, contrato de verdade."));
      if (sabotagem === "terminador-ausente") emitir(s, "content", conteudoPayload("(fim abrupto, sem done)"));
      else emitir(s, "done", { usage: { input_tokens: 10, output_tokens: partes.length * 4 } });
      encerrarStream(s);
    }, passo * (partes.length + 1)));
  }

  const servidor = createServer((req, res) => {
    const url = new URL(req.url, "http://localhost");
    const partes = url.pathname.split("/").filter(Boolean); // ["aph","sessions",id?,resto?]

    if (partes[0] !== PREFIXO || partes[1] !== "sessions") {
      return erroHttp(res, 404, "SESSION_NOT_FOUND", "rota desconhecida");
    }

    // POST /aph/sessions -> cria sessão
    if (req.method === "POST" && partes.length === 2) {
      const id = `ref-${++contador}`;
      sessoes.set(id, { eventos: [], proxSeq: 1, res: null, timers: [], encerrada: true });
      res.writeHead(201, { "content-type": "application/json" });
      return res.end(JSON.stringify(sabotagem === "sessao-sem-id" ? {} : { [CAMPO_SESSAO]: id }));
    }

    const s = sessoes.get(partes[2]);
    if (!s) return erroHttp(res, 404, "SESSION_NOT_FOUND", `sessão inexistente: ${partes[2]}`);

    // POST /aph/sessions/{id}/messages -> stream SSE
    if (req.method === "POST" && partes[3] === "messages") {
      let bruto = "";
      req.on("data", (c) => (bruto += c));
      req.on("end", () => {
        let corpo;
        try { corpo = JSON.parse(bruto || "{}"); } catch { return erroHttp(res, 400, "INVALID_CONTEXT", "corpo não é JSON"); }
        if (corpo.snapshot !== undefined) {
          const snap = corpo.snapshot;
          if (sabotagem === "snapshot-recusado")
            return erroHttp(res, 400, "INVALID_CONTEXT", "defeito deliberado: recuso qualquer snapshot");
          const invalido = typeof snap !== "object" || snap === null || Array.isArray(snap)
            || Object.keys(snap).some((k) => !CHAVES_SNAPSHOT.has(k))
            || typeof snap.screen?.id !== "string" || typeof snap.screen?.route !== "string";
          // schema fechado na borda (APH-3.3/3.5): campo desconhecido não viaja — rejeita
          if (invalido && sabotagem !== "snapshot-aberto")
            return erroHttp(res, 400, "INVALID_CONTEXT", "snapshot rejeitado pelo schema fechado");
        }
        responderMensagem(s, res, String(corpo.text ?? ""));
      });
      return;
    }

    // GET /aph/sessions/{id}/events?after=N -> replay
    if (req.method === "GET" && partes[3] === "events") {
      const after = Number(url.searchParams.get("after") ?? 0);
      let eventos = s.eventos.filter((e) => e.seq > after);
      if (sabotagem === "replay-perde-evento") eventos = eventos.filter((e) => e.seq !== 2);
      // no dialeto local o replay ainda é array nu; só os nomes mudam (já aplicados na emissão)
      res.writeHead(200, { "content-type": "application/json" });
      return res.end(JSON.stringify(eventos));
    }

    // DELETE /aph/sessions/{id}/stream -> cancelamento cooperativo
    if (req.method === "DELETE" && partes[3] === "stream") {
      if (!s.encerrada) {
        for (const t of s.timers) clearTimeout(t);
        s.timers = [];
        if (sabotagem !== "cancelamento-silencioso") {
          emitir(s, "error", { code: "STREAM_CANCELLED", message: "stream cancelado a pedido do cliente" });
        }
        encerrarStream(s);
      }
      res.writeHead(204);
      return res.end();
    }

    return erroHttp(res, 404, "SESSION_NOT_FOUND", "rota desconhecida");
  });

  return new Promise((resolver) => {
    servidor.listen(porta, "127.0.0.1", () => {
      const { port } = servidor.address();
      resolver({
        url: `http://127.0.0.1:${port}`,
        fechar: () => new Promise((r) => { servidor.closeAllConnections?.(); servidor.close(() => r()); }),
      });
    });
  });
}

// execução direta: node servidor-referencia.mjs [porta] [sabotagem]
const { pathToFileURL } = await import("node:url");
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [porta, sabotagem] = [Number(process.argv[2] || 8080), process.argv[3] || null];
  iniciar({ porta, sabotagem }).then((srv) =>
    console.log(`servidor de referência APH Nível 1 em ${srv.url}${sabotagem ? ` (sabotagem: ${sabotagem})` : ""}`));
}
