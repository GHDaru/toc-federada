"""Produz o manifesto de admissão da TOC (spec 013; contrato do manifesto §1 a §5).

Siglas: **PSL** — Public Suffix List · **eTLD+1** — *effective Top-Level Domain plus one* ·
**CI** — integração contínua.

Uso (de apps/api):

    uv run python ferramentas/produzir_manifesto.py --origem https://ghdaru-toc.vercel.app [--escrever | --verificar]
    uv run python ferramentas/produzir_manifesto.py --admissao [--saida manifesto.json]

- `--origem`: modo de teste. Imprime o manifesto, a lista de exclusão e a versão da PSL.
  `--escrever` grava os versionados (deploy/manifesto/manifesto-de-teste.json,
  deploy/manifesto/telas-excluidas.json e apps/web/src/telas/superficie-de-producao.json);
  `--verificar` sai 1 se algum deles não é, byte a byte, o que esta execução produz.
- `--admissao`: lê deploy/producao.json e recusa `estado: sugerido`
  (MANIFESTO_ORIGEM_NAO_DECIDIDA): a origem de produção é decisão do dono.

A superfície é SEMPRE a restrita, a de produção: não existe parâmetro que produza manifesto
da completa. O `tldextract` mora no grupo de desenvolvimento (fora da imagem) e roda com a
lista embarcada, sem rede, com os domínios privados — sem eles, `vercel.app` não é sufixo e o
cálculo diverge do navegador.
"""
from __future__ import annotations

import argparse
import json
import sys
from importlib.metadata import version
from pathlib import Path

from toc_api.dominio.federacao.catalogo import CATALOGO_TOC
from toc_api.dominio.federacao.manifesto import (
    ManifestoRecusado,
    lista_de_exclusao,
    produzir_manifesto,
)
from toc_api.dominio.federacao.superficie import SUPERFICIE_RESTRITA
from toc_api.dominio.federacao.telas import REGISTRO_DE_TELAS

API = Path(__file__).resolve().parents[1]
RAIZ = API.parents[1]
PARAMETROS = RAIZ / "deploy" / "producao.json"
MANIFESTO_DE_TESTE = RAIZ / "deploy" / "manifesto" / "manifesto-de-teste.json"
EXCLUSAO = RAIZ / "deploy" / "manifesto" / "telas-excluidas.json"
SUPERFICIE_DA_INTERFACE = RAIZ / "apps" / "web" / "src" / "telas" / "superficie-de-producao.json"

_extrator = None


def etld1(host: str) -> str:
    """eTLD+1 pela PSL completa embarcada no `tldextract` (domínios privados incluídos)."""
    global _extrator
    if _extrator is None:
        import tldextract

        _extrator = tldextract.TLDExtract(
            cache_dir=None, suffix_list_urls=(), include_psl_private_domains=True
        )
    resultado = _extrator(host)
    return resultado.top_domain_under_public_suffix or host


def _json(dado) -> str:
    return json.dumps(dado, ensure_ascii=False, indent=2) + "\n"


def _produtos(origem: str) -> dict[Path, str]:
    manifesto = produzir_manifesto(
        telas=REGISTRO_DE_TELAS,
        catalogo=CATALOGO_TOC,
        superficie=SUPERFICIE_RESTRITA,
        origem=origem,
        etld1=etld1,
    )
    superficie = {
        "nota": "gerado por apps/api/ferramentas/produzir_manifesto.py — não edite à mão",
        "telas": sorted(SUPERFICIE_RESTRITA.telas),
        "acoes": sorted(SUPERFICIE_RESTRITA.acoes),
    }
    return {
        MANIFESTO_DE_TESTE: _json(manifesto),
        EXCLUSAO: _json(lista_de_exclusao(SUPERFICIE_RESTRITA)),
        SUPERFICIE_DA_INTERFACE: _json(superficie),
    }


def main(argumentos: list[str]) -> int:
    leitor = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    modo = leitor.add_mutually_exclusive_group(required=True)
    modo.add_argument("--origem")
    modo.add_argument("--admissao", action="store_true")
    leitor.add_argument("--escrever", action="store_true")
    leitor.add_argument("--verificar", action="store_true")
    leitor.add_argument("--saida")
    opcoes = leitor.parse_args(argumentos)

    origem = opcoes.origem
    if opcoes.admissao:
        parametros = json.loads(PARAMETROS.read_text(encoding="utf-8"))
        if parametros.get("estado") != "decidido-pelo-dono":
            print(
                f"MANIFESTO_ORIGEM_NAO_DECIDIDA: deploy/producao.json está em estado "
                f"{parametros.get('estado')!r}; a origem de produção é decisão do dono",
                file=sys.stderr,
            )
            return 1
        origem = parametros.get("origem_da_interface")
    try:
        produtos = _produtos(origem)
    except ManifestoRecusado as erro:
        print(str(erro), file=sys.stderr)
        return 1

    print(f"PSL: tldextract {version('tldextract')} (lista embarcada, domínios privados incluídos)")
    print(f"superfície: {SUPERFICIE_RESTRITA.nome}")
    print("lista de exclusão:")
    print(produtos[EXCLUSAO], end="")
    if opcoes.saida:
        Path(opcoes.saida).write_text(produtos[MANIFESTO_DE_TESTE], encoding="utf-8", newline="\n")
    if opcoes.admissao:
        return 0
    if opcoes.escrever:
        for caminho, texto in produtos.items():
            caminho.parent.mkdir(parents=True, exist_ok=True)
            caminho.write_text(texto, encoding="utf-8", newline="\n")
            print(f"escrito: {caminho.relative_to(RAIZ).as_posix()}")
    if opcoes.verificar:
        velhos = [
            caminho.relative_to(RAIZ).as_posix()
            for caminho, texto in produtos.items()
            if not caminho.exists() or caminho.read_text(encoding="utf-8").replace("\r\n", "\n") != texto
        ]
        if velhos:
            print(f"✗ versionados que não são o gerado: {velhos} — rode com --escrever", file=sys.stderr)
            return 1
        print(f"✓ os {len(produtos)} versionados são, byte a byte, o gerado")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
