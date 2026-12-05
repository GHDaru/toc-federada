"""T-40 (spec 013, D-21, RF-70): a proposta não fica presa em `executing`.

Siglas: **P5** — princípio de observabilidade de nascença · **RI** — requisito de interface.

Qualquer exceção que escape do executor **depois** da reserva conclui a proposta `failed`,
com uma mensagem fixa (sem a mensagem da exceção nem pilha, RI-03), grava, deixa **uma**
linha de traço e loga a exceção. Uma segunda decisão devolve o desfecho `failed`, sem
reexecutar. A mesma bateria no PostgreSQL real está em
`tests/integracao/test_execucao_com_excecao_no_postgres.py`.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field

import pytest

from toc_api.dominio.federacao.principal import Principal
from toc_api.dominio.federacao.proposta import Origem

from .test_casos_de_uso_da_federacao import PRINCIPAL, UUID_SINTETICO, _montar

INQUILINO = "instituicao-horizonte"
SEGREDO_DA_EXCECAO = "detalhe interno: tabela no_causal coluna titulo"


class ErroDeBancoSimulado(Exception):
    """O que um driver de banco levantaria no meio do efeito."""


@dataclass
class ExecutorQueExplode:
    erro: type[Exception] = RuntimeError
    falhar_no_alvo: str = ""
    chamadas: list[str] = field(default_factory=list)

    def executar(self, *, action_id: str, args: dict, principal: Principal) -> tuple[str, str]:
        alvo = str(args.get("__alvo__", ""))
        self.chamadas.append(alvo)
        if not self.falhar_no_alvo or alvo == self.falhar_no_alvo:
            raise self.erro(SEGREDO_DA_EXCECAO)
        return ("executed", "")


def _propor(m, alvos: int = 1) -> str:
    return (
        m["propor"]
        .rodar(
            principal=PRINCIPAL,
            action_id="toc.criar_nos",
            args={
                "projeto_id": UUID_SINTETICO,
                "nos": [{"titulo": f"UDE {i}", "tipo": "ude"} for i in range(1, alvos + 1)],
            },
            origem=Origem.IA,
        )
        .proposta.proposal_id
    )


@pytest.mark.parametrize("erro", [RuntimeError, ErroDeBancoSimulado], ids=["runtime", "banco"])
def test_execucao_com_excecao_fora_do_dominio_termina_failed(erro, caplog) -> None:
    executor = ExecutorQueExplode(erro=erro)
    m = _montar(executor=executor)
    pid = _propor(m)

    with caplog.at_level(logging.ERROR):
        resultado = m["decidir"].rodar(principal=PRINCIPAL, proposal_id=pid, aprovado=True)

    gravada = m["propostas"].obter(INQUILINO, pid)
    assert gravada.estado == "failed"
    assert resultado.proposta.estado == "failed"
    assert SEGREDO_DA_EXCECAO not in gravada.desfecho.mensagem
    assert "Traceback" not in gravada.desfecho.mensagem
    linhas = [t for t in m["tracos"].linhas if t.proposal_id == pid]
    assert [t.desfecho for t in linhas] == ["failed"]
    assert SEGREDO_DA_EXCECAO not in linhas[0].motivo
    registros = [r for r in caplog.records if pid in r.getMessage()]
    assert registros, "a exceção tem de ir ao log, com a proposta"
    # RF-70 (Cauda do 013, REVIEW BAIXA): o `trace_id` é o do traço corrente, não "".
    registro = json.loads(registros[0].getMessage())
    assert registro["trace_id"], "o log da exceção tem de carregar o trace_id real"
    assert registro["trace_id"] == m["rastreador"].trace_id_de(f"caso_de_uso.{m['decidir'].nome}")


def test_execucao_com_excecao_fora_do_dominio_segunda_decisao_nao_reexecuta() -> None:
    executor = ExecutorQueExplode()
    m = _montar(executor=executor)
    pid = _propor(m)
    m["decidir"].rodar(principal=PRINCIPAL, proposal_id=pid, aprovado=True)

    de_novo = m["decidir"].rodar(principal=PRINCIPAL, proposal_id=pid, aprovado=True)

    assert de_novo.proposta.estado == "failed"
    assert len(executor.chamadas) == 1
    assert len([t for t in m["tracos"].linhas if t.proposal_id == pid]) == 1


def test_execucao_com_excecao_fora_do_dominio_em_lote_nao_afirma_sucesso() -> None:
    executor = ExecutorQueExplode(falhar_no_alvo="UDE 2")
    m = _montar(executor=executor)
    pid = _propor(m, alvos=3)

    resultado = m["decidir"].rodar(principal=PRINCIPAL, proposal_id=pid, aprovado=True)

    assert resultado.proposta.estado == "failed"
    assert resultado.proposta.desfecho.outcomes == (
        ("UDE 1", "executed", ""),
        ("UDE 2", "failed", resultado.proposta.desfecho.outcomes[1][2]),
        ("UDE 3", "skipped", resultado.proposta.desfecho.outcomes[2][2]),
    )
    assert executor.chamadas == ["UDE 1", "UDE 2"]
