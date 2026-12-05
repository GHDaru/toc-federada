#!/usr/bin/env node
// A moldura conferida antes do build (spec 013, RF-16; contrato de descritores §3.3).
//
// Roda como `prebuild` do `npm run build`. Lê o `frame-ancestors` do vercel.json (gerado de
// deploy/producao.json) e compara com `VITE_GHD_HOST_ORIGIN` do ambiente do build — a origem
// que a interface aceita no handshake. As duas têm de ser a MESMA: um bundle que aceita o
// handshake de uma origem e se deixa emoldurar por outra quebra o embarque em produção, e
// o defeito só apareceria no aceite.
//
// - diferentes → sai 1 nomeando as duas;
// - ausente com VERCEL_ENV=production → sai 1;
// - ausente fora da Vercel → avisa e segue (o build local de desenvolvimento não tem
//   hospedeiro).
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const AQUI = dirname(fileURLToPath(import.meta.url));
const VERCEL = resolve(AQUI, "..", "vercel.json");

function frameAncestors() {
  const vercel = JSON.parse(readFileSync(VERCEL, "utf-8"));
  for (const bloco of vercel.headers ?? []) {
    for (const { key, value } of bloco.headers ?? []) {
      if (key.toLowerCase() !== "content-security-policy") continue;
      for (const diretiva of value.split(";")) {
        const [nome, ...origens] = diretiva.trim().split(/\s+/);
        if (nome === "frame-ancestors") return origens;
      }
    }
  }
  return [];
}

const origens = frameAncestors();
const doBuild = (process.env.VITE_GHD_HOST_ORIGIN ?? "").trim();

if (origens.length !== 1) {
  process.stderr.write(`conferir-moldura: o vercel.json tem ${origens.length} origem(ns) em frame-ancestors; esperada 1\n`);
  process.exit(1);
}
if (!doBuild) {
  if (process.env.VERCEL_ENV === "production") {
    process.stderr.write("conferir-moldura: VITE_GHD_HOST_ORIGIN ausente no build de produção\n");
    process.exit(1);
  }
  process.stderr.write(
    `conferir-moldura: aviso — VITE_GHD_HOST_ORIGIN ausente fora da Vercel; a moldura de produção é ${origens[0]}\n`,
  );
  process.exit(0);
}
if (doBuild !== origens[0]) {
  process.stderr.write(
    `conferir-moldura: VITE_GHD_HOST_ORIGIN=${doBuild} difere do frame-ancestors do vercel.json (${origens[0]})\n`,
  );
  process.exit(1);
}
process.stdout.write(`conferir-moldura: ${doBuild} = frame-ancestors do vercel.json\n`);
