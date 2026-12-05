"""Ambiente explícito: sem `TOC_AMBIENTE`, não existe provedor falso (spec 013, RF-07..RF-10).

Siglas, uma vez: **RF** — requisito funcional da spec 013 · **D-02/D-27** — decisões do plano
013 · **APH** — Aplicação ↔ Harness.

O defeito medido pela spec (frente 2): o padrão `"desenvolvimento"` morava em **dois**
lugares — no campo de `Configuracao` e na leitura do ambiente — e cada um, sozinho, montava o
provedor falso, que aceita o token público `tok-desenvolvimento-facilitadora`. Um serviço
publicado sem a variável abria a superfície inteira para quem lesse este repositório.
Os testes abaixo tratam as duas metades separadamente (sabotagem S-04, uma de cada vez).

A segunda metade da D-27: "exatamente `desenvolvimento` ou `teste`" é comparação **exata**,
sem normalizar caixa nem espaço. `Teste` e ` teste ` são erro de digitação, e erro de
digitação monta o provedor que nega tudo.

Personas fictícias (ADR 0006).
"""
from __future__ import annotations

import re
import uuid

import pytest
from fastapi.testclient import TestClient

from toc_api.dominio.federacao.ambiente import e_ambiente_de_mentira
from toc_api.http.app import criar_app
from toc_api.infra.configuracao import Configuracao
from toc_api.infra.identidade.falso import (
    TOKEN_DE_DESENVOLVIMENTO,
    ProvedorDeIdentidadeFalso,
    ProvedorQueNegaTudo,
    criar_provedor_de_identidade,
)

from .rotas import rotas_da_aplicacao

# -- RF-07: sem ambiente, sem falso, nas DUAS metades ----------------------------------


def test_ambiente_ausente_no_campo_nao_monta_o_falso() -> None:
    """`Configuracao()` sem argumentos — o padrão do campo (`configuracao.py:39`)."""
    config = Configuracao()

    assert config.ambiente is None
    assert not isinstance(criar_provedor_de_identidade(config), ProvedorDeIdentidadeFalso)


@pytest.mark.parametrize("bruto", [{}, {"TOC_AMBIENTE": ""}, {"TOC_AMBIENTE": "   "}])
def test_ambiente_ausente_na_leitura_nao_monta_o_falso(bruto: dict[str, str]) -> None:
    """`Configuracao.do_ambiente(...)` sem a variável, ou vazia — a leitura (`:58`)."""
    config = Configuracao.do_ambiente(bruto)

    assert config.ambiente is None
    provedor = criar_provedor_de_identidade(config)
    assert isinstance(provedor, ProvedorQueNegaTudo)
    assert provedor.identificar(TOKEN_DE_DESENVOLVIMENTO) is None


def test_ambiente_ausente_a_aplicacao_recusa_o_token_publico() -> None:
    """A mesma regra vista de fora: `criar_app({})` não aceita o token do repositório."""
    cliente = TestClient(criar_app({}))
    cliente.headers["Authorization"] = f"Bearer {TOKEN_DE_DESENVOLVIMENTO}"

    assert cliente.get("/aph/traco").status_code == 401
    assert cliente.get("/saude").json()["identidade"] == "ProvedorQueNegaTudo"


# -- D-27: comparação exata -------------------------------------------------------------


@pytest.mark.parametrize("valor", ["Teste", " teste ", "TESTE", "Desenvolvimento", "desenvolvimento "])
def test_ambiente_exato_valor_aproximado_monta_o_que_nega(valor: str) -> None:
    """`Teste` e ` teste ` montavam o falso pela normalização de `falso.py:127`."""
    pela_leitura = Configuracao.do_ambiente({"TOC_AMBIENTE": valor})
    direto = Configuracao(ambiente=valor)

    assert e_ambiente_de_mentira(valor) is False
    assert isinstance(criar_provedor_de_identidade(pela_leitura), ProvedorQueNegaTudo)
    assert isinstance(criar_provedor_de_identidade(direto), ProvedorQueNegaTudo)


@pytest.mark.parametrize("valor", ["desenvolvimento", "teste"])
def test_ambiente_exato_os_dois_valores_declarados_montam_o_falso(valor: str) -> None:
    """RF-10: quem desenvolve declara a variável, e o falso continua como hoje."""
    config = Configuracao.do_ambiente({"TOC_AMBIENTE": valor})

    assert e_ambiente_de_mentira(valor) is True
    assert isinstance(criar_provedor_de_identidade(config), ProvedorDeIdentidadeFalso)


@pytest.mark.parametrize("valor", [None, "", "producao", "desenvolvimentoo", "tes"])
def test_ambiente_exato_o_predicado_e_falso_para_o_resto(valor: str | None) -> None:
    assert e_ambiente_de_mentira(valor) is False


# -- RF-09: o token fixo dá 401 em toda rota autenticada ------------------------------

#: A única rota sob `/toc` ou `/aph` que não autentica por portador: o embarque recebe o
#: grant da fundação **no corpo** e o troca na introspecção (spec 003). O cabeçalho
#: `Authorization` não é lido ali, então ela não é "rota autenticada por token".
FORA_DO_PORTADOR = {("POST", "/toc/embarque")}


def test_token_fixo_em_producao_recebe_401_em_toda_rota_autenticada(capsys) -> None:
    app = criar_app({"TOC_AMBIENTE": "producao"})
    cliente = TestClient(app, raise_server_exceptions=False)
    cliente.headers["Authorization"] = f"Bearer {TOKEN_DE_DESENVOLVIMENTO}"

    conferidas, fora_do_401 = 0, []
    for metodo, caminho, _ in rotas_da_aplicacao(app):
        if not caminho.startswith(("/toc/", "/aph/")) or (metodo, caminho) in FORA_DO_PORTADOR:
            continue
        url = re.sub(r"\{[^}]+\}", str(uuid.uuid4()), caminho)
        resposta = cliente.request(metodo, url, json={})
        conferidas += 1
        if resposta.status_code != 401:
            fora_do_401.append((metodo, caminho, resposta.status_code))

    with capsys.disabled():
        print(f"\n  rotas autenticadas conferidas com o token fixo: {conferidas} · fora do 401: {len(fora_do_401)}")
    # Uma varredura que não viu rota nenhuma seria um verde sobre nada (regra R2).
    assert conferidas >= 20
    assert fora_do_401 == []
