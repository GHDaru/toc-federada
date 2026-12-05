"""T-42 (spec 013, D-24, RF-73; ressalva do ciclo 007): a geração preserva o texto humano.

Siglas: **NC** — Nuvem de Conflito · **RF** — requisito funcional da spec 013.

`aplicar_geracao` preenche só a entidade que ainda tem o texto de exemplo neutro e só o
racional vazio: o que uma pessoa escreveu fica **byte a byte**. As premissas e injeções
continuam acumulando (RN-05), e o resultado diz quantos foram preservados. A mesma regra
entra no span do caso de uso. Dilema e texto fictícios (ADR 0006).
"""
from __future__ import annotations

from datetime import timedelta

from toc_api.aplicacao.nuvem import AplicarGeracaoDeNuvem
from toc_api.dominio.eventos import ORIGEM_DE_GERACAO, EntidadeEditada
from toc_api.dominio.geracao import ResultadoDeGeracao
from toc_api.dominio.nuvem import TEXTO_DE_EXEMPLO, PapelDaEntidade, novo_projeto_nc

from ..aplicacao.test_casos_de_uso_da_nuvem import INQUILINO, montar, nuvem_criada
from .nuvem_sintetica import AGORA, DONO, ID_DA_NUVEM, NOME
from .test_resultado_de_geracao import BRUTO

TEXTO_DA_PESSOA = "Uma Instituição Horizonte que se sustente sem perder a reputação"
RACIONAL_DA_PESSOA = "Escrito pela Gestora na oficina de terça."


def _nuvem_com_a_e_racional_escritos():
    nuvem = novo_projeto_nc(id=ID_DA_NUVEM, dono=DONO, nome=NOME, em=AGORA)
    nuvem.editar_entidade(PapelDaEntidade.A, TEXTO_DA_PESSOA, em=AGORA)
    nuvem.editar_racional(RACIONAL_DA_PESSOA, em=AGORA)
    return nuvem


def test_geracao_preserva_texto_humano_byte_a_byte() -> None:
    nuvem = _nuvem_com_a_e_racional_escritos()
    antes = len(nuvem.eventos)

    aplicada = nuvem.aplicar_geracao(
        ResultadoDeGeracao.de_dicionario(BRUTO), em=AGORA + timedelta(minutes=1), proposta_id="prop-042"
    )

    assert nuvem.texto(PapelDaEntidade.A) == TEXTO_DA_PESSOA
    assert nuvem.racional == RACIONAL_DA_PESSOA
    for papel in (PapelDaEntidade.B, PapelDaEntidade.C, PapelDaEntidade.D, PapelDaEntidade.D_PRIME):
        assert nuvem.texto(papel) == BRUTO["entidades"][papel.value]
    editadas = [e for e in nuvem.eventos[antes:] if isinstance(e, EntidadeEditada)]
    assert sorted(e.papel for e in editadas) == ["B", "C", "D", "D_PRIME"]
    assert {e.origem for e in editadas} == {ORIGEM_DE_GERACAO}
    assert (aplicada.entidades, aplicada.entidades_preservadas, aplicada.racional_preservado) == (4, 1, True)
    assert aplicada.premissas == sum(len(v) for v in BRUTO["arestas"].values())
    assert "1 entidade e o racional preservados" in aplicada.preservados


def test_geracao_preserva_texto_humano_nuvem_vazia_preenche_tudo() -> None:
    nuvem = novo_projeto_nc(id=ID_DA_NUVEM, dono=DONO, nome=NOME, em=AGORA)
    assert all(nuvem.texto(p) == TEXTO_DE_EXEMPLO[p] for p in PapelDaEntidade)

    aplicada = nuvem.aplicar_geracao(ResultadoDeGeracao.de_dicionario(BRUTO), em=AGORA, proposta_id="prop-042")

    for papel in PapelDaEntidade:
        assert nuvem.texto(papel) == BRUTO["entidades"][papel.value]
    assert nuvem.racional == BRUTO["racional"]
    assert (aplicada.entidades, aplicada.entidades_preservadas, aplicada.racional_preservado) == (5, 0, False)


def test_geracao_preserva_texto_humano_premissas_acumulam_como_hoje() -> None:
    nuvem = _nuvem_com_a_e_racional_escritos()
    resultado = ResultadoDeGeracao.de_dicionario(BRUTO)

    nuvem.aplicar_geracao(resultado, em=AGORA, proposta_id="prop-1")
    primeira = len(nuvem.premissas())
    nuvem.aplicar_geracao(resultado, em=AGORA, proposta_id="prop-2")

    assert len(nuvem.premissas()) == 2 * primeira


def test_geracao_preserva_texto_humano_o_span_diz_quantos() -> None:
    from toc_api.aplicacao.nuvem import EditarEntidadeDaNuvem

    executor, rastreador, repositorio = montar()
    projeto_id = nuvem_criada(executor)
    executor.rodar(EditarEntidadeDaNuvem, projeto_id=projeto_id, papel=PapelDaEntidade.A, texto=TEXTO_DA_PESSOA)

    executor.rodar(
        AplicarGeracaoDeNuvem,
        projeto_id=projeto_id,
        resultado=ResultadoDeGeracao.de_dicionario(BRUTO),
        proposta_id="prop-042",
    )

    span = [s for s in rastreador.spans if s.nome.endswith("aplicar_geracao_de_nuvem")][-1]
    assert span.atributos["toc.entidades_preservadas"] == 1
    assert span.atributos["toc.racional_preservado"] is False
    assert repositorio.obter_nuvem(INQUILINO, projeto_id).texto(PapelDaEntidade.A) == TEXTO_DA_PESSOA
