"""T-48 (spec 013, D-29; condição S3 do `gate-plan-013`): `ghda_` fora da borda é 401.

Siglas: **APH** — Aplicação ↔ Harness · **RF** — requisito funcional da spec 013.

A credencial de ação vale para **uma** ação e **só** em `POST /aph/actions/{action_id}`. Em
qualquer outra rota, o resolvedor único do portador recusa a `ghda_` com 401 **antes** de
qualquer chamada ao hospedeiro — inclusive a chave `ghda_teste` do provedor falso em
`teste`. Quatro rotas: `GET /aph/traco`, `GET /aph/catalog`, `POST /toc/propostas` e uma de
leitura `/toc/*` (`GET /toc/projetos`). O teste imprime as chamadas ao duplo (tem de ser 0).
"""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from toc_api.http.app import criar_app

from .hospedeiro_duplo import DuploDoHospedeiro, credencial_de_acao

ROTAS = (
    ("GET", "/aph/traco", None),
    ("GET", "/aph/catalog", None),
    ("POST", "/toc/propostas", {"action_id": "toc.listar_projetos", "args": {}}),
    ("GET", "/toc/projetos", None),
)
IDS = [f"{m} {c}" for m, c, _ in ROTAS]


def _pedir(cliente: TestClient, metodo: str, caminho: str, corpo, token: str):
    return cliente.request(metodo, caminho, json=corpo, headers={"Authorization": f"Bearer {token}"})


@pytest.mark.parametrize(("metodo", "caminho", "corpo"), ROTAS, ids=IDS)
def test_ghda_fora_da_borda_com_o_hospedeiro_e_401_sem_troca(metodo, caminho, corpo) -> None:
    app = criar_app({"TOC_AMBIENTE": "producao"})
    duplo = DuploDoHospedeiro()
    duplo.instalar(app)
    duplo.responder("ghda_valida_para_listar", credencial_de_acao("toc.listar_projetos"))

    resposta = _pedir(TestClient(app), metodo, caminho, corpo, "ghda_valida_para_listar")

    print(f"  {metodo} {caminho}: {resposta.status_code} · chamadas ao duplo: {len(duplo.chamadas)}")
    assert resposta.status_code == 401, resposta.text
    assert duplo.chamadas == []


@pytest.mark.parametrize(("metodo", "caminho", "corpo"), ROTAS, ids=IDS)
def test_ghda_fora_da_borda_a_chave_do_provedor_falso_e_401(metodo, caminho, corpo) -> None:
    registro = {
        "ghda_teste": {
            "inquilino_id": "inq-horizonte",
            "usuario_id": "usr-facilitadora",
            "capabilities": ["toc:read", "toc:write"],
        }
    }
    app = criar_app({"TOC_AMBIENTE": "teste", "TOC_IDENTIDADES_FALSAS": json.dumps(registro)})

    resposta = _pedir(TestClient(app), metodo, caminho, corpo, "ghda_teste")

    print(f"  {metodo} {caminho} com ghda_teste: {resposta.status_code}")
    assert resposta.status_code == 401, resposta.text
