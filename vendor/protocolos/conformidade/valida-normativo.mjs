// Gate dos invariantes normativos (spec 035). Roda no CI (Gate 6).
//
// A spec 035 reescreveu os três documentos normativos por inteiro, por motivo
// editorial. Reescrita de texto que carrega obrigação é a maneira mais fácil de
// mudar a norma sem que ninguém revise a mudança como mudança. Este gate existe
// para tornar isso impossível de passar despercebido.
//
// Ele extrai, de cada requisito (APH-x.y) e de cada cláusula (B.x.y):
//   - a maturidade declarada (✅ comprovado, ⚗️ parcial, 🧪 desenhado)
//   - a contagem de cada palavra normativa (DEVE, NÃO DEVE, DEVERIA, NÃO DEVERIA, PODE)
// e compara com o instantâneo em padrao/invariantes-normativos.json, tirado ANTES
// da reescrita. Requisito que sumiu, apareceu, mudou de maturidade ou trocou a força
// de uma obrigação derruba o gate.
//
// O QUE ELE NÃO PEGA, e está dito aqui para que ninguém suponha o contrário:
//   - trocar o OBJETO de uma obrigação ("o hospedeiro DEVE verificar X" para
//     "...verificar Y") mantém maturidade e contagem, e passa;
//   - NEGAÇÃO LEXICAL não é contada. Só "NÃO DEVE" conta como negativa, então inverter
//     "NADA que venha do frame DEVE ser usado como parâmetro de autorização" para
//     "QUALQUER COISA que venha do frame DEVE ser usada..." passa em verde. A revisão da
//     spec 035 demonstrou essa inversão exata no §B.9.4, que é a cláusula do delegado
//     confuso;
//   - perda de ressalva que não mude contagem nem maturidade.
// Os três são trabalho de revisão humana, e é por isso que o Maestro exige revisão
// independente além do gate.
//
// Uso: node valida-normativo.mjs              verifica contra o instantâneo
//      node valida-normativo.mjs --gravar     regrava o instantâneo (mudança normativa deliberada)

import { readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve, join } from "node:path";
import { fileURLToPath } from "node:url";

const RAIZ = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const INSTANTANEO = join(RAIZ, "padrao/invariantes-normativos.json");

const DOCS = [
  { arquivo: "padrao/padrao-aph.md", padrao: /\*\*(APH-\d+\.\d+)\*\*/ },
  { arquivo: "padrao/anexo-b-federacao.md", padrao: /\*\*(B\.\d+\.\d+)(?:\*\*| )/ },
  // O Anexo A não numera requisitos, numera seções: a unidade dele é o §A.N. A revisão
  // da spec 035 mostrou o custo de deixá-lo fora — os dois desvios de sentido que
  // escaparam à reescrita estavam justamente nele.
  { arquivo: "padrao/anexo-a-wire-format.md", padrao: /^## (A\.\d+)/, porSecao: true },
];

// Ordem importa: "NÃO DEVERIA" e "NÃO DEVE" precisam ser contados antes de
// "DEVERIA" e "DEVE", senão a negativa seria contada como a positiva.
const PALAVRAS = ["NÃO DEVERIA", "NÃO DEVE", "DEVERIA", "DEVE", "PODE"];
const MATURIDADES = ["✅", "⚗️", "🧪"];

/** Um "bloco" é o texto de um requisito: da linha onde o id aparece até o próximo id. */
function blocos(texto, padraoId, porSecao = false) {
  const linhas = texto.split("\n");
  if (porSecao) {
    // Seção = do cabeçalho até o próximo cabeçalho de mesmo nível.
    const achados = [];
    let atual = null;
    for (const linha of linhas) {
      const casa = linha.match(padraoId);
      if (casa) { if (atual) achados.push(atual); atual = { id: casa[1], texto: linha }; }
      else if (atual) {
        if (/^## /.test(linha)) { achados.push(atual); atual = null; }
        else atual.texto += "\n" + linha;
      }
    }
    if (atual) achados.push(atual);
    return achados;
  }
  const achados = [];
  let atual = null;
  for (const linha of linhas) {
    const casa = linha.match(padraoId);
    if (casa) {
      if (atual) achados.push(atual);
      atual = { id: casa[1], texto: linha };
    } else if (atual) {
      // continuação: linha indentada ou de citação pertence ao requisito anterior
      if (/^(\s{2,}|>|\*)/.test(linha) && linha.trim()) atual.texto += "\n" + linha;
      else if (/^#{1,4}\s/.test(linha)) { achados.push(atual); atual = null; }
    }
  }
  if (atual) achados.push(atual);
  return achados;
}

function extrair() {
  const mapa = {};
  for (const { arquivo, padrao, porSecao } of DOCS) {
    const texto = readFileSync(join(RAIZ, arquivo), "utf8");
    const doDoc = {};
    for (const b of blocos(texto, padrao, porSecao)) {
      let resto = b.texto;
      const palavras = {};
      for (const p of PALAVRAS) {
        const partes = resto.split(p);
        if (partes.length > 1) palavras[p] = partes.length - 1;
        resto = partes.join("\u0000");            // consome, para a positiva não recontar a negativa
      }
      // a maturidade é o primeiro marcador da linha do id (os do corpo são citações)
      const cabecalho = b.texto.split("\n")[0];
      const maturidade = MATURIDADES.find((m) => cabecalho.includes(m)) || null;
      if (doDoc[b.id]) {
        console.error(`FALHA ${b.id} aparece mais de uma vez como requisito em ${arquivo}`);
        process.exitCode = 1;
      }
      doDoc[b.id] = { maturidade, palavras };
    }
    mapa[arquivo] = doDoc;
  }
  return mapa;
}

const atual = extrair();

if (process.argv.includes("--gravar")) {
  writeFileSync(INSTANTANEO, JSON.stringify({
    _sobre: "Instantaneo dos invariantes normativos: por requisito, a maturidade e a contagem de palavras normativas. Gerado por conformidade/valida-normativo.mjs --gravar. Regravar so em mudanca normativa DELIBERADA, com spec propria — regravar para 'consertar' o gate anula o gate.",
    documentos: atual,
  }, null, 2) + "\n");
  const total = Object.values(atual).reduce((n, d) => n + Object.keys(d).length, 0);
  console.log(`instantâneo gravado: ${total} requisitos em ${Object.keys(atual).length} documentos`);
  process.exit(0);
}

const esperado = JSON.parse(readFileSync(INSTANTANEO, "utf8")).documentos;
const falhas = [];
const fmt = (p) => Object.entries(p || {}).map(([k, v]) => `${k}×${v}`).join(", ") || "nenhuma";

for (const arquivo of new Set([...Object.keys(esperado), ...Object.keys(atual)])) {
  const antes = esperado[arquivo] || {};
  const agora = atual[arquivo] || {};
  for (const id of Object.keys(antes))
    if (!agora[id]) falhas.push(`${arquivo}: o requisito ${id} SUMIU do texto`);
  for (const id of Object.keys(agora))
    if (!antes[id]) falhas.push(`${arquivo}: o requisito ${id} APARECEU sem estar no instantâneo — requisito novo é mudança normativa, não editorial`);
  for (const id of Object.keys(agora).filter((i) => antes[i])) {
    if (agora[id].maturidade !== antes[id].maturidade)
      falhas.push(`${arquivo}: ${id} mudou de maturidade "${antes[id].maturidade}" para "${agora[id].maturidade}"`);
    if (JSON.stringify(agora[id].palavras) !== JSON.stringify(antes[id].palavras))
      falhas.push(`${arquivo}: ${id} mudou a força das obrigações — antes ${fmt(antes[id].palavras)}; agora ${fmt(agora[id].palavras)}`);
  }
}

if (falhas.length) {
  for (const f of falhas) console.error(`FALHA ${f}`);
  console.error(`\ninvariantes normativos: ${falhas.length} divergência(s). Se a mudança é normativa e deliberada, ela precisa de spec própria e de \`--gravar\`; se é editorial, o texto está errado.`);
  process.exit(1);
}

const total = Object.values(atual).reduce((n, d) => n + Object.keys(d).length, 0);
const porMaturidade = {};
for (const d of Object.values(atual)) for (const r of Object.values(d)) {
  const k = r.maturidade || "sem marcador";
  porMaturidade[k] = (porMaturidade[k] || 0) + 1;
}
console.log(`invariantes normativos ok: ${total} requisitos com maturidade e força inalteradas (${Object.entries(porMaturidade).map(([k, v]) => `${k} ${v}`).join(" · ")})`);
