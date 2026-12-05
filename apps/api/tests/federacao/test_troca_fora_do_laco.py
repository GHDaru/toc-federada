"""T-49 (spec 013, D-30; condição S4 do `gate-plan-013`): a troca não bloqueia o laço de eventos.

Siglas: **HTTP** — *HyperText Transfer Protocol* · **RNF** — requisito não funcional.

O cliente `httpx` do adaptador de introspecção é síncrono, e as rotas são `async def`: chamado
direto, ele para o laço de eventos inteiro enquanto o hospedeiro não responde, e o serviço
deixa de atender **qualquer** pedido — inclusive o `/saude` da plataforma. O teste sobe um
servidor real (uvicorn numa thread: o cliente de teste do Starlette serializa os pedidos e
esconderia o bloqueio), deixa o duplo do hospedeiro dormir 1 s dentro da chamada síncrona e
mede um `GET /saude` concorrente: tem de voltar em menos de 200 ms. Os dois caminhos que
falam com a introspecção: a borda (`ghda_`) e o embarque (`ghdg_`).
"""
from __future__ import annotations

import socket
import threading
import time

import httpx
import pytest
import uvicorn

from toc_api.http.app import criar_app

from .hospedeiro_duplo import DuploDoHospedeiro, credencial_de_acao, grant_ativo

DEMORA_DO_HOSPEDEIRO_S = 1.0
LIMITE_DO_SAUDE_S = 0.2


def _porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture()
def servidor():
    app = criar_app({"TOC_AMBIENTE": "producao"})
    duplo = DuploDoHospedeiro(demora_s=DEMORA_DO_HOSPEDEIRO_S)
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
        yield f"http://127.0.0.1:{porta}", duplo
    finally:
        servidor.should_exit = True
        thread.join(timeout=5)


def _saude_durante(base: str, pedido_lento) -> float:
    # O cliente nasce ANTES e aquece com um pedido: a primeira construção de um cliente
    # `httpx` no Windows custa centenas de milissegundos (contexto TLS), e esse custo é do
    # teste, não do servidor — medido: 817 ms no primeiro `/saude`, 43 ms nos seguintes.
    cliente = httpx.Client(timeout=5)
    assert cliente.get(f"{base}/saude").status_code == 200
    lento = threading.Thread(target=pedido_lento, daemon=True)
    lento.start()
    time.sleep(0.3)  # o pedido lento já está dentro da troca, dormindo no duplo
    inicio = time.monotonic()
    resposta = cliente.get(f"{base}/saude")
    medido = time.monotonic() - inicio
    lento.join(timeout=5)
    assert resposta.status_code == 200
    return medido


def test_troca_fora_do_laco_de_eventos_na_borda(servidor) -> None:
    base, duplo = servidor
    duplo.responder("ghda_lenta", credencial_de_acao("toc.listar_projetos"))
    respostas: list[int] = []

    def borda() -> None:
        respostas.append(
            httpx.post(
                f"{base}/aph/actions/toc.listar_projetos",
                json={"params": {}},
                headers={"Authorization": "Bearer ghda_lenta"},
                timeout=5,
            ).status_code
        )

    medido = _saude_durante(base, borda)

    print(f"  /saude durante a troca da borda: {medido * 1000:.0f} ms (limite {LIMITE_DO_SAUDE_S * 1000:.0f} ms)")
    assert respostas == [200]
    assert medido < LIMITE_DO_SAUDE_S


def test_troca_fora_do_laco_de_eventos_no_embarque(servidor) -> None:
    base, duplo = servidor
    duplo.responder("ghdg_lento", grant_ativo())
    respostas: list[int] = []

    def embarque() -> None:
        respostas.append(
            httpx.post(f"{base}/toc/embarque", json={"token": "ghdg_lento"}, timeout=5).status_code
        )

    medido = _saude_durante(base, embarque)

    print(f"  /saude durante a introspecção do embarque: {medido * 1000:.0f} ms (limite {LIMITE_DO_SAUDE_S * 1000:.0f} ms)")
    assert respostas == [201]
    assert medido < LIMITE_DO_SAUDE_S
