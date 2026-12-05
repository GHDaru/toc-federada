"""T-27 (spec 013, condição M6): ponta a ponta no PostgreSQL real, com o duplo do hospedeiro.

Siglas: **APH** — Aplicação ↔ Harness · **US** — história de usuário da spec 013.

Os mesmos cenários de `tests/federacao/ponta_a_ponta_013.py`, sobre o esquema migrado, com
os seis parâmetros de admissão (fictícios, menos o banco, que é o do job) e
`TOC_AMBIENTE=producao`. É o juiz do verde, no job `servico` da CI.
"""
from __future__ import annotations

import pytest

from toc_api.http.app import criar_app

from ..federacao.hospedeiro_duplo import DuploDoHospedeiro
from ..federacao.ponta_a_ponta_013 import CENARIOS
from ..federacao.test_arranque_de_producao import ADMISSAO_FICTICIA

pytestmark = pytest.mark.integracao


@pytest.mark.parametrize("cenario", CENARIOS, ids=[c.__name__ for c in CENARIOS])
def test_ponta_a_ponta_013_no_postgres(cenario, url_postgres, esquema_migrado) -> None:
    app = criar_app(
        {
            **ADMISSAO_FICTICIA,
            "DATABASE_URL": url_postgres,
            "TOC_DB_SCHEMA": esquema_migrado,
            "TOC_AMBIENTE": "producao",
        }
    )
    duplo = DuploDoHospedeiro()
    duplo.instalar(app)

    cenario(app, duplo)
