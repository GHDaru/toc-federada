"""O arranque do serviço — onde a admissão do §B.4 recusa subir, e o processo morre.

Siglas, uma vez: **APH** — Aplicação ↔ Harness · **HTTP** — *HyperText Transfer Protocol*.

A cláusula §B.4.1 do Anexo B é literal: *"a aplicação DEVE recusar-se a subir quando faltar
parâmetro obrigatório, com erro categorizado que diga qual faltou. Subir pela metade,
funcionar até alguém clicar, ou perguntar ao usuário o que o operador deveria ter
configurado são não-conformidades."*

Isso é comportamento de **processo**, não de objeto: por isso mora aqui, e não em
`criar_app`. Quem sobe o serviço em produção usa este módulo:

    uvicorn --factory toc_api.http.arranque:aplicacao

e, faltando qualquer parâmetro, o processo termina com código diferente de zero, com o
código de recusa na **última linha** do log — e sem abrir porta nenhuma (RF-04).

`criar_app` continua funcionando sem admissão, e a assimetria é declarada: é o modo de
desenvolvimento, que não tem introspecção, logo não tem identidade da fundação, logo tem
catálogo composto vazio. Fail-closed, não permissivo.
"""
from __future__ import annotations

import json
import os
import sys
from typing import Mapping, TextIO

from ..dominio.federacao.admissao import OBRIGATORIOS, AdmissaoRecusada, exigir_admissao
from ..dominio.federacao.superficie import SUPERFICIE_COMPLETA
from ..infra.identidade.falso import ProvedorDeIdentidadeFalso
from .app import criar_app

CODIGO_DE_SAIDA_DA_RECUSA = 78  # EX_CONFIG do sysexits.h: erro de configuração

#: A fábrica de produção montou o provedor falso de identidade (RF-08 da spec 013).
ARRANQUE_IDENTIDADE_FALSA = "ARRANQUE_IDENTIDADE_FALSA"
#: A fábrica de produção montou a superfície completa (D-27; condição S1 do gate-plan-013).
ARRANQUE_SUPERFICIE_COMPLETA = "ARRANQUE_SUPERFICIE_COMPLETA"


def _recusar(saida: TextIO, codigo: str, **contexto: str) -> None:
    """Uma linha JSON com o código e o processo termina com 78, antes de abrir porta."""
    saida.write(
        json.dumps(
            {"nivel": "critical", "evento": "arranque_recusado", "codigo": codigo, **contexto},
            ensure_ascii=False,
        )
        + "\n"
    )
    saida.flush()
    raise SystemExit(CODIGO_DE_SAIDA_DA_RECUSA)


def verificar_admissao(ambiente: Mapping[str, str], saida: TextIO) -> None:
    """Confere os parâmetros e **encerra o processo** quando falta algum.

    O log é estruturado (uma linha JSON) porque falha de admissão é o primeiro evento que
    alguém procura num agregador — e uma frase em prosa não se filtra por código.
    """
    try:
        admissao = exigir_admissao(ambiente)
    except AdmissaoRecusada as recusa:
        saida.write(
            json.dumps(
                {
                    "nivel": "critical",
                    "evento": "admissao_recusada",
                    "codigo": recusa.codigo,
                    "parametro": recusa.parametro,
                    "detalhe": recusa.detalhe,
                    "referencia": "Anexo B §B.4.1 · specs/003-esqueleto-federado/contracts/parametros-de-admissao.md",
                    "obrigatorios": [p.variavel for p in OBRIGATORIOS],
                },
                ensure_ascii=False,
            )
            + "\n"
        )
        saida.flush()
        raise SystemExit(CODIGO_DE_SAIDA_DA_RECUSA) from None
    saida.write(
        json.dumps(
            {
                "nivel": "info",
                "evento": "admissao_aceita",
                "app_id": admissao.app_id,
                "host_origin": admissao.host_origin,
                "embed_url": admissao.embed_url,
            },
            ensure_ascii=False,
        )
        + "\n"
    )
    saida.flush()


def recusar_identidade_falsa(composicao, saida: TextIO) -> None:
    """D-03 do plano 013: o provedor falso aceita o token público deste repositório.

    A conferência é pelo **tipo** montado, nunca pelo valor de `TOC_AMBIENTE`: o falso nasce
    por mais de um caminho (o desenvolvimento declarado, o registro `TOC_IDENTIDADES_FALSAS`
    em `teste`), e uma lista de valores proibidos esqueceria o caminho que ela não nomeia.
    """
    if isinstance(composicao.identidade, ProvedorDeIdentidadeFalso):
        _recusar(
            saida,
            ARRANQUE_IDENTIDADE_FALSA,
            identidade=type(composicao.identidade).__name__,
            detalhe="a fábrica de produção não sobe com o provedor falso de identidade",
            referencia="specs/013-embarque-no-ghdaru/spec.md RF-08 · ADR 0020 (6)",
        )


def recusar_superficie_completa(composicao, saida: TextIO) -> None:
    """D-27 do plano 013: produção nunca monta os módulos excluídos (ADR 0022, decisão 3).

    Vem **depois** da conferência de identidade, e fecha o caso que ela não vê: o provedor
    não é o falso (um registro `TOC_IDENTIDADES_FALSAS` ilegível monta o que nega tudo) e,
    mesmo assim, `TOC_AMBIENTE` vale `desenvolvimento` ou `teste` — e a superfície montada
    é a completa. Qualquer que seja o provedor, a fábrica de produção não sobe assim.
    """
    if composicao.superficie is SUPERFICIE_COMPLETA:
        _recusar(
            saida,
            ARRANQUE_SUPERFICIE_COMPLETA,
            superficie=composicao.superficie.nome,
            detalhe="a fábrica de produção não sobe com a superfície completa",
            referencia="ADR 0022 (3) · plano 013 D-27",
        )


def aplicacao():  # noqa: ANN201 - fábrica do uvicorn
    """A fábrica de produção: admite e confere a composição **antes** de existir servidor.

    A ordem das conferências é declarada e testada: admissão, depois identidade (o tipo
    montado), depois superfície.
    """
    verificar_admissao(os.environ, sys.stderr)
    app = criar_app()
    recusar_identidade_falsa(app.state.composicao, sys.stderr)
    recusar_superficie_completa(app.state.composicao, sys.stderr)
    return app


if __name__ == "__main__":  # pragma: no cover - exercitado por subprocesso no teste
    verificar_admissao(os.environ, sys.stderr)
    print(
        json.dumps({"nivel": "info", "evento": "admissao_verificada"}, ensure_ascii=False),
        file=sys.stderr,
    )
