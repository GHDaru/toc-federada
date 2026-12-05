// Gate da matriz de obrigação por lado (spec 034). Roda no CI (Gate 4).
// A matriz (padrao/matriz-obrigacoes.json) diz, por cláusula do Anexo B e por
// requisito do §4.9 do padrão, de quem é a obrigação e como ela se verifica.
// Prosa envelhece em silêncio; este gate não deixa:
//
//   1. sem cláusula órfã     — toda cláusula B.x.y do anexo tem entrada
//   2. sem requisito órfão   — todo APH-9.x do §4.9 tem entrada
//   3. sem entrada fantasma  — toda entrada corresponde a algo que existe
//   4. sem promessa vazia    — `verificacao: "suite"` aponta para check(s) que EXISTEM
//   5. sem check órfão       — todo check da suíte é reivindicado por alguma entrada
//   6. sem lacuna de motivo  — `schema`, `declarado` e cobertura `parcial` exigem `motivo`
//
// O item 6 existe por causa de um defeito real: cobertura parcial lida como total
// foi o que a revisão da spec 033 encontrou. Dizer o que NÃO se cobre é metade do
// valor desta matriz.
//
// Uso: node valida-matriz.mjs

import { readFileSync } from "node:fs";
import { dirname, resolve, join } from "node:path";
import { fileURLToPath } from "node:url";
import { CHECK_IDS } from "./suite-federacao.mjs";
import { CHECK_IDS as CHECK_IDS_FIO } from "./suite.mjs";

const RAIZ = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const anexo = readFileSync(join(RAIZ, "padrao/anexo-b-federacao.md"), "utf8");
const padrao = readFileSync(join(RAIZ, "padrao/padrao-aph.md"), "utf8");
const matriz = JSON.parse(readFileSync(join(RAIZ, "padrao/matriz-obrigacoes.json"), "utf8"));

const LADOS = new Set(Object.keys(matriz._lados || {}));
const falhas = [];

// Cláusula normativa do anexo: id em negrito, no início da linha ou de um item de
// lista/citação. A tolerância a `>` e a indentação é deliberada — o anexo já usa as
// duas formas, e um id que escapasse sairia PARECENDO coberto.
const idsEm = (texto, re) => new Set([...texto.matchAll(re)].map((m) => m[1]));
const noAnexo = idsEm(anexo, /^[>\s-]*\*\*(B\.\d+\.\d+)\.?(?:\*\*| )/gm);
// Requisitos do §4.9 do padrão (a federação): APH-9.x
const secao49 = padrao.slice(padrao.indexOf("### 4.9 Federação"), padrao.indexOf("## 5. Maturidade"));
const noPadrao = idsEm(secao49, /^[>\s-]*\*\*(APH-9\.\d+)\*\*/gm);
// Requisitos do fio (§4.1 a §4.8) — spec 038. Fecha a L6 do lado do fio, que a
// spec 034 fechou só para a federação.
const secaoFio = padrao.slice(padrao.indexOf("## 4. Requisitos"), padrao.indexOf("### 4.9 Federação"));
const noFio = idsEm(secaoFio, /^[>\s-]*\*\*(APH-[1-8]\.\d+)\*\*/gm);

const entradas = [
  ...(matriz.clausulas || []).map((c) => ({ ...c, universo: "anexo" })),
  ...(matriz.requisitos_padrao || []).map((c) => ({ ...c, universo: "padrao" })),
  ...(matriz.requisitos_fio || []).map((c) => ({ ...c, universo: "fio" })),
];
const naMatriz = new Map(entradas.map((c) => [c.id, c]));

for (const id of noAnexo)
  if (!naMatriz.has(id)) falhas.push(`cláusula ${id} existe no Anexo B e NÃO está na matriz — obrigação sem dono declarado`);
for (const id of noPadrao)
  if (!naMatriz.has(id)) falhas.push(`requisito ${id} existe no §4.9 do padrão e NÃO está na matriz — obrigação sem dono declarado`);
for (const id of noFio)
  if (!naMatriz.has(id)) falhas.push(`requisito ${id} existe no fio (§4.1–§4.8) e NÃO está na matriz — obrigação sem dono declarado`);

const UNIVERSOS = {
  anexo: { ids: noAnexo, onde: "Anexo B", checks: CHECK_IDS },
  padrao: { ids: noPadrao, onde: "§4.9 do padrão", checks: CHECK_IDS },
  fio: { ids: noFio, onde: "fio (§4.1–§4.8) do padrão", checks: CHECK_IDS_FIO },
};

for (const c of entradas) {
  const u = UNIVERSOS[c.universo];
  if (!u.ids.has(c.id))
    falhas.push(`entrada ${c.id} está na matriz e NÃO existe no ${u.onde} — a matriz descreve um documento que não é este`);
}

const reivindicados = new Set();
for (const c of entradas) {
  if (!LADOS.has(c.lado)) falhas.push(`${c.id}: lado "${c.lado}" fora do vocabulário (${[...LADOS].join(", ")})`);
  if (!c.obrigacao || c.obrigacao.length < 10) falhas.push(`${c.id}: sem resumo utilizável da obrigação`);
  if (c.check) falhas.push(`${c.id}: usa \`check\` (singular); o campo é \`checks\`, lista — uma cláusula costuma ser verificada por mais de um`);

  if (c.verificacao === "suite") {
    const doUniverso = UNIVERSOS[c.universo].checks;
    const nomeSuite = c.universo === "fio" ? "suíte do fio" : "suíte da federação";
    if (!Array.isArray(c.checks) || !c.checks.length) falhas.push(`${c.id}: verificacao "suite" sem \`checks\``);
    else for (const ck of c.checks) {
      if (!doUniverso.includes(ck))
        falhas.push(`${c.id}: aponta para o check "${ck}", que NÃO existe na ${nomeSuite} — promessa de verificação sem verificação`);
      else reivindicados.add(ck);
    }
    if (c.parcial && !c.motivo)
      falhas.push(`${c.id}: cobertura marcada \`parcial\` sem \`motivo\` — cobertura parcial lida como total é o defeito que este campo existe para evitar`);
  } else if (c.verificacao === "schema" || c.verificacao === "declarado") {
    if (c.parcial) falhas.push(`${c.id}: \`parcial\` só faz sentido em verificacao "suite"`);
    if (!c.motivo) falhas.push(`${c.id}: verificacao "${c.verificacao}" exige \`motivo\` — dizer o que não é verificado é metade do valor da matriz`);
  } else {
    falhas.push(`${c.id}: verificacao "${c.verificacao}" fora do vocabulário (suite | schema | declarado)`);
  }
}

for (const [ck, suite] of [...CHECK_IDS.map((c) => [c, "suíte da federação"]), ...CHECK_IDS_FIO.map((c) => [c, "suíte do fio"])])
  if (!reivindicados.has(ck))
    falhas.push(`o check "${ck}" existe na ${suite} e NENHUMA entrada o reivindica — check sem cláusula é comportamento exigido sem norma`);

if (falhas.length) {
  for (const f of falhas) console.error(`FALHA ${f}`);
  console.error(`\nmatriz de obrigações: ${falhas.length} falha(s)`);
  process.exit(1);
}

const conta = (chave) => entradas.reduce((acc, c) => ({ ...acc, [c[chave]]: (acc[c[chave]] || 0) + 1 }), {});
const fmt = (o) => Object.entries(o).map(([k, v]) => `${k} ${v}`).join(" · ");
const parciais = entradas.filter((c) => c.parcial).length;
console.log(`matriz ok: ${entradas.length} obrigações (${noAnexo.size} cláusulas do Anexo B + ${noPadrao.size} requisitos do §4.9 + ${noFio.size} requisitos do fio §4.1–§4.8), todas com lado e verificação`);
console.log(`  por lado: ${fmt(conta("lado"))} | por verificação: ${fmt(conta("verificacao"))} | cobertura parcial declarada: ${parciais}`);
