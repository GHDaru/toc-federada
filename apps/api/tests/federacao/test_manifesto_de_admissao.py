"""T-25 e T-43 (spec 013, D-12; ADR 0021, emendado pelo 0022; contrato do manifesto): o manifesto gerado.

Siglas: **APH** — Aplicação ↔ Harness · **PSL** — Public Suffix List · **eTLD+1** —
*effective Top-Level Domain plus one* · **S&T** — Estratégia e Táticas.

`manifesto_de_admissao`: a função pura recusa nomeando o motivo (origem ausente, sem
`https`, com caminho, no mesmo site do hospedeiro pela PSL completa, tela ou ação sem
módulo); o gerado não tem "Rascunho" nem `.example`; `capabilities_required` são
exatamente as duas; todo id começa por `toc.`; tem exatamente as 7 telas e as 5 ações dos
módulos embarcados, com as quatro `toc.snt_*`; a lista de exclusão impressa é igual, byte a
byte, à versionada; e o modo `--admissao` da ferramenta recusa `estado: sugerido`.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from toc_api.dominio.federacao.catalogo import CATALOGO_TOC
from toc_api.dominio.federacao.manifesto import ManifestoRecusado, produzir_manifesto
from toc_api.dominio.federacao.superficie import SUPERFICIE_RESTRITA
from toc_api.dominio.federacao.telas import REGISTRO_DE_TELAS, RegistroDeTelas, Tela

API = Path(__file__).resolve().parents[2]
RAIZ = API.parents[1]
FERRAMENTA = API / "ferramentas" / "produzir_manifesto.py"
VERSIONADOS = RAIZ / "deploy" / "manifesto"
ORIGEM = "https://ghdaru-toc.vercel.app"


def _ferramenta():
    especificacao = importlib.util.spec_from_file_location("produzir_manifesto", FERRAMENTA)
    modulo = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(modulo)
    return modulo


def _produzir(origem, telas: RegistroDeTelas = REGISTRO_DE_TELAS) -> dict:
    return produzir_manifesto(
        telas=telas,
        catalogo=CATALOGO_TOC,
        superficie=SUPERFICIE_RESTRITA,
        origem=origem,
        etld1=_ferramenta().etld1,
    )


def _recusa(origem, telas: RegistroDeTelas = REGISTRO_DE_TELAS) -> ManifestoRecusado:
    with pytest.raises(ManifestoRecusado) as erro:
        _produzir(origem, telas)
    return erro.value


def _rodar_ferramenta(*argumentos: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(FERRAMENTA), *argumentos],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={
            "PATH": os.environ.get("PATH", ""),
            "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
            "PYTHONIOENCODING": "utf-8",
        },
    )


# -- as recusas (DoD 12) ---------------------------------------------------------------


@pytest.mark.parametrize("origem", [None, "", "   "], ids=["none", "vazia", "espacos"])
def test_manifesto_de_admissao_sem_origem_nomeia_o_parametro(origem) -> None:
    erro = _recusa(origem)

    assert erro.codigo == "MANIFESTO_ORIGEM_AUSENTE" and "origem" in str(erro)


def test_manifesto_de_admissao_mesmo_site_cita_o_etld1() -> None:
    erro = _recusa("https://toc.ghdaru.com.br")

    assert erro.codigo == "MANIFESTO_MESMO_SITE" and "ghdaru.com.br" in str(erro)


@pytest.mark.parametrize(
    ("origem", "codigo"),
    [
        ("http://ghdaru-toc.vercel.app", "MANIFESTO_ORIGEM_SEM_HTTPS"),
        ("https://ghdaru-toc.vercel.app/x", "MANIFESTO_ORIGEM_COM_CAMINHO"),
        ("https://ghdaru-toc.vercel.app?x=1", "MANIFESTO_ORIGEM_COM_CAMINHO"),
    ],
    ids=["http", "com-caminho", "com-consulta"],
)
def test_manifesto_de_admissao_origem_fora_da_forma(origem: str, codigo: str) -> None:
    assert _recusa(origem).codigo == codigo


def test_manifesto_de_admissao_vercel_app_e_site_distinto_pela_psl_privada() -> None:
    manifesto = _produzir(ORIGEM)

    assert manifesto["origin"] == ORIGEM
    assert manifesto["url"] == f"{ORIGEM}/embarcado?embarcado=1"


# -- o conteúdo (DoD 12 e 31) ----------------------------------------------------------


def test_manifesto_de_admissao_sem_rascunho_nem_example() -> None:
    texto = json.dumps(_produzir(ORIGEM), ensure_ascii=False)

    assert texto.count("Rascunho") == 0
    assert texto.count(".example") == 0


def test_manifesto_de_admissao_capabilities_e_prefixos() -> None:
    manifesto = _produzir(ORIGEM)

    assert manifesto["capabilities_required"] == ["toc:read", "toc:write"]
    ids = [t["id"] for t in manifesto["screens"]] + [a["action_id"] for a in manifesto["actions"]]
    assert all(i.split(".", 1)[0] == "toc" for i in ids), ids
    assert manifesto["app_id"] == "toc" and manifesto["mode"] == "embedded"
    assert manifesto["theme"]["fallback"] is True
    assert manifesto["endpoints"]["openapi"] == f"{ORIGEM}/aph/openapi.json"


def test_manifesto_de_admissao_sai_da_superficie_restrita() -> None:
    manifesto = _produzir(ORIGEM)
    telas = {t["id"] for t in manifesto["screens"]}
    acoes = {a["action_id"] for a in manifesto["actions"]}
    print(f"  manifesto gerado: {len(telas)} telas · {len(acoes)} ações")

    assert telas == SUPERFICIE_RESTRITA.telas and len(telas) == 7
    assert acoes == SUPERFICIE_RESTRITA.acoes and len(acoes) == 5
    assert {"toc.snt_arvore", "toc.snt_passo", "toc.snt_tabela", "toc.snt_acompanhamento"} <= telas
    assert not telas & {"toc.ara", "toc.lixeira", "toc.cadeia"}


def test_manifesto_de_admissao_tela_sem_modulo_nomeia_o_id() -> None:
    orfa = Tela(id="toc.orfa", route="/toc/orfa", title="Órfã", ai_actions=("READ",))
    telas = RegistroDeTelas((*REGISTRO_DE_TELAS.telas, orfa))

    erro = _recusa(ORIGEM, telas)

    assert erro.codigo == "MANIFESTO_SEM_MODULO" and "toc.orfa" in str(erro)


# -- a ferramenta ----------------------------------------------------------------------


def test_manifesto_de_admissao_a_ferramenta_bate_com_os_versionados() -> None:
    """A lista de exclusão e o manifesto de teste, byte a byte, como a ferramenta os imprime."""
    rodada = _rodar_ferramenta("--origem", ORIGEM, "--verificar")
    print(rodada.stdout[-600:])

    assert rodada.returncode == 0, rodada.stderr
    assert "tldextract" in rodada.stdout, "a versão da PSL usada é impressa (R2)"


def test_manifesto_de_admissao_modo_admissao_recusa_estado_sugerido() -> None:
    rodada = _rodar_ferramenta("--admissao")

    assert rodada.returncode == 1
    assert "MANIFESTO_ORIGEM_NAO_DECIDIDA" in rodada.stderr


def test_manifesto_de_admissao_superficie_de_producao_para_a_interface() -> None:
    """T-43: a ferramenta escreve a superfície de produção que a navegação da interface lê."""
    superficie = json.loads(
        (RAIZ / "apps" / "web" / "src" / "telas" / "superficie-de-producao.json").read_text(encoding="utf-8")
    )

    assert set(superficie["telas"]) == SUPERFICIE_RESTRITA.telas
    assert set(superficie["acoes"]) == SUPERFICIE_RESTRITA.acoes


def test_manifesto_de_admissao_o_servico_serve_o_openapi_do_manifesto() -> None:
    """`endpoints.openapi` é `<origem>/aph/openapi.json`, alcançado pela reescrita de `/aph/`."""
    from fastapi.testclient import TestClient

    from toc_api.http.app import criar_app

    resposta = TestClient(criar_app({"TOC_AMBIENTE": "producao"})).get("/aph/openapi.json")

    assert resposta.status_code == 200
    assert resposta.json()["openapi"].startswith("3.")
