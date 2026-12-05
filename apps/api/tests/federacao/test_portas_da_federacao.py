"""As portas da federação e os portões que as guardam — conformidade e execução.

Siglas: **APH** — Aplicação ↔ Harness · **JSON** — *JavaScript Object Notation*.

Duas coisas aqui, e as duas são "o portão olha para o que promete olhar" (regra R2):

1. **Conformidade estrutural das portas**: cada duplo de teste e cada adaptador de produção
   satisfazem o `typing.Protocol` correspondente. Sem isto, a porta mudaria de forma e só o
   adaptador quebraria — o duplo continuaria verde, e a suíte inteira mediria uma forma que
   já não existe.
2. **O portão do manifesto roda dentro da suíte**, e não só na integração contínua: a
   DoD 11 da spec 006 pede o script; tê-lo também aqui é o que impede o manifesto de
   divergir do schema entre duas execuções da CI.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from toc_api.dominio.federacao.portas import (
    EstimadorDeLatencia,
    ExecutorDeAcao,
    GeradorDeIdentificadores,
    MotorDeConversa,
    PortaDeIntrospeccao,
    RepositorioDePropostas,
    RepositorioDeSessoes,
    RepositorioDeTraco,
)
from toc_api.infra.federacao.estimador import EstimadorDeLatenciaEmMemoria
from toc_api.dominio.federacao.catalogo import CATALOGO_TOC
from toc_api.infra.federacao.executor import ExecutorDoCatalogo
from toc_api.infra.federacao.introspeccao import IntrospeccaoHttp
from toc_api.infra.federacao.memoria import (
    IdentificadoresUuid,
    RepositorioDePropostasEmMemoria,
    RepositorioDeSessoesEmMemoria,
    RepositorioDeTracoEmMemoria,
)
from toc_api.infra.federacao.motor_local import MotorDeConversaLocal
from toc_api.infra.federacao.repositorio_sql import (
    RepositorioDePropostasSQL,
    RepositorioDeTracoSQL,
)

from .fakes import (
    EstimadorDeLatenciaFalso,
    ExecutorFalso,
    IdentificadoresFalsos,
    IntrospeccaoFalsa,
    MotorFalso,
    RepositorioDePropostasFalso,
    RepositorioDeSessoesFalso,
    RepositorioDeTracoFalso,
)

RAIZ_DO_REPO = Path(__file__).resolve().parents[4]


def _portao(nome: str) -> list[str]:
    """O portão chamado pelo `bash`, e não como executável (T-30, spec 013).

    No Linux é o mesmo que o shebang (`#!/usr/bin/env bash`); no Windows um `.sh` não é
    executável (`OSError: [WinError 193]`). `shutil.which` segue o `PATH` (o `bash` do Git
    Bash), e não a ordem de busca do Windows, que acharia antes o `bash.exe` do WSL.
    """
    return [shutil.which("bash") or "bash", (RAIZ_DO_REPO / "scripts" / nome).as_posix()]

CONFORMIDADES = [
    (PortaDeIntrospeccao, IntrospeccaoFalsa()),
    (PortaDeIntrospeccao, IntrospeccaoHttp(url="https://x.exemplo/auth/introspect", credencial="ghd_x")),
    (RepositorioDeSessoes, RepositorioDeSessoesFalso()),
    (RepositorioDeSessoes, RepositorioDeSessoesEmMemoria()),
    (RepositorioDePropostas, RepositorioDePropostasFalso()),
    (RepositorioDePropostas, RepositorioDePropostasEmMemoria()),
    (RepositorioDePropostas, RepositorioDePropostasSQL(fabrica_de_sessao=lambda: None)),
    (RepositorioDeTraco, RepositorioDeTracoFalso()),
    (RepositorioDeTraco, RepositorioDeTracoEmMemoria()),
    (RepositorioDeTraco, RepositorioDeTracoSQL(fabrica_de_sessao=lambda: None)),
    (ExecutorDeAcao, ExecutorFalso()),
    (MotorDeConversa, MotorFalso()),
    (MotorDeConversa, MotorDeConversaLocal()),
    (GeradorDeIdentificadores, IdentificadoresFalsos()),
    (GeradorDeIdentificadores, IdentificadoresUuid()),
    (EstimadorDeLatencia, EstimadorDeLatenciaFalso()),
    (EstimadorDeLatencia, EstimadorDeLatenciaEmMemoria()),
]

#: O que o ciclo 013 acrescenta às portas (`data-model.md` §2), numa tarefa só, antes das
#: fatias que as implementam (T-10). A conformidade acima já mede a forma pelo `Protocol`;
#: esta tabela mede **pelo nome**, sem depender da porta, para que uma porta esquecida (o
#: método tirado do `Protocol`) também apareça, e não só um adaptador esquecido.
METODOS_DO_013 = {
    PortaDeIntrospeccao: ("trocar_grant", "trocar_credencial_de_acao"),
    RepositorioDePropostas: ("por_chave_de_idempotencia",),
    EstimadorDeLatencia: ("registrar", "p95"),
}


@pytest.mark.parametrize(("porta", "objeto"), CONFORMIDADES, ids=lambda v: getattr(v, "__name__", type(v).__name__))
def test_o_objeto_conforma_a_porta(porta, objeto) -> None:
    assert isinstance(objeto, porta), f"{type(objeto).__name__} não satisfaz {porta.__name__}"


@pytest.mark.parametrize(
    ("porta", "objeto"),
    [(porta, objeto) for porta, objeto in CONFORMIDADES if porta in METODOS_DO_013],
    ids=lambda v: getattr(v, "__name__", type(v).__name__),
)
def test_as_portas_e_os_conformantes_tem_os_metodos_do_013(porta, objeto) -> None:
    for metodo in METODOS_DO_013[porta]:
        assert metodo in dir(porta), f"a porta {porta.__name__} não declara {metodo}"
        assert callable(getattr(objeto, metodo, None)), (
            f"{type(objeto).__name__} não tem {metodo} ({porta.__name__}, data-model §2)"
        )


def _proposta_com_chave(proposal_id: str, chave: str):
    from datetime import datetime, timedelta, timezone

    from toc_api.dominio.federacao.proposta import Origem, PropostaDeAcao

    agora = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)
    proposta = PropostaDeAcao.nova(
        proposal_id=proposal_id,
        action_id="toc.generate_conflict_cloud",
        args={"projeto_id": "p1"},
        risk="confirm",
        alvos=("Nuvem",),
        origem=Origem.IA,
        criada_em=agora,
        ttl=timedelta(minutes=10),
    )
    proposta.apresentar(em=agora)
    # A chave nasce na confirmação (APH-5.3); aqui ela é posta direto porque o que se mede
    # é a busca do repositório, não a transição.
    proposta.idempotency_key = chave
    return proposta


def test_por_chave_de_idempotencia_acha_a_proposta_do_inquilino_e_so_dele() -> None:
    """A busca que a janela de repetição usa (D-10): por inquilino e chave, cópia com estado lido."""
    repositorio = RepositorioDePropostasEmMemoria()
    repositorio.salvar("inq-horizonte", "usr-facilitadora", _proposta_com_chave("prop-1", "hospedeiro:abc"))

    achada = repositorio.por_chave_de_idempotencia("inq-horizonte", "hospedeiro:abc")

    assert achada is not None and achada.proposal_id == "prop-1"
    assert achada.estado_lido == achada.estado
    assert repositorio.por_chave_de_idempotencia("inq-outra-instituicao", "hospedeiro:abc") is None
    assert repositorio.por_chave_de_idempotencia("inq-horizonte", "hospedeiro:outra") is None


def test_o_executor_do_catalogo_conforma_a_porta() -> None:
    """Construído à parte porque precisa de repositórios — e é o que a porta esconde."""
    from toc_api.infra.federacao.memoria import IdentificadoresUuid  # noqa: F401
    from toc_api.infra.persistencia.memoria import RepositorioDeProjetosEmMemoria
    from toc_api.infra.relogio import RelogioDoSistema
    from toc_api.infra.observabilidade.otel import RastreadorNulo

    repositorio = RepositorioDeProjetosEmMemoria()
    executor = ExecutorDoCatalogo(
        rastreador=RastreadorNulo(),
        projetos=repositorio,
        aras=repositorio,
        relogio=RelogioDoSistema(),
        catalogo=CATALOGO_TOC,
    )

    assert isinstance(executor, ExecutorDeAcao)


def test_toda_porta_da_federacao_tem_ao_menos_dois_conformantes() -> None:
    """Uma porta com um só implementador é uma interface que ninguém precisou de fato.

    O `ExecutorDeAcao` é a exceção declarada: o duplo está na lista e o real tem teste
    próprio logo acima, porque construí-lo exige repositórios.
    """
    contagem: dict[str, int] = {}
    for porta, _ in CONFORMIDADES:
        contagem[porta.__name__] = contagem.get(porta.__name__, 0) + 1
    contagem["ExecutorDeAcao"] += 1  # o real, verificado no teste acima

    medida = f"portas da federação conferidas: {len(contagem)}; conformantes: {contagem}"
    print(medida)
    magras = [nome for nome, quantos in contagem.items() if quantos < 2]
    assert magras == [], medida


def test_o_portao_do_manifesto_roda_e_repele_as_sabotagens() -> None:
    """DoD 11 da spec 006, dentro da suíte — e com a saída do portão colada na falha."""
    executado = subprocess.run(
        _portao("check-manifesto.sh"),
        capture_output=True,
        text=True,
        timeout=120,
    )

    assert executado.returncode == 0, executado.stdout + executado.stderr
    assert "manifesto aceito pelo schema normativo — 0 erro" in executado.stdout
    # Spec 013 (T-25): as 7 do schema e as 4 das conferências nossas, sobre o manifesto gerado.
    assert "sabotagens aplicadas: 11; repelidas: 11" in executado.stdout


def test_o_portao_da_politica_recusa_a_sabotagem_no_codigo_de_producao() -> None:
    executado = subprocess.run(
        _portao("check-politica.sh"),
        capture_output=True,
        text=True,
        timeout=120,
    )

    assert executado.returncode == 0, executado.stdout + executado.stderr


def test_o_portao_do_canal_roda_os_testes_do_ghd() -> None:
    """O canal é JavaScript e não entra no pytest — mas o portão dele, sim."""
    executado = subprocess.run(
        _portao("check-canal.sh"),
        capture_output=True,
        text=True,
        timeout=180,
    )

    assert executado.returncode == 0, executado.stdout + executado.stderr
    # `# fail 0` no relator TAP (padrão do Node 22, o da CI, com a saída capturada) e
    # `ℹ fail 0` no relator spec (padrão do Node 23 em diante) — T-30, spec 013.
    assert re.search(r"^(#|ℹ) fail 0$", executado.stdout, re.MULTILINE), executado.stdout
