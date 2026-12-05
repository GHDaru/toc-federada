"""Varredura das rotas registradas numa aplicação FastAPI — apoio dos testes do ciclo 013.

Siglas, uma vez: **HTTP** — *HyperText Transfer Protocol* · **APH** — Aplicação ↔ Harness.

Por que existe: na versão instalada do FastAPI, `app.routes` não achata os roteadores
incluídos; cada `include_router` vira um nó `_IncludedRouter` com o roteador original
dentro, e uma leitura rasa de `app.routes` devolveria só `/saude` e as rotas de
documentação — um verde sobre nada (regra R2). Os testes deste ciclo precisam da lista
inteira, **com o endpoint** (para saber de que módulo cada rota é), e não só do que o
OpenAPI publica. Por isso a descida recursiva mora num lugar só.
"""
from __future__ import annotations

from typing import Any, Callable, Iterator

from fastapi.routing import APIRoute

#: Métodos que o framework acrescenta sozinho e que não são rota declarada.
METODOS_IMPLICITOS = frozenset({"HEAD", "OPTIONS"})


def rotas_registradas(rotas: Any, prefixo: str = "") -> Iterator[tuple[str, str, Callable]]:
    """`(MÉTODO, caminho, endpoint)` de cada rota declarada, descendo nos roteadores incluídos."""
    for rota in rotas:
        if isinstance(rota, APIRoute):
            # `path_format` e não `path`: um conversor de caminho (`{projeto_id:uuid}`) é
            # detalhe do roteamento, e o caminho que o cliente vê — e o OpenAPI publica — é
            # o sem conversor.
            for metodo in sorted(rota.methods - METODOS_IMPLICITOS):
                yield metodo, prefixo + rota.path_format, rota.endpoint
        elif hasattr(rota, "original_router"):
            yield from rotas_registradas(
                rota.original_router.routes, prefixo + rota.include_context.prefix
            )


def rotas_da_aplicacao(app) -> list[tuple[str, str, Callable]]:
    return sorted(rotas_registradas(app.routes), key=lambda r: (r[1], r[0]))
