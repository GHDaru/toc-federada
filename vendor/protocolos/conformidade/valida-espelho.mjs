// Verificador de deriva entre a norma e o livro (spec 035, Princípio VIII).
//
// NÃO é gate de CI, e a razão é honesta: o CI de um repositório não tem o outro.
// Buscar o arquivo remoto dependeria de rede e de credencial de repositório privado,
// e um gate que às vezes passa por indisponibilidade é pior que uma ausência declarada.
// Ele roda contra um clone local, e o seu lugar é antes de fechar uma entrega normativa.
//
// O que ele compara:
//   1. a versão do padrão que o livro anuncia × a que o padrão declara
//   2. os anexos e as suítes que existem × os que o livro lista
//   3. as siglas presentes NOS DOIS glossários, apontando as que divergem na primeira
//      palavra da expansão (o da norma manda, Princípio VIII)
//
// O alcance do item 3 é estreito, e a revisão da spec 035 mostrou o quanto: ele compara
// a expansão, não a descrição. A definição errada de LLM06 passou por aqui justamente
// por isso, e a linha do glossário da norma nem tinha contraparte do lado do livro.
//
// O que ele NÃO faz: ler o mérito dos capítulos. Um requisito que mudou de sentido e
// continua citado com o mesmo nome passa por aqui. Isso é trabalho de leitura humana,
// e é o motivo de o princípio falar em "verificar", não em "rodar o script".
//
// Uso: node valida-espelho.mjs --livro /caminho/para/aph-livro

import { readFileSync, existsSync } from "node:fs";
import { dirname, resolve, join } from "node:path";
import { fileURLToPath } from "node:url";

const RAIZ = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const i = process.argv.indexOf("--livro");
const LIVRO = i > 0 ? process.argv[i + 1] : null;
if (!LIVRO || !existsSync(LIVRO)) {
  console.error("uso: node valida-espelho.mjs --livro <caminho do clone de GHDaru/aph-livro>");
  process.exit(2);
}

const ler = (base, rel) => (existsSync(join(base, rel)) ? readFileSync(join(base, rel), "utf8") : null);
const avisos = [];

// 1. versão anunciada
const padrao = ler(RAIZ, "padrao/padrao-aph.md") || "";
const versao = padrao.match(/^# Padrão APH (v\d+\.\d+)/m)?.[1];
const readmeLivro = ler(LIVRO, "livro/README.md") || "";
const anunciada = readmeLivro.match(/Padrão APH (v\d+\.\d+)/)?.[1];
if (versao && anunciada && versao !== anunciada)
  avisos.push(`o livro anuncia o Padrão APH ${anunciada}; a norma está em ${versao}`);

// 2. artefatos que existem e o livro deveria listar
for (const [arquivo, rotulo] of [
  ["padrao/anexo-a-wire-format.md", "Anexo A"],
  ["padrao/anexo-b-federacao.md", "Anexo B"],
  ["padrao/glossario.md", "glossário da norma"],
  ["conformidade/README.md", "suíte do Nível 1"],
  ["conformidade/README-federacao.md", "suíte da federação"],
]) {
  if (!ler(RAIZ, arquivo)) continue;
  const nome = arquivo.split("/").pop();
  if (!readmeLivro.includes(nome)) avisos.push(`o livro não menciona o ${rotulo} (\`${arquivo}\`)`);
}

// 3. siglas: o glossário do livro não pode divergir do da norma
const siglasDe = (md) => {
  const m = new Map();
  for (const linha of (md || "").split("\n")) {
    const casa = linha.match(/^\|\s*\*\*([^*]+)\*\*\s*\|\s*([^|]+?)\s*\|/);
    if (casa) for (const s of casa[1].split(",").map((x) => x.trim())) m.set(s, casa[2].trim());
  }
  return m;
};
const daNorma = siglasDe(ler(RAIZ, "padrao/glossario.md"));
const doLivro = siglasDe(ler(LIVRO, "livro/glossario.md"));
const primeiraPalavra = (t) => t.split(/[\s(/]+/)[0].toLowerCase();
for (const [sigla, extenso] of daNorma)
  if (doLivro.has(sigla) && primeiraPalavra(doLivro.get(sigla)) !== primeiraPalavra(extenso))
    avisos.push(`a sigla ${sigla} diverge: a norma diz "${extenso}", o livro diz "${doLivro.get(sigla)}"`);

if (avisos.length) {
  for (const a of avisos) console.error(`DERIVA ${a}`);
  console.error(`\n${avisos.length} ponto(s) de deriva. O Princípio VIII manda corrigir, ou registrar como dívida com data no CHANGELOG dos dois lados.`);
  process.exit(1);
}
const emComum = [...daNorma.keys()].filter((k) => doLivro.has(k)).length;
console.log(`espelho ok: o livro anuncia ${anunciada} e lista os artefatos que existem.`);
console.log(`  siglas: ${emComum} das ${daNorma.size} da norma têm contraparte no glossário do livro, e nenhuma delas diverge na primeira palavra da expansão.`);
console.log(`  o que isto NÃO cobre: divergência de SIGNIFICADO na descrição (foi assim que o LLM06 errado passou), sigla que só um dos lados define, e o mérito dos capítulos. Verificar continua sendo ler.`);
