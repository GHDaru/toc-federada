"""T-13 (spec 013, D-07, RN-02): o caso de uso `TrocarCredencialDeAcao` e a confirmação.

Siglas: **AST** — árvore sintática abstrata · **RN** — regra de negócio da spec 013.

A troca bem-sucedida devolve o principal **e** a `ConfirmacaoDoHospedeiro`, com o mesmo
`user.id`, `tenant_id` e `action_id`; o principal vale só para a requisição (não entra em
`sessoes_de_aplicacao`). E a aptidão: o serviço constrói `ConfirmacaoDoHospedeiro` em **um**
lugar só — o caso de uso — contado por árvore sintática (sabotagem S-09). Junto, a parte da
T-12 que é da composição: o tempo-limite configurado chega à troca (sabotagem S-08).
"""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from toc_api.aplicacao.federacao.troca import TrocarCredencialDeAcao
from toc_api.dominio.federacao.decisao import ConfirmacaoDoHospedeiro
from toc_api.dominio.federacao.principal import IntrospeccaoInvalida
from toc_api.http.app import criar_app

from ..aplicacao.fakes import RastreadorFalso
from .fakes import IntrospeccaoFalsa
from .test_arranque_de_producao import ADMISSAO_FICTICIA

FONTES = Path(__file__).resolve().parents[2] / "src" / "toc_api"
ACAO = "toc.suggest_assumptions"


def test_troca_devolve_principal_e_confirmacao_da_mesma_pessoa() -> None:
    porta = IntrospeccaoFalsa()
    caso = TrocarCredencialDeAcao(
        rastreador=RastreadorFalso(), introspeccao=porta, app_id="toc", tempo_limite=1.5
    )

    troca = caso.rodar(credencial="ghda_ficticia", action_id=ACAO)

    assert isinstance(troca.confirmacao, ConfirmacaoDoHospedeiro)
    assert troca.confirmacao.decisor_id == troca.principal.usuario_id == "u-horizonte-01"
    assert troca.confirmacao.inquilino_id == troca.principal.inquilino_id
    assert troca.confirmacao.action_id == ACAO
    assert porta.trocas == [{"action_id": ACAO, "app_id": "toc", "tempo_limite": 1.5}]
    assert "ghda_" not in repr(troca)


def test_troca_o_span_carrega_acao_e_nunca_o_token() -> None:
    rastreador = RastreadorFalso()
    caso = TrocarCredencialDeAcao(
        rastreador=rastreador, introspeccao=IntrospeccaoFalsa(), app_id="toc", tempo_limite=1.5
    )

    caso.rodar(credencial="ghda_ficticia", action_id=ACAO)

    assert "ghda_" not in repr(rastreador.spans)


def test_troca_o_principal_nao_entra_nas_sessoes_de_aplicacao() -> None:
    app = criar_app({**ADMISSAO_FICTICIA, "TOC_AMBIENTE": "producao"})
    federacao = app.state.composicao.federacao
    federacao.trocar_credencial._introspeccao = IntrospeccaoFalsa()  # sem rede

    federacao.trocar_credencial.rodar(credencial="ghda_ficticia", action_id=ACAO)

    assert federacao.sessoes_de_aplicacao.itens == {}


def test_troca_a_composicao_repassa_o_tempo_limite_configurado() -> None:
    """S-08: sem o repasse, a troca usaria o padrão, e não o valor configurado."""
    app = criar_app({**ADMISSAO_FICTICIA, "TOC_AMBIENTE": "producao", "TOC_TROCA_TEMPO_LIMITE_S": "0.7"})
    porta = IntrospeccaoFalsa()
    troca = app.state.composicao.federacao.trocar_credencial
    troca._introspeccao = porta

    troca.rodar(credencial="ghda_ficticia", action_id=ACAO)

    assert porta.trocas[0]["tempo_limite"] == 0.7
    assert porta.trocas[0]["app_id"] == "toc"


def _construtores_de_confirmacao() -> tuple[list[str], int]:
    achados: list[str] = []
    arquivos = sorted(FONTES.rglob("*.py"))
    for arquivo in arquivos:
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
        for no in ast.walk(arvore):
            if isinstance(no, ast.Call):
                alvo = no.func
                nome = alvo.id if isinstance(alvo, ast.Name) else getattr(alvo, "attr", "")
                if nome == "ConfirmacaoDoHospedeiro":
                    achados.append(f"{arquivo.relative_to(FONTES).as_posix()}:{no.lineno}")
    return achados, len(arquivos)


def test_troca_confirmacao_do_hospedeiro_nasce_num_lugar_so() -> None:
    achados, examinados = _construtores_de_confirmacao()
    print(f"  arquivos do serviço examinados: {examinados} · construtores de ConfirmacaoDoHospedeiro: {achados}")

    assert len(achados) == 1, achados
    assert achados[0].startswith("aplicacao/federacao/troca.py:")


def test_troca_sem_admissao_nao_ha_troca() -> None:
    """Sem os parâmetros do §B.4 não há introspecção, logo a troca falha fechada."""
    app = criar_app({"TOC_AMBIENTE": "producao"})

    with pytest.raises(IntrospeccaoInvalida):
        app.state.composicao.federacao.trocar_credencial.rodar(credencial="ghda_x", action_id=ACAO)
