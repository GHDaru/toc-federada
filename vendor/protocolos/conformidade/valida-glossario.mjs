// Gate do glossário (spec 035). Roda no CI (Gate 7).
//
// O teste de aptidão que o Anexo B fixou é "um autor que só leu GHDaru/protocolos
// consegue implementar o seu lado?". Sigla sem definição reprova esse teste em
// silêncio: o leitor não percebe que lhe falta uma peça, ele só entende menos.
//
// Duas cobranças:
//   1. toda sigla usada no normativo tem entrada em padrao/glossario.md
//   2. a PRIMEIRA ocorrência de cada sigla, em cada documento, vem por extenso
//
// O que fica de fora da varredura, e por quê:
//   - blocos de código e trechos entre crases: um exemplo de JSON não é prosa;
//   - identificadores em CamelCase (ActionSpec): são nomes de tipos, e estão na §3
//     do glossário;
//   - identificadores de requisito (APH-4.1, B.6.3): são referências cruzadas, e a
//     sigla APH que os inicia já é cobrada por conta própria;
//   - nomes de arquivo do repositório (README, CHANGELOG, HISTORICO): são caminhos,
//     não vocabulário. A lista é curta e está aqui à vista de propósito, porque
//     lista de exceção escondida é o jeito silencioso de um gate parar de morder.
//
// Uso: node valida-glossario.mjs

import { readFileSync } from "node:fs";
import { dirname, resolve, join } from "node:path";
import { fileURLToPath } from "node:url";

const RAIZ = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const GLOSSARIO = join(RAIZ, "padrao/glossario.md");
const DOCS = ["padrao/padrao-aph.md", "padrao/anexo-a-wire-format.md", "padrao/anexo-b-federacao.md"];

// Palavras normativas do §0: maiúsculas por convenção, não por serem siglas.
// O próprio glossário diz isso, e o gate repete para não depender de leitura.
const NORMATIVAS = new Set(["DEVE", "DEVEM", "DEVERIA", "DEVERIAM", "PODE", "PODEM", "NÃO", "NAO"]);
const NOMES_DE_ARQUIVO = new Set(["README", "CHANGELOG", "HISTORICO"]);
// Verbos do HTTP: têm entrada no glossário, mas escrever "o método POST (Verbos do
// HTTP)" na prosa seria pior que não escrever nada. Ficam definidos e não são
// cobrados na primeira ocorrência.
const VERBOS_HTTP = new Set(["GET", "POST", "PUT", "DELETE", "PATCH"]);
// Sigla que só existe dentro de nome de produto ("Vercel AI SDK"). Expandi-la seria
// inventar um nome que o produto não tem, e a revisão da spec 035 pegou exatamente
// isso acontecendo por pressão deste gate. Fica definida no glossário e não é cobrada.
const EM_NOME_DE_PRODUTO = new Set(["AI"]);

/** Remove blocos cercados, trechos entre crases e identificadores de requisito.
    O bloco de código vira o MESMO número de quebras de linha que ocupava: colapsá-lo
    num espaço deslocaria a numeração e faria o gate apontar a linha errada. */
function soProsa(md) {
  return md
    .replace(/```[\s\S]*?```/g, (bloco) => "\n".repeat((bloco.match(/\n/g) || []).length))
    .replace(/`[^`\n]*`/g, " ")
    .replace(/\bAPH-\d+\.(\d+(\.\d+)?|\*)/g, "APH")   // referência cruzada, não sigla nova
    .replace(/\bB\.\d+\.\d+\b/g, " ")
    .replace(/\bFR-\d+\b/g, " ")                    // identificador de requisito do laboratório
    .replace(/\b§?A\.\d+(\.\d+)?\b/g, " ");
}

/** Sigla = duas ou mais maiúsculas seguidas, com dígitos, hífen ou "+N" opcionais, e
    admitindo UMA minúscula inicial colada (eTLD+1). Sem essa minúscula inicial o gate
    era cego justamente a uma das siglas que motivaram a spec: a revisão da 035 provou
    isso acrescentando `eFOO+1` ao texto sem que nada acusasse.
    CamelCase (ActionSpec) continua fora, porque exige a segunda letra maiúscula. */
const RE_SIGLA = /\b[a-z]?[A-ZÁÉÍÓÚÂÊÔÃÕÇ]{2,}(?:[0-9]+)?(?:[-+][A-Z0-9]+)?\b/g;

/** Normaliza a forma citada para a chave do glossário: LLM01 -> LLM01, UTF-8 -> UTF-8. */
function siglasDe(texto) {
  return [...texto.matchAll(RE_SIGLA)].map((m) => m[0])
    .filter((s) => !NORMATIVAS.has(s) && !NOMES_DE_ARQUIVO.has(s) && !VERBOS_HTTP.has(s)
      && !EM_NOME_DE_PRODUTO.has(s));
}

// --- glossário: sigla -> por extenso ----------------------------------------
const glossario = readFileSync(GLOSSARIO, "utf8");
const entradas = new Map();
for (const linha of glossario.split("\n")) {
  const casa = linha.match(/^\|\s*\*\*([^*]+)\*\*\s*\|\s*([^|]+?)\s*\|/);
  if (!casa) continue;
  const extenso = casa[2].trim();
  // uma linha pode cobrir várias siglas irmãs: "LLM01, LLM06" ou "MAJOR, MINOR, PATCH"
  for (const sigla of casa[1].split(",").map((s) => s.trim()).filter(Boolean))
    entradas.set(sigla, extenso);
}

const falhas = [];
if (entradas.size === 0) falhas.push("glossário sem nenhuma entrada legível — a tabela do §1 mudou de formato?");

/** A primeira ocorrência está expandida se a mesma linha traz o "por extenso" do
    glossário. A coluna costuma ter duas formas, o nome original e a tradução entre
    parênteses ("Finite State Machine (máquina de estados finitos)"), e QUALQUER UMA
    das duas serve: o texto do padrão é em português, e obrigar o nome em inglês
    forçaria uma expansão que ninguém escreveria. Bastam as duas primeiras palavras
    da forma escolhida, o que evita falso negativo por diferença de pontuação. */
function expandidaNaLinha(linha, sigla, extenso) {
  const dentro = extenso.match(/\(([^)]+)\)/)?.[1] || "";
  const fora = extenso.replace(/\([^)]*\)/g, " ");
  const semAcento = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const duasPalavras = (t) => t.split(/[\s,]+/).filter(Boolean).slice(0, 2).join(" ");
  return [fora, dentro].filter(Boolean)
    .some((forma) => semAcento(linha).includes(semAcento(duasPalavras(forma))));
}

const usadas = new Map();   // sigla -> Set(documento)
for (const doc of DOCS) {
  const prosa = soProsa(readFileSync(join(RAIZ, doc), "utf8"));
  const linhas = prosa.split("\n");
  const jaVista = new Set();
  linhas.forEach((linha, i) => {
    // Citação em bloco não se edita, e não é onde se ensina um termo: a epígrafe do
    // padrão é reproduzida verbatim na constituição do livro, e expandir a sigla dentro
    // dela para satisfazer este gate criaria deriva entre os dois (Princípio VIII).
    if (/^>\s*\*?"[^"]*"\*?\s*$/.test(linha.trim())) return;
    for (const sigla of siglasDe(linha)) {
      if (!usadas.has(sigla)) usadas.set(sigla, new Set());
      usadas.get(sigla).add(doc);
      if (jaVista.has(sigla)) continue;
      jaVista.add(sigla);
      const extenso = entradas.get(sigla);
      if (!extenso) {
        falhas.push(`${doc}:${i + 1}: a sigla "${sigla}" é usada e NÃO tem entrada em padrao/glossario.md`);
        continue;
      }
      if (!expandidaNaLinha(linha, sigla, extenso))
        falhas.push(`${doc}:${i + 1}: primeira ocorrência de "${sigla}" não vem por extenso — esperado algo com "${extenso}" na mesma linha`);
    }
  });
}

// Entrada de glossário que nenhum documento usa: o glossário também envelhece.
// A busca aqui é por ocorrência literal no texto BRUTO, e não na prosa filtrada:
// entrada usada só dentro de um exemplo de código continua sendo usada, e entradas
// legítimas com minúsculas (SemVer, eTLD+1) não podem ser dadas como órfãs.
const prosaToda = DOCS.map((d) => readFileSync(join(RAIZ, d), "utf8")).join("\n");
for (const sigla of entradas.keys())
  if (!prosaToda.includes(sigla))
    falhas.push(`o glossário define "${sigla}", que nenhum documento normativo usa — entrada órfã`);

if (falhas.length) {
  for (const f of falhas) console.error(`FALHA ${f}`);
  console.error(`\nglossário: ${falhas.length} falha(s)`);
  process.exit(1);
}

console.log(`glossário ok: ${entradas.size} siglas definidas, todas usadas, todas por extenso na primeira ocorrência de cada um dos ${DOCS.length} documentos`);
