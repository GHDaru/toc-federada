"""A superfície de produção — a lista declarada de módulos, fonte única (ADR 0022; plano D-16).

Siglas, uma vez: **ADR** — Architecture Decision Record (Registro de Decisão Arquitetural) ·
**HTTP** — *HyperText Transfer Protocol* · **ARA** — Árvore da Realidade Atual · **ARF** —
Árvore da Realidade Futura · **APR** — Árvore de Pré-Requisitos · **AT** — Árvore de
Transição · **NC** — Nuvem de Conflito · **S&T** — Estratégia e Táticas.

O caminho (b) do dono embarca o subconjunto que a revisão dos ciclos 003–012 aprovou (003,
006, 007 e 010) e deixa os reprovados fora de produção até um ciclo de correção próprio.
"Fora" não pode ser cosmético: tirar a tela do manifesto não fecha a rota dela. Por isso a
fronteira é **uma** lista, e três consumidores a leem: a montagem dos roteadores
(`http/app.py`), o catálogo e o despacho da federação, e o gerador do manifesto.

O que mora aqui é dado puro: cada módulo com nome, ciclo de origem, estado, motivo, as
ações do catálogo e as telas do registro que são dele. A tabela "módulo → roteadores" é da
camada HTTP, ao lado de `criar_app`; o domínio não conhece roteador.

A escolha entre as duas superfícies é do **predicado único** de ambiente
(`ambiente.py`, D-27): a completa só existe com `TOC_AMBIENTE` exatamente `desenvolvimento`
ou `teste`, os mesmos dois valores — e a mesma função — em que a identidade monta o falso.
Ausente, vazio, `producao` ou qualquer erro de digitação dá a restrita. Não existe variável
que ligue a completa em produção, e a volta de um módulo é uma linha aqui, mais readmissão.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .ambiente import e_ambiente_de_mentira
from .catalogo import CATALOGO_TOC, Catalogo
from .telas import REGISTRO_DE_TELAS, RegistroDeTelas


class EstadoDoModulo(str, Enum):
    EMBARCADO = "embarcado"
    EXCLUIDO = "excluido"


@dataclass(frozen=True, slots=True)
class Modulo:
    """Uma linha da tabela do ADR 0022, decisão 1."""

    nome: str
    ciclo: str
    estado: EstadoDoModulo
    motivo: str
    acoes: tuple[str, ...] = ()
    telas: tuple[str, ...] = ()


def _exigir_unicidade(modulos: tuple[Modulo, ...]) -> None:
    """Na construção: nome, ação e tela nunca aparecem em dois módulos (ADR 0022, decisão 2).

    A cobertura — toda ação do catálogo e toda tela do registro **têm** módulo — é conferida
    por teste e pelo gerador do manifesto, que nomeiam o `id` órfão; uma ação nova sem
    módulo derruba o teste, não o arranque.
    """
    vistos: dict[str, str] = {}
    for modulo in modulos:
        if modulo.nome in vistos.values():
            raise ValueError(f"módulo repetido na superfície: {modulo.nome}")
        for item in (*modulo.acoes, *modulo.telas):
            if item in vistos:
                raise ValueError(
                    f"{item} declarado em dois módulos: {vistos[item]} e {modulo.nome}"
                )
            vistos[item] = modulo.nome


_EMBARCADO = EstadoDoModulo.EMBARCADO
_EXCLUIDO = EstadoDoModulo.EXCLUIDO

#: Os onze módulos, na ordem da tabela do ADR 0022. 2 + 3 + 4 + 6 + 4 + 1 = 20 ações;
#: 1 + 1 + 1 + 4 + 1 + 1 + 4 + 1 + 3 = 17 telas (as 16 do registro e `toc.nuvem`).
MODULOS: tuple[Modulo, ...] = (
    Modulo(
        "federacao",
        "003, 006",
        _EMBARCADO,
        "esqueleto federado e ações governadas, aprovados com ressalvas",
        telas=("toc.configuracao",),
    ),
    Modulo(
        "projetos_leitura",
        "004 (só leitura)",
        _EMBARCADO,
        "listar e abrir projeto, que a NC e a S&T precisam",
        acoes=("toc.listar_projetos", "toc.exportar_projeto"),
        telas=("toc.projetos",),
    ),
    Modulo(
        "nuvem",
        "007",
        _EMBARCADO,
        "Nuvem de Conflito, aprovada com ressalvas (menos a derivação)",
        acoes=("toc.generate_conflict_cloud", "toc.suggest_assumptions", "toc.suggest_injections"),
        telas=("toc.nuvem",),
    ),
    Modulo(
        "snt",
        "010",
        _EMBARCADO,
        "Estratégia e Táticas, aprovada com ressalvas",
        telas=("toc.snt_arvore", "toc.snt_passo", "toc.snt_tabela", "toc.snt_acompanhamento"),
    ),
    Modulo(
        "nucleo_generico",
        "004",
        _EXCLUIDO,
        "excluído: 004 reprovado (escrita genérica do núcleo, lixeira, excluir e restaurar)",
        acoes=("toc.criar_nos", "toc.criar_arestas", "toc.atualizar_no", "toc.excluir_nos"),
        telas=("toc.lixeira",),
    ),
    Modulo(
        "nuvem_derivacao",
        "007 (rota), 008 (defeito)",
        _EXCLUIDO,
        "excluído: a derivação lê a ARA e herda o achado do 008",
    ),
    Modulo(
        "ara",
        "005",
        _EXCLUIDO,
        "excluído: 005 reprovado",
        acoes=(
            "toc.sugerir_udes",
            "toc.analisar_suficiencia",
            "toc.suggest_udes",
            "toc.suggest_causes",
            "toc.suggest_relations",
            "toc.suggest_reformulation",
        ),
        telas=("toc.ara",),
    ),
    Modulo(
        "arvores",
        "008",
        _EXCLUIDO,
        "excluído: 008 reprovado (ARF, APR e AT)",
        acoes=(
            "toc.suggest_future_effects",
            "toc.suggest_obstacles",
            "toc.suggest_intermediate_objectives",
            "toc.suggest_transition_steps",
        ),
        telas=("toc.arf_canvas", "toc.apr_canvas", "toc.apr_sequencia", "toc.at_canvas"),
    ),
    Modulo(
        "cadeia",
        "008",
        _EXCLUIDO,
        "excluído: 008 reprovado (encadeamento entre ferramentas)",
        telas=("toc.cadeia",),
    ),
    Modulo(
        "focalizacao",
        "009",
        _EXCLUIDO,
        "excluído: 009 reprovado",
        acoes=("toc.suggest_constraint",),
        telas=("toc.foco_jornada", "toc.foco_passo", "toc.foco_linha_do_tempo"),
    ),
    Modulo(
        "portabilidade",
        "011",
        _EXCLUIDO,
        "excluído: 011 reprovado (a importação pode sobrescrever dados entre inquilinos)",
    ),
)
_exigir_unicidade(MODULOS)


@dataclass(frozen=True)
class Superficie:
    """Um recorte da lista: os módulos montados num processo."""

    nome: str
    modulos: tuple[Modulo, ...]

    @property
    def nomes(self) -> frozenset[str]:
        return frozenset(m.nome for m in self.modulos)

    @property
    def acoes(self) -> frozenset[str]:
        return frozenset(a for m in self.modulos for a in m.acoes)

    @property
    def telas(self) -> frozenset[str]:
        return frozenset(t for m in self.modulos for t in m.telas)

    @property
    def excluidos(self) -> tuple[Modulo, ...]:
        """Os módulos da lista que este recorte deixa de fora (fonte da lista de exclusão)."""
        return tuple(m for m in MODULOS if m.nome not in self.nomes)


SUPERFICIE_COMPLETA = Superficie("completa", MODULOS)
SUPERFICIE_RESTRITA = Superficie(
    "restrita", tuple(m for m in MODULOS if m.estado is EstadoDoModulo.EMBARCADO)
)


def superficie_para(ambiente: str | None) -> Superficie:
    """A completa só para `desenvolvimento` e `teste`, exatos; a restrita para todo o resto."""
    if e_ambiente_de_mentira(ambiente):
        return SUPERFICIE_COMPLETA
    return SUPERFICIE_RESTRITA


def catalogo_da_superficie(superficie: Superficie) -> Catalogo:
    """O catálogo só com as ações dos módulos da superfície (D-18), na ordem do inteiro.

    É o único lugar, com `catalogo.py`, que lê `CATALOGO_TOC`: a composição recebe o recorte
    (D-28), e o executor despacha só o que está nele — inclusive para proposta já gravada.
    As ações são as mesmas instâncias do catálogo inteiro, sem cópia editada.
    """
    return Catalogo(tuple(a for a in CATALOGO_TOC.acoes if a.action_id in superficie.acoes))


def registro_da_superficie(superficie: Superficie) -> RegistroDeTelas:
    """O registro de telas só com as telas dos módulos da superfície (D-28).

    É o registro que sanitiza o snapshot: tela de módulo excluído vira tela desconhecida e
    cai na allowlist. Interseção com o registro do serviço — tela da lista que o registro
    ainda não declara (a `toc.nuvem`, até a T-24) não é inventada aqui.
    """
    return RegistroDeTelas(tuple(t for t in REGISTRO_DE_TELAS.telas if t.id in superficie.telas))
