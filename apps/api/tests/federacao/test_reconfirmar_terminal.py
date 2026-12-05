"""T-39 (spec 013, D-20, RF-69): confirmar de novo uma proposta terminal não duplica o traço.

Siglas: **TTL** — *Time To Live* (tempo de vida) · **FSM** — máquina de estados finitos.

O traço do ramo de `TransicaoInvalida` em `DecidirProposta` só é gravado quando a proposta
**se tornou** terminal nesta chamada (venceu agora, ou o contexto divergiu agora). Uma
proposta que já era terminal quando foi lida responde `409 INVALID_TRANSITION` e a contagem
das linhas de traço dela não muda.
"""
from __future__ import annotations

from datetime import timedelta

import pytest

from toc_api.dominio.federacao.proposta import Origem, TransicaoInvalida

from .fakes import AGORA, RelogioFixo
from .test_casos_de_uso_da_federacao import PRINCIPAL, UUID_SINTETICO, _montar


def _linhas_de(m, proposal_id: str) -> int:
    return sum(1 for t in m["tracos"].linhas if t.proposal_id == proposal_id)


def _propor(m) -> str:
    return (
        m["propor"]
        .rodar(
            principal=PRINCIPAL,
            action_id="toc.criar_nos",
            args={"projeto_id": UUID_SINTETICO, "nos": [{"titulo": "UDE 1", "tipo": "ude"}]},
            origem=Origem.IA,
        )
        .proposta.proposal_id
    )


def test_reconfirmar_terminal_vencida_nao_duplica_o_traco() -> None:
    relogio = RelogioFixo()
    m = _montar(relogio=relogio)
    pid = _propor(m)
    relogio.instante = AGORA + timedelta(minutes=11)

    with pytest.raises(TransicaoInvalida) as primeira:
        m["decidir"].rodar(principal=PRINCIPAL, proposal_id=pid, aprovado=True)
    assert primeira.value.codigo == "PROPOSAL_EXPIRED"
    assert _linhas_de(m, pid) == 1, "a primeira confirmação, que venceu AGORA, grava a linha"

    with pytest.raises(TransicaoInvalida) as segunda:
        m["decidir"].rodar(principal=PRINCIPAL, proposal_id=pid, aprovado=True)

    assert segunda.value.codigo == "INVALID_TRANSITION"
    assert _linhas_de(m, pid) == 1


def test_reconfirmar_terminal_negada_nao_duplica_o_traco() -> None:
    m = _montar()
    pid = _propor(m)
    m["decidir"].rodar(principal=PRINCIPAL, proposal_id=pid, aprovado=False)
    assert _linhas_de(m, pid) == 1

    with pytest.raises(TransicaoInvalida) as erro:
        m["decidir"].rodar(principal=PRINCIPAL, proposal_id=pid, aprovado=True)

    assert erro.value.codigo == "INVALID_TRANSITION"
    assert _linhas_de(m, pid) == 1


def test_reconfirmar_terminal_executada_nao_duplica_o_traco() -> None:
    """Executada e confirmada de novo: o desfecho original (RF-16 da spec 006), sem linha nova."""
    m = _montar()
    pid = _propor(m)
    m["decidir"].rodar(principal=PRINCIPAL, proposal_id=pid, aprovado=True)
    assert _linhas_de(m, pid) == 1

    de_novo = m["decidir"].rodar(principal=PRINCIPAL, proposal_id=pid, aprovado=True)
    with pytest.raises(TransicaoInvalida) as erro:
        m["decidir"].rodar(principal=PRINCIPAL, proposal_id=pid, aprovado=False)

    assert de_novo.proposta.estado == "executed"
    assert erro.value.codigo == "INVALID_TRANSITION"
    assert _linhas_de(m, pid) == 1
    assert len(m["executor"].executados) == 1
