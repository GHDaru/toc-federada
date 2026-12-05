"""O predicado único de ambiente — quem pode montar o que é de mentira (D-27 do plano 013).

Siglas, uma vez: **ADR** — Architecture Decision Record (Registro de Decisão Arquitetural).

Dois lugares do serviço perguntam a mesma coisa: a fábrica de identidade ("posso montar o
provedor falso, que aceita o token público?") e a superfície de produção ("posso montar os
módulos excluídos?"). Se cada um respondesse com o seu código, os dois divergiriam no
primeiro valor estranho — e divergiram: a identidade normalizava caixa e espaço
(`" Teste "` virava `teste`), e a decisão 3 do ADR 0022 diz **exatamente**. Uma função só,
de comparação exata, é a defesa.

"Exatamente" quer dizer: sem `strip`, sem `lower`. `Teste`, ` teste ` e `desenvolvimentoo`
são erro de digitação, e erro de digitação em produção tem de cair do lado fechado.
"""
from __future__ import annotations

#: Os únicos valores de `TOC_AMBIENTE` em que algo de mentira pode existir.
AMBIENTES_DE_MENTIRA: frozenset[str] = frozenset({"desenvolvimento", "teste"})


def e_ambiente_de_mentira(ambiente: str | None) -> bool:
    """`True` só para `desenvolvimento` e `teste`, comparados byte a byte."""
    return ambiente in AMBIENTES_DE_MENTIRA
