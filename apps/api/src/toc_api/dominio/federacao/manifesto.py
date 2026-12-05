"""O manifesto de admissão gerado e a lista de exclusão (spec 013; ADR 0021, emendado pelo 0022).

Siglas, uma vez: **APH** — Aplicação ↔ Harness · **ADR** — Architecture Decision Record ·
**PSL** — Public Suffix List · **eTLD+1** — *effective Top-Level Domain plus one*.

Funções puras (P3): sem rede, sem disco, sem relógio. A lista de exclusão **não** é um
arquivo mantido à mão: é a projeção dos módulos excluídos da superfície de produção — uma
entrada por tela, com o motivo do módulo (contrato do manifesto §5). Uma segunda fonte para
a mesma fronteira é a divergência que o ADR 0022 fecha.
"""
from __future__ import annotations

from .superficie import Superficie


def lista_de_exclusao(superficie: Superficie) -> dict[str, str]:
    """`{id da tela: motivo}` das telas dos módulos que a superfície deixa de fora."""
    return {
        tela: f"módulo {modulo.nome} excluído: ciclo {modulo.ciclo} reprovado (ADR 0022)"
        for modulo in superficie.excluidos
        for tela in modulo.telas
    }
