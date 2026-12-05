"""T-51 (spec 013, D-08, condição A5 do `gate-plan-013`): o `_autorizar` distingue.

Siglas: **APH** — Aplicação ↔ Harness · **ADR** — Architecture Decision Record.

Ação que existe no catálogo recebido, sem a capability do principal, levanta
`AcaoNaoPermitida`; ação ausente do catálogo levanta `AcaoDesconhecida` — e **não** a filha.
A filha é subclasse da mãe: todo caminho que só conhece `AcaoDesconhecida` continua
respondendo 404, e só a borda da credencial de ação (T-15) traduz a filha em 403 (ADR 0019).
"""
from __future__ import annotations

import pytest

from toc_api.dominio.federacao.catalogo import AcaoDesconhecida, AcaoNaoPermitida
from toc_api.dominio.federacao.principal import principal_de_introspeccao
from toc_api.dominio.federacao.proposta import Origem

from .fakes import RESPOSTA_ATIVA
from .test_casos_de_uso_da_federacao import UUID_SINTETICO, _montar

SO_LEITURA = principal_de_introspeccao({**RESPOSTA_ATIVA, "capabilities": ["toc:read"]})


def test_autorizar_distingue_a_filha_e_subclasse_da_mae() -> None:
    assert issubclass(AcaoNaoPermitida, AcaoDesconhecida)


def test_autorizar_distingue_acao_existente_sem_capability_e_nao_permitida() -> None:
    m = _montar()

    with pytest.raises(AcaoNaoPermitida) as erro:
        m["propor"].rodar(
            principal=SO_LEITURA,
            action_id="toc.excluir_nos",
            args={"projeto_id": UUID_SINTETICO, "no_ids": ["n1"]},
            origem=Origem.IA,
        )

    # quem só conhece a mãe continua pegando (os caminhos de 404 não mudam)
    assert isinstance(erro.value, AcaoDesconhecida)
    assert m["tracos"].desfechos == ["denied"]
    assert m["executor"].executados == []


def test_autorizar_distingue_acao_ausente_do_catalogo_e_desconhecida_e_nao_a_filha() -> None:
    m = _montar()

    with pytest.raises(AcaoDesconhecida) as erro:
        m["propor"].rodar(
            principal=SO_LEITURA, action_id="toc.apagar_tudo", args={}, origem=Origem.IA
        )

    assert not isinstance(erro.value, AcaoNaoPermitida)
