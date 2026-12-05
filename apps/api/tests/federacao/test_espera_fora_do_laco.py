"""Cauda do 013 (TAIL:review, BAIXA): a espera da repetição não congela o laço de eventos.

Siglas: **HTTP** — *HyperText Transfer Protocol* · **APH** — Aplicação ↔ Harness.

`ProporAcao.rodar` é síncrono, e a repetição que acha a primeira execução ainda em
`executing` espera por ela com `time.sleep` até o prazo da borda. Chamado direto dentro do
`async def` de `/aph/actions/{action_id}`, esse sono para o laço de eventos inteiro — o
`/saude` da plataforma inclusive — por até o prazo inteiro (4 s no padrão). O teste planta,
no repositório, a primeira execução presa em `executing` (mesma pessoa, mesma ação, mesmos
parâmetros, decidida pelo hospedeiro: a repetição legítima), dispara a segunda pela borda
`ghda_` e mede um `GET /saude` concorrente: tem de voltar em menos de 200 ms. Mesmo padrão
de `test_troca_fora_do_laco.py` (servidor real; o cliente de teste serializaria os pedidos).
"""
from __future__ import annotations

import threading
import time
from datetime import timedelta
from uuid import uuid4

import httpx
import pytest
import uvicorn

from toc_api.dominio.federacao.decisao import (
    ConfirmacaoDoHospedeiro,
    DecisaoHumana,
    chave_de_repeticao,
)
from toc_api.dominio.federacao.proposta import Origem, PropostaDeAcao
from toc_api.http.app import criar_app

from .hospedeiro_duplo import INQUILINO, USUARIO, DuploDoHospedeiro, credencial_de_acao
from .test_troca_fora_do_laco import LIMITE_DO_SAUDE_S, _porta_livre, _saude_durante

ACAO = "toc.suggest_assumptions"
PRAZO_S = 1.5


@pytest.fixture()
def servidor():
    app = criar_app({"TOC_AMBIENTE": "producao", "TOC_BORDA_PRAZO_S": str(PRAZO_S)})
    duplo = DuploDoHospedeiro()
    duplo.instalar(app)
    porta = _porta_livre()
    servidor = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=porta, log_level="warning", lifespan="off")
    )
    thread = threading.Thread(target=servidor.run, daemon=True)
    thread.start()
    limite = time.monotonic() + 10
    while not servidor.started:
        assert time.monotonic() < limite, "o servidor não subiu"
        time.sleep(0.01)
    try:
        yield app, f"http://127.0.0.1:{porta}", duplo
    finally:
        servidor.should_exit = True
        thread.join(timeout=5)


def _plantar_primeira_em_execucao(app, params: dict) -> None:
    composicao = app.state.composicao
    agora = composicao.relogio.agora()
    proposta = PropostaDeAcao.nova(
        proposal_id=str(uuid4()),
        action_id=ACAO,
        args=dict(params),
        risk="confirm",
        alvos=(),
        origem=Origem.IA,
        criada_em=agora,
        ttl=timedelta(minutes=10),
    )
    proposta.apresentar(em=agora)
    proposta.confirmar(
        em=agora,
        decisao=DecisaoHumana.do_hospedeiro(
            ConfirmacaoDoHospedeiro(decisor_id=USUARIO, inquilino_id=INQUILINO, action_id=ACAO)
        ),
        idempotency_key=chave_de_repeticao(
            inquilino_id=INQUILINO,
            usuario_id=USUARIO,
            action_id=ACAO,
            args=params,
            instante=agora,
            janela=timedelta(seconds=60),
        ),
    )
    proposta.transicionar("executar", em=agora)
    composicao.federacao.propostas.salvar(INQUILINO, USUARIO, proposta)


def test_espera_da_repeticao_fora_do_laco_de_eventos(servidor) -> None:
    app, base, duplo = servidor
    params = {"projeto_id": str(uuid4()), "aresta": "A_B", "texto": "Premissa sintética"}
    _plantar_primeira_em_execucao(app, params)
    duplo.responder("ghda_repetida", credencial_de_acao(ACAO))
    respostas: list[httpx.Response] = []

    def repeticao() -> None:
        respostas.append(
            httpx.post(
                f"{base}/aph/actions/{ACAO}",
                json={"params": params},
                headers={"Authorization": "Bearer ghda_repetida"},
                timeout=10,
            )
        )

    medido = _saude_durante(base, repeticao)

    print(
        f"  /saude durante a espera da repetição: {medido * 1000:.0f} ms "
        f"(limite {LIMITE_DO_SAUDE_S * 1000:.0f} ms); borda: {respostas[0].status_code}"
    )
    # A primeira nunca termina: a repetição desiste no prazo, sem executar.
    assert respostas[0].status_code == 503, respostas[0].text
    assert medido < LIMITE_DO_SAUDE_S
