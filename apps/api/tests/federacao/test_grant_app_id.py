"""T-38 (spec 013, D-23, RF-72; ressalva do ciclo 003): o grant do embarque confere o `app_id`.

Siglas: **APH** — Aplicação ↔ Harness · **RF** — requisito funcional da spec 013.

A guarda `conferir_app_id` (a mesma da troca da credencial de ação, T-11) passa a ser
chamada por `EstabelecerIdentidade` com o `APP_ID` da admissão: grant emitido para outra
aplicação, ou sem `app_id`, é 401 e nenhuma sessão abre.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from toc_api.http.app import criar_app

from .hospedeiro_duplo import DuploDoHospedeiro, grant_ativo


def _embarcar(resposta_do_hospedeiro: dict):
    app = criar_app({"TOC_AMBIENTE": "producao"})
    duplo = DuploDoHospedeiro()
    duplo.instalar(app)
    duplo.responder("ghdg_grant", resposta_do_hospedeiro)
    resposta = TestClient(app).post("/toc/embarque", json={"token": "ghdg_grant"})
    return resposta, app.state.composicao.federacao.sessoes_de_aplicacao.itens


@pytest.mark.parametrize(
    "resposta_do_hospedeiro",
    [{**grant_ativo(), "app_id": "outra"}, {k: v for k, v in grant_ativo().items() if k != "app_id"}],
    ids=["app_id-outra", "app_id-ausente"],
)
def test_grant_app_id_de_outra_aplicacao_e_401_sem_sessao(resposta_do_hospedeiro: dict) -> None:
    resposta, sessoes = _embarcar(resposta_do_hospedeiro)

    assert resposta.status_code == 401, resposta.text
    assert sessoes == {}


def test_grant_app_id_desta_aplicacao_abre_a_sessao() -> None:
    resposta, sessoes = _embarcar(grant_ativo())

    assert resposta.status_code == 201, resposta.text
    assert len(sessoes) == 1
