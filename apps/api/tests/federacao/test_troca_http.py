"""T-12 (spec 013, D-07; contrato da troca §1 e §3): o adaptador da troca da credencial de ação.

Siglas: **HTTP** — *HyperText Transfer Protocol* · **JSON** — *JavaScript Object Notation*.

Transporte `httpx` falso (`MockTransport`), sem rede: a troca manda `Authorization: Bearer
<credencial da app>` e `{"token": …}` no corpo, com o tempo-limite **passado na chamada**
(1,5 s por padrão, não os 5 s da troca do grant); 401 → `CredencialRecusada` sem retry;
5xx, rede, tempo esgotado, 4xx fora do contrato e corpo que não é objeto →
`FundacaoIndisponivel`; a resposta ativa passa pelas conferências da T-11.
Usuário e inquilino fictícios (ADR 0006).
"""
from __future__ import annotations

import json

import httpx
import pytest

from toc_api.dominio.federacao.principal import IntrospeccaoInvalida
from toc_api.infra.configuracao import Configuracao, ConfiguracaoInvalida
from toc_api.infra.federacao.introspeccao import (
    CredencialRecusada,
    FundacaoIndisponivel,
    IntrospeccaoHttp,
)

URL = "https://hospedeiro.exemplo.invalid/auth/introspect"
CREDENCIAL_DA_APP = "ghd_credencial_ficticia_da_aplicacao"
TOKEN = "ghda_token_ficticio_de_acao"
ACAO = "toc.suggest_assumptions"
ATIVA = {
    "active": True,
    "user": {"id": "u-horizonte-01"},
    "tenant_id": "instituicao-horizonte",
    "capabilities": ["toc:read"],
    "app_id": "toc",
    "action_id": ACAO,
}


def _adaptador(responder) -> tuple[IntrospeccaoHttp, list[httpx.Request]]:
    pedidos: list[httpx.Request] = []

    def transporte(pedido: httpx.Request) -> httpx.Response:
        pedidos.append(pedido)
        return responder(pedido)

    cliente = httpx.Client(transport=httpx.MockTransport(transporte))
    return IntrospeccaoHttp(url=URL, credencial=CREDENCIAL_DA_APP, cliente=cliente), pedidos


def _trocar(adaptador: IntrospeccaoHttp, tempo_limite: float = 1.5):
    return adaptador.trocar_credencial_de_acao(TOKEN, action_id=ACAO, app_id="toc", tempo_limite=tempo_limite)


def test_troca_manda_a_credencial_da_app_no_cabecalho_e_o_token_no_corpo() -> None:
    adaptador, pedidos = _adaptador(lambda p: httpx.Response(200, json=ATIVA))

    principal = _trocar(adaptador)

    (pedido,) = pedidos
    assert pedido.method == "POST" and str(pedido.url) == URL
    assert pedido.headers["Authorization"] == f"Bearer {CREDENCIAL_DA_APP}"
    assert json.loads(pedido.content) == {"token": TOKEN}
    assert principal.usuario_id == "u-horizonte-01"


def test_troca_usa_o_tempo_limite_passado_na_chamada() -> None:
    adaptador, pedidos = _adaptador(lambda p: httpx.Response(200, json=ATIVA))

    _trocar(adaptador, tempo_limite=1.5)
    _trocar(adaptador, tempo_limite=0.7)

    assert [p.extensions["timeout"]["read"] for p in pedidos] == [1.5, 0.7]


def test_troca_401_e_credencial_recusada_sem_retry() -> None:
    adaptador, pedidos = _adaptador(lambda p: httpx.Response(401, json={"error": "x"}))

    with pytest.raises(CredencialRecusada):
        _trocar(adaptador)

    assert len(pedidos) == 1


@pytest.mark.parametrize(
    "responder",
    [
        lambda p: httpx.Response(503, json={}),
        lambda p: httpx.Response(500, text="erro"),
        lambda p: httpx.Response(403, json={"active": False}),
        lambda p: httpx.Response(302, headers={"Location": "https://outro.invalid"}),
        lambda p: httpx.Response(200, json=["não", "é", "objeto"]),
        lambda p: httpx.Response(200, text="<html>"),
    ],
    ids=["503", "500", "403-fora-do-contrato", "302-sem-seguir", "lista", "nao-json"],
)
def test_troca_fora_do_contrato_e_fundacao_indisponivel(responder) -> None:
    adaptador, pedidos = _adaptador(responder)

    with pytest.raises(FundacaoIndisponivel):
        _trocar(adaptador)

    assert len(pedidos) == 1


@pytest.mark.parametrize(
    "erro", [httpx.ConnectError("recusada"), httpx.ReadTimeout("tempo")], ids=["rede", "tempo-esgotado"]
)
def test_troca_rede_e_tempo_esgotado_sao_fundacao_indisponivel(erro) -> None:
    def explode(pedido):
        raise erro

    adaptador, _ = _adaptador(explode)

    with pytest.raises(FundacaoIndisponivel) as capturado:
        _trocar(adaptador)

    assert TOKEN not in str(capturado.value)


def test_troca_ativa_passa_pelas_conferencias_da_t11() -> None:
    adaptador, _ = _adaptador(lambda p: httpx.Response(200, json={**ATIVA, "role": "admin"}))

    with pytest.raises(IntrospeccaoInvalida) as erro:
        _trocar(adaptador)

    assert erro.value.codigo == "TROCA_COM_ROLE"


# -- a configuração do tempo-limite (`data-model.md` §1.6) -----------------------------


def test_troca_tempo_limite_configurado_tem_padrao_de_1_5_e_recusa_fora_da_faixa() -> None:
    assert Configuracao.do_ambiente({}).tempo_limite_da_troca_s == 1.5
    assert Configuracao.do_ambiente({"TOC_TROCA_TEMPO_LIMITE_S": "0.7"}).tempo_limite_da_troca_s == 0.7
    for invalido in ("0", "-1", "2.5", "abc"):
        with pytest.raises(ConfiguracaoInvalida):
            Configuracao.do_ambiente({"TOC_TROCA_TEMPO_LIMITE_S": invalido})
