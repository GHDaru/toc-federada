"""T-40 (spec 013, D-21, RF-70): a exceção fora do domínio não deixa `executing` no BANCO.

Siglas: **SQL** — *Structured Query Language* · **RI** — requisito de interface.

O executor falso levanta uma exceção que não é de domínio depois da reserva; a linha da
proposta, relida por outro repositório sobre o mesmo esquema, tem de estar `failed`, com a
mensagem fixa (sem o texto da exceção), e o traço tem uma linha. Base sintética (ADR 0006).
"""
from __future__ import annotations

from datetime import timedelta

import pytest

from toc_api.aplicacao.federacao.acoes import ProporAcao
from toc_api.aplicacao.politica import PoliticaPorCapability
from toc_api.dominio.federacao.catalogo import CATALOGO_TOC
from toc_api.dominio.federacao.decisao import ConfirmacaoDoHospedeiro
from toc_api.dominio.federacao.principal import Principal, principal_de_introspeccao
from toc_api.dominio.federacao.proposta import Origem
from toc_api.infra.federacao.repositorio_sql import (
    RepositorioDePropostasSQL,
    RepositorioDeTracoSQL,
)
from toc_api.infra.persistencia.motor import criar_fabrica_de_sessao, criar_motor

from ..aplicacao.fakes import RastreadorFalso
from ..federacao.fakes import RESPOSTA_ATIVA, IdentificadoresFalsos, RelogioFixo

pytestmark = pytest.mark.integracao

PRINCIPAL = principal_de_introspeccao(RESPOSTA_ATIVA)
INQUILINO = "instituicao-horizonte"


class ExecutorQueExplode:
    def executar(self, *, action_id: str, args: dict, principal: Principal) -> tuple[str, str]:
        raise RuntimeError("detalhe interno do driver")


def test_execucao_com_excecao_fora_do_dominio_grava_failed_no_postgres(url_postgres, esquema_migrado):
    motor = criar_motor(url_postgres, esquema=esquema_migrado)
    outro_motor = criar_motor(url_postgres, esquema=esquema_migrado)
    try:
        propostas = RepositorioDePropostasSQL(criar_fabrica_de_sessao(motor))
        tracos = RepositorioDeTracoSQL(criar_fabrica_de_sessao(motor))
        caso = ProporAcao(
            rastreador=RastreadorFalso(),
            catalogo=CATALOGO_TOC,
            propostas=propostas,
            tracos=tracos,
            executor=ExecutorQueExplode(),
            relogio=RelogioFixo(),
            identificadores=IdentificadoresFalsos(),
            politica=PoliticaPorCapability(),
            ttl=timedelta(minutes=10),
        )

        resultado = caso.rodar(
            principal=PRINCIPAL,
            action_id="toc.criar_nos",
            args={
                "projeto_id": "11111111-1111-4111-8111-111111111111",
                "nos": [{"titulo": "UDE 1", "tipo": "ude"}],
            },
            origem=Origem.IA,
            confirmacao_do_hospedeiro=ConfirmacaoDoHospedeiro(
                decisor_id="u-horizonte-01", inquilino_id=INQUILINO, action_id="toc.criar_nos"
            ),
        )

        relida = RepositorioDePropostasSQL(criar_fabrica_de_sessao(outro_motor)).obter(
            INQUILINO, resultado.proposta.proposal_id
        )
        assert relida.estado == "failed"
        assert "detalhe interno" not in relida.desfecho.mensagem
        assert [t.desfecho for t in tracos.listar(INQUILINO)] == ["failed"]
        print(f"  estado gravado depois da exceção: {relida.estado}")
    finally:
        motor.dispose()
        outro_motor.dispose()
