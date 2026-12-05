"""T-19 (spec 013, D-10, RF-56, ADR 0018 decisão 6): orçamento, janela de repetição, p95.

Siglas: **p95** — percentil 95 da duração medida · **ADR** — Architecture Decision Record ·
**TTL** — *Time To Live*.

`mutacao_tardia`: o hospedeiro espera 5 s; a borda trabalha com um prazo de cerca de 4 s.

- **Antes de mutar**: restante menor que o p95 da ação → desistência — proposta
  `cancelled`, traço, `ORCAMENTO_ESGOTADO` (503), nada executado.
- **Depois de mutar**: a confirmação do hospedeiro leva uma chave derivada com janela de
  repetição; a repetição dentro da janela (inclusive a que atravessa a fronteira dela)
  devolve o desfecho da primeira, sem executar de novo; depois de duas janelas, executa.
- O estimador real usa o p95 inicial com menos de 20 amostras.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

import pytest

from toc_api.aplicacao.federacao.acoes import ProporAcao
from toc_api.aplicacao.politica import PoliticaPorCapability
from toc_api.dominio.federacao.catalogo import CATALOGO_TOC
from toc_api.dominio.federacao.decisao import ConfirmacaoDoHospedeiro, chave_de_repeticao
from toc_api.dominio.federacao.principal import Principal, principal_de_introspeccao
from toc_api.dominio.federacao.proposta import Origem, OrcamentoEsgotado, PropostaDeAcao
from toc_api.dominio.federacao.wire import CODIGOS_PROPRIOS
from toc_api.infra.federacao.estimador import EstimadorDeLatenciaEmMemoria

from ..aplicacao.fakes import RastreadorFalso
from .fakes import (
    RESPOSTA_ATIVA,
    EstimadorDeLatenciaFalso,
    IdentificadoresFalsos,
    RepositorioDePropostasFalso,
    RepositorioDeTracoFalso,
)

PRINCIPAL = principal_de_introspeccao(RESPOSTA_ATIVA)
USUARIO = "u-horizonte-01"
INQUILINO = "instituicao-horizonte"
ACAO = "toc.criar_nos"
JANELA = timedelta(seconds=60)
# início exato de uma janela de 60 s (epoch múltiplo de 60)
T0 = datetime(2026, 9, 5, 12, 0, 0, tzinfo=timezone.utc)
ARGS = {
    "projeto_id": "11111111-1111-4111-8111-111111111111",
    "nos": [{"titulo": "UDE 1", "tipo": "ude"}],
}
CONFIRMACAO = ConfirmacaoDoHospedeiro(decisor_id=USUARIO, inquilino_id=INQUILINO, action_id=ACAO)


class RelogioControlado:
    def __init__(self, instante: datetime = T0) -> None:
        self.instante = instante

    def agora(self) -> datetime:
        return self.instante

    def avancar(self, segundos: float) -> None:
        self.instante += timedelta(seconds=segundos)


@dataclass
class ExecutorLento:
    relogio: RelogioControlado
    demora_s: float = 0.0
    execucoes: list[str] = field(default_factory=list)

    def executar(self, *, action_id: str, args: dict, principal: Principal) -> tuple[str, str]:
        self.relogio.avancar(self.demora_s)
        self.execucoes.append(args["__proposta__"])
        return ("executed", "nó criado")


def _montar(*, p95: float = 1.0, demora_s: float = 0.0):
    relogio = RelogioControlado()
    executor = ExecutorLento(relogio, demora_s=demora_s)
    propostas = RepositorioDePropostasFalso()
    tracos = RepositorioDeTracoFalso()
    estimador = EstimadorDeLatenciaFalso(p95_fixo=p95)
    caso = ProporAcao(
        rastreador=RastreadorFalso(),
        catalogo=CATALOGO_TOC,
        propostas=propostas,
        tracos=tracos,
        executor=executor,
        relogio=relogio,
        identificadores=IdentificadoresFalsos(),
        politica=PoliticaPorCapability(),
        ttl=timedelta(minutes=10),
        estimador=estimador,
        janela_de_repeticao=JANELA,
        esperar=lambda s: relogio.avancar(s),
    )
    return caso, relogio, executor, propostas, tracos, estimador


def _propor(caso: ProporAcao, relogio: RelogioControlado, prazo_s: float = 4.0):
    return caso.rodar(
        principal=PRINCIPAL,
        action_id=ACAO,
        args=ARGS,
        origem=Origem.IA,
        confirmacao_do_hospedeiro=CONFIRMACAO,
        prazo=relogio.agora() + timedelta(seconds=prazo_s),
    )


# -- o código ------------------------------------------------------------------------


def test_mutacao_tardia_o_codigo_novo_esta_no_registro() -> None:
    assert "ORCAMENTO_ESGOTADO" in CODIGOS_PROPRIOS
    assert OrcamentoEsgotado("x").codigo == "ORCAMENTO_ESGOTADO"
    assert OrcamentoEsgotado("x").http == 503


# -- antes de mutar: a desistência -----------------------------------------------------


def test_mutacao_tardia_restante_menor_que_o_p95_desiste_antes_de_mutar() -> None:
    caso, relogio, executor, propostas, tracos, _ = _montar(p95=3.0)

    with pytest.raises(OrcamentoEsgotado):
        _propor(caso, relogio, prazo_s=2.0)

    assert executor.execucoes == [], "nada pode ter sido executado"
    (proposta,) = propostas.itens.values()
    assert proposta.estado == "cancelled"
    assert proposta.desfecho.status == "cancelled"
    assert ("cancelled", "motivo", "orcamento_esgotado") in proposta.historico
    (traco,) = tracos.linhas
    assert traco.desfecho == "cancelled"
    assert "orcamento_esgotado" in traco.motivo


def test_mutacao_tardia_restante_maior_que_o_p95_executa_e_alimenta_o_estimador() -> None:
    caso, relogio, executor, _, _, estimador = _montar(p95=1.0, demora_s=0.5)

    resultado = _propor(caso, relogio, prazo_s=4.0)

    assert resultado.proposta.estado == "executed"
    assert len(executor.execucoes) == 1
    assert estimador.medidas == [(ACAO, 0.5)]


# -- depois de mutar: a janela de repetição --------------------------------------------


def test_mutacao_tardia_execucao_lenta_e_repeticao_na_janela_executam_uma_vez() -> None:
    caso, relogio, executor, _, tracos, _ = _montar(p95=1.0, demora_s=6.0)

    primeira = _propor(caso, relogio)  # terminou DEPOIS do prazo: o hospedeiro já desistiu
    relogio.avancar(2)
    repeticao = _propor(caso, relogio)

    assert len(executor.execucoes) == 1
    assert repeticao.deduplicada is True
    assert repeticao.proposta.proposal_id == primeira.proposta.proposal_id
    assert repeticao.proposta.desfecho == primeira.proposta.desfecho
    assert len(tracos.linhas) == 1, "repetição não é execução: não deixa traço"


def test_mutacao_tardia_repeticao_que_atravessa_a_fronteira_da_janela_e_deduplicada() -> None:
    caso, relogio, executor, _, _, _ = _montar()
    relogio.avancar(58)  # perto do fim da janela corrente

    _propor(caso, relogio)
    relogio.avancar(4)  # já na janela seguinte
    repeticao = _propor(caso, relogio)

    assert len(executor.execucoes) == 1
    assert repeticao.deduplicada is True


def test_mutacao_tardia_mesmos_parametros_depois_de_duas_janelas_executam_de_novo() -> None:
    caso, relogio, executor, _, _, _ = _montar()

    _propor(caso, relogio)
    relogio.avancar(121)
    segunda = _propor(caso, relogio)

    assert len(executor.execucoes) == 2
    assert segunda.deduplicada is False


def test_mutacao_tardia_primeira_ainda_executando_alem_do_prazo_responde_503() -> None:
    caso, relogio, executor, propostas, _, _ = _montar()
    em_curso = PropostaDeAcao.nova(
        proposal_id="prop-em-curso",
        action_id=ACAO,
        args=ARGS,
        risk="confirm",
        origem=Origem.IA,
        criada_em=T0,
        ttl=timedelta(minutes=10),
    )
    em_curso._forcar_estado_para_teste("executing")
    em_curso.idempotency_key = chave_de_repeticao(
        inquilino_id=INQUILINO, usuario_id=USUARIO, action_id=ACAO, args=ARGS, instante=T0, janela=JANELA
    )
    propostas.salvar(INQUILINO, USUARIO, em_curso)

    with pytest.raises(OrcamentoEsgotado):
        _propor(caso, relogio)

    assert executor.execucoes == []


def test_mutacao_tardia_a_chave_e_derivada_e_tem_o_prefixo_do_hospedeiro() -> None:
    chave = chave_de_repeticao(
        inquilino_id=INQUILINO, usuario_id=USUARIO, action_id=ACAO, args=ARGS, instante=T0, janela=JANELA
    )
    outra_ordem = chave_de_repeticao(
        inquilino_id=INQUILINO,
        usuario_id=USUARIO,
        action_id=ACAO,
        args={"nos": ARGS["nos"], "projeto_id": ARGS["projeto_id"]},
        instante=T0 + timedelta(seconds=59),
        janela=JANELA,
    )

    assert chave.startswith("hospedeiro:") and len(chave) == len("hospedeiro:") + 64
    assert chave == outra_ordem
    assert chave != chave_de_repeticao(
        inquilino_id=INQUILINO, usuario_id="outra", action_id=ACAO, args=ARGS, instante=T0, janela=JANELA
    )


# -- o estimador real ------------------------------------------------------------------


def test_mutacao_tardia_estimador_usa_o_p95_inicial_com_menos_de_20_amostras() -> None:
    estimador = EstimadorDeLatenciaEmMemoria(p95_inicial=1.0)
    for _ in range(19):
        estimador.registrar(ACAO, 0.1)

    assert estimador.p95(ACAO) == 1.0
    assert estimador.p95("toc.outra") == 1.0


def test_mutacao_tardia_estimador_mede_o_p95_das_ultimas_100() -> None:
    estimador = EstimadorDeLatenciaEmMemoria(p95_inicial=1.0)
    for i in range(1, 101):
        estimador.registrar(ACAO, i / 100)  # 0,01 .. 1,00

    assert estimador.p95(ACAO) == pytest.approx(0.95)
    for _ in range(100):
        estimador.registrar(ACAO, 0.2)  # as 100 antigas saem da janela
    assert estimador.p95(ACAO) == pytest.approx(0.2)
