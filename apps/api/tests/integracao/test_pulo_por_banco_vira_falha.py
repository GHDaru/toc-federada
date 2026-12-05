"""Na CI, teste pulado por falta de banco é VERMELHO, não amarelo (RF-02, RF-05; D-01).

Siglas, uma vez: **CI** — integração contínua · **RF** — requisito funcional da spec 013.

A fixture `url_postgres` (`tests/integracao/conftest.py`) pula a suíte de integração quando
o PostgreSQL não responde. Na máquina de quem desenvolve sem banco isso é o certo: um teste
de integração que caísse num duplo não integraria nada. Na CI é o defeito que o RF-02 nomeia:
"a CI verde" com 175 testes de integração pulados não olhou para o banco nenhuma vez, e o
verde não diria quanto examinou (regra R2).

Por isso a mesma fixture lê `TOC_EXIGIR_POSTGRES`: ligada, o banco ausente vira **falha**
com a mesma mensagem do pulo. Este arquivo prova as duas metades rodando a fixture de
verdade dentro de um `pytester`, contra uma cadeia de conexão que nunca responde.
"""
from __future__ import annotations

from pathlib import Path

import pytest

pytest_plugins = ("pytester",)

RAIZ_DA_API = Path(__file__).resolve().parents[2]

# Porta 1 em 127.0.0.1: nada escuta ali. O `connect_timeout` curto existe porque, no
# Windows medido, a tentativa sem ele esperou 132 s antes de desistir.
URL_INALCANCAVEL = "postgresql+psycopg://toc@127.0.0.1:1/banco_que_nao_existe?connect_timeout=2"

TESTE_QUE_USA_A_FIXTURE = """
from tests.integracao.conftest import url_postgres  # noqa: F401 - a fixture real

def test_precisa_do_banco(url_postgres):
    assert url_postgres
"""


@pytest.fixture()
def suite_isolada(pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch) -> pytest.Pytester:
    pytester.syspathinsert(RAIZ_DA_API)
    pytester.makepyfile(test_usa_o_banco=TESTE_QUE_USA_A_FIXTURE)
    monkeypatch.setenv("DATABASE_URL", URL_INALCANCAVEL)
    return pytester


def test_pulo_por_banco_vira_falha_com_toc_exigir_postgres(
    suite_isolada: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TOC_EXIGIR_POSTGRES", "1")

    resultado = suite_isolada.runpytest_inprocess("-q", "-rfs", "-p", "no:cacheprovider")

    resultado.assert_outcomes(failed=0, errors=1, skipped=0)
    resultado.stdout.fnmatch_lines(["*PostgreSQL indisponível em *127.0.0.1:1*"])


def test_sem_a_variavel_o_banco_ausente_continua_pulando(
    suite_isolada: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A metade do desenvolvimento local não muda: sem a variável, pula com o motivo."""
    monkeypatch.delenv("TOC_EXIGIR_POSTGRES", raising=False)

    resultado = suite_isolada.runpytest_inprocess("-q", "-rfs", "-p", "no:cacheprovider")

    resultado.assert_outcomes(skipped=1)
    resultado.stdout.fnmatch_lines(["*PostgreSQL indisponível em *127.0.0.1:1*"])
