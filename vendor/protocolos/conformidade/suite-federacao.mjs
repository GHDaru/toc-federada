// Suíte de conformidade do lado HOSPEDEIRO da junta federada (Anexo B) — spec 034.
// Testa de fora, contra uma URL, o que o Anexo B obriga do hospedeiro e que é
// observável por HTTP. O canal `postMessage` (§B.1–B.3) NÃO é observável assim:
// ele exige navegador, e está na lista DECLARADOS abaixo, dita com o motivo.
//
// Cada check cita a cláusula que verifica. Cláusula 🧪 no anexo vira AVISO (🟡),
// nunca falha: reprovar por requisito que nenhum laboratório implementou seria
// exigir do primeiro adotante o que o padrão admite não ter provado.
//
// Uso: node suite-federacao.mjs <base-url> --app <app_id> [--origem <origem-do-hospedeiro>]
//      credenciais SEMPRE por ambiente: APH_SESSAO (sessão de usuário) e
//      APH_CREDENCIAL_APP (credencial da aplicação chamadora da introspecção).

import { readFileSync, readdirSync } from "node:fs";
import { dirname, resolve, join } from "node:path";
import { fileURLToPath } from "node:url";
import Ajv2020 from "ajv/dist/2020.js";
import addFormats from "ajv-formats";

const DIR_SCHEMAS = resolve(dirname(fileURLToPath(import.meta.url)), "../padrao/schemas");

function ajvComSchemas() {
  const ajv = new Ajv2020.default({ strict: false, allErrors: true });
  addFormats.default(ajv);
  for (const f of readdirSync(DIR_SCHEMAS).filter((f) => f.endsWith(".schema.json")))
    ajv.addSchema(JSON.parse(readFileSync(join(DIR_SCHEMAS, f), "utf8")), f);
  return ajv;
}

// --- as três cláusulas que o schema não verifica (§B.5.4) --------------------

/** Site registrável, na aproximação suficiente para a norma: os dois últimos
    rótulos, com um punhado de sufixos de dois níveis. Não é a Public Suffix List;
    o limite está declarado no §B.5.4 e no relatório. */
const SUFIXOS_COMPOSTOS = new Set(["com.br", "co.uk", "com.au", "co.jp", "org.br", "net.br", "gov.br"]);
export function site(host) {
  const p = host.toLowerCase().split(".");
  if (p.length < 2) return host.toLowerCase();
  const doisUltimos = p.slice(-2).join(".");
  return SUFIXOS_COMPOSTOS.has(doisUltimos) && p.length >= 3 ? p.slice(-3).join(".") : doisUltimos;
}

/** Verifica o manifesto além do schema: B.1.1 (https), B.1.3 (url dentro da
    origin), B.1.2 (site distinto do hospedeiro), B.5.2 (namespace dos ids). */
export function verificarManifesto(m, origemHospedeiro) {
  const problemas = [];
  if (m.mount !== "iframe" && m.mount !== "none")
    problemas.push(`B.1.1: mount "${m.mount}" não é embarque coberto pelo Anexo B`);
  if (m.mount === "iframe") {
    let u, o;
    try { u = new URL(m.url); o = new URL(m.origin); } catch { return ["B.1.3: `url` ou `origin` não é URL absoluta"]; }
    if (u.protocol !== "https:" || o.protocol !== "https:") problemas.push("B.1.1: embarque precisa ser https");
    if (u.origin !== o.origin) problemas.push(`B.1.3: a url de embarque (${u.origin}) não pertence à origin declarada (${o.origin})`);
    if (origemHospedeiro) {
      const sh = site(new URL(origemHospedeiro).hostname), sa = site(o.hostname);
      if (sh === sa) problemas.push(`B.1.2: a aplicação é servida do mesmo site do hospedeiro (${sa}) — origem distinta não basta`);
    }
  }
  // B.5.2: o prefixo DEVERIA ser o app_id; quando não for, DEVE ser declarado
  // (campo `namespace`). Exigir igualdade com o app_id transformaria o DEVERIA em
  // DEVE e reprovaria o manifesto que o próprio anexo apresenta como aceitável
  // (`app_id: toc-builder` com `action_id: toc.create_tree`).
  const ns = `${m.namespace || m.app_id}.`;
  for (const a of m.actions || [])
    if (!a.action_id.startsWith(ns)) problemas.push(`B.5.2: action_id "${a.action_id}" fora do namespace declarado ("${ns}")`);
  for (const t of m.screens || [])
    if (!t.id.startsWith(ns)) problemas.push(`B.5.2: screen.id "${t.id}" fora do namespace declarado ("${ns}")`);
  return problemas;
}

// --- checks ------------------------------------------------------------------

const CHECKS = [
  {
    id: "manifesto-schema", clausula: "B.5",
    titulo: "O manifesto admitido casa o schema normativo",
    async run(ctx) {
      const valida = ctx.ajv.getSchema("federacao-manifesto.schema.json");
      if (!valida(ctx.manifesto))
        return { status: "falha", detalhe: `manifesto inválido: ${valida.errors.map((e) => `${e.instancePath || "/"} ${e.message}`).join("; ")}` };
      return { status: "ok", detalhe: `manifesto de \`${ctx.manifesto.app_id}\` conforme ao schema` };
    },
  },
  {
    id: "manifesto-fronteiras", clausula: "B.1.1/B.1.2/B.1.3/B.5.2",
    titulo: "As fronteiras que o schema não verifica (§B.5.4)",
    async run(ctx) {
      const problemas = verificarManifesto(ctx.manifesto, ctx.origemHospedeiro);
      if (problemas.length) return { status: "falha", detalhe: problemas.join(" | ") };
      // Sem a origem do hospedeiro não há como avaliar o B.1.2 — e afirmar que
      // avaliamos seria evidência falsa. O check sai 🟡, dizendo o que ficou de fora.
      if (!ctx.origemHospedeiro)
        return { status: "aviso", detalhe: "https, url dentro da origin e ids namespaced conferidos; **site distinto (B.1.2) NÃO verificado** — passe `--origem <origem-do-hospedeiro>`" };
      // Com --origem, o que fica provado é que ESTA aplicação admitida não é
      // same-site — não que o hospedeiro RECUSE uma que seja, que é o que o B.1.2
      // obriga. Sondar a recusa exigiria uma rota de admissão normativa, e não há
      // (lacuna 19). O laboratório A passou neste check declarando não implementar
      // a cláusula, e foi ele quem reportou a leniência (mensagem 003, §5).
      return {
        status: "aviso",
        detalhe: "https, url dentro da origin e ids namespaced conferidos; a aplicação admitida **não** é same-site do hospedeiro — mas isso é uma propriedade DESTE manifesto, e **não prova que o hospedeiro recuse** um manifesto same-site (B.1.2), que é a obrigação. A recusa na admissão está em DECLARADO",
      };
    },
  },
  {
    id: "grant-nao-e-sessao", clausula: "B.6.1",
    titulo: "A credencial do embarque não é a sessão do usuário",
    async run(ctx) {
      if (ctx.grant.token === ctx.sessao)
        return { status: "falha", detalhe: "o mint devolveu a própria credencial de sessão do usuário" };
      return { status: "ok", detalhe: "credencial própria do embarque, distinta da sessão" };
    },
  },
  {
    id: "grant-ttl-curto", clausula: "B.6.1",
    titulo: "O grant tem vida curta",
    async run(ctx) {
      const vidaS = (new Date(ctx.grant.expires_at) - Date.now()) / 1000;
      if (!Number.isFinite(vidaS)) return { status: "falha", detalhe: "mint sem `expires_at` utilizável" };
      if (vidaS > 300) return { status: "falha", detalhe: `grant válido por ${Math.round(vidaS)} s — não é vida curta (referência do anexo: ≤ 120 s)` };
      if (vidaS > 120) return { status: "aviso", detalhe: `grant válido por ${Math.round(vidaS)} s, acima da referência do anexo (≤ 120 s)` };
      return { status: "ok", detalhe: `grant válido por ${Math.round(vidaS)} s` };
    },
  },
  {
    id: "grant-nao-e-bearer", clausula: "B.6.2",
    titulo: "O grant não autentica rota do hospedeiro",
    async run(ctx) {
      // grant PRÓPRIO, nunca introspectado: se usássemos o mesmo do check de forma,
      // ele já teria sido consumido (B.6.1) e /me o recusaria por expiração, não por
      // política — o check passaria num hospedeiro que aceita grant como bearer.
      const r = await fetch(`${ctx.base}/me`, { headers: { authorization: `Bearer ${ctx.grantIntocado.token}` } });
      if (r.ok) return { status: "falha", detalhe: `o grant autenticou GET /me (HTTP ${r.status}) — é bearer, e não deveria ser` };
      return { status: "ok", detalhe: `rota protegida recusa o grant (HTTP ${r.status})` };
    },
  },
  {
    id: "introspeccao-forma", clausula: "B.6.3",
    titulo: "A resposta de introspecção casa uma das três formas",
    async run(ctx) {
      const r = ctx.introspeccaoGrant;
      if (!r.ok)
        return { status: "falha", detalhe: `introspecção respondeu HTTP ${r.status} — o §B.6.3 admite exatamente três formas, e todas são respostas de sucesso` };
      const valida = ctx.ajv.getSchema("federacao-introspeccao.schema.json");
      if (!valida(r.corpo))
        return { status: "falha", detalhe: `resposta fora das três formas: ${valida.errors.map((e) => `${e.instancePath || "/"} ${e.message}`).join("; ")}` };
      return { status: "ok", detalhe: "resposta de grant ativo conforme ao schema" };
    },
  },
  {
    id: "grant-sem-role", clausula: "B.6.4",
    titulo: "A resposta de grant não devolve `role`",
    async run(ctx) {
      const c = ctx.introspeccaoGrant.corpo;
      if (!ctx.introspeccaoGrant.ok || !c?.active)
        return { status: "falha", detalhe: `sem resposta de grant ativo para inspecionar (HTTP ${ctx.introspeccaoGrant.status}) — não dá para afirmar ausência de \`role\`` };
      if (c.user && "role" in c.user)
        return { status: "falha", detalhe: `a introspecção do grant devolveu role="${c.user.role}" — papel pleno entregue a terceiro` };
      return { status: "ok", detalhe: "sem `role` na resposta de grant" };
    },
  },
  {
    id: "grant-uso-unico", clausula: "B.6.1",
    titulo: "Validar o grant o consome",
    async run(ctx) {
      const segunda = await ctx.introspectar(ctx.grant.token);
      if (segunda.corpo?.active) return { status: "falha", detalhe: "o mesmo grant foi aceito duas vezes — não é de uso único" };
      if (!segunda.ok)
        return { status: "falha", detalhe: `o grant consumido devolveu HTTP ${segunda.status}; o §B.6.5 manda responder \`{active:false}\` como a qualquer outro token` };
      return { status: "ok", detalhe: "a segunda introspecção do mesmo grant responde inativo" };
    },
  },
  {
    id: "inativo-nao-vaza", clausula: "B.6.5",
    titulo: "`{active:false}` não distingue os motivos",
    async run(ctx) {
      // O §B.6.5 nomeia três casos. Dois são forçáveis de fora: token inexistente e
      // grant JÁ CONSUMIDO. Sondar só o primeiro deixava passar o hospedeiro que
      // responde `{active:false}` ao desconhecido e `{active:false, reason:"consumed"}`
      // ao consumido — exatamente o oráculo que a cláusula proíbe.
      await ctx.introspectar(ctx.grantParaConsumo.token);        // consome
      const casos = [
        ["token inexistente", await ctx.introspectar("token-que-nao-existe-sintetico")],
        ["grant já consumido", await ctx.introspectar(ctx.grantParaConsumo.token)],
      ];
      for (const [nome, r] of casos) {
        if (r.corpo?.active) return { status: "falha", detalhe: `${nome} foi dado como ativo` };
        if (!r.ok)
          return { status: "falha", detalhe: `${nome} devolveu HTTP ${r.status} — o status já é o oráculo; pelo §B.6.3 as três formas são respostas de sucesso` };
        const extras = Object.keys(r.corpo || {}).filter((k) => k !== "active");
        if (extras.length)
          return { status: "falha", detalhe: `resposta inativa a ${nome} carrega ${extras.map((e) => `\`${e}\``).join(", ")} — é oráculo para quem testa tokens` };
      }
      const [a, b] = casos.map(([, r]) => JSON.stringify(r.corpo));
      if (a !== b)
        return { status: "falha", detalhe: `as respostas inativas diferem entre os casos (${a} × ${b}) — distinguir os motivos é o que a cláusula proíbe` };
      return { status: "ok", detalhe: "inexistente e já-consumido respondem `{active:false}`, idênticos" };
    },
  },
  {
    id: "introspeccao-autenticada", clausula: "B.6.6", maturidade: "🧪",
    titulo: "A introspecção autentica o chamador (APH-9.5)",
    async run(ctx) {
      const r = await fetch(`${ctx.base}${ctx.rotaIntrospeccao}`, {
        method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({ token: "qualquer-coisa" }),
      });
      if (r.ok) return { status: "aviso", detalhe: "a introspecção respondeu a chamador não autenticado (HTTP 200) — oráculo aberto (🧪 no anexo: não reprova)" };
      return { status: "ok", detalhe: `chamador não autenticado é recusado (HTTP ${r.status})` };
    },
  },
];

export const CHECK_IDS = CHECKS.map((c) => c.id);

export const DECLARADOS = [
  { clausula: "B.1.1/B.1.2", item: "Configuração real do `sandbox` e do site do embarque no navegador", porque: "atributo de DOM do hospedeiro; de fora só se vê o manifesto, e é o que o check `manifesto-fronteiras` cobra" },
  { clausula: "B.1.2", item: "O hospedeiro **recusa na admissão** manifesto servido de site same-site (e origem opaca)", porque: "a obrigação é RECUSAR, e a suíte só lê o manifesto de uma aplicação já admitida — provar recusa exigiria admitir uma aplicação same-site de propósito, por uma rota de admissão que a norma não especifica (lacuna 19). Reportado pelo laboratório A, que passava no check sem implementar a cláusula (mensagem 003, §5)" },
  { clausula: "B.2.1–B.2.5", item: "Envelope, sequência e evolução aditiva do canal `ghd.*`", porque: "`postMessage` entre janelas — exige navegador; a FORMA das mensagens é verificada pelo gate de wire (schema do envelope)" },
  { clausula: "B.2.3/B.2.4", item: "Verificação de `event.origin` e `event.source`; `targetOrigin` dirigido", porque: "comportamento de janela, não de HTTP" },
  { clausula: "B.4", item: "Contrato de admissão entregue por configuração", porque: "é o que o hospedeiro publica FORA da API, por aplicação admitida" },
  { clausula: "B.6.7", item: "Autoridade efetiva = capabilities(usuário) ∩ concessão(aplicação)", porque: "🧪; exige conhecer as capabilities do usuário no hospedeiro para comparar — a suíte vê só o resultado, e um conjunto pequeno não prova interseção" },
  { clausula: "B.8", item: "Modo embarcado (a app renderiza só o conteúdo)", porque: "obrigação do lado da APLICAÇÃO, e visual" },
  { clausula: "B.9", item: "Confiança assimétrica (re-sanitização, escopo derivado do contexto admitido)", porque: "montagem interna do hospedeiro, como o APH-7.1 no Nível 1" },
  { clausula: "B.10", item: "Rota canônica e prefixos reservados", porque: "depende do conjunto de rotas nativas do hospedeiro, que a suíte não conhece" },
];

// --- runner ------------------------------------------------------------------

export async function rodarSuiteFederacao(base, { appId, origemHospedeiro = null, log = console.log } = {}) {
  const ajv = ajvComSchemas();
  const sessao = process.env.APH_SESSAO;
  const credencialApp = process.env.APH_CREDENCIAL_APP;
  if (!sessao) throw new Error("APH_SESSAO ausente: a suíte precisa de uma sessão de usuário (variável de ambiente, nunca arquivo)");

  const rMan = await fetch(`${base}/federated/apps/${appId}/manifest`);
  if (!rMan.ok) throw new Error(`manifesto indisponível em /federated/apps/${appId}/manifest (HTTP ${rMan.status})`);
  const manifesto = await rMan.json();

  const rotaIntrospeccao = manifesto.endpoints?.introspect || "/auth/introspect";
  // Devolve SEMPRE o que aconteceu, nunca `null`. Resposta fora de 2xx é um fato
  // sobre o alvo (o §B.6.3 admite exatamente três formas, todas 2xx), e engoli-la
  // como `null` fazia checks lerem "não observei nada" como "está conforme" —
  // um hospedeiro que responde 404 a token inválido passava em tudo.
  const introspectar = async (token) => {
    const r = await fetch(`${base}${rotaIntrospeccao}`, {
      method: "POST",
      headers: { "content-type": "application/json", ...(credencialApp ? { authorization: `Bearer ${credencialApp}` } : {}) },
      body: JSON.stringify({ token }),
    });
    let corpo = null;
    try { corpo = await r.json(); } catch { corpo = null; }
    return { ok: r.ok, status: r.status, corpo };
  };

  const mintar = async () => {
    const r = await fetch(`${base}/federated/apps/${appId}/embed-token`, {
      method: "POST", headers: { authorization: `Bearer ${sessao}` },
    });
    if (!r.ok) throw new Error(`mint do grant recusado (HTTP ${r.status})`);
    return r.json();
  };
  // Dois grants por desenho: o uso único (B.6.1) faz de cada introspecção um consumo,
  // e um único grant tornaria o check de bearer falso-positivo.
  const grantIntocado = await mintar();
  const grant = await mintar();
  const grantParaConsumo = await mintar();
  const introspeccaoGrant = await introspectar(grant.token);

  const ctx = { base, ajv, manifesto, grant, grantIntocado, grantParaConsumo, introspeccaoGrant, sessao, appId, origemHospedeiro, rotaIntrospeccao, introspectar };
  const resultados = [];
  for (const c of CHECKS) {
    let r;
    try { r = await c.run(ctx); }
    catch (e) { r = { status: "falha", detalhe: `erro ao executar: ${e.message}` }; }
    resultados.push({ id: c.id, clausula: c.clausula, titulo: c.titulo, ...r });
    const icone = r.status === "ok" ? "✅" : r.status === "aviso" ? "🟡" : "❌";
    log(`${icone} ${c.id} (${c.clausula}) — ${r.detalhe}`);
  }
  const apto = resultados.every((r) => r.status !== "falha");
  return { resultados, apto };
}

const { pathToFileURL } = await import("node:url");
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [base] = process.argv.slice(2).filter((a) => !a.startsWith("--"));
  const arg = (nome) => { const i = process.argv.indexOf(`--${nome}`); return i > 0 ? process.argv[i + 1] : null; };
  if (!base) {
    console.error("uso: node suite-federacao.mjs <base-url> --app <app_id> [--origem <origem-do-hospedeiro>]");
    process.exit(2);
  }
  const { resultados, apto } = await rodarSuiteFederacao(base, { appId: arg("app"), origemHospedeiro: arg("origem") });
  console.log(`\n${apto ? "APTO" : "NÃO APTO"} — ${resultados.filter((r) => r.status === "ok").length}/${resultados.length} checks; ${DECLARADOS.length} itens para autodeclaração`);
  process.exit(apto ? 0 : 1);
}
