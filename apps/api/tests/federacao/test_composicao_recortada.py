"""T-47 (spec 013, D-28; condições S2, A1 e A2 do `gate-plan-013`): a composição recortada.

Siglas: **APH** — Aplicação ↔ Harness · **ARA** — Árvore da Realidade Atual.

- `compor_federacao` exige o catálogo e o registro de telas, sem padrão (`TypeError` sem
  eles), e usa o **mesmo objeto** recebido no executor, em `ComporCatalogo`, em
  `ProporAcao` e em `DecidirProposta` (por `is`; sabotagem S-46).
- O registro de telas que sanitiza o snapshot é o recortado: na restrita, a tela `toc.ara`
  é desconhecida e cai na allowlist — o campo `nos_visiveis`, que o registro inteiro declara
  `ai_visible`, não chega ao contexto; na completa, chega (sabotagem S-47).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest
from fastapi.testclient import TestClient

from toc_api.dominio.federacao.superficie import (
    SUPERFICIE_RESTRITA,
    catalogo_da_superficie,
    registro_da_superficie,
)
from toc_api.http.app import criar_app
from toc_api.infra.federacao.composicao import compor_federacao
from toc_api.infra.persistencia.memoria import RepositorioDeProjetosEmMemoria
from toc_api.infra.relogio import RelogioDoSistema

from ..aplicacao.fakes import RastreadorFalso

SNAPSHOT_DA_ARA = {
    "screen": {"id": "toc.ara", "route": "/toc/ara", "title": "Árvore da Realidade Atual"},
    "fields": [{"name": "nos_visiveis", "type": "number", "value": 3}],
}


def _compor(**extra: Any):
    repositorio = RepositorioDeProjetosEmMemoria()
    return compor_federacao(
        rastreador=RastreadorFalso(),
        relogio=RelogioDoSistema(),
        projetos=repositorio,
        aras=repositorio,
        admissao=None,
        intervalo_do_turno=0.0,
        tempo_limite_da_troca=1.5,
        **extra,
    )


def test_composicao_usa_o_mesmo_catalogo_recortado() -> None:
    catalogo = catalogo_da_superficie(SUPERFICIE_RESTRITA)
    registro = registro_da_superficie(SUPERFICIE_RESTRITA)

    fed = _compor(catalogo=catalogo, registro_de_telas=registro)

    assert fed.catalogo is catalogo
    assert fed.compor_catalogo._catalogo is catalogo
    assert fed.propor_acao._catalogo is catalogo
    assert fed.decidir_proposta._catalogo is catalogo
    assert fed.propor_acao._executor._catalogo is catalogo
    assert fed.registro_de_telas is registro
    print(f"  catálogo da composição: {len(catalogo.acoes)} ações, o mesmo objeto nos cinco lugares")


@pytest.mark.parametrize("falta", ["catalogo", "registro_de_telas"])
def test_composicao_sem_o_recorte_nao_compoe(falta: str) -> None:
    recortes = {
        "catalogo": catalogo_da_superficie(SUPERFICIE_RESTRITA),
        "registro_de_telas": registro_da_superficie(SUPERFICIE_RESTRITA),
    }
    del recortes[falta]

    with pytest.raises(TypeError):
        _compor(**recortes)


@dataclass
class MotorEspiao:
    contextos: list[dict] = field(default_factory=list)

    def responder(self, *, texto, snapshot, principal):
        self.contextos.append(snapshot.como_dicionario() if snapshot is not None else {})
        yield ("done", {})


def _campos_que_chegam(ambiente: str) -> list[str]:
    app = criar_app({"TOC_AMBIENTE": ambiente, "TOC_INTERVALO_DO_TURNO_MS": "1"})
    espiao = MotorEspiao()
    app.state.composicao.federacao.motor = espiao
    cliente = TestClient(app)
    sessao = cliente.post("/aph/sessions").json()["session_id"]

    with cliente.stream(
        "POST", f"/aph/sessions/{sessao}/messages", json={"text": "olá", "snapshot": SNAPSHOT_DA_ARA}
    ) as resposta:
        assert resposta.status_code == 200
        "".join(resposta.iter_text())
    (contexto,) = espiao.contextos
    return [c["name"] for c in contexto.get("fields", [])]


def test_snapshot_de_tela_excluida_sanitizado() -> None:
    na_restrita = _campos_que_chegam("producao")
    na_completa = _campos_que_chegam("teste")
    print(f"  campos da toc.ara no contexto · restrita: {na_restrita} · completa: {na_completa}")

    assert na_restrita == []
    assert na_completa == ["nos_visiveis"]
