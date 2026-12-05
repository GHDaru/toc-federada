/**
 * T-23 (spec 013, RF-16; contrato de descritores §3.3): a moldura conferida antes do build.
 *
 * `scripts/conferir-moldura.mjs` roda como `prebuild`: lê o `frame-ancestors` do
 * `vercel.json` e compara com `VITE_GHD_HOST_ORIGIN` do ambiente do build. Diferente → sai 1
 * nomeando as duas origens; ausente com `VERCEL_ENV=production` → sai 1; ausente fora da
 * Vercel → avisa e segue (o build local de desenvolvimento não tem hospedeiro).
 */
import { spawnSync } from "node:child_process";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const AQUI = dirname(fileURLToPath(import.meta.url));
const SCRIPT = resolve(AQUI, "conferir-moldura.mjs");
const HOSPEDEIRO = "https://app.ghdaru.com.br";

function conferir(ambiente: Record<string, string>) {
  const base: Record<string, string> = { PATH: process.env.PATH ?? "" };
  if (process.env.SYSTEMROOT) base.SYSTEMROOT = process.env.SYSTEMROOT;
  return spawnSync(process.execPath, [SCRIPT], { env: { ...base, ...ambiente }, encoding: "utf-8" });
}

describe("conferir-moldura (prebuild)", () => {
  it("passa quando a origem do build é a do frame-ancestors", () => {
    const r = conferir({ VITE_GHD_HOST_ORIGIN: HOSPEDEIRO });
    expect(r.status).toBe(0);
  });

  it("recusa a origem divergente nomeando as duas (S-25)", () => {
    const r = conferir({ VITE_GHD_HOST_ORIGIN: "https://outro.exemplo" });
    expect(r.status).toBe(1);
    expect(r.stderr).toContain("https://outro.exemplo");
    expect(r.stderr).toContain(HOSPEDEIRO);
  });

  it("recusa a origem ausente no build de produção da Vercel", () => {
    const r = conferir({ VERCEL_ENV: "production" });
    expect(r.status).toBe(1);
  });

  it("avisa e segue sem origem fora da Vercel (desenvolvimento local)", () => {
    const r = conferir({});
    expect(r.status).toBe(0);
    expect(r.stderr).toContain("VITE_GHD_HOST_ORIGIN");
  });
});
