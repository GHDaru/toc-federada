"""T-17 (spec 013, `data-model.md` §3): a migração 0010 é o modelo, nos dois sentidos.

Siglas: **SQL** — *Structured Query Language* · **ORM** — mapeamento objeto-relacional ·
**CI** — integração contínua.

Sem banco: o Alembic gera o SQL **offline** (`--sql`) do passo `0009 → 0010` e do passo de
volta, e o teste confere que cada coluna nova que `tabelas.py` declara é acrescentada na
subida e removida na descida, e cada restrição nova, criada e derrubada. É o que pega, no
Windows e sem PostgreSQL, a sabotagem S-18 (um `downgrade` que esquece uma coluna); o ensaio
de verdade (`upgrade head` → `downgrade 0009` → `upgrade head`, com a deriva de esquema) roda
no PostgreSQL do job `servico` da CI, em `tests/integracao/test_migracao_0010_no_postgres.py`.
"""
from __future__ import annotations

import os
import pathlib
import subprocess
import sys

from toc_api.infra.persistencia.tabelas import proposta_de_acao, traco_de_execucao

RAIZ_DA_API = pathlib.Path(__file__).resolve().parents[2]

COLUNAS_NOVAS = {
    "proposta_de_acao": ("decisor_id", "via_da_decisao"),
    "traco_de_execucao": ("decisor_id", "via_da_decisao", "params_sha256"),
}
RESTRICOES_NOVAS = (
    "ck_proposta_de_acao_via_do_vocabulario",
    "ck_proposta_de_acao_decisao_completa",
    "ck_traco_de_execucao_via_do_vocabulario",
    "ck_traco_de_execucao_hash_hexadecimal",
)


def _sql_offline(*argumentos: str) -> str:
    ambiente = {
        "PATH": os.environ.get("PATH", ""),
        "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        "PYTHONIOENCODING": "utf-8",
        # Nenhuma conexão é aberta no modo offline: a URL só escolhe o dialeto.
        "DATABASE_URL": "postgresql+psycopg://toc@/offline",
    }
    executado = subprocess.run(
        [sys.executable, "-m", "alembic", *argumentos, "--sql"],
        cwd=RAIZ_DA_API,
        env=ambiente,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert executado.returncode == 0, f"{executado.stdout}\n{executado.stderr}"
    return executado.stdout


def test_o_modelo_declara_as_colunas_novas() -> None:
    tabelas = {"proposta_de_acao": proposta_de_acao, "traco_de_execucao": traco_de_execucao}
    for nome, colunas in COLUNAS_NOVAS.items():
        for coluna in colunas:
            assert coluna in tabelas[nome].c, f"{nome}.{coluna} não está em tabelas.py"


def test_a_0010_sobe_e_desce_cada_coluna_e_restricao_sem_residuo() -> None:
    subida = _sql_offline("upgrade", "0009:0010")
    descida = _sql_offline("downgrade", "0010:0009")

    conferidos = 0
    for tabela, colunas in COLUNAS_NOVAS.items():
        for coluna in colunas:
            assert f"ALTER TABLE {tabela} ADD COLUMN {coluna}" in subida, (tabela, coluna)
            assert f"ALTER TABLE {tabela} DROP COLUMN {coluna}" in descida, (
                f"resíduo: o downgrade não remove {tabela}.{coluna}"
            )
            conferidos += 1
    for restricao in RESTRICOES_NOVAS:
        assert f"ADD CONSTRAINT {restricao} CHECK" in subida, restricao
        assert f"DROP CONSTRAINT {restricao}" in descida, f"resíduo: {restricao}"
        conferidos += 1
    print(f"  0010 offline: {conferidos} objetos conferidos na subida e na descida")
