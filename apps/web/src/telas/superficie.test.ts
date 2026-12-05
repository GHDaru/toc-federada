// Spec 013, RI-05: a ponte entre os destinos da casca e as telas do registro. Um `id`
// digitado errado aqui faria o destino sumir (ou ficar) em produção em silêncio.
import { describe, expect, it } from "vitest";
import { REGISTRO_DE_TELAS } from "./registro";
import SUPERFICIE from "./superficie-de-producao.json";
import { TELA_DO_DESTINO, destinosOferecidos, type DestinoDaCasca } from "./superficie";

const IDS = new Set(REGISTRO_DE_TELAS.map((tela) => tela.id));

describe("superfície da interface (spec 013, RI-05)", () => {
  it("todo destino da casca aponta para uma tela do registro", () => {
    const orfaos = Object.values(TELA_DO_DESTINO).filter((id) => !IDS.has(id));
    expect(orfaos).toEqual([]);
  });

  it("toda tela do arquivo gerado existe no registro", () => {
    expect(SUPERFICIE.telas.filter((id) => !IDS.has(id))).toEqual([]);
  });

  it("em produção, oferece exatamente projetos, nuvem e S&T", () => {
    const oferece = destinosOferecidos({ MODE: "production" });
    const destinos = Object.keys(TELA_DO_DESTINO) as DestinoDaCasca[];
    expect(destinos.filter(oferece)).toEqual(["projetos", "nuvem", "snt"]);
  });
});
