// Autoteste dos Gates 6 e 7 (spec 035, achado da revisão). A regra 4 deste repositório
// diz que todo check executável precisa de sabotagem que o derrube. Os dois gates da
// spec 035 nasceram sem, e o Constitution Check do plano afirmava o contrário. Isto
// fecha a dívida.
//
// Cada sabotagem é aplicada a uma CÓPIA da árvore, e o gate precisa cair pelo motivo
// certo. As duas últimas entradas são diferentes: elas exercitam LIMITAÇÕES DECLARADAS,
// casos em que o gate passa e isso é conhecido. Testar a limitação parece estranho, mas
// tem função: no dia em que alguém fechar o buraco, este autoteste falha e obriga a
// atualizar o texto que promete o buraco.
//
// Uso: node autoteste-normativo.mjs

import { mkdtempSync, cpSync, readFileSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, resolve, join } from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";

const AQUI = dirname(fileURLToPath(import.meta.url));
const RAIZ = resolve(AQUI, "..");

let problemas = 0;
const reprovar = (msg) => { problemas++; console.error(`AUTOTESTE FALHOU: ${msg}`); };

function rodar(gate, sabotar) {
  const base = mkdtempSync(join(tmpdir(), "aph-norma-"));
  try {
    cpSync(join(RAIZ, "padrao"), join(base, "padrao"), { recursive: true });
    cpSync(AQUI, join(base, "conformidade"), { recursive: true });
    const a = {
      padrao: join(base, "padrao/padrao-aph.md"),
      anexoA: join(base, "padrao/anexo-a-wire-format.md"),
      anexoB: join(base, "padrao/anexo-b-federacao.md"),
      glossario: join(base, "padrao/glossario.md"),
    };
    const troca = (arq, de, para) => {
      const t = readFileSync(a[arq], "utf8");
      if (!t.includes(de)) throw new Error(`sabotagem não encontrou o alvo em ${arq}: ${de.slice(0, 50)}`);
      writeFileSync(a[arq], t.replace(de, para));
    };
    sabotar({ ...a, troca });
    try {
      return { code: 0, saida: execFileSync(process.execPath, [gate], { cwd: join(base, "conformidade"), encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }) };
    } catch (e) {
      return { code: e.status ?? 1, saida: `${e.stdout || ""}${e.stderr || ""}` };
    }
  } finally {
    rmSync(base, { recursive: true, force: true });
  }
}

const SABOTAGENS = [
  // --- Gate 6: invariantes normativos ---
  { gate: "valida-normativo.mjs", nome: "requisito apagado",
    esperado: /o requisito APH-8\.2 SUMIU do texto/,
    sabotar: (a) => a.troca("padrao", "- **APH-8.2** 🧪 A intenção", "- APH-8.2 removido da lista: ") },
  { gate: "valida-normativo.mjs", nome: "requisito novo entrando como se fosse editorial",
    esperado: /o requisito APH-8\.3 APARECEU sem estar no instantâneo/,
    sabotar: (a) => a.troca("padrao", "- **APH-8.2** 🧪", "- **APH-8.3** 🧪 Requisito acrescentado sem spec.\n- **APH-8.2** 🧪") },
  { gate: "valida-normativo.mjs", nome: "maturidade promovida sem lastro",
    esperado: /APH-8\.2 mudou de maturidade "🧪" para "✅"/,
    sabotar: (a) => a.troca("padrao", "- **APH-8.2** 🧪", "- **APH-8.2** ✅") },
  { gate: "valida-normativo.mjs", nome: "DEVERIA endurecido para DEVE",
    esperado: /APH-5\.3 mudou a força das obrigações/,
    sabotar: (a) => a.troca("padrao", "A confirmação DEVERIA carregar `idempotency_key`", "A confirmação DEVE carregar `idempotency_key`") },
  { gate: "valida-normativo.mjs", nome: "proibição virando obrigação (NÃO DEVE → DEVE)",
    esperado: /B\.6\.2 mudou a força das obrigações/,
    sabotar: (a) => a.troca("anexoB", "A aplicação **NÃO DEVE** confiar na credencial", "A aplicação **DEVE** confiar na credencial") },
  { gate: "valida-normativo.mjs", nome: "Anexo A afrouxado (o documento que ficara sem cobertura)",
    esperado: /A\.7 mudou a força das obrigações/,
    sabotar: (a) => a.troca("anexoA", "uma implementação DEVE usar estes códigos", "uma implementação PODE usar estes códigos") },

  // --- Gate 7: glossário ---
  { gate: "valida-glossario.mjs", nome: "sigla usada perde a entrada no glossário",
    esperado: /a sigla "FSM" é usada e NÃO tem entrada/,
    sabotar: (a) => a.troca("glossario", "| **FSM** |", "| **FSMX** |") },
  { gate: "valida-glossario.mjs", nome: "sigla nova entra nua no texto",
    esperado: /a sigla "XYZP" é usada e NÃO tem entrada/,
    sabotar: (a) => a.troca("padrao", "## 1. Escopo", "## 1. Escopo\n\nEsta seção fala de XYZP sem definir.") },
  { gate: "valida-glossario.mjs", nome: "primeira ocorrência deixa de vir por extenso",
    esperado: /primeira ocorrência de "SSE" não vem por extenso/,
    sabotar: (a) => a.troca("padrao", "Server-Sent Events (SSE) sobre POST, com parser próprio", "SSE sobre POST, com parser próprio") },
  { gate: "valida-glossario.mjs", nome: "entrada de glossário que ninguém usa",
    esperado: /o glossário define "ZZTOP", que nenhum documento normativo usa/,
    sabotar: (a) => a.troca("glossario", "| **FSM** |", "| **ZZTOP** | Zé Zé Top | entrada inventada |\n| **FSM** |") },
];

// Limitações declaradas: o gate passa, e o texto que promete o buraco precisa continuar
// dizendo isso. Se algum dia elas caírem, este autoteste falha e cobra a atualização.
const LIMITACOES = [
  { gate: "valida-normativo.mjs", nome: "negação lexical invertida (§B.9.4, o delegado confuso)",
    declaradaEm: "conformidade/valida-normativo.mjs, bloco \"O QUE ELE NÃO PEGA\"",
    sabotar: (a) => a.troca("anexoB", "Nada que venha do frame **DEVE** ser usado como parâmetro de autorização",
                                      "Qualquer coisa que venha do frame **DEVE** ser usada como parâmetro de autorização") },
  { gate: "valida-normativo.mjs", nome: "objeto de uma obrigação trocado",
    declaradaEm: "conformidade/valida-normativo.mjs, bloco \"O QUE ELE NÃO PEGA\"",
    sabotar: (a) => a.troca("anexoB", "(1) verificar `event.source`", "(1) verificar `event.charset`") },
];

// 1) árvore íntegra: os dois gates passam
for (const gate of ["valida-normativo.mjs", "valida-glossario.mjs"]) {
  const { code, saida } = rodar(gate, () => {});
  if (code !== 0) reprovar(`árvore íntegra deveria passar em ${gate}; saída: ${saida.trim()}`);
  else console.log(`íntegro ok: ${saida.trim().split("\n")[0]}`);
}

// 2) cada sabotagem derruba o gate certo, pelo motivo certo
for (const s of SABOTAGENS) {
  const { code, saida } = rodar(s.gate, s.sabotar);
  if (code === 0) { reprovar(`sabotagem "${s.nome}" NÃO derrubou ${s.gate}`); continue; }
  if (!s.esperado.test(saida)) { reprovar(`sabotagem "${s.nome}" derrubou ${s.gate} pelo motivo errado: ${saida.trim().split("\n")[0]}`); continue; }
  console.log(`sabotagem ok: ${s.nome}`);
}

// 3) limitações declaradas: o gate passa, e isso é conhecido
for (const l of LIMITACOES) {
  const { code } = rodar(l.gate, l.sabotar);
  if (code !== 0)
    reprovar(`a limitação "${l.nome}" deixou de existir: ${l.gate} agora a pega. Boa notícia, mas o texto que a declara (${l.declaradaEm}) precisa ser corrigido, e este autoteste também.`);
  else console.log(`limitação declarada, confirmada: ${l.nome} passa em verde (e o gate diz isso no cabeçalho)`);
}

if (problemas) { console.error(`\nautoteste dos Gates 6 e 7: ${problemas} problema(s)`); process.exit(1); }
console.log(`\nautoteste dos Gates 6 e 7 ok: ${SABOTAGENS.length} sabotagens detectadas pelo motivo certo; ${LIMITACOES.length} limitações declaradas confirmadas.`);
