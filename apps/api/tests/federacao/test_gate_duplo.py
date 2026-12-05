"""T-18 (spec 013, D-09, ADR 0018): a opção A no caso de uso — `gate_duplo`.

Siglas: **APH** — Aplicação ↔ Harness · **FSM** — máquina de estados finitos · **ADR** —
Architecture Decision Record · **SHA-256** — Secure Hash Algorithm de 256 bits.

Com uma `ConfirmacaoDoHospedeiro` (que só a troca da credencial de ação produz), a ação
`risk: confirm` executa **na mesma chamada**: `apresentar` → `confirmar(decisão do
hospedeiro)` → reserva no banco → efeito → traço com decisor, via e hash. Sem ela, para em
`awaiting_approval`, como sempre (RF-39). `DecidirProposta` grava a via `interface`.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from toc_api.dominio.erros import ErroDeDominio
from toc_api.dominio.federacao.decisao import (
    ConfirmacaoDoHospedeiro,
    DecisaoHumana,
    ViaDaDecisao,
    sha256_dos_parametros,
)
from toc_api.dominio.federacao.principal import Principal, principal_de_introspeccao
from toc_api.dominio.federacao.proposta import Origem

from .fakes import RESPOSTA_ATIVA, RepositorioDePropostasFalso
from .test_casos_de_uso_da_federacao import UUID_SINTETICO, _montar

PRINCIPAL = principal_de_introspeccao(RESPOSTA_ATIVA)
USUARIO = "u-horizonte-01"
INQUILINO = "instituicao-horizonte"


def _confirmacao(action_id: str = "toc.criar_nos", decisor: str = USUARIO) -> ConfirmacaoDoHospedeiro:
    return ConfirmacaoDoHospedeiro(decisor_id=decisor, inquilino_id=INQUILINO, action_id=action_id)


def _args(alvos: int = 1) -> dict:
    return {
        "projeto_id": UUID_SINTETICO,
        "nos": [{"titulo": f"UDE {i}", "tipo": "ude"} for i in range(1, alvos + 1)],
    }


@dataclass
class ExecutorQueObserva:
    """Lê a linha da proposta no repositório **de dentro** do efeito (I-3)."""

    propostas: RepositorioDePropostasFalso | None = None
    estados_vistos: list[str] = field(default_factory=list)
    falhar_em: set[str] = field(default_factory=set)

    def executar(self, *, action_id: str, args: dict, principal: Principal) -> tuple[str, str]:
        linha = self.propostas.obter(INQUILINO, args["__proposta__"])
        self.estados_vistos.append(linha.estado if linha else "<sem linha>")
        alvo = str(args.get("__alvo__", ""))
        if alvo in self.falhar_em:
            return ("failed", f"o alvo {alvo!r} violou uma invariante")
        return ("executed", "nó criado")


def _montar_observado(falhar_em: set[str] | None = None):
    executor = ExecutorQueObserva(falhar_em=falhar_em or set())
    m = _montar(executor=executor)
    executor.propostas = m["propostas"]
    return m, executor


def test_gate_duplo_com_confirmacao_executa_na_mesma_chamada_com_decisor_e_via() -> None:
    m, executor = _montar_observado()

    resultado = m["propor"].rodar(
        principal=PRINCIPAL,
        action_id="toc.criar_nos",
        args=_args(),
        origem=Origem.IA,
        confirmacao_do_hospedeiro=_confirmacao(),
    )

    assert resultado.proposta.estado == "executed"
    gravada = m["propostas"].obter(INQUILINO, resultado.proposta.proposal_id)
    assert gravada.estado == "executed"
    assert gravada.decisao == DecisaoHumana.do_hospedeiro(_confirmacao())
    assert gravada.decisao.via is ViaDaDecisao.HOSPEDEIRO
    assert gravada.decisao.decisor_id == USUARIO  # I-4
    assert [k for k, _ in resultado.eventos] == ["action_proposal", "action_result"]


def test_gate_duplo_executing_esta_gravado_antes_do_efeito() -> None:
    m, executor = _montar_observado()

    m["propor"].rodar(
        principal=PRINCIPAL,
        action_id="toc.criar_nos",
        args=_args(),
        origem=Origem.IA,
        confirmacao_do_hospedeiro=_confirmacao(),
    )

    assert executor.estados_vistos == ["executing"]


def test_gate_duplo_o_traco_tem_decisor_via_e_hash() -> None:
    m, _ = _montar_observado()

    m["propor"].rodar(
        principal=PRINCIPAL,
        action_id="toc.criar_nos",
        args=_args(),
        origem=Origem.IA,
        confirmacao_do_hospedeiro=_confirmacao(),
    )

    (traco,) = m["tracos"].linhas
    assert traco.desfecho == "executed"
    assert traco.decisor_id == USUARIO
    assert traco.via_da_decisao == "hospedeiro"
    assert traco.params_sha256 == sha256_dos_parametros(_args())


def test_gate_duplo_lote_com_alvo_falho_nunca_diz_executed() -> None:
    m, _ = _montar_observado(falhar_em={"UDE 2"})

    resultado = m["propor"].rodar(
        principal=PRINCIPAL,
        action_id="toc.criar_nos",
        args=_args(alvos=3),
        origem=Origem.IA,
        confirmacao_do_hospedeiro=_confirmacao(),
    )

    assert resultado.proposta.estado == "failed"
    assert resultado.proposta.desfecho.status == "failed"


def test_gate_duplo_sem_confirmacao_para_em_awaiting_approval() -> None:
    m, executor = _montar_observado()

    resultado = m["propor"].rodar(
        principal=PRINCIPAL, action_id="toc.criar_nos", args=_args(), origem=Origem.IA
    )

    assert resultado.proposta.estado == "awaiting_approval"
    assert resultado.proposta.decisao is None
    assert executor.estados_vistos == []


@pytest.mark.parametrize(
    "impostora",
    [True, {"decisor_id": USUARIO, "inquilino_id": INQUILINO, "action_id": "toc.criar_nos"}],
    ids=["booleano", "dicionario"],
)
def test_gate_duplo_a_via_hospedeiro_nao_nasce_de_outra_coisa(impostora: object) -> None:
    """S-20: o tipo é a prova — booleano ou dicionário com a mesma forma são recusados."""
    m, executor = _montar_observado()

    with pytest.raises(ErroDeDominio):
        m["propor"].rodar(
            principal=PRINCIPAL,
            action_id="toc.criar_nos",
            args=_args(),
            origem=Origem.IA,
            confirmacao_do_hospedeiro=impostora,
        )
    assert executor.estados_vistos == []


@pytest.mark.parametrize(
    "confirmacao",
    [
        _confirmacao(action_id="toc.excluir_nos"),
        _confirmacao(decisor="outra-pessoa"),
        ConfirmacaoDoHospedeiro(decisor_id=USUARIO, inquilino_id="outra-instituicao", action_id="toc.criar_nos"),
    ],
    ids=["outra-acao", "outro-decisor", "outro-inquilino"],
)
def test_gate_duplo_confirmacao_de_outra_acao_pessoa_ou_inquilino_e_recusada(confirmacao) -> None:
    m, executor = _montar_observado()

    with pytest.raises(ErroDeDominio):
        m["propor"].rodar(
            principal=PRINCIPAL,
            action_id="toc.criar_nos",
            args=_args(),
            origem=Origem.IA,
            confirmacao_do_hospedeiro=confirmacao,
        )
    assert executor.estados_vistos == []


def test_gate_duplo_decidir_proposta_grava_a_via_interface() -> None:
    m, _ = _montar_observado()
    proposta = m["propor"].rodar(
        principal=PRINCIPAL, action_id="toc.criar_nos", args=_args(), origem=Origem.IA
    ).proposta

    m["decidir"].rodar(principal=PRINCIPAL, proposal_id=proposta.proposal_id, aprovado=True)

    gravada = m["propostas"].obter(INQUILINO, proposta.proposal_id)
    assert gravada.decisao == DecisaoHumana.na_interface(USUARIO)
    (traco,) = m["tracos"].linhas
    assert traco.via_da_decisao == "interface"
