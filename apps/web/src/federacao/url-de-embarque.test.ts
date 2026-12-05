/**
 * T-26 (spec 013, RF-58, L-07; contrato de descritores §3.4): a URL de embarque sai de `/toc/`.
 *
 * Em produção, `/toc/*` é reescrito para o serviço (vercel.json, V-4); uma URL de embarque sob
 * `/toc/` chegaria ao serviço, e não à interface. A URL passa a ser
 * `<origem>/embarcado?embarcado=1`: o caminho cai no fallback da SPA (Single-Page
 * Application) e o sinal explícito do modo embarcado continua na consulta (§B.8.2).
 * Este teste confere o exemplo de ambiente e as URLs de embarque dos testes da interface.
 */
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, resolve } from "node:path";
import { describe, expect, it } from "vitest";

const RAIZ = process.cwd();

function arquivos(diretorio: string): string[] {
  return readdirSync(diretorio).flatMap((nome) => {
    const caminho = join(diretorio, nome);
    return statSync(caminho).isDirectory() ? arquivos(caminho) : [caminho];
  });
}

describe("URL de embarque fora de /toc/", () => {
  it("o exemplo de ambiente da interface usa /embarcado?embarcado=1", () => {
    const exemplo = readFileSync(resolve(RAIZ, ".env.example"), "utf8");
    const linha = exemplo.split(/\r?\n/).find((l) => l.startsWith("VITE_GHD_EMBED_URL="));
    expect(linha, "VITE_GHD_EMBED_URL ausente do .env.example").toBeDefined();
    const url = new URL(linha!.split("=").slice(1).join("="));
    expect(url.pathname).toBe("/embarcado");
    expect(url.searchParams.get("embarcado")).toBe("1");
  });

  it("nenhum teste da interface embarca sob /toc/", () => {
    const sob = arquivos(resolve(RAIZ, "src"))
      .filter((c) => /\.test\.(ts|tsx|mjs)$/.test(c) && !c.endsWith("url-de-embarque.test.ts"))
      .filter((c) => readFileSync(c, "utf8").includes("/toc/embarcado"));
    expect(sob).toEqual([]);
  });
});
