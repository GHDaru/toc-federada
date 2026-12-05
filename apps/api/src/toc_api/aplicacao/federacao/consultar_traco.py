"""Consultar o traço — a leitura do registro de auditoria, decidida no caso de uso (D-19).

Siglas, uma vez: **APH** — Aplicação ↔ Harness · **RF** — requisito funcional da spec 013.

A ressalva B1 do ciclo 006: `GET /aph/traco` lia o repositório direto da rota e devolvia as
linhas do inquilino inteiro a qualquer principal identificado. O §B.7.2 manda a decisão de
acesso para o caso de uso, e é aqui que ela mora agora (RF-68):

- anônimo → recusa de identidade (401 na borda);
- sem `toc:read` → `TracoNaoPermitido` (403 na borda);
- com `toc:read` e sem `toc:write` → só as linhas do próprio `usuario_id`, pelo filtro que a
  porta já tem;
- com `toc:write` → as linhas do inquilino.

O escopo por inquilino continua sendo a consulta: outro inquilino não alcança nada.
"""
from __future__ import annotations

from ...dominio.erros import ErroDeDominio
from ...dominio.federacao.portas import RepositorioDeTraco
from ...dominio.federacao.principal import IntrospeccaoInvalida, Principal
from ...dominio.federacao.traco import TracoDeExecucao
from ...dominio.portas import Rastreador, SpanDeTraco
from ..casos_de_uso import CasoDeUso
from ..politica import PoliticaDeAutorizacao


class TracoNaoPermitido(ErroDeDominio):
    """O principal é identificado e não tem `toc:read`."""


class ConsultarTraco(CasoDeUso):
    nome = "consultar_traco"

    def __init__(
        self, *, rastreador: Rastreador, tracos: RepositorioDeTraco, politica: PoliticaDeAutorizacao
    ) -> None:
        super().__init__(rastreador=rastreador)
        self._tracos = tracos
        self._politica = politica

    def anotar(self, span: SpanDeTraco, **kwargs) -> None:
        principal = kwargs.get("principal")
        if principal is not None and principal.inquilino_id:
            span.atributo("toc.inquilino_id", principal.inquilino_id)

    def executar(self, *, principal: Principal) -> list[TracoDeExecucao]:
        if principal.anonimo or not principal.inquilino_id or not principal.usuario_id:
            raise IntrospeccaoInvalida("SEM_IDENTIDADE", "o traço é escopado por inquilino")
        if not self._politica.permite(principal, "toc:read"):
            raise TracoNaoPermitido("ler o traço exige toc:read")
        if self._politica.permite(principal, "toc:write"):
            return self._tracos.listar(principal.inquilino_id)
        return self._tracos.listar(principal.inquilino_id, usuario_id=principal.usuario_id)
