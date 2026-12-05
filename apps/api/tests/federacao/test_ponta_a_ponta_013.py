"""T-27 (spec 013, condição M6): os cenários de ponta a ponta, em memória.

Siglas: **APH** — Aplicação ↔ Harness.

A aplicação restrita (`TOC_AMBIENTE=producao`) sem banco, com o duplo do hospedeiro no
adaptador de introspecção real. O juiz no PostgreSQL é
`tests/integracao/test_ponta_a_ponta_013_no_postgres.py`, com os mesmos cenários
(`tests/federacao/ponta_a_ponta_013.py`).
"""
from __future__ import annotations

import pytest

from toc_api.http.app import criar_app

from .hospedeiro_duplo import DuploDoHospedeiro
from .ponta_a_ponta_013 import CENARIOS


@pytest.mark.parametrize("cenario", CENARIOS, ids=[c.__name__ for c in CENARIOS])
def test_ponta_a_ponta_013_em_memoria(cenario) -> None:
    app = criar_app({"TOC_AMBIENTE": "producao"})
    duplo = DuploDoHospedeiro()
    duplo.instalar(app)

    cenario(app, duplo)
