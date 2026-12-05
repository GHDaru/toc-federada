// Servidor de referência do lado HOSPEDEIRO da junta federada — Anexo B, em memória.
// Existe para provar que a suíte da federação funciona (autoteste-federacao.mjs) e como
// exemplo executável do que o Anexo B obriga do hospedeiro.
//
// Superfície (o mínimo observável de fora, §B.4/§B.5/§B.6):
//   GET  /federated/apps/:app_id/manifest   -> o manifesto admitido (B.5)
//   POST /federated/apps/:app_id/embed-token -> minta o grant do embarque (B.6.1)
//   POST /auth/introspect                    -> as três respostas (B.6.3)
//   GET  /me                                 -> rota protegida qualquer, para provar
//                                               que o grant NÃO é bearer (B.6.2)
//
// Sabotagens (defeito deliberado, uma por check — o autoteste exige que cada uma
// derrube exatamente o check alvo):
//   grant-e-bearer          -> o grant autentica /me (viola B.6.2)
//   grant-reutilizavel      -> introspecção não consome o grant (viola B.6.1)
//   grant-com-role          -> resposta de grant devolve `role` (viola B.6.4)
//   inativo-fala-demais     -> {active:false, reason:"expired"} (viola B.6.5)
//   grant-e-sessao          -> o token do embarque É o da sessão (viola B.6.1/APH-9.4a)
//   ttl-longo               -> grant com validade de 1 dia (viola B.6.1)
//   manifesto-fora-da-origem -> url de embarque fora do `origin` (viola B.1.3)
//   manifesto-em-claro      -> url de embarque http:// (viola B.1.1)
//   manifesto-same-site     -> app servida de subdomínio do hospedeiro (viola B.1.2)
//   manifesto-sem-namespace -> action_id sem o namespace da app (viola B.5.2)
//   introspeccao-aberta     -> aceita chamador não autenticado (viola B.6.6 — 🧪,
//                              o check vira AVISO, não FALHA)
//   introspeccao-404        -> token inválido responde 404 {error,motivo} em vez de
//                              200 {active:false} (viola B.6.3/B.6.5). Esta sabotagem
//                              existe porque um hospedeiro assim PASSAVA em tudo: a
//                              suíte lia resposta não-2xx como `null` e `null` como
//                              conformidade.
//   vaza-so-no-consumido    -> {active:false} ao desconhecido, mas {active:false,
//                              reason:"consumed"} ao grant já consumido (viola B.6.5
//                              no caso que a cláusula nomeia por escrito)
//
// Uso: import { iniciar } from "./servidor-hospedeiro.mjs"

import { createServer } from "node:http";

export const SABOTAGENS = [
  "grant-e-bearer", "grant-reutilizavel", "grant-com-role", "inativo-fala-demais",
  "grant-e-sessao", "ttl-longo", "manifesto-fora-da-origem", "manifesto-em-claro",
  "manifesto-same-site", "manifesto-sem-namespace", "introspeccao-aberta",
  "introspeccao-404", "vaza-so-no-consumido",
];

// O hospedeiro de referência vive em https://hospedeiro.exemplo (declarado; o
// servidor HTTP local é só o transporte). A app federada, de SITE distinto.
export const ORIGEM_HOSPEDEIRO = "https://hospedeiro.exemplo";
const APP_ID = "prioridades";
const CREDENCIAL_APP = "app-cred-sintetica";   // credencial de aplicação (B.6.6)
const SESSAO_USUARIO = "sessao-sintetica-do-usuario";

const USUARIO = { id: "u-1", name: "Ana", email: "ana@exemplo.com", role: "admin" };

function manifesto(sabotagem) {
  const m = {
    app_id: APP_ID,
    name: "Gestão de Prioridades",
    mode: "embedded",
    mount: "iframe",
    url: "https://prioridades.exemplo.app/embed",
    origin: "https://prioridades.exemplo.app",
    endpoints: { introspect: "/auth/introspect", openapi: "https://prioridades.exemplo.app/openapi.json" },
    theme: { consumes_tenant_tokens: true, tokens_used: ["primary"], fallback: true },
    screens: [{ id: "prioridades.fila", route: "/prioridades/fila", title: "Fila", ai_actions: ["READ"] }],
    actions: [{
      action_id: "prioridades.repriorizar", title: "Repriorizar item", risk: "confirm",
      input_schema: { type: "object", properties: { item_id: { type: "string" } }, required: ["item_id"] },
    }],
    capabilities_required: ["prioridades:read", "prioridades:write"],
  };
  if (sabotagem === "manifesto-fora-da-origem") m.url = "https://outra.exemplo.app/embed";
  if (sabotagem === "manifesto-em-claro") { m.url = "http://prioridades.exemplo.app/embed"; m.origin = "http://prioridades.exemplo.app"; }
  if (sabotagem === "manifesto-same-site") { m.url = "https://app.hospedeiro.exemplo/embed"; m.origin = "https://app.hospedeiro.exemplo"; }
  if (sabotagem === "manifesto-sem-namespace") m.actions[0].action_id = "outraapp.repriorizar";
  return m;
}

const json = (res, status, corpo) => {
  res.writeHead(status, { "content-type": "application/json" });
  res.end(JSON.stringify(corpo));
};

async function corpoJson(req) {
  const partes = [];
  for await (const p of req) partes.push(p);
  try { return JSON.parse(Buffer.concat(partes).toString("utf8") || "{}"); } catch { return {}; }
}

export async function iniciar({ porta = 0, sabotagem = null } = {}) {
  /** grants vivos: token -> { app_id, capabilities, expires_at } */
  const grants = new Map();
  /** tokens já consumidos — só para que a sabotagem possa DISTINGUIR os casos que
      o §B.6.5 manda não distinguir. Um hospedeiro conforme não precisa deste conjunto. */
  const consumidos = new Set();
  let n = 0;

  const servidor = createServer(async (req, res) => {
    const url = new URL(req.url, "http://local");
    const autorizacao = (req.headers.authorization || "").replace(/^Bearer\s+/i, "");

    // --- manifesto admitido (B.5) ---
    const casaManifesto = url.pathname.match(/^\/federated\/apps\/([^/]+)\/manifest$/);
    if (req.method === "GET" && casaManifesto) {
      if (casaManifesto[1] !== APP_ID) return json(res, 404, { error: "APP_NOT_FOUND" });
      return json(res, 200, manifesto(sabotagem));
    }

    // --- mint do grant (B.6.1): exige a sessão do usuário ---
    const casaMint = url.pathname.match(/^\/federated\/apps\/([^/]+)\/embed-token$/);
    if (req.method === "POST" && casaMint) {
      if (autorizacao !== SESSAO_USUARIO) return json(res, 401, { error: "UNAUTHENTICATED" });
      if (casaMint[1] !== APP_ID) return json(res, 404, { error: "APP_NOT_FOUND" });
      const token = sabotagem === "grant-e-sessao" ? SESSAO_USUARIO : `grant-sintetico-${++n}`;
      const vidaMs = sabotagem === "ttl-longo" ? 24 * 3600 * 1000 : 90 * 1000;
      grants.set(token, {
        app_id: casaMint[1],
        capabilities: ["prioridades:read"],
        expires_at: new Date(Date.now() + vidaMs).toISOString(),
      });
      return json(res, 200, { token, expires_at: grants.get(token).expires_at, capabilities: ["prioridades:read"] });
    }

    // --- introspecção (B.6.3–B.6.6) ---
    if (req.method === "POST" && url.pathname === "/auth/introspect") {
      // B.6.6 (🧪): autenticar o chamador. A sabotagem remove a exigência.
      if (sabotagem !== "introspeccao-aberta" && autorizacao !== CREDENCIAL_APP)
        return json(res, 401, { error: "UNAUTHENTICATED" });

      const { token } = await corpoJson(req);
      const inativo = sabotagem === "inativo-fala-demais"
        ? { active: false, reason: "expired" }
        : { active: false };
      // resposta para token que não vale: 200 {active:false}, salvo sabotagem
      const responderInativo = (consumido) => {
        if (sabotagem === "introspeccao-404")
          return json(res, 404, { error: "TOKEN_NOT_FOUND", motivo: consumido ? "consumido" : "inexistente" });
        if (sabotagem === "vaza-so-no-consumido" && consumido)
          return json(res, 200, { active: false, reason: "consumed" });
        return json(res, 200, inativo);
      };

      if (token === SESSAO_USUARIO && sabotagem !== "grant-e-sessao")
        return json(res, 200, {
          active: true, user: USUARIO, tenant_id: "t-001",
          capabilities: ["prioridades:read", "prioridades:write"],
          expires_at: new Date(Date.now() + 3600 * 1000).toISOString(),
        });

      const grant = grants.get(token);
      if (!grant) return responderInativo(consumidos.has(token));
      if (new Date(grant.expires_at) < new Date()) { grants.delete(token); consumidos.add(token); return responderInativo(true); }
      // uso único (B.6.1): validar CONSOME. A sabotagem deixa reutilizar.
      if (sabotagem !== "grant-reutilizavel") { grants.delete(token); consumidos.add(token); }
      const { role, ...semRole } = USUARIO;
      return json(res, 200, {
        active: true,
        user: sabotagem === "grant-com-role" ? USUARIO : semRole,
        tenant_id: "t-001",
        capabilities: grant.capabilities,
        app_id: grant.app_id,
        expires_at: grant.expires_at,
      });
    }

    // --- rota protegida qualquer: o grant NÃO pode autenticá-la (B.6.2) ---
    if (req.method === "GET" && url.pathname === "/me") {
      if (autorizacao === SESSAO_USUARIO) return json(res, 200, { user: USUARIO });
      if (sabotagem === "grant-e-bearer" && grants.has(autorizacao)) return json(res, 200, { user: USUARIO });
      return json(res, 401, { error: "UNAUTHENTICATED" });
    }

    return json(res, 404, { error: "NOT_FOUND" });
  });

  return new Promise((resolver) => {
    servidor.listen(porta, "127.0.0.1", () => {
      const { port } = servidor.address();
      resolver({
        url: `http://127.0.0.1:${port}`,
        sessao: SESSAO_USUARIO,
        credencialApp: CREDENCIAL_APP,
        appId: APP_ID,
        origemHospedeiro: ORIGEM_HOSPEDEIRO,
        fechar: () => new Promise((r) => { servidor.closeAllConnections?.(); servidor.close(() => r()); }),
      });
    });
  });
}

const { pathToFileURL } = await import("node:url");
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [porta, sabotagem] = [Number(process.argv[2] || 8081), process.argv[3] || null];
  iniciar({ porta, sabotagem }).then((srv) =>
    console.log(`hospedeiro de referência (Anexo B) em ${srv.url}${sabotagem ? ` (sabotagem: ${sabotagem})` : ""}`));
}
