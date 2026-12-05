"""O manifesto de admissão gerado e a lista de exclusão (spec 013; ADR 0021, emendado pelo 0022).

Siglas, uma vez: **APH** — Aplicação ↔ Harness · **ADR** — Architecture Decision Record ·
**PSL** — Public Suffix List · **eTLD+1** — *effective Top-Level Domain plus one*.

Funções puras (P3): sem rede, sem disco, sem relógio. A lista de exclusão **não** é um
arquivo mantido à mão: é a projeção dos módulos excluídos da superfície de produção — uma
entrada por tela, com o motivo do módulo (contrato do manifesto §5). Uma segunda fonte para
a mesma fronteira é a divergência que o ADR 0022 fecha.
"""
from __future__ import annotations

from typing import Any, Callable
from urllib.parse import urlsplit

from ..erros import ErroDeDominio
from .catalogo import Catalogo
from .superficie import MODULOS, Superficie
from .telas import RegistroDeTelas

#: O site do hospedeiro (eTLD+1 de `https://app.ghdaru.com.br`): a aplicação embarcada
#: vive em site DISTINTO (§B.1.2, ADR 0003), conferido pela PSL completa.
SITE_DO_HOSPEDEIRO = "ghdaru.com.br"
CAPABILITIES_REQUERIDAS = ["toc:read", "toc:write"]
DESCRICAO = (
    "Processos de Pensamento da Teoria das Restrições como aplicação federada da plataforma "
    "GHDaru. Em produção, o subconjunto embarcado: projetos (leitura), Nuvem de Conflito e "
    "Estratégia e Táticas, com o catálogo toc.* governado (ADR 0022)."
)
TEMA = {
    "consumes_tenant_tokens": True,
    "tokens_used": ["color-primary", "color-surface", "color-text", "color-danger"],
    "fallback": True,
}


class ManifestoRecusado(ErroDeDominio):
    """O gerador recusou, nomeando o motivo (contrato do manifesto §2)."""

    def __init__(self, codigo: str, detalhe: str) -> None:
        super().__init__(f"{codigo}: {detalhe}")
        self.codigo = codigo


def _origem_conferida(origem: str | None, etld1: Callable[[str], str]) -> str:
    if origem is None or not str(origem).strip():
        raise ManifestoRecusado("MANIFESTO_ORIGEM_AUSENTE", "parâmetro `origem` ausente, sem padrão")
    partes = urlsplit(origem)
    if partes.scheme != "https":
        raise ManifestoRecusado("MANIFESTO_ORIGEM_SEM_HTTPS", f"a origem tem de ser https: {origem}")
    if partes.path or partes.query or partes.fragment or not partes.hostname:
        raise ManifestoRecusado(
            "MANIFESTO_ORIGEM_COM_CAMINHO", f"origem é esquema://host[:porta], sem mais nada: {origem}"
        )
    site = etld1(partes.hostname)
    if site == SITE_DO_HOSPEDEIRO:
        raise ManifestoRecusado(
            "MANIFESTO_MESMO_SITE",
            f"a origem {origem} está no site do hospedeiro ({site}); a aplicação embarcada vive "
            "em site distinto (§B.1.2)",
        )
    return origem


def _exigir_modulo(telas: RegistroDeTelas, catalogo: Catalogo) -> None:
    """Toda tela e toda ação pertencem a exatamente um módulo (ADR 0022, decisão 2)."""
    com_modulo = {item for m in MODULOS for item in (*m.telas, *m.acoes)}
    orfas = [t.id for t in telas.telas if t.id not in com_modulo]
    orfas += [a.action_id for a in catalogo.acoes if a.action_id not in com_modulo]
    if orfas:
        raise ManifestoRecusado("MANIFESTO_SEM_MODULO", f"sem módulo na superfície: {', '.join(orfas)}")


def produzir_manifesto(
    *,
    telas: RegistroDeTelas,
    catalogo: Catalogo,
    superficie: Superficie,
    origem: str | None,
    etld1: Callable[[str], str],
) -> dict[str, Any]:
    """O manifesto de admissão, das MESMAS fontes que servem as telas e o catálogo (ADR 0021).

    Pura: a função de eTLD+1 é injetada (a ferramenta injeta a do `tldextract`, com a lista
    embarcada e os domínios privados). As telas e ações são as dos módulos da `superficie`
    — a de produção, sempre a restrita na ferramenta.
    """
    origem = _origem_conferida(origem, etld1)
    _exigir_modulo(telas, catalogo)
    return {
        "app_id": "toc",
        "name": "TOC Federada",
        "description": DESCRICAO,
        "owner": "GHDaru",
        "repository": "https://github.com/GHDaru/toc-federada",
        "mode": "embedded",
        "mount": "iframe",
        # Fora de `/toc/` (RF-58): o caminho cai no fallback da interface, e o sinal
        # explícito do modo embarcado continua na consulta (§B.8.2).
        "url": f"{origem}/embarcado?embarcado=1",
        "origin": origem,
        "endpoints": {"introspect": "/auth/introspect", "openapi": f"{origem}/aph/openapi.json"},
        "theme": dict(TEMA),
        "screens": [t.como_manifesto() for t in telas.telas if t.id in superficie.telas],
        "actions": [a.como_manifesto() for a in catalogo.acoes if a.action_id in superficie.acoes],
        "capabilities_required": list(CAPABILITIES_REQUERIDAS),
        "audit": {"returns_execution_trace": True, "idempotent_mutations": True},
    }


def lista_de_exclusao(superficie: Superficie) -> dict[str, str]:
    """`{id da tela: motivo}` das telas dos módulos que a superfície deixa de fora."""
    return {
        tela: f"módulo {modulo.nome} excluído: ciclo {modulo.ciclo} reprovado (ADR 0022)"
        for modulo in superficie.excluidos
        for tela in modulo.telas
    }
