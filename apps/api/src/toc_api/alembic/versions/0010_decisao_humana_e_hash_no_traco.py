"""0010 — a decisão humana na proposta e o hash dos parâmetros no traço (spec 013, ADR 0018).

Siglas, uma vez neste arquivo: **SQL** — *Structured Query Language* · **SHA-256** — Secure
Hash Algorithm de 256 bits · **CI** — integração contínua · **ADR** — Architecture Decision
Record.

**Aditiva** (`data-model.md` §3): só acrescenta colunas anuláveis (ou com padrão vazio) e
restrições que valem para as linhas existentes.

- `proposta_de_acao` ganha `decisor_id` e `via_da_decisao`, anuláveis: a proposta ainda não
  decidida e a de leitura executada direto não têm decisão. As duas andam juntas
  (`decisao_completa`) e a via é do vocabulário fechado (`via_do_vocabulario`).
- `traco_de_execucao` ganha `decisor_id`, `via_da_decisao` e `params_sha256`, com `''` como
  ausência — o mesmo motivo de `motivo` e `trace_id` na 0004: o traço é lido por varredura, e
  uma coluna que mistura vazio e nulo dá duas respostas para a mesma pergunta.

A invariante I-1 (proposta `confirm` decidida tem decisão) **não** vira restrição de banco
aqui: as linhas decididas antes do 013 não têm decisor, e inventar um seria mentir na
auditoria (`data-model.md` §3.1; dívida para o ciclo infra).

O `downgrade` **perde** decisor, via e hash das linhas gravadas depois do `upgrade`; em
banco com dado real, exporte as três colunas antes (`data-model.md` §3.4). O ensaio
`upgrade head → downgrade 0009 → upgrade head` roda na CI.

Os nomes passam por `op.f`: são os nomes finais, e a convenção de `tabelas.py` não os
prefixa de novo (o defeito da 0002, contado em `test_deriva_do_esquema.py`).

Revisão: 0010
Anterior: 0009 (M5 — Estratégia e Táticas)
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None

RESTRICOES = (
    (
        "ck_proposta_de_acao_via_do_vocabulario",
        "proposta_de_acao",
        "via_da_decisao is null or via_da_decisao in ('hospedeiro','interface')",
    ),
    (
        "ck_proposta_de_acao_decisao_completa",
        "proposta_de_acao",
        "(decisor_id is null) = (via_da_decisao is null)",
    ),
    (
        "ck_traco_de_execucao_via_do_vocabulario",
        "traco_de_execucao",
        "via_da_decisao in ('','hospedeiro','interface')",
    ),
    (
        "ck_traco_de_execucao_hash_hexadecimal",
        "traco_de_execucao",
        "params_sha256 = '' or params_sha256 ~ '^[0-9a-f]{64}$'",
    ),
)


def upgrade() -> None:
    op.add_column("proposta_de_acao", sa.Column("decisor_id", sa.Text(), nullable=True))
    op.add_column("proposta_de_acao", sa.Column("via_da_decisao", sa.Text(), nullable=True))
    for coluna in ("decisor_id", "via_da_decisao", "params_sha256"):
        op.add_column(
            "traco_de_execucao",
            sa.Column(coluna, sa.Text(), nullable=False, server_default=""),
        )
    for nome, tabela, condicao in RESTRICOES:
        op.create_check_constraint(op.f(nome), tabela, condicao)


def downgrade() -> None:
    # A ordem inversa, sem resíduo: as quatro restrições, depois as cinco colunas.
    for nome, tabela, _ in reversed(RESTRICOES):
        op.drop_constraint(op.f(nome), tabela, type_="check")
    for coluna in ("params_sha256", "via_da_decisao", "decisor_id"):
        op.drop_column("traco_de_execucao", coluna)
    op.drop_column("proposta_de_acao", "via_da_decisao")
    op.drop_column("proposta_de_acao", "decisor_id")
