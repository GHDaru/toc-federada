/**
 * A superfície de produção, do lado da interface (spec 013, RI-05; ADR 0022).
 *
 * Siglas, uma vez: **ARA** — Árvore da Realidade Atual · **ARF** — Árvore da Realidade
 * Futura · **APR** — Árvore de Pré-Requisitos · **AT** — Árvore de Transição · **NC** —
 * Nuvem de Conflito · **S&T** — Estratégia e Táticas.
 *
 * No build de produção a interface NÃO oferece navegação para os módulos que o serviço não
 * monta (lá, as rotas deles respondem 404). A lista do que fica vem de
 * `superficie-de-producao.json`, escrito por `apps/api/ferramentas/produzir_manifesto.py` a
 * partir da MESMA superfície que recorta rotas, catálogo e manifesto — nunca de uma segunda
 * lista escrita aqui. O que este módulo declara é só a ponte de vocabulário: qual tela do
 * registro (`registro.ts`) cada destino da casca abre.
 *
 * Falha fechada, como o predicado do serviço (D-27): só `MODE` exatamente `development` ou
 * `test` oferece tudo; qualquer outro valor — inclusive ausente — é produção.
 */
import SUPERFICIE_DE_PRODUCAO from "./superficie-de-producao.json";

/** Destino da casca → `id` da tela no registro. */
export const TELA_DO_DESTINO = {
  projetos: "toc.projetos",
  lixeira: "toc.lixeira",
  ara: "toc.ara",
  nuvem: "toc.nuvem",
  arf: "toc.arf_canvas",
  apr: "toc.apr_canvas",
  at: "toc.at_canvas",
  cadeia: "toc.cadeia",
  focalizacao: "toc.foco_jornada",
  analises_de_focalizacao: "toc.foco_jornada",
  snt: "toc.snt_arvore",
} as const;

export type DestinoDaCasca = keyof typeof TELA_DO_DESTINO;

const MODOS_COM_TUDO: ReadonlySet<string> = new Set(["development", "test"]);

/**
 * O destino que a ferramenta de um projeto abre: dado certo na tela errada é defeito
 * silencioso. O ramo genérico abre como ARA. A S&T tem linha própria (spec 010): sem ela,
 * um projeto `snt` caía no ramo genérico e abria como ARA, que recusa a ferramenta errada
 * com `MUTATION_REFUSED` — medido na bancada da jornada J-011.
 */
export function destinoDaFerramenta(
  ferramenta: string,
): "nuvem" | "arf" | "apr" | "at" | "focalizacao" | "snt" | "ara" {
  if (ferramenta === "nc") return "nuvem";
  if (ferramenta === "arf" || ferramenta === "apr" || ferramenta === "at") return ferramenta;
  if (ferramenta === "focalizacao" || ferramenta === "snt") return ferramenta;
  return "ara";
}

/** Se o destino é oferecido neste build. Em produção, só o que a superfície publica. */
export function destinosOferecidos(
  ambiente: Record<string, string | undefined>,
): (destino: DestinoDaCasca) => boolean {
  if (MODOS_COM_TUDO.has(ambiente.MODE ?? "")) return () => true;
  const telas: ReadonlySet<string> = new Set(SUPERFICIE_DE_PRODUCAO.telas);
  return (destino) => telas.has(TELA_DO_DESTINO[destino]);
}
