"""T-22 (spec 013, D-05; contrato de descritores §3.1 e §3.2): parâmetros de produção e `vercel.json`.

Siglas: **CSP** — Content Security Policy · **XFO** — `X-Frame-Options` · **CORS** —
Cross-Origin Resource Sharing · **SPA** — Single-Page Application · **JSON** — *JavaScript
Object Notation*.

`reescrita`: as regras V-1 a V-8 sobre `apps/web/vercel.json`; o gerador
(`apps/web/scripts/gerar-vercel-json.mjs`, rodado pelo `node`) recusa parâmetro ausente,
origem que não é `https`, origem com caminho e interface no mesmo site do hospedeiro,
nomeando o motivo; e o serviço não responde CORS a uma origem qualquer (RF-18).
Os valores de `deploy/producao.json` são **sugeridos** (`estado: sugerido`): o valor concreto
é do dono (CT-5), e nenhum é segredo.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from fastapi.testclient import TestClient

from toc_api.http.app import criar_app

RAIZ = Path(__file__).resolve().parents[4]
PARAMETROS = RAIZ / "deploy" / "producao.json"
VERCEL = RAIZ / "apps" / "web" / "vercel.json"
GERADOR = RAIZ / "apps" / "web" / "scripts" / "gerar-vercel-json.mjs"
NODE = shutil.which("node")


def _parametros() -> dict:
    return json.loads(PARAMETROS.read_text(encoding="utf-8"))


def _vercel() -> dict:
    return json.loads(VERCEL.read_text(encoding="utf-8"))


def _cabecalhos(vercel: dict) -> list[tuple[str, str, str]]:
    return [(bloco["source"], h["key"], h["value"]) for bloco in vercel.get("headers", []) for h in bloco["headers"]]


def _gerar(parametros: Path | None = None) -> subprocess.CompletedProcess:
    # Sem pulo: o job `servico` da CI instala o node, e um teste que pula sem ele seria um
    # verde que não olhou para o gerador (R2; nenhum marcador de pulo novo, DoD 24).
    assert NODE is not None, "o node é necessário para conferir o gerador do vercel.json"
    argumentos = [NODE, str(GERADOR), "--saida", "-"]
    if parametros is not None:
        argumentos += ["--parametros", str(parametros)]
    return subprocess.run(
        argumentos,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={"PATH": os.environ.get("PATH", ""), "SYSTEMROOT": os.environ.get("SYSTEMROOT", "")},
    )


def test_reescrita_parametros_de_producao_sugeridos() -> None:
    parametros = _parametros()

    assert parametros["estado"] in {"sugerido", "decidido-pelo-dono"}
    assert parametros["estado"] == "sugerido", "neste ciclo os valores são sugestão; a troca é do dono"
    assert parametros["origem_do_hospedeiro"] == "https://app.ghdaru.com.br"


def test_reescrita_v1_um_frame_ancestors_com_a_origem_do_hospedeiro() -> None:
    csp = [(s, v) for s, k, v in _cabecalhos(_vercel()) if k.lower() == "content-security-policy"]

    assert len(csp) == 1 and csp[0][0] == "/(.*)", csp
    diretivas = [d.strip() for d in csp[0][1].split(";") if d.strip()]
    (ancestrais,) = [d for d in diretivas if d.startswith("frame-ancestors")]
    origens = ancestrais.split()[1:]
    assert origens == [_parametros()["origem_do_hospedeiro"]], origens


def test_reescrita_v2_v3_sem_xfo_e_sem_cors() -> None:
    chaves = [k.lower() for _, k, _ in _cabecalhos(_vercel())]

    assert "x-frame-options" not in chaves
    assert not [k for k in chaves if k.startswith("access-control-allow-")]


def _reescritas() -> list[dict]:
    return _vercel()["rewrites"]


def test_reescrita_v4_v5_as_tres_da_api_vem_antes_do_fallback_com_host() -> None:
    reescritas = _reescritas()
    fontes = [r["source"] for r in reescritas]
    fallback = next(i for i, r in enumerate(reescritas) if r["destination"] == "/index.html")
    host = urlsplit(_parametros()["origem_da_interface"]).hostname

    for fonte in ("/aph/:path*", "/toc/:path*", "/saude"):
        assert fonte in fontes and fontes.index(fonte) < fallback, fonte
        (regra,) = [r for r in reescritas if r["source"] == fonte]
        assert regra["has"] == [{"type": "host", "value": host}], regra


def test_reescrita_v6_o_fallback_exclui_aph_toc_e_saude() -> None:
    (fallback,) = [r for r in _reescritas() if r["destination"] == "/index.html"]
    padrao = re.compile("^" + fallback["source"] + "$")

    for caminho in ("/aph/catalog", "/toc/embarque", "/saude"):
        assert not padrao.match(caminho), caminho
    for caminho in ("/", "/embarcado", "/assets/index.js"):
        assert padrao.match(caminho), caminho


def test_reescrita_v7_sem_redirects_e_so_destinos_conhecidos() -> None:
    vercel = _vercel()
    api = _parametros()["origem_da_api"]

    assert "redirects" not in vercel
    for regra in vercel["rewrites"]:
        assert regra["destination"] == "/index.html" or regra["destination"].startswith(api + "/"), regra


def test_reescrita_v8_o_versionado_e_byte_a_byte_o_gerado() -> None:
    gerado = _gerar()

    assert gerado.returncode == 0, gerado.stderr
    assert gerado.stdout == VERCEL.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("troca", "motivo"),
    [
        ({"origem_da_api": None}, "PARAMETRO_AUSENTE"),
        ({"origem_da_api": "http://toc-api.exemplo"}, "NAO_HTTPS"),
        ({"origem_da_interface": "https://ghdaru-toc.vercel.app/app"}, "COM_CAMINHO"),
        ({"origem_da_interface": "https://toc.ghdaru.com.br"}, "MESMO_SITE"),
    ],
    ids=["ausente", "nao-https", "com-caminho", "mesmo-site"],
)
def test_reescrita_o_gerador_recusa_nomeando_o_motivo(tmp_path: Path, troca: dict, motivo: str) -> None:
    parametros = {**_parametros(), **troca}
    parametros = {k: v for k, v in parametros.items() if v is not None}
    arquivo = tmp_path / "producao.json"
    arquivo.write_text(json.dumps(parametros), encoding="utf-8")

    gerado = _gerar(arquivo)

    assert gerado.returncode == 1, gerado.stdout
    assert motivo in gerado.stderr, gerado.stderr


def test_reescrita_o_servico_nao_responde_cors_a_origem_qualquer() -> None:
    cliente = TestClient(criar_app({"TOC_AMBIENTE": "producao"}))

    for resposta in (
        cliente.get("/saude", headers={"Origin": "https://evil.example"}),
        cliente.options(
            "/aph/catalog",
            headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"},
        ),
    ):
        assert "access-control-allow-origin" not in {k.lower() for k in resposta.headers}
