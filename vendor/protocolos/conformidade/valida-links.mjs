// Gate de links da especificação (spec 028, fase 2).
//
// A divisão em dois repositórios levou o motor de publicação para o livro — e,
// com ele, o verificador de links que falhava o build em alvo inexistente. Este
// script devolve a garantia ao lado normativo: **link relativo apontando para
// arquivo que não existe reprova**. Sem ele, a especificação poderia publicar
// uma referência quebrada sem ninguém perceber, que é exatamente o defeito que
// esta divisão criou (o `skills.md` esquecido, pego na extração do livro).
//
// Escopo deliberado: só links relativos, que são os que este repositório pode
// garantir. URLs externas (incl. as do site do livro) não são buscadas — seriam
// rede no CI e falso-vermelho quando o alvo estiver fora do ar.
//
// Uso: node valida-links.mjs

import { readFileSync, readdirSync, statSync, existsSync } from "node:fs";
import { dirname, resolve, join, relative, posix } from "node:path";
import { fileURLToPath } from "node:url";

const RAIZ = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const IGNORAR = new Set([".git", "node_modules", "docs"]);

function colher(dir, acc = []) {
  for (const nome of readdirSync(dir)) {
    if (IGNORAR.has(nome)) continue;
    const p = join(dir, nome);
    if (statSync(p).isDirectory()) colher(p, acc);
    else if (nome.endsWith(".md")) acc.push(p);
  }
  return acc;
}

const quebrados = [];
let conferidos = 0;

for (const arq of colher(RAIZ)) {
  const texto = readFileSync(arq, "utf8");
  for (const [, alvoBruto] of texto.matchAll(/\]\(([^)\s]+)\)/g)) {
    if (/^(https?:|mailto:|#)/.test(alvoBruto)) continue;
    const [alvo] = alvoBruto.split("#");
    if (!alvo) continue;                       // âncora pura, na própria página
    conferidos++;
    const destino = resolve(dirname(arq), decodeURIComponent(alvo));
    if (!existsSync(destino)) {
      quebrados.push(`${posix.join(...relative(RAIZ, arq).split(/[\\/]/))} -> ${alvoBruto}`);
    }
  }
}

if (quebrados.length) {
  console.error(`LINKS RELATIVOS QUEBRADOS (${quebrados.length}):\n` + quebrados.join("\n"));
  process.exit(1);
}
console.log(`links ok: ${conferidos} links relativos conferidos, nenhum quebrado`);
