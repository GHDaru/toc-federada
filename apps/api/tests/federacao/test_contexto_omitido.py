"""T-41 (spec 013, D-22, RF-71; condição S6 do `gate-plan-013`): o `context_hash` omitido falha fechado.

Siglas: **APH** — Aplicação ↔ Harness · **ADR** — Architecture Decision Record.

Proposta **com** hash e decisão **sem** hash têm o mesmo desfecho do hash divergente
(`cancelled`, `PROPOSAL_CONTEXT_STALE`). Proposta **sem** hash (a da borda federada, condição
10 do ADR 0018) e decisão sem hash confirmam, como hoje. E o fechamento vale nos dois
caminhos de decisão: `POST /toc/propostas/{id}/decisao` e o `decidir` do APH — nenhuma rota
completa o hash ausente com o da proposta.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from toc_api.dominio.federacao.decisao import DecisaoHumana
from toc_api.dominio.federacao.proposta import Origem, PropostaDeAcao, TransicaoInvalida
from toc_api.http.app import criar_app

from .test_superficie_aph import CABECALHO, UUID_INEXISTENTE, _abrir, _propor_com_snapshot

AGORA = datetime(2026, 9, 5, 12, 0, tzinfo=timezone.utc)
DECISAO = DecisaoHumana.na_interface("facilitadora-toc")
HASH = "0123456789abcdef"


def _aguardando(contexto_hash: str | None) -> PropostaDeAcao:
    proposta = PropostaDeAcao.nova(
        proposal_id="prop-041",
        action_id="toc.criar_nos",
        args={},
        risk="confirm",
        origem=Origem.IA,
        criada_em=AGORA,
        ttl=timedelta(minutes=10),
        contexto_hash=contexto_hash,
    )
    proposta.apresentar(em=AGORA)
    return proposta


def _desfecho(proposta: PropostaDeAcao, contexto_hash: str | None) -> tuple[str, str | None]:
    try:
        proposta.confirmar(em=AGORA, decisao=DECISAO, contexto_hash=contexto_hash)
    except TransicaoInvalida as erro:
        return proposta.estado, erro.codigo
    return proposta.estado, None


def test_contexto_omitido_com_hash_na_proposta_e_igual_ao_divergente() -> None:
    omitido = _desfecho(_aguardando(HASH), None)
    divergente = _desfecho(_aguardando(HASH), "fedcba9876543210")

    assert omitido == divergente == ("cancelled", "PROPOSAL_CONTEXT_STALE")


def test_contexto_omitido_sem_hash_na_proposta_confirma() -> None:
    assert _desfecho(_aguardando(None), None) == ("confirmed", None)


def test_contexto_omitido_hash_igual_confirma() -> None:
    assert _desfecho(_aguardando(HASH), HASH) == ("confirmed", None)


# -- as duas rotas (condição S6) --------------------------------------------------------


@pytest.fixture()
def cliente() -> TestClient:
    return TestClient(criar_app({"TOC_INTERVALO_DO_TURNO_MS": "1", "TOC_AMBIENTE": "teste"}))


def _gravada(cliente: TestClient, proposal_id: str) -> PropostaDeAcao:
    federacao = cliente.app.state.composicao.federacao
    (achada,) = [p for (_, pid), p in federacao.propostas.itens.items() if pid == proposal_id]
    return achada


def test_contexto_omitido_nas_duas_rotas_pela_rota_da_interface(cliente: TestClient) -> None:
    criada = cliente.post(
        "/toc/propostas",
        json={
            "action_id": "toc.criar_nos",
            "args": {"projeto_id": UUID_INEXISTENTE, "nos": [{"titulo": "UDE 1", "tipo": "ude"}]},
            "contexto_hash": HASH,
        },
        headers=CABECALHO,
    )
    assert criada.status_code == 201, criada.text
    pid = criada.json()["proposal_id"]
    executados_antes = len(cliente.app.state.composicao.federacao.tracos.linhas)

    resposta = cliente.post(f"/toc/propostas/{pid}/decisao", json={"aprovado": True}, headers=CABECALHO)

    assert resposta.status_code == 409, resposta.text
    assert resposta.json()["error"]["code"] == "PROPOSAL_CONTEXT_STALE"
    assert _gravada(cliente, pid).estado == "cancelled"
    novas = cliente.app.state.composicao.federacao.tracos.linhas[executados_antes:]
    assert [t.desfecho for t in novas] == ["cancelled"], "nenhum efeito executado"


def test_contexto_omitido_nas_duas_rotas_pelo_decidir_do_aph(cliente: TestClient) -> None:
    sessao = _abrir(cliente, CABECALHO)
    pid, _hash_original = _propor_com_snapshot(cliente, sessao)

    resposta = cliente.post(
        f"/aph/sessions/{sessao}/proposals/{pid}", json={"approved": True}, headers=CABECALHO
    )

    assert resposta.status_code == 409, resposta.text
    assert resposta.json()["error"]["code"] == "PROPOSAL_CONTEXT_STALE"
    assert _gravada(cliente, pid).estado == "cancelled"
