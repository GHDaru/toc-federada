"""O catálogo e o despacho recortados pela mesma superfície (spec 013, RF-65; plano D-18, D-28).

Siglas, uma vez: **APH** — Aplicação ↔ Harness · **ADR** — Architecture Decision Record ·
**RF** — requisito funcional da spec 013 · **ARA** — Árvore da Realidade Atual.

Tirar a ação do catálogo servido e deixar o despacho com as vinte seria só cosmético: uma
proposta gravada **antes** — de quando a ação existia, ou de outro processo — chega ao
executor pelo `action_id` guardado, e o executor de hoje a executa. Por isso o recorte vale
nos dois lugares, e o executor deixa de ter catálogo padrão: quem o compõe diz qual catálogo
ele serve, e o esquecimento não pode virar "todas as ações" (condição S2 do `gate-plan-013`).

Personas fictícias (ADR 0006).
"""
from __future__ import annotations

import inspect
from datetime import datetime, timedelta, timezone

from toc_api.dominio.federacao.catalogo import CATALOGO_TOC, Catalogo
from toc_api.dominio.federacao.principal import principal_de_introspeccao
from toc_api.dominio.federacao.proposta import Origem, PropostaDeAcao
from toc_api.dominio.federacao.superficie import (
    SUPERFICIE_COMPLETA,
    SUPERFICIE_RESTRITA,
    catalogo_da_superficie,
    registro_da_superficie,
)
from toc_api.dominio.federacao.telas import REGISTRO_DE_TELAS
from toc_api.infra.federacao.executor import ExecutorDoCatalogo
from toc_api.infra.observabilidade.otel import RastreadorNulo
from toc_api.infra.persistencia.memoria import RepositorioDeProjetosEmMemoria
from toc_api.infra.relogio import RelogioDoSistema

from .fakes import RepositorioDePropostasFalso

AGORA = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)
PRINCIPAL = principal_de_introspeccao(
    {
        "active": True,
        "user": {"id": "usr-facilitadora", "name": "Facilitadora TOC"},
        "tenant_id": "inq-horizonte",
        "capabilities": ["toc:read", "toc:write"],
        "app_id": "toc",
    }
)


def _executor(catalogo: Catalogo) -> ExecutorDoCatalogo:
    repositorio = RepositorioDeProjetosEmMemoria()
    return ExecutorDoCatalogo(
        rastreador=RastreadorNulo(),
        projetos=repositorio,
        aras=repositorio,
        nuvens=repositorio,
        arvores=repositorio,
        focalizacoes=repositorio,
        relogio=RelogioDoSistema(),
        catalogo=catalogo,
    )


def test_catalogo_de_producao_tem_exatamente_as_cinco_acoes(capsys) -> None:
    restrito = catalogo_da_superficie(SUPERFICIE_RESTRITA)
    ids = sorted(a.action_id for a in restrito.acoes)
    with capsys.disabled():
        print(f"\n  catálogo de produção: {len(ids)} ações — {ids}")

    assert ids == sorted(
        [
            "toc.listar_projetos",
            "toc.exportar_projeto",
            "toc.generate_conflict_cloud",
            "toc.suggest_assumptions",
            "toc.suggest_injections",
        ]
    )
    # As ações são as MESMAS do catálogo inteiro, não cópias editadas.
    assert all(a is CATALOGO_TOC.acao(a.action_id) for a in restrito.acoes)


def test_catalogo_de_producao_na_completa_e_o_inteiro() -> None:
    completo = catalogo_da_superficie(SUPERFICIE_COMPLETA)

    assert [a.action_id for a in completo.acoes] == [a.action_id for a in CATALOGO_TOC.acoes]


def test_catalogo_de_producao_registro_de_telas_recortado() -> None:
    restrito = registro_da_superficie(SUPERFICIE_RESTRITA)
    ids = sorted(t.id for t in restrito.telas)

    # `toc.nuvem` é da superfície e ainda não está no registro do serviço (entra na T-24):
    # o recorte é uma interseção, e uma tela da lista que o registro não tem não é inventada.
    assert ids == sorted(
        t for t in SUPERFICIE_RESTRITA.telas if REGISTRO_DE_TELAS.procurar(t) is not None
    )
    assert "toc.ara" not in ids
    assert "toc.projetos" in ids and "toc.configuracao" in ids
    assert [t.id for t in registro_da_superficie(SUPERFICIE_COMPLETA).telas] == [
        t.id for t in REGISTRO_DE_TELAS.telas
    ]


def test_catalogo_de_producao_proposta_gravada_de_acao_excluida_nao_executa() -> None:
    """A proposta de `toc.suggest_udes` foi gravada antes; o executor de produção a recusa."""
    propostas = RepositorioDePropostasFalso()
    gravada = PropostaDeAcao.nova(
        proposal_id="prop-ara-antiga",
        action_id="toc.suggest_udes",
        args={"projeto_id": "00000000-0000-4000-8000-000000000001", "udes": ["Entregas atrasam"]},
        risk="confirm",
        alvos=("Entregas atrasam",),
        origem=Origem.IA,
        criada_em=AGORA,
        ttl=timedelta(minutes=10),
    )
    gravada.apresentar(em=AGORA)
    propostas.salvar("inq-horizonte", "usr-facilitadora", gravada)
    executor = _executor(catalogo_da_superficie(SUPERFICIE_RESTRITA))
    chamadas: list[str] = []
    executor._despacho["toc.suggest_udes"] = lambda args, principal: (
        chamadas.append("toc.suggest_udes") or ("executed", "")
    )

    lida = propostas.obter("inq-horizonte", "prop-ara-antiga")
    status, mensagem = executor.executar(action_id=lida.action_id, args=lida.args, principal=PRINCIPAL)

    assert status == "failed"
    assert "toc.suggest_udes" in mensagem
    assert chamadas == [], "o executor de produção despachou uma ação fora do catálogo que recebeu"


def test_catalogo_de_producao_acao_embarcada_continua_despachando() -> None:
    executor = _executor(catalogo_da_superficie(SUPERFICIE_RESTRITA))
    chamadas: list[str] = []
    executor._despacho["toc.listar_projetos"] = lambda args, principal: (
        chamadas.append("toc.listar_projetos") or ("executed", "")
    )

    assert executor.executar(action_id="toc.listar_projetos", args={}, principal=PRINCIPAL) == (
        "executed",
        "",
    )
    assert chamadas == ["toc.listar_projetos"]


def test_executor_sem_catalogo_padrao() -> None:
    """Condição S2: quem compõe diz o catálogo; o esquecimento não vira "as vinte ações"."""
    parametro = inspect.signature(ExecutorDoCatalogo).parameters["catalogo"]

    assert parametro.default is inspect.Parameter.empty
