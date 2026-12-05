/**
 * O exportador do registro de telas da interface (spec 013, D-13; contrato do manifesto §6).
 *
 * O serviço é a fonte única das telas (ADR 0021), e a paridade é conferida pelo pytest
 * `paridade_de_telas`, que lê o JSON que este teste produz: `id` e o conjunto de campos
 * `ai_visible` de cada tela, ordenados. O JSON é versionado ao lado do registro, e este
 * teste falha quando ele não corresponde ao `registro.ts` — é o que impede o arquivo
 * exportado de envelhecer sem ninguém ver. Para regenerar:
 *
 *   cd apps/web && TOC_EXPORTAR_TELAS=1 npx vitest run src/telas/exportar.test.ts
 *
 * Sem dependência nova (G-10): é o próprio Vitest que lê o TypeScript.
 */
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { REGISTRO_DE_TELAS } from "./registro";

const CAMINHO = resolve(process.cwd(), "src/telas/registro-exportado.json");
const COMANDO = "cd apps/web && TOC_EXPORTAR_TELAS=1 npx vitest run src/telas/exportar.test.ts";

function projecao(): string {
  const telas = [...REGISTRO_DE_TELAS]
    .map((t) => ({ id: t.id, ai_visible: t.campos.filter((c) => c.aiVisivel).map((c) => c.nome).sort() }))
    .sort((a, b) => a.id.localeCompare(b.id));
  return `${JSON.stringify(telas, null, 2)}\n`;
}

describe("exportador do registro de telas", () => {
  it("o JSON versionado é a projeção atual do registro da interface", () => {
    if (process.env.TOC_EXPORTAR_TELAS === "1") writeFileSync(CAMINHO, projecao());
    expect(existsSync(CAMINHO), `exportação ausente; rode: ${COMANDO}`).toBe(true);
    expect(readFileSync(CAMINHO, "utf8").replace(/\r\n/g, "\n"), `exportação velha; rode: ${COMANDO}`).toBe(projecao());
  });
});
