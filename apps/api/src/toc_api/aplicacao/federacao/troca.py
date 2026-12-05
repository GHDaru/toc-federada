"""Trocar a credencial de ação — a `ghda_` vira Principal **e** confirmação (spec 013, D-07).

Siglas, uma vez: **APH** — Aplicação ↔ Harness · **ADR** — Architecture Decision Record ·
**RN** — regra de negócio da spec 013.

É o **único** lugar do serviço que constrói `ConfirmacaoDoHospedeiro` (invariante 1 do
`data-model.md` §1.2; uma aptidão conta os construtores por árvore sintática). Por isso a
marca da via `hospedeiro` vem do **tipo do caminho** — passou pela troca —, e nunca do texto
do token (RF-52, ADR 0018).

O principal vale só para a requisição (RN-02): este caso de uso não abre sessão, não guarda
o principal nem a credencial, e não a reapresenta ao hospedeiro.
"""
from __future__ import annotations

from dataclasses import dataclass

from ...dominio.federacao.decisao import ConfirmacaoDoHospedeiro
from ...dominio.federacao.portas import PortaDeIntrospeccao
from ...dominio.federacao.principal import Principal
from ...dominio.portas import Rastreador, SpanDeTraco
from ..casos_de_uso import CasoDeUso


@dataclass(frozen=True)
class ResultadoDaTroca:
    principal: Principal
    confirmacao: ConfirmacaoDoHospedeiro


class TrocarCredencialDeAcao(CasoDeUso):
    nome = "troca_da_credencial"

    def __init__(
        self,
        *,
        rastreador: Rastreador,
        introspeccao: PortaDeIntrospeccao,
        app_id: str,
        tempo_limite: float,
    ) -> None:
        super().__init__(rastreador=rastreador)
        self._introspeccao = introspeccao
        self.app_id = app_id
        self.tempo_limite = tempo_limite

    def anotar(self, span: SpanDeTraco, **kwargs) -> None:
        # A credencial NUNCA entra no span (RF-34); o `action_id` é do caminho, nosso.
        if kwargs.get("action_id"):
            span.atributo("toc.action_id", str(kwargs["action_id"]))

    def executar(self, *, credencial: str, action_id: str) -> ResultadoDaTroca:
        principal = self._introspeccao.trocar_credencial_de_acao(
            credencial, action_id=action_id, app_id=self.app_id, tempo_limite=self.tempo_limite
        )
        return ResultadoDaTroca(
            principal=principal,
            confirmacao=ConfirmacaoDoHospedeiro(
                decisor_id=principal.usuario_id or "",
                inquilino_id=principal.inquilino_id or "",
                action_id=action_id,
            ),
        )

    def anotar_resultado(self, span: SpanDeTraco, resultado: ResultadoDaTroca) -> None:
        if resultado.principal.inquilino_id:
            span.atributo("toc.inquilino_id", resultado.principal.inquilino_id)
        if resultado.principal.usuario_id:
            span.atributo("toc.usuario_id", resultado.principal.usuario_id)
