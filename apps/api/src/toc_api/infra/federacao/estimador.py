"""O adaptador em memória da porta `EstimadorDeLatencia` (spec 013, RF-56; plano D-10).

Siglas, uma vez: **p95** — percentil 95 da duração medida.

Janela das últimas 100 execuções **por ação**; com menos de 20 amostras, vale o p95 inicial
configurável (`TOC_BORDA_P95_INICIAL_S`, padrão 1,0 s). Em memória de propósito: o p95 é do
processo que executa, há uma réplica só (ADR 0020), e o reinício volta ao valor inicial —
risco G-7, declarado no plano.

O percentil é o de posto mais próximo (*nearest-rank*): o menor valor tal que ao menos 95%
das amostras são menores ou iguais a ele. Sem interpolação: com 100 amostras, é a 95ª.
"""
from __future__ import annotations

import math
import threading
from collections import defaultdict, deque

JANELA_DE_AMOSTRAS = 100
MINIMO_DE_AMOSTRAS = 20


class EstimadorDeLatenciaEmMemoria:
    """Implementa `EstimadorDeLatencia`."""

    def __init__(self, p95_inicial: float = 1.0) -> None:
        if p95_inicial <= 0:
            raise ValueError("o p95 inicial tem de ser positivo")
        self._p95_inicial = p95_inicial
        self._amostras: dict[str, deque[float]] = defaultdict(
            lambda: deque(maxlen=JANELA_DE_AMOSTRAS)
        )
        self._trava = threading.Lock()

    def registrar(self, action_id: str, segundos: float) -> None:
        with self._trava:
            self._amostras[action_id].append(max(0.0, float(segundos)))

    def p95(self, action_id: str) -> float:
        with self._trava:
            amostras = sorted(self._amostras.get(action_id, ()))
        if len(amostras) < MINIMO_DE_AMOSTRAS:
            return self._p95_inicial
        posto = math.ceil(0.95 * len(amostras)) - 1
        return amostras[posto]
