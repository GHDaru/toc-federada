"""T-37 (spec 013, D-19, RF-68; ressalva B1 do ciclo 006): o traço lido por caso de uso.

Siglas: **APH** — Aplicação ↔ Harness · **RF** — requisito funcional da spec 013.

`GET /aph/traco` deixa de ler o repositório direto e de decidir acesso na rota: o caso de
uso `ConsultarTraco` decide pela capability. Anônimo → 401; sem `toc:read` → 403; só
`toc:read` → as próprias linhas; `toc:write` → as do inquilino; outro inquilino → nenhuma.
Dois usuários fictícios do mesmo inquilino, cada um com linhas (ADR 0006).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from toc_api.dominio.federacao.proposta import Origem
from toc_api.dominio.federacao.traco import TracoDeExecucao
from toc_api.http.app import criar_app

INQ = "inq-horizonte"
IDENTIDADES = {
    "tok-sem-nada": {"inquilino_id": INQ, "usuario_id": "usr-sem-nada", "capabilities": []},
    "tok-leitora": {"inquilino_id": INQ, "usuario_id": "usr-leitora", "capabilities": ["toc:read"]},
    "tok-gestora": {"inquilino_id": INQ, "usuario_id": "usr-gestora", "capabilities": ["toc:read", "toc:write"]},
    "tok-outra": {"inquilino_id": "inq-outra", "usuario_id": "usr-outra", "capabilities": ["toc:read", "toc:write"]},
}


def _cliente() -> TestClient:
    app = criar_app({"TOC_AMBIENTE": "teste", "TOC_IDENTIDADES_FALSAS": json.dumps(IDENTIDADES)})
    tracos = app.state.composicao.federacao.tracos
    for i, usuario in enumerate(["usr-leitora", "usr-gestora", "usr-gestora"]):
        tracos.registrar(
            TracoDeExecucao(
                proposal_id=f"prop-{i}",
                action_id="toc.listar_projetos",
                desfecho="executed",
                inquilino_id=INQ,
                usuario_id=usuario,
                origem=Origem.IA,
                instante=datetime(2026, 9, 5, 12, i, tzinfo=timezone.utc),
            )
        )
    return TestClient(app)


def _traco(cliente: TestClient, token: str | None):
    cabecalho = {"Authorization": f"Bearer {token}"} if token else {}
    return cliente.get("/aph/traco", headers=cabecalho)


def test_traco_por_capability_sem_toc_read_e_403() -> None:
    resposta = _traco(_cliente(), "tok-sem-nada")

    assert resposta.status_code == 403, resposta.text


def test_traco_por_capability_so_toc_read_ve_so_as_proprias() -> None:
    resposta = _traco(_cliente(), "tok-leitora")

    assert resposta.status_code == 200
    assert [l["proposal_id"] for l in resposta.json()] == ["prop-0"]


def test_traco_por_capability_com_toc_write_ve_as_do_inquilino() -> None:
    resposta = _traco(_cliente(), "tok-gestora")

    assert resposta.status_code == 200
    assert [l["proposal_id"] for l in resposta.json()] == ["prop-0", "prop-1", "prop-2"]


def test_traco_por_capability_anonimo_e_401() -> None:
    assert _traco(_cliente(), None).status_code == 401


def test_traco_por_capability_outro_inquilino_nao_ve_nada() -> None:
    resposta = _traco(_cliente(), "tok-outra")

    assert resposta.status_code == 200
    assert resposta.json() == []
