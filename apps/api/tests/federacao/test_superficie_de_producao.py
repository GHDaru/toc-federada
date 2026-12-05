"""A superfície de produção como dado puro: onze módulos, uma fonte (spec 013, RF-62, RF-63).

Siglas, uma vez: **ADR** — Architecture Decision Record (Registro de Decisão Arquitetural) ·
**RF** — requisito funcional da spec 013 · **D-16/D-27** — decisões do plano 013 · **ARA** —
Árvore da Realidade Atual · **S&T** — Estratégia e Táticas.

O caminho (b) do dono (ADR 0022) embarca o subconjunto sólido e deixa os ciclos reprovados
fora de produção. "Fora" só é real se a mesma lista decidir as rotas, o catálogo e o
manifesto; este arquivo prova a lista em si — as invariantes da decisão 2 do ADR 0022 que
não dependem de HTTP — e o predicado único de ambiente que escolhe entre as duas superfícies.

As contagens são impressas (regra R2): um verde que não diz quanto examinou não é evidência.
"""
from __future__ import annotations

import pytest

from toc_api.dominio.federacao.catalogo import CATALOGO_TOC
from toc_api.dominio.federacao.superficie import (
    MODULOS,
    SUPERFICIE_COMPLETA,
    SUPERFICIE_RESTRITA,
    EstadoDoModulo,
    superficie_para,
)
from toc_api.dominio.federacao.telas import REGISTRO_DE_TELAS
from toc_api.infra.configuracao import Configuracao
from toc_api.infra.identidade.falso import ProvedorDeIdentidadeFalso, criar_provedor_de_identidade


def _imprimir(capsys, texto: str) -> None:
    with capsys.disabled():
        print(f"\n  {texto}")


# -- (a) e (b): toda ação e toda tela em exatamente um módulo --------------------------


def test_superficie_de_producao_toda_acao_do_catalogo_em_exatamente_um_modulo(capsys) -> None:
    donos = {
        acao.action_id: [m.nome for m in MODULOS if acao.action_id in m.acoes]
        for acao in CATALOGO_TOC.acoes
    }
    sem_modulo = sorted(a for a, ms in donos.items() if not ms)
    em_varios = sorted(f"{a} ({', '.join(ms)})" for a, ms in donos.items() if len(ms) > 1)
    _imprimir(capsys, f"ações do catálogo conferidas: {len(donos)} · sem módulo: {sem_modulo} · em mais de um: {em_varios}")

    assert len(donos) == 20
    assert sem_modulo == [], f"ação sem módulo: {sem_modulo}"
    assert em_varios == [], f"ação em mais de um módulo: {em_varios}"


def test_superficie_de_producao_nenhum_modulo_declara_acao_que_o_catalogo_nao_tem() -> None:
    do_catalogo = {a.action_id for a in CATALOGO_TOC.acoes}
    declaradas = {a for m in MODULOS for a in m.acoes}

    assert declaradas - do_catalogo == set()


def test_superficie_de_producao_toda_tela_do_registro_em_exatamente_um_modulo(capsys) -> None:
    donos = {
        tela.id: [m.nome for m in MODULOS if tela.id in m.telas] for tela in REGISTRO_DE_TELAS.telas
    }
    sem_modulo = sorted(t for t, ms in donos.items() if not ms)
    em_varios = sorted(f"{t} ({', '.join(ms)})" for t, ms in donos.items() if len(ms) > 1)
    declaradas = sorted({t for m in MODULOS for t in m.telas})
    _imprimir(
        capsys,
        f"telas do registro conferidas: {len(donos)} · declaradas nos módulos: {len(declaradas)}"
        f" · sem módulo: {sem_modulo} · em mais de um: {em_varios}",
    )

    assert sem_modulo == [], f"tela sem módulo: {sem_modulo}"
    assert em_varios == [], f"tela em mais de um módulo: {em_varios}"
    # As 17 do ADR 0022: as 16 do registro de hoje e `toc.nuvem`, que a T-24 acrescenta a ele.
    assert len(declaradas) == 17
    assert set(donos) <= set(declaradas)


# -- (c): o ambiente escolhe, e a ausência escolhe a restrita -------------------------


@pytest.mark.parametrize(
    "ambiente", [None, "", "producao", "desenvolvimentoo", "Teste", " teste ", "homologacao"]
)
def test_superficie_de_producao_fora_dos_dois_valores_e_a_restrita(ambiente) -> None:
    assert superficie_para(ambiente) is SUPERFICIE_RESTRITA


@pytest.mark.parametrize("ambiente", ["desenvolvimento", "teste"])
def test_superficie_de_producao_so_os_dois_valores_dao_a_completa(ambiente) -> None:
    assert superficie_para(ambiente) is SUPERFICIE_COMPLETA


# -- (d): o tamanho da restrita --------------------------------------------------------


def test_superficie_de_producao_contagens_da_restrita(capsys) -> None:
    restrita = SUPERFICIE_RESTRITA
    leitura = sorted(
        a for a in restrita.acoes if CATALOGO_TOC.acao(a).risk == "read"
    )
    _imprimir(
        capsys,
        f"módulos: {len(MODULOS)} · embarcados: {len(restrita.modulos)} · "
        f"ações na restrita: {len(restrita.acoes)} ({len(leitura)} de leitura) · "
        f"telas na restrita: {len(restrita.telas)}",
    )

    assert len(MODULOS) == 11
    assert [m.nome for m in restrita.modulos] == ["federacao", "projetos_leitura", "nuvem", "snt"]
    assert all(m.estado is EstadoDoModulo.EMBARCADO for m in restrita.modulos)
    assert sorted(restrita.acoes) == sorted(
        [
            "toc.listar_projetos",
            "toc.exportar_projeto",
            "toc.generate_conflict_cloud",
            "toc.suggest_assumptions",
            "toc.suggest_injections",
        ]
    )
    assert leitura == ["toc.exportar_projeto", "toc.listar_projetos"]
    assert sorted(restrita.telas) == sorted(
        [
            "toc.configuracao",
            "toc.projetos",
            "toc.nuvem",
            "toc.snt_arvore",
            "toc.snt_passo",
            "toc.snt_tabela",
            "toc.snt_acompanhamento",
        ]
    )


def test_superficie_de_producao_a_completa_tem_todos_os_modulos() -> None:
    assert SUPERFICIE_COMPLETA.modulos == MODULOS
    assert len(SUPERFICIE_COMPLETA.acoes) == 20
    assert len(SUPERFICIE_COMPLETA.telas) == 17


def test_superficie_de_producao_todo_excluido_diz_o_motivo() -> None:
    excluidos = [m for m in MODULOS if m.estado is EstadoDoModulo.EXCLUIDO]

    assert len(excluidos) == 7
    assert all(m.motivo.strip() for m in excluidos)


# -- condição S1/A3 do gate-plan-013: UM predicado de ambiente --------------------------

VALORES_DO_PREDICADO = ["Teste", " teste ", "desenvolvimentoo", "teste", "desenvolvimento", "producao", "", None]


@pytest.mark.parametrize("valor", VALORES_DO_PREDICADO, ids=repr)
def test_predicado_de_ambiente_unico_superficie_e_identidade_concordam(valor, capsys) -> None:
    """A superfície é a completa **se e somente se** a fábrica de identidade monta o falso.

    Mede os dois caminhos de leitura: a `Configuracao` construída direto e a lida do mapa de
    ambiente (é esta que a composição usa).
    """
    direto = Configuracao(ambiente=valor)
    lido = Configuracao.do_ambiente({} if valor is None else {"TOC_AMBIENTE": valor})
    linhas = []
    for config in (direto, lido):
        completa = superficie_para(config.ambiente) is SUPERFICIE_COMPLETA
        falso = isinstance(criar_provedor_de_identidade(config), ProvedorDeIdentidadeFalso)
        linhas.append((completa, falso))
        assert completa == falso, (
            f"TOC_AMBIENTE={valor!r}: superfície {'completa' if completa else 'restrita'}, "
            f"identidade {'falsa' if falso else 'que nega'} — os dois lados divergem"
        )
    _imprimir(
        capsys,
        f"TOC_AMBIENTE={valor!r:20} → superfície {'completa' if linhas[0][0] else 'restrita'} · "
        f"identidade {'falsa' if linhas[0][1] else 'que nega tudo'}",
    )
