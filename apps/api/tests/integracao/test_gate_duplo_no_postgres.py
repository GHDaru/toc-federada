"""T-18 (spec 013, I-3, ADR 0018): `executing` está no BANCO antes do efeito, na opção A.

Siglas: **APH** — Aplicação ↔ Harness · **SQL** — *Structured Query Language* · **ADR** —
Architecture Decision Record.

O caso de uso `ProporAcao`, com a confirmação do hospedeiro, sobre o repositório SQL real; o
executor falso abre **outro** repositório sobre o mesmo esquema (o equivalente a outro
processo) e lê a linha de dentro do efeito. Se a reserva descer para depois do efeito
(sabotagem S-19), a linha lida é `None` (a proposta nunca foi gravada) e o teste fica
vermelho. Base sintética (ADR 0006).
"""
from __future__ import annotations

from dataclasses import dataclass, field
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


@dataclass
class ExecutorQueLeOBanco:
    propostas: RepositorioDePropostasSQL
    estados_vistos: list[str] = field(default_factory=list)

    def executar(self, *, action_id: str, args: dict, principal: Principal) -> tuple[str, str]:
        linha = self.propostas.obter(INQUILINO, args["__proposta__"])
        self.estados_vistos.append(linha.estado if linha else "<sem linha>")
        return ("executed", "nó criado")


def test_gate_duplo_executing_no_banco_antes_do_efeito(url_postgres, esquema_migrado):
    motor = criar_motor(url_postgres, esquema=esquema_migrado)
    outro_motor = criar_motor(url_postgres, esquema=esquema_migrado)
    try:
        propostas = RepositorioDePropostasSQL(criar_fabrica_de_sessao(motor))
        tracos = RepositorioDeTracoSQL(criar_fabrica_de_sessao(motor))
        executor = ExecutorQueLeOBanco(RepositorioDePropostasSQL(criar_fabrica_de_sessao(outro_motor)))
        caso = ProporAcao(
            rastreador=RastreadorFalso(),
            catalogo=CATALOGO_TOC,
            propostas=propostas,
            tracos=tracos,
            executor=executor,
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

        assert executor.estados_vistos == ["executing"]
        gravada = propostas.obter(INQUILINO, resultado.proposta.proposal_id)
        assert gravada.estado == "executed"
        assert gravada.decisao.via.value == "hospedeiro"
        (traco,) = tracos.listar(INQUILINO)
        assert traco.via_da_decisao == "hospedeiro" and len(traco.params_sha256) == 64
        print(f"  estado lido de dentro do efeito: {executor.estados_vistos}")
    finally:
        motor.dispose()
        outro_motor.dispose()
