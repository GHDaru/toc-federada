"""O adaptador em memória da porta `EstimadorDeLatencia` (spec 013, RF-56; plano D-10).

Siglas, uma vez: **p95** — percentil 95 da duração medida.

Este arquivo nasce na T-10 com a **forma** da porta, para que ela entre numa tarefa só,
antes das fatias que a usam. O comportamento — janela das últimas 100 execuções por ação,
p95 inicial configurável enquanto houver menos de 20 amostras — é da T-19, que começa pelo
teste que o mede. Até lá, chamar falha alto: nenhum caminho do serviço o compõe.
"""
from __future__ import annotations


class EstimadorDeLatenciaEmMemoria:
    """Implementa `EstimadorDeLatencia` (forma só; comportamento na T-19)."""

    def registrar(self, action_id: str, segundos: float) -> None:
        raise NotImplementedError("EstimadorDeLatenciaEmMemoria.registrar entra na T-19 do ciclo 013")

    def p95(self, action_id: str) -> float:
        raise NotImplementedError("EstimadorDeLatenciaEmMemoria.p95 entra na T-19 do ciclo 013")
