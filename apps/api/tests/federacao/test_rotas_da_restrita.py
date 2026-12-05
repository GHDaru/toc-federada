"""A lista de referência das rotas da superfície restrita (condição A4 do gate-plan-013; D-31).

Siglas, uma vez: **ADR** — Architecture Decision Record · **HTTP** — *HyperText Transfer
Protocol* · **APH** — Aplicação ↔ Harness.

O teste das rotas excluídas prova que o que saiu não responde; este prova o outro lado: o
que **ficou** é exatamente o que foi revisto. Uma rota nova dentro de um módulo embarcado
(`apps/api/src/toc_api/http/aph.py`, por exemplo) entra em produção sem passar pela tabela
de módulos — e só aparece no diff se houver um arquivo versionado para mudar junto. É este:
`rotas_da_superficie_restrita.txt`, uma linha `MÉTODO caminho` por rota, ordenada, gerada uma
vez pela varredura e revisada linha a linha contra a tabela de módulos do ADR 0022.

Entram também as rotas de documentação do framework (`/docs`, `/openapi.json`, `/redoc`):
elas são servidas em produção como qualquer outra, e a lista não pode fingir que não.
"""
from __future__ import annotations

from pathlib import Path

from fastapi.routing import APIRoute
from starlette.routing import Route

from toc_api.http.app import criar_app

from .rotas import METODOS_IMPLICITOS, rotas_registradas

REFERENCIA = Path(__file__).with_name("rotas_da_superficie_restrita.txt")


def linhas_da_aplicacao(app) -> list[str]:
    linhas = {f"{metodo} {caminho}" for metodo, caminho, _ in rotas_registradas(app.routes)}
    for rota in app.routes:
        if isinstance(rota, Route) and not isinstance(rota, APIRoute):
            for metodo in sorted((rota.methods or set()) - METODOS_IMPLICITOS):
                linhas.add(f"{metodo} {rota.path}")
    return sorted(linhas, key=lambda linha: (linha.split(" ", 1)[1], linha.split(" ", 1)[0]))


def test_rotas_da_restrita_iguais_a_referencia(capsys) -> None:
    atuais = linhas_da_aplicacao(criar_app({"TOC_AMBIENTE": "producao"}))
    assert REFERENCIA.is_file(), (
        f"lista de referência ausente: {REFERENCIA.name} — gere com a varredura, revise contra "
        f"a tabela de módulos do ADR 0022 e versione ({len(atuais)} rotas na restrita hoje)"
    )
    referencia = [l for l in REFERENCIA.read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]

    a_mais = sorted(set(atuais) - set(referencia))
    a_menos = sorted(set(referencia) - set(atuais))
    with capsys.disabled():
        print(f"\n  rotas da restrita: {len(atuais)} · na referência: {len(referencia)} · a mais: {a_mais} · a menos: {a_menos}")
    assert a_mais == [], f"rota na restrita que a referência não tem: {a_mais}"
    assert a_menos == [], f"rota da referência que a restrita não tem: {a_menos}"
    assert referencia == sorted(referencia, key=lambda l: (l.split(" ", 1)[1], l.split(" ", 1)[0])), (
        "a referência tem de estar ordenada por caminho e método"
    )
