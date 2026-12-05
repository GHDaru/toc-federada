"""As rotas dos módulos excluídos não existem em produção (spec 013, RF-63, RF-64, RF-66, RF-74).

Siglas, uma vez: **ADR** — Architecture Decision Record (Registro de Decisão Arquitetural) ·
**HTTP** — *HyperText Transfer Protocol* · **ARA** — Árvore da Realidade Atual · **S&T** —
Estratégia e Táticas · **D-16/D-17** — decisões do plano 013.

A superfície restrita (ADR 0022) **não monta** os roteadores dos módulos excluídos — não os
filtra por middleware, não os esconde do manifesto: eles não existem no processo. O teste
toma da aplicação completa (`TOC_AMBIENTE=teste`) tudo o que a restrita
(`TOC_AMBIENTE=producao`) não tem e chama cada rota com um portador **válido**: a resposta
tem de ser 404, ou 405 quando o caminho é compartilhado com uma leitura que ficou (CT-9 do
plano), e nenhum caso de uso pode ter rodado. Um portador válido é o que torna o teste
honesto: com o provedor que nega tudo, um 401 esconderia uma rota aberta.

Personas fictícias (ADR 0006).
"""
from __future__ import annotations

import dataclasses
import re
import uuid

import pytest
from fastapi.testclient import TestClient

from toc_api.aplicacao.governanca import Executor
from toc_api.dominio.federacao.superficie import MODULOS, SUPERFICIE_COMPLETA, SUPERFICIE_RESTRITA
from toc_api.http import app as modulo_app
from toc_api.http.app import criar_app
from toc_api.infra.identidade.falso import PERSONA_DE_DESENVOLVIMENTO, ProvedorDeIdentidadeFalso

from .rotas import rotas_da_aplicacao, rotas_registradas

TOKEN, PERSONA = PERSONA_DE_DESENVOLVIMENTO


def _restrita_com_portador_valido():
    """A aplicação de produção, com o duplo de identidade no lugar do que nega tudo."""
    app = criar_app({"TOC_AMBIENTE": "producao"})
    composicao = app.state.composicao
    app.state.composicao = dataclasses.replace(
        composicao, identidade=ProvedorDeIdentidadeFalso({TOKEN: PERSONA})
    )
    return app


def _chaves(app) -> set[tuple[str, str]]:
    return {(metodo, caminho) for metodo, caminho, _ in rotas_da_aplicacao(app)}


@pytest.fixture()
def casos_de_uso_invocados(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Conta toda chamada ao executor de casos de uso — o único caminho de uma rota de produto."""
    chamados: list[str] = []
    original = Executor.rodar

    def contando(self, caso, *args, **kwargs):
        chamados.append(getattr(caso, "__name__", str(caso)))
        return original(self, caso, *args, **kwargs)

    monkeypatch.setattr(Executor, "rodar", contando)
    return chamados


def _url(caminho: str) -> str:
    return re.sub(r"\{[^}]+\}", str(uuid.uuid4()), caminho)


def test_rotas_excluidas_respondem_404_ou_405_sem_caso_de_uso(capsys, casos_de_uso_invocados) -> None:
    completa = criar_app({"TOC_AMBIENTE": "teste"})
    restrita = _restrita_com_portador_valido()
    excluidas = sorted(_chaves(completa) - _chaves(restrita))
    cliente = TestClient(restrita, raise_server_exceptions=False)
    cliente.headers["Authorization"] = f"Bearer {TOKEN}"
    # O portador é válido de fato: uma leitura montada responde com ele.
    assert cliente.get("/toc/projetos").status_code == 200
    casos_de_uso_invocados.clear()

    contagem = {404: 0, 405: 0}
    fora: list[tuple[str, str, int]] = []
    for metodo, caminho in excluidas:
        status = cliente.request(metodo, _url(caminho), json={}).status_code
        if status in contagem:
            contagem[status] += 1
        else:
            fora.append((metodo, caminho, status))

    with capsys.disabled():
        print(
            f"\n  rotas excluídas conferidas: {len(excluidas)} · 404: {contagem[404]} · "
            f"405: {contagem[405]} · casos de uso invocados: {len(casos_de_uso_invocados)}"
        )
    assert len(excluidas) >= 50, "a restrita não excluiu quase nada — o recorte não aconteceu"
    assert fora == [], f"rota excluída respondendo fora de 404/405: {fora}"
    assert casos_de_uso_invocados == []


@pytest.mark.parametrize(
    ("metodo", "caminho", "esperado"),
    [
        ("POST", "/toc/nc/derivacoes", 404),
        # RF-74: a única entrada da importação da S&T é a portabilidade do 011.
        ("POST", "/toc/portabilidade/importacoes", 404),
        ("GET", "/toc/ara/projetos/{projeto_id}", 404),
        ("POST", "/toc/projetos", 405),
        ("GET", "/toc/projetos/lixeira", 404),
    ],
)
def test_rotas_excluidas_casos_nomeados(metodo, caminho, esperado, casos_de_uso_invocados) -> None:
    cliente = TestClient(_restrita_com_portador_valido(), raise_server_exceptions=False)
    cliente.headers["Authorization"] = f"Bearer {TOKEN}"

    resposta = cliente.request(metodo, _url(caminho), json={})

    assert resposta.status_code == esperado, resposta.text
    assert casos_de_uso_invocados == []


def test_rotas_excluidas_as_leituras_do_subconjunto_continuam_na_restrita() -> None:
    restrita = _chaves(_restrita_com_portador_valido())

    for rota in [
        ("GET", "/saude"),
        ("GET", "/toc/projetos"),
        ("GET", "/toc/projetos/{projeto_id}"),
        ("GET", "/toc/nc/projetos/{projeto_id}"),
        ("POST", "/toc/embarque"),
        ("GET", "/aph/catalog"),
        ("POST", "/aph/actions/{action_id}"),
        ("POST", "/toc/propostas"),
    ]:
        assert rota in restrita, rota
    assert any(caminho.startswith("/toc/snt/") for _, caminho in restrita)


def test_rotas_excluidas_toda_rota_da_completa_pertence_a_exatamente_um_modulo(capsys) -> None:
    """Invariante (c) do ADR 0022: rota sem módulo derruba o teste, não o arranque."""
    completa = criar_app({"TOC_AMBIENTE": "teste"})
    composicao = completa.state.composicao
    tabela = modulo_app.ROTEADORES_POR_MODULO
    assert {nome for nome, _ in tabela} == {m.nome for m in MODULOS}

    dono: dict[tuple[str, str], list[str]] = {}
    for nome, fabricas in tabela:
        for fabrica in fabricas:
            for metodo, caminho, _ in rotas_registradas(fabrica(composicao).routes):
                dono.setdefault((metodo, caminho), []).append(nome)

    da_completa = {
        (metodo, caminho)
        for metodo, caminho, _ in rotas_da_aplicacao(completa)
        if not caminho.startswith(("/docs", "/redoc", "/openapi.json"))
    }
    sem_modulo = sorted(da_completa - set(dono))
    em_varios = sorted(f"{m} {c} ({', '.join(ns)})" for (m, c), ns in dono.items() if len(ns) > 1)
    with capsys.disabled():
        print(
            f"\n  rotas da completa: {len(da_completa)} · com módulo: {len(set(dono) & da_completa)}"
            f" · sem módulo: {len(sem_modulo)} · em mais de um: {len(em_varios)}"
        )
    assert sem_modulo == [], f"rota sem módulo: {sem_modulo}"
    assert em_varios == [], f"rota em mais de um módulo: {em_varios}"
    assert set(dono) == da_completa


def test_rotas_excluidas_a_composicao_guarda_a_superficie_escolhida() -> None:
    assert criar_app({"TOC_AMBIENTE": "teste"}).state.composicao.superficie is SUPERFICIE_COMPLETA
    assert criar_app({"TOC_AMBIENTE": "producao"}).state.composicao.superficie is SUPERFICIE_RESTRITA
    assert criar_app({}).state.composicao.superficie is SUPERFICIE_RESTRITA


ADMISSAO_FICTICIA = {
    "HOST_ORIGIN": "https://plataforma.exemplo",
    "HOST_BASE_URL": "https://api.plataforma.exemplo",
    "APP_ID": "toc",
    "EMBED_URL": "https://toc-federada.exemplo/embarcado?embarcado=1",
    "TOC_APP_CREDENTIAL": "ghd_credencial_sintetica",
    "DATABASE_URL": "postgresql+psycopg://toc@banco.exemplo/toc_federada",
}


def test_fabrica_de_producao_monta_superficie_restrita(monkeypatch: pytest.MonkeyPatch) -> None:
    """O acoplamento escrito, não implícito (ADR 0022, decisão 3): a fábrica monta a restrita."""
    from toc_api.http.arranque import aplicacao

    for variavel in ("TOC_IDENTIDADES_FALSAS",):
        monkeypatch.delenv(variavel, raising=False)
    for variavel, valor in {**ADMISSAO_FICTICIA, "TOC_AMBIENTE": "producao"}.items():
        monkeypatch.setenv(variavel, valor)

    app = aplicacao()

    assert app.state.composicao.superficie is SUPERFICIE_RESTRITA
    assert _chaves(app) == _chaves(criar_app({"TOC_AMBIENTE": "producao"}))
    assert ("POST", "/toc/nc/derivacoes") not in _chaves(app)
