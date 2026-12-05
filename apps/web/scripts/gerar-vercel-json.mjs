#!/usr/bin/env node
// Gera apps/web/vercel.json a partir de deploy/producao.json (spec 013, contrato de
// descritores §3.1 e §3.2; ADR 0020, decisão 3). O arquivo versionado é BYTE A BYTE o que
// este gerador produz (regra V-8): editar o vercel.json à mão é a sabotagem S-24.
//
// Uso:
//   node scripts/gerar-vercel-json.mjs                 # escreve apps/web/vercel.json
//   node scripts/gerar-vercel-json.mjs --saida -       # escreve na saída padrão
//   node scripts/gerar-vercel-json.mjs --parametros <arquivo.json>
//
// Recusa (sai 1, com o motivo na primeira palavra do erro): PARAMETRO_AUSENTE, NAO_HTTPS,
// COM_CAMINHO, MESMO_SITE, ESTADO_INVALIDO, HOSPEDEIRO_INESPERADO. Sem dependência e sem
// rede.
//
// O "mesmo site" daqui é uma conferência estreita e declarada: o hospedeiro deste ciclo é
// exatamente https://app.ghdaru.com.br, cujo site (eTLD+1, com `com.br` sufixo público) é
// `ghdaru.com.br`, e a interface não pode ser esse host nem um subdomínio dele. A conferência
// pela Public Suffix List completa é do gerador do manifesto (T-25, ADR 0021).
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const AQUI = dirname(fileURLToPath(import.meta.url));
const RAIZ = resolve(AQUI, "..", "..", "..");
const HOSPEDEIRO_DESTE_CICLO = "https://app.ghdaru.com.br";
const SITE_DO_HOSPEDEIRO = "ghdaru.com.br";
const ESTADOS = new Set(["sugerido", "decidido-pelo-dono"]);
const ORIGENS = ["origem_da_interface", "origem_da_api", "origem_do_hospedeiro"];

function recusar(motivo, detalhe) {
  process.stderr.write(`${motivo}: ${detalhe}\n`);
  process.exit(1);
}

function argumento(nome) {
  const i = process.argv.indexOf(nome);
  return i >= 0 ? process.argv[i + 1] : undefined;
}

function origem(parametros, campo) {
  const bruto = parametros[campo];
  if (typeof bruto !== "string" || !bruto.trim()) recusar("PARAMETRO_AUSENTE", campo);
  let url;
  try {
    url = new URL(bruto);
  } catch {
    recusar("NAO_HTTPS", `${campo} não é uma URL: ${bruto}`);
  }
  if (url.protocol !== "https:") recusar("NAO_HTTPS", `${campo} = ${bruto}`);
  if (url.origin !== bruto) recusar("COM_CAMINHO", `${campo} tem caminho, consulta ou fragmento: ${bruto}`);
  return url;
}

export function gerar(parametros) {
  if (!ESTADOS.has(parametros.estado)) {
    recusar("ESTADO_INVALIDO", `estado = ${parametros.estado}; esperado um de ${[...ESTADOS].join(", ")}`);
  }
  const [interface_, api, hospedeiro] = ORIGENS.map((campo) => origem(parametros, campo));
  if (hospedeiro.origin !== HOSPEDEIRO_DESTE_CICLO) {
    recusar("HOSPEDEIRO_INESPERADO", `origem_do_hospedeiro = ${hospedeiro.origin}; neste ciclo, ${HOSPEDEIRO_DESTE_CICLO}`);
  }
  const host = interface_.hostname;
  if (host === SITE_DO_HOSPEDEIRO || host.endsWith(`.${SITE_DO_HOSPEDEIRO}`)) {
    recusar("MESMO_SITE", `origem_da_interface (${host}) está no site do hospedeiro (${SITE_DO_HOSPEDEIRO})`);
  }
  const has = [{ type: "host", value: host }];
  return {
    $schema: "https://openapi.vercel.sh/vercel.json",
    headers: [
      {
        source: "/(.*)",
        headers: [{ key: "Content-Security-Policy", value: `frame-ancestors ${hospedeiro.origin}` }],
      },
    ],
    rewrites: [
      { source: "/aph/:path*", has, destination: `${api.origin}/aph/:path*` },
      { source: "/toc/:path*", has, destination: `${api.origin}/toc/:path*` },
      { source: "/saude", has, destination: `${api.origin}/saude` },
      { source: "/((?!aph/|toc/|saude$).*)", destination: "/index.html" },
    ],
  };
}

const caminhoDosParametros = argumento("--parametros") ?? resolve(RAIZ, "deploy", "producao.json");
const parametros = JSON.parse(readFileSync(caminhoDosParametros, "utf-8"));
const texto = `${JSON.stringify(gerar(parametros), null, 2)}\n`;
const saida = argumento("--saida") ?? resolve(RAIZ, "apps", "web", "vercel.json");
if (saida === "-") process.stdout.write(texto);
else writeFileSync(saida, texto);
