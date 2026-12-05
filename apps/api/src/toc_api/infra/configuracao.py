"""Configuração do serviço — função pura sobre um mapa, nunca leitura solta de `os.environ`.

Por que recebe o ambiente como argumento em vez de lê-lo: assim a configuração é testável
sem processo e sem monkeypatch, e existe **um** lugar que sabe o nome de cada variável.
É o mesmo motivo pelo qual o `ghdaru` concentra a escolha de backend num módulo só
(`apps/api/src/ghdaru_api/persistence/factory.py`, leitura apenas).

P7 — segredo nunca no cliente: tudo aqui vem de variável de ambiente do SERVIDOR, e o
`__repr__` de `Configuracao` **redige** a cadeia de conexão, porque cadeia de conexão de
produção carrega senha e cai em log por acidente.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping

# Nome de esquema entra em DDL por interpolação (o driver não parametriza identificador),
# então ele é validado aqui e em lugar nenhum mais.
ESQUEMA_VALIDO = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")

VERDADEIROS = {"1", "true", "sim", "on", "yes"}

#: O tempo-limite da troca da credencial de ação (spec 013, RNF-02; `data-model.md` §1.6):
#: o hospedeiro espera 5 s e a borda trabalha com cerca de 4 s; a troca não pode comer o
#: orçamento inteiro.
TEMPO_LIMITE_DA_TROCA_PADRAO_S = 1.5
TEMPO_LIMITE_DA_TROCA_MAXIMO_S = 2.0
#: O prazo da borda, contado da chegada (RNF-02): o hospedeiro espera 5 s.
PRAZO_DA_BORDA_PADRAO_S = 4.0
ORCAMENTO_DO_HOSPEDEIRO_S = 5.0
P95_INICIAL_PADRAO_S = 1.0
JANELA_DE_REPETICAO_PADRAO_S = 60
TETO_GLOBAL_DE_TROCAS_PADRAO = 120


class ConfiguracaoInvalida(ValueError):
    """Configuração que não pode subir — recusada nomeando o que está errado."""


def _sem_credencial(url: str) -> str:
    """Troca o que vem entre `://` e `@` (usuário e senha) por `***`: `…://***@host/base`.

    O exemplo não traz a cadeia inteira de propósito: a varredura da imagem (job `imagem`,
    RF-14) recusa qualquer texto com a forma de cadeia com senha, docstring inclusive."""
    return re.sub(r"://[^/@\s]*@", "://***@", url)


def _ambiente_declarado(bruto: str | None) -> str | None:
    """Ausente ou só espaço → `None`. Qualquer outro valor passa **como veio**.

    Sem `strip` no valor que fica: "exatamente `desenvolvimento` ou `teste`" é comparação
    exata (D-27 do plano 013), e ` teste ` é erro de digitação, que tem de cair no lado
    fechado — não ser corrigido aqui em silêncio.
    """
    if bruto is None or not bruto.strip():
        return None
    return bruto


def _tempo_limite_da_troca(bruto: str | None) -> float:
    """`TOC_TROCA_TEMPO_LIMITE_S`: ausente → 1,5 s; recusa ≤ 0 e > 2,0, nomeando o valor."""
    if bruto is None or not bruto.strip():
        return TEMPO_LIMITE_DA_TROCA_PADRAO_S
    try:
        valor = float(bruto)
    except ValueError:
        raise ConfiguracaoInvalida(f"TOC_TROCA_TEMPO_LIMITE_S não é número: {bruto!r}") from None
    if not 0 < valor <= TEMPO_LIMITE_DA_TROCA_MAXIMO_S:
        raise ConfiguracaoInvalida(
            f"TOC_TROCA_TEMPO_LIMITE_S={valor} fora de (0, {TEMPO_LIMITE_DA_TROCA_MAXIMO_S}] s"
        )
    return valor


def _numero(
    ambiente: Mapping[str, str],
    nome: str,
    padrao: float,
    *,
    maximo_exclusivo: float | None = None,
) -> float:
    """Número positivo de operação; ausente → padrão; inválido → recusa nomeando a variável."""
    bruto = ambiente.get(nome)
    if bruto is None or not bruto.strip():
        return padrao
    try:
        valor = float(bruto)
    except ValueError:
        raise ConfiguracaoInvalida(f"{nome} não é número: {bruto!r}") from None
    if valor <= 0 or (maximo_exclusivo is not None and valor >= maximo_exclusivo):
        limite = f" e menor que {maximo_exclusivo}" if maximo_exclusivo is not None else ""
        raise ConfiguracaoInvalida(f"{nome}={valor} tem de ser positivo{limite}")
    return valor


@dataclass(frozen=True, slots=True)
class Configuracao:
    url_do_banco: str | None = None
    esquema_do_banco: str | None = None
    nome_do_servico: str = "toc-api"
    #: `TOC_AMBIENTE`, **sem padrão** (RF-07 da spec 013). `None` = não declarado, e não
    #: declarado não monta nada de mentira: nem o provedor falso de identidade, nem a
    #: superfície completa (ADR 0022). O padrão `"desenvolvimento"` que morava aqui e na
    #: leitura abaixo abria o token público num serviço publicado sem a variável.
    ambiente: str | None = None
    otel_ligado: bool = False
    otel_endpoint: str | None = None
    #: Registro JSON `token → persona` do adaptador FALSO de identidade. Só tem
    #: efeito em `desenvolvimento`/`teste`; personas são fictícias (ADR 0006).
    identidades_falsas: str | None = None
    tempo_limite_da_troca_s: float = TEMPO_LIMITE_DA_TROCA_PADRAO_S
    # Spec 013, `data-model.md` §1.6: valores de operação, não de segurança — nenhum abre
    # acesso. O único padrão que abria (`ambiente`) é o que deixou de existir.
    prazo_da_borda_s: float = PRAZO_DA_BORDA_PADRAO_S
    p95_inicial_s: float = P95_INICIAL_PADRAO_S
    janela_de_repeticao_s: int = JANELA_DE_REPETICAO_PADRAO_S
    teto_global_de_trocas: int = TETO_GLOBAL_DE_TROCAS_PADRAO

    @classmethod
    def do_ambiente(cls, ambiente: Mapping[str, str]) -> "Configuracao":
        url = (ambiente.get("DATABASE_URL") or "").strip() or None
        esquema = (ambiente.get("TOC_DB_SCHEMA") or "").strip() or None
        if esquema and not ESQUEMA_VALIDO.match(esquema):
            raise ConfiguracaoInvalida(
                f"TOC_DB_SCHEMA inválido: {esquema!r} — esperado [a-z_][a-z0-9_]*"
            )
        return cls(
            url_do_banco=url,
            esquema_do_banco=esquema,
            nome_do_servico=(ambiente.get("OTEL_SERVICE_NAME") or "toc-api").strip(),
            ambiente=_ambiente_declarado(ambiente.get("TOC_AMBIENTE")),
            otel_ligado=(ambiente.get("OTEL_LIGADO") or "").strip().lower() in VERDADEIROS,
            otel_endpoint=(ambiente.get("OTEL_EXPORTER_OTLP_ENDPOINT") or "").strip() or None,
            identidades_falsas=ambiente.get("TOC_IDENTIDADES_FALSAS"),
            tempo_limite_da_troca_s=_tempo_limite_da_troca(ambiente.get("TOC_TROCA_TEMPO_LIMITE_S")),
            prazo_da_borda_s=_numero(
                ambiente, "TOC_BORDA_PRAZO_S", PRAZO_DA_BORDA_PADRAO_S, maximo_exclusivo=ORCAMENTO_DO_HOSPEDEIRO_S
            ),
            p95_inicial_s=_numero(ambiente, "TOC_BORDA_P95_INICIAL_S", P95_INICIAL_PADRAO_S),
            janela_de_repeticao_s=int(
                _numero(ambiente, "TOC_BORDA_JANELA_DE_REPETICAO_S", JANELA_DE_REPETICAO_PADRAO_S)
            ),
            teto_global_de_trocas=int(
                _numero(ambiente, "TOC_BORDA_TETO_GLOBAL_POR_MIN", TETO_GLOBAL_DE_TROCAS_PADRAO)
            ),
        )

    @property
    def url_redigida(self) -> str:
        return _sem_credencial(self.url_do_banco) if self.url_do_banco else "(ausente)"

    def __repr__(self) -> str:  # pragma: no cover - existe para o log não vazar senha
        return (
            f"Configuracao(url_do_banco={self.url_redigida!r}, "
            f"esquema_do_banco={self.esquema_do_banco!r}, "
            f"nome_do_servico={self.nome_do_servico!r}, ambiente={self.ambiente!r}, "
            f"otel_ligado={self.otel_ligado!r})"
        )
