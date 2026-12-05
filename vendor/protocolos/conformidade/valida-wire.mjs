// Gate do wire format (specs 021, 033): valida os schemas do Anexo A (o fio do chat)
// e do Anexo B (o fio da junta federada), contra os exemplos E CONTRAEXEMPLOS de
// padrao/schemas/exemplos*.json. Roda no CI antes do build do site — se um schema
// quebrar, um exemplo divergir ou um CONTRAEXEMPLO for aceito, a publicação FALHA.
// Contraexemplo aceito é defeito do schema, nunca do exemplo.
// Uso: node valida-wire.mjs

import { readFileSync, readdirSync } from "node:fs";
import { dirname, resolve, join } from "node:path";
import { fileURLToPath } from "node:url";
import Ajv2020 from "ajv/dist/2020.js";
import addFormats from "ajv-formats";

const DIR = resolve(dirname(fileURLToPath(import.meta.url)), "../padrao/schemas");
const ajv = new Ajv2020.default({ strict: false, allErrors: true });
addFormats.default(ajv);

// registra todos os schemas (permite $ref entre arquivos, ex.: evento -> erro)
const arquivos = readdirSync(DIR).filter((f) => f.endsWith(".schema.json"));
for (const f of arquivos) ajv.addSchema(JSON.parse(readFileSync(join(DIR, f), "utf8")), f);

// Um arquivo de exemplos por anexo — o gate percorre os dois e reporta separado,
// para que "verde" nunca signifique "verde só no anexo antigo".
const CONJUNTOS = [
  { anexo: "A (fio do chat)", arquivo: "exemplos.json" },
  { anexo: "B (junta federada)", arquivo: "exemplos-anexo-b.json" },
];

let falhas = 0, ok = 0;
const porAnexo = [];
for (const { anexo, arquivo } of CONJUNTOS) {
  const antes = ok;
  const exemplos = JSON.parse(readFileSync(join(DIR, arquivo), "utf8"));
for (const [schema, grupos] of Object.entries(exemplos)) {
  if (schema.startsWith("_")) continue;
  const valida = ajv.getSchema(schema);
  if (!valida) { console.error(`schema não registrado: ${schema}`); falhas++; continue; }
  (grupos.validos || []).forEach((ex, i) => {
    if (valida(ex)) ok++;
    else { falhas++; console.error(`FALHA ${schema} válido#${i} rejeitado:`, JSON.stringify(valida.errors, null, 1)); }
  });
  (grupos.invalidos || []).forEach((ex, i) => {
    if (!valida(ex)) ok++;
    else { falhas++; console.error(`FALHA ${schema} inválido#${i} foi ACEITO (deveria ser rejeitado): ${JSON.stringify(ex)}`); }
  });
}
  porAnexo.push(`Anexo ${anexo}: ${ok - antes} casos`);
}
if (falhas) { console.error(`\nwire format: ${falhas} falha(s)`); process.exit(1); }
console.log(`wire format ok: ${arquivos.length} schemas carregados, ${ok} casos verificados (válidos aceitos, inválidos rejeitados) — ${porAnexo.join(" · ")}`);
