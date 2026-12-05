"""T-17 (spec 013, raia infra): o ensaio da 0010 — `upgrade head` → `downgrade 0009` → `upgrade head`.

Siglas: **CI** — integração contínua · **SQL** — *Structured Query Language*.

Num esquema limpo do PostgreSQL real (o do job `servico` da CI): depois do `downgrade 0009`,
nenhuma das cinco colunas nem das quatro restrições sobra (sem resíduo); depois do novo
`upgrade head`, o esquema volta a não derivar do modelo declarado. A saída do ensaio é
impressa para o `qa-report.md` (`data-model.md` §3.4, linha da CI).
"""
from __future__ import annotations

import os
import subprocess

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import text

from toc_api.infra.persistencia.motor import criar_motor
from toc_api.infra.persistencia.tabelas import metadados

from .conftest import RAIZ_DA_API

pytestmark = pytest.mark.integracao

COLUNAS = {
    ("proposta_de_acao", "decisor_id"),
    ("proposta_de_acao", "via_da_decisao"),
    ("traco_de_execucao", "decisor_id"),
    ("traco_de_execucao", "via_da_decisao"),
    ("traco_de_execucao", "params_sha256"),
}
RESTRICOES = {
    "ck_proposta_de_acao_via_do_vocabulario",
    "ck_proposta_de_acao_decisao_completa",
    "ck_traco_de_execucao_via_do_vocabulario",
    "ck_traco_de_execucao_hash_hexadecimal",
}


def _alembic(url: str, esquema: str, *argumentos: str) -> str:
    ambiente = {**os.environ, "DATABASE_URL": url, "TOC_DB_SCHEMA": esquema}
    executado = subprocess.run(
        ["alembic", *argumentos], cwd=RAIZ_DA_API, env=ambiente, capture_output=True, text=True
    )
    assert executado.returncode == 0, f"{executado.stdout}\n{executado.stderr}"
    return executado.stdout + executado.stderr


def _medir(url: str, esquema: str) -> tuple[set[tuple[str, str]], set[str], list]:
    motor = criar_motor(url, esquema=esquema)
    try:
        with motor.connect() as conexao:
            colunas = {
                (linha[0], linha[1])
                for linha in conexao.execute(
                    text(
                        "select table_name, column_name from information_schema.columns"
                        " where table_schema = :e"
                    ),
                    {"e": esquema},
                )
            }
            restricoes = {
                linha[0]
                for linha in conexao.execute(
                    text(
                        "select con.conname from pg_constraint con"
                        " join pg_namespace ns on ns.oid = con.connamespace"
                        " where ns.nspname = :e"
                    ),
                    {"e": esquema},
                )
            }
            contexto = MigrationContext.configure(conexao, opts={"compare_type": True})
            deriva = [d for d in compare_metadata(contexto, metadados) if "alembic_version" not in repr(d)]
    finally:
        motor.dispose()
    return colunas, restricoes, deriva


def test_ensaio_da_0010_sobe_desce_e_sobe_sem_residuo(url_postgres, esquema_migrado):
    colunas, restricoes, deriva = _medir(url_postgres, esquema_migrado)
    assert COLUNAS <= colunas and RESTRICOES <= restricoes
    assert deriva == [], f"deriva depois do primeiro upgrade: {deriva}"

    _alembic(url_postgres, esquema_migrado, "downgrade", "0009")
    colunas, restricoes, _ = _medir(url_postgres, esquema_migrado)
    residuo = (COLUNAS & colunas) | (RESTRICOES & restricoes)
    assert residuo == set(), f"resíduo do downgrade 0009: {residuo}"

    _alembic(url_postgres, esquema_migrado, "upgrade", "head")
    colunas, restricoes, deriva = _medir(url_postgres, esquema_migrado)
    assert COLUNAS <= colunas and RESTRICOES <= restricoes
    assert deriva == [], f"deriva depois do segundo upgrade: {deriva}"
    print(
        f"  ensaio 0010: upgrade head → downgrade 0009 → upgrade head · "
        f"{len(COLUNAS)} colunas e {len(RESTRICOES)} restrições conferidas · resíduo: 0 · deriva: 0"
    )
