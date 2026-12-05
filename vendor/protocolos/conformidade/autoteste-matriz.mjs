// Autoteste do Gate 4 (spec 034, achado da revisão). O ADR 0009 recusou a tabela
// markdown porque ela envelhece em silêncio — e um gate cujos modos de falha nunca
// são exercitados envelhece do mesmo jeito. Aqui cada modo é sabotado numa CÓPIA
// da árvore e o gate precisa cair.
//
// Uso: node autoteste-matriz.mjs

import { mkdtempSync, cpSync, readFileSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, resolve, join } from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync } from "node:child_process";

const AQUI = dirname(fileURLToPath(import.meta.url));
const RAIZ = resolve(AQUI, "..");

let problemas = 0;
const reprovar = (msg) => { problemas++; console.error(`AUTOTESTE FALHOU: ${msg}`); };

/** Roda o gate numa cópia da árvore, com a sabotagem aplicada. Devolve {code, saida}. */
function rodarSabotado(nome, sabotar) {
  const base = mkdtempSync(join(tmpdir(), "aph-matriz-"));
  try {
    cpSync(join(RAIZ, "padrao"), join(base, "padrao"), { recursive: true });
    cpSync(AQUI, join(base, "conformidade"), { recursive: true });
    const arquivos = {
      matriz: join(base, "padrao/matriz-obrigacoes.json"),
      anexo: join(base, "padrao/anexo-b-federacao.md"),
      padrao: join(base, "padrao/padrao-aph.md"),
    };
    sabotar(arquivos);
    try {
      const saida = execFileSync(process.execPath, ["valida-matriz.mjs"], {
        cwd: join(base, "conformidade"), encoding: "utf8", stdio: ["ignore", "pipe", "pipe"],
      });
      return { code: 0, saida };
    } catch (e) {
      return { code: e.status ?? 1, saida: `${e.stdout || ""}${e.stderr || ""}` };
    }
  } finally {
    rmSync(base, { recursive: true, force: true });
  }
}

const lerMatriz = (a) => JSON.parse(readFileSync(a.matriz, "utf8"));
const gravar = (a, m) => writeFileSync(a.matriz, JSON.stringify(m, null, 2));

const SABOTAGENS = [
  {
    nome: "cláusula órfã (anexo ganha cláusula, matriz não)",
    esperado: /cláusula B\.6\.99 existe no Anexo B e NÃO está na matriz/,
    sabotar: (a) => writeFileSync(a.anexo, readFileSync(a.anexo, "utf8") + "\n**B.6.99** Cláusula acrescentada sem entrada na matriz.\n"),
  },
  {
    nome: "cláusula órfã em bloco de citação (formatação que já existe no anexo)",
    esperado: /cláusula B\.6\.98 existe no Anexo B e NÃO está na matriz/,
    sabotar: (a) => writeFileSync(a.anexo, readFileSync(a.anexo, "utf8") + "\n> **B.6.98** Cláusula dentro de citação.\n"),
  },
  {
    nome: "requisito órfão no §4.9 do padrão",
    esperado: /requisito APH-9\.9 existe no §4\.9 do padrão e NÃO está na matriz/,
    sabotar: (a) => {
      const t = readFileSync(a.padrao, "utf8");
      writeFileSync(a.padrao, t.replace("## 5. Maturidade", "- **APH-9.9** 🧪 Requisito acrescentado sem entrada na matriz.\n\n## 5. Maturidade"));
    },
  },
  {
    nome: "entrada fantasma (matriz descreve cláusula que não existe)",
    esperado: /entrada B\.99\.1 está na matriz e NÃO existe no Anexo B/,
    sabotar: (a) => {
      const m = lerMatriz(a);
      m.clausulas.push({ id: "B.99.1", lado: "ambos", obrigacao: "Cláusula inventada pela matriz", verificacao: "declarado", motivo: "nenhum" });
      gravar(a, m);
    },
  },
  {
    nome: "promessa vazia (aponta para check inexistente)",
    esperado: /aponta para o check "check-que-nao-existe".*NÃO existe na suíte/,
    sabotar: (a) => {
      const m = lerMatriz(a);
      m.clausulas.find((c) => c.id === "B.6.4").checks = ["check-que-nao-existe"];
      gravar(a, m);
    },
  },
  {
    nome: "check órfão (suíte verifica o que nenhuma cláusula pede)",
    esperado: /o check "grant-sem-role" existe na suíte da federação e NENHUMA entrada o reivindica/,
    sabotar: (a) => {
      const m = lerMatriz(a);
      const c = m.clausulas.find((x) => x.id === "B.6.4");
      c.verificacao = "declarado"; c.motivo = "removido só para a sabotagem"; delete c.checks;
      gravar(a, m);
    },
  },
  // --- as três trilhas que o universo do fio acrescentou (spec 038) ----------
  // A regra 4 vale para o gate como vale para a suíte: caminho novo sem sabotagem
  // é caminho que ninguém sabe se funciona.
  {
    nome: "requisito órfão no fio (§4.1–§4.8)",
    esperado: /requisito APH-1\.9 existe no fio \(§4\.1–§4\.8\) e NÃO está na matriz/,
    sabotar: (a) => {
      const t = readFileSync(a.padrao, "utf8");
      writeFileSync(a.padrao, t.replace("### 4.2 Eventos tipados", "- **APH-1.9** 🧪 Requisito do fio acrescentado sem entrada na matriz.\n\n### 4.2 Eventos tipados"));
    },
  },
  {
    nome: "entrada fantasma no fio (matriz descreve requisito que não existe)",
    esperado: /entrada APH-1\.99 está na matriz e NÃO existe no fio \(§4\.1–§4\.8\) do padrão/,
    sabotar: (a) => {
      const m = lerMatriz(a);
      m.requisitos_fio.push({ id: "APH-1.99", lado: "servidor", obrigacao: "Requisito inventado pela matriz", verificacao: "declarado", motivo: "nenhum" });
      gravar(a, m);
    },
  },
  {
    nome: "check órfão na suíte do fio (o fio verifica o que nenhuma obrigação pede)",
    esperado: /o check "cancelamento" existe na suíte do fio e NENHUMA entrada o reivindica/,
    sabotar: (a) => {
      const m = lerMatriz(a);
      const r = m.requisitos_fio.find((x) => x.id === "APH-1.4");
      r.verificacao = "declarado"; r.motivo = "removido só para a sabotagem"; delete r.checks;
      gravar(a, m);
    },
  },
  {
    nome: "cobertura parcial sem motivo",
    esperado: /cobertura marcada `parcial` sem `motivo`/,
    sabotar: (a) => {
      const m = lerMatriz(a);
      delete m.clausulas.find((c) => c.id === "B.1.1").motivo;
      gravar(a, m);
    },
  },
  {
    nome: "declarado sem motivo",
    esperado: /verificacao "declarado" exige `motivo`/,
    sabotar: (a) => {
      const m = lerMatriz(a);
      delete m.clausulas.find((c) => c.verificacao === "declarado").motivo;
      gravar(a, m);
    },
  },
  {
    nome: "campo `check` singular (regressão de formato)",
    esperado: /usa `check` \(singular\)/,
    sabotar: (a) => {
      const m = lerMatriz(a);
      const c = m.clausulas.find((x) => x.id === "B.6.4");
      c.check = c.checks[0];
      gravar(a, m);
    },
  },
  {
    nome: "lado fora do vocabulário",
    esperado: /lado "terceiro" fora do vocabulário/,
    sabotar: (a) => {
      const m = lerMatriz(a);
      m.clausulas.find((c) => c.id === "B.6.4").lado = "terceiro";
      gravar(a, m);
    },
  },
];

// 1) árvore íntegra: o gate passa
{
  const { code, saida } = rodarSabotado("íntegro", () => {});
  if (code !== 0) reprovar(`árvore íntegra deveria passar no Gate 4; saída: ${saida.trim()}`);
  else console.log(`íntegro ok: ${saida.trim().split("\n")[0]}`);
}

// 2) cada sabotagem derruba o gate, com a mensagem certa
for (const s of SABOTAGENS) {
  const { code, saida } = rodarSabotado(s.nome, s.sabotar);
  if (code === 0) { reprovar(`sabotagem "${s.nome}" NÃO derrubou o Gate 4 — o modo de falha não está sendo exercitado`); continue; }
  if (!s.esperado.test(saida)) {
    reprovar(`sabotagem "${s.nome}" derrubou o gate pelo motivo errado; saída: ${saida.trim().split("\n")[0]}`);
    continue;
  }
  console.log(`sabotagem ok: ${s.nome}`);
}

if (problemas) { console.error(`\nautoteste da matriz: ${problemas} problema(s)`); process.exit(1); }
console.log(`\nautoteste da matriz ok: árvore íntegra passa; ${SABOTAGENS.length}/${SABOTAGENS.length} modos de falha do Gate 4 exercitados pelo motivo certo.`);
