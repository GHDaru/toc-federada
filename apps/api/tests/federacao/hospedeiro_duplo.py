"""O duplo do hospedeiro (contrato da troca §5): `POST /auth/introspect` por transporte falso.

Siglas: **HTTP** — *HyperText Transfer Protocol* · **APH** — Aplicação ↔ Harness.

Sem rede: um `httpx.MockTransport` responde por token, como o hospedeiro responderia, e
**conta** as chamadas recebidas — é a contagem que prova "zero chamadas" para `ghdg_` na
borda (RF-37) e "teto, não rajada" no limite global (RNF-03). Quem o instala troca o cliente
do adaptador de introspecção **real** da composição (`IntrospeccaoHttp`), então as
conferências da troca (T-11) e a tradução de status (T-12) rodam de verdade.

Usuários e inquilinos fictícios (ADR 0006).
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from toc_api.infra.federacao.introspeccao import IntrospeccaoHttp

URL_DA_INTROSPECCAO = "https://api.plataforma.exemplo/auth/introspect"
CREDENCIAL_DA_APP = "ghd_credencial_sintetica"
NO_FUTURO = "2099-01-01T00:00:00Z"
USUARIO = "u-horizonte-01"
INQUILINO = "instituicao-horizonte"


def grant_ativo(usuario: str = USUARIO, inquilino: str = INQUILINO) -> dict[str, Any]:
    return {
        "active": True,
        "user": {"id": usuario, "name": "Facilitadora TOC"},
        "tenant_id": inquilino,
        "capabilities": ["toc:read", "toc:write"],
        "app_id": "toc",
        "expires_at": NO_FUTURO,
    }


def credencial_de_acao(action_id: str, **extra: Any) -> dict[str, Any]:
    return {**grant_ativo(), "action_id": action_id, **extra}


@dataclass
class DuploDoHospedeiro:
    """Token → (status, corpo). Token desconhecido → `{"active": false}`."""

    respostas: dict[str, tuple[int, Any]] = field(default_factory=dict)
    chamadas: list[str] = field(default_factory=list)
    #: Segundos que a chamada síncrona dorme antes de responder (a T-49 mede o laço).
    demora_s: float = 0.0
    #: Exceção levantada em vez de responder (rede caída, tempo esgotado).
    erro: Exception | None = None

    def responder(self, token: str, corpo: Any, status: int = 200) -> None:
        self.respostas[token] = (status, corpo)

    def _transporte(self, pedido: httpx.Request) -> httpx.Response:
        token = json.loads(pedido.content or b"{}").get("token", "")
        self.chamadas.append(token)
        if self.demora_s:
            time.sleep(self.demora_s)
        if self.erro is not None:
            raise self.erro
        status, corpo = self.respostas.get(token, (200, {"active": False}))
        return httpx.Response(status, json=corpo)

    def adaptador(self) -> IntrospeccaoHttp:
        return IntrospeccaoHttp(
            url=URL_DA_INTROSPECCAO,
            credencial=CREDENCIAL_DA_APP,
            cliente=httpx.Client(transport=httpx.MockTransport(self._transporte)),
        )

    def instalar(self, app) -> None:
        """Liga o duplo à composição: a troca do grant e a da credencial de ação."""
        federacao = app.state.composicao.federacao
        adaptador = self.adaptador()
        federacao.estabelecer_identidade._introspeccao = adaptador
        federacao.estabelecer_identidade.app_id = "toc"
        federacao.trocar_credencial._introspeccao = adaptador
        federacao.trocar_credencial.app_id = "toc"

    @property
    def credenciais_de_acao_recebidas(self) -> int:
        return sum(1 for t in self.chamadas if t.startswith("ghda_"))
