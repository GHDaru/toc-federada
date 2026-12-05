"""T-16 (spec 013, D-09, `data-model.md` §1.2 a §1.5): o domínio da decisão humana.

Siglas: **APH** — Aplicação ↔ Harness · **FSM** — máquina de estados finitos · **JSON** —
*JavaScript Object Notation* · **SHA-256** — Secure Hash Algorithm de 256 bits.

O que estes testes fixam:

- `DecisaoHumana.do_hospedeiro` só aceita uma `ConfirmacaoDoHospedeiro` — o tipo, e nunca
  um booleano nem um dicionário com a mesma forma (RF-52: a marca vem do tipo do caminho);
- `awaiting_approval → confirmed` e `→ denied` **sem** decisão são `INVALID_TRANSITION`, e a
  guarda mora na transição crua, como a do APH-5.2;
- a tabela de transições continua com as mesmas doze entradas;
- o JSON canônico dá o mesmo SHA-256 para as mesmas chaves em outra ordem, e ignora as
  chaves `__…__` que a governança acrescenta na execução;
- o traço carrega decisor, via e `params_sha256`.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone

import pytest

from toc_api.dominio.erros import ErroDeDominio
from toc_api.dominio.federacao.decisao import (
    ConfirmacaoDoHospedeiro,
    DecisaoHumana,
    ViaDaDecisao,
    json_canonico,
    sha256_dos_parametros,
)
from toc_api.dominio.federacao.proposta import (
    TABELA_DE_TRANSICOES,
    Desfecho,
    Origem,
    PropostaDeAcao,
    TransicaoInvalida,
)
from toc_api.dominio.federacao.traco import TracoDeExecucao

AGORA = datetime(2026, 9, 5, 12, 0, tzinfo=timezone.utc)
CONFIRMACAO = ConfirmacaoDoHospedeiro(
    decisor_id="facilitadora-toc", inquilino_id="instituicao-horizonte", action_id="toc.criar_nos"
)


def _aguardando() -> PropostaDeAcao:
    proposta = PropostaDeAcao.nova(
        proposal_id="prop-016",
        action_id="toc.criar_nos",
        args={"projeto_id": "p1", "nos": [{"titulo": "t", "tipo": "ude"}]},
        risk="confirm",
        origem=Origem.IA,
        criada_em=AGORA,
        ttl=timedelta(minutes=10),
    )
    proposta.apresentar(em=AGORA)
    return proposta


# -- o objeto de valor -----------------------------------------------------------------


def test_decisao_do_hospedeiro_nasce_da_confirmacao() -> None:
    decisao = DecisaoHumana.do_hospedeiro(CONFIRMACAO)

    assert decisao.via is ViaDaDecisao.HOSPEDEIRO
    assert decisao.decisor_id == "facilitadora-toc"


@pytest.mark.parametrize(
    "impostora",
    [
        True,
        {"decisor_id": "facilitadora-toc", "inquilino_id": "i", "action_id": "toc.criar_nos"},
        "facilitadora-toc",
        None,
    ],
    ids=["booleano", "dicionario-com-a-mesma-forma", "texto", "nada"],
)
def test_decisao_do_hospedeiro_recusa_o_que_nao_e_confirmacao(impostora: object) -> None:
    with pytest.raises(ErroDeDominio):
        DecisaoHumana.do_hospedeiro(impostora)  # type: ignore[arg-type]


def test_decisao_na_interface_tem_a_via_da_interface() -> None:
    decisao = DecisaoHumana.na_interface("gestora")

    assert decisao.via is ViaDaDecisao.INTERFACE
    assert decisao.decisor_id == "gestora"


def test_decisao_sem_decisor_e_recusada() -> None:
    with pytest.raises(ErroDeDominio):
        DecisaoHumana.na_interface("")


def test_decisao_com_via_hospedeiro_so_nasce_do_construtor_tipado() -> None:
    """I-2: o construtor direto com `via=HOSPEDEIRO` é recusado — só `do_hospedeiro` a dá."""
    with pytest.raises(ErroDeDominio):
        DecisaoHumana(decisor_id="facilitadora-toc", via=ViaDaDecisao.HOSPEDEIRO)


# -- a guarda na transição -------------------------------------------------------------


@pytest.mark.parametrize("evento", ["confirmar", "negar"])
def test_sair_de_awaiting_approval_sem_decisao_e_transicao_invalida(evento: str) -> None:
    proposta = _aguardando()

    with pytest.raises(TransicaoInvalida) as erro:
        proposta.transicionar(evento, em=AGORA)

    assert erro.value.codigo == "INVALID_TRANSITION"
    assert proposta.estado == "awaiting_approval"


def test_confirmar_sem_decisao_pelo_metodo_tambem_e_recusado() -> None:
    proposta = _aguardando()

    with pytest.raises(TransicaoInvalida):
        proposta.confirmar(em=AGORA)
    with pytest.raises(TransicaoInvalida):
        proposta.negar(em=AGORA)
    assert proposta.estado == "awaiting_approval"


def test_confirmar_com_decisao_grava_a_decisao_no_agregado() -> None:
    proposta = _aguardando()

    proposta.confirmar(em=AGORA, decisao=DecisaoHumana.do_hospedeiro(CONFIRMACAO))

    assert proposta.estado == "confirmed"
    assert proposta.decisao == DecisaoHumana.do_hospedeiro(CONFIRMACAO)


def test_negar_com_decisao_grava_a_decisao_no_agregado() -> None:
    proposta = _aguardando()

    proposta.negar(em=AGORA, decisao=DecisaoHumana.na_interface("gestora"))

    assert proposta.estado == "denied"
    assert proposta.decisao.via is ViaDaDecisao.INTERFACE


def test_a_tabela_continua_com_as_doze_entradas() -> None:
    assert len(TABELA_DE_TRANSICOES) == 12


# -- o JSON canônico -------------------------------------------------------------------


def test_json_canonico_independe_da_ordem_das_chaves() -> None:
    a = {"projeto_id": "p1", "nos": [{"titulo": "Prazo", "tipo": "ude"}]}
    b = {"nos": [{"tipo": "ude", "titulo": "Prazo"}], "projeto_id": "p1"}

    assert json_canonico(a) == json_canonico(b)
    assert sha256_dos_parametros(a) == sha256_dos_parametros(b)


def test_json_canonico_exclui_as_chaves_da_governanca() -> None:
    limpo = {"projeto_id": "p1"}
    com_governanca = {"projeto_id": "p1", "__proposta__": "x", "__alvo__": "a", "__indice__": 0}

    assert sha256_dos_parametros(com_governanca) == sha256_dos_parametros(limpo)


def test_json_canonico_e_a_forma_declarada_no_modelo() -> None:
    args = {"b": "ação", "a": 1}
    esperado = hashlib.sha256('{"a":1,"b":"ação"}'.encode("utf-8")).hexdigest()

    assert json_canonico(args) == '{"a":1,"b":"ação"}'
    assert sha256_dos_parametros(args) == esperado
    assert len(esperado) == 64


# -- o traço ---------------------------------------------------------------------------


def test_o_traco_carrega_decisor_via_e_hash_dos_parametros() -> None:
    proposta = _aguardando()
    proposta.confirmar(em=AGORA, decisao=DecisaoHumana.do_hospedeiro(CONFIRMACAO))
    proposta.transicionar("executar", em=AGORA)
    proposta.concluir(desfecho=Desfecho(status="executed", mensagem="ok"), em=AGORA)

    traco = TracoDeExecucao.da_proposta(
        proposta, inquilino_id="instituicao-horizonte", usuario_id="facilitadora-toc", instante=AGORA
    )

    assert traco.decisor_id == "facilitadora-toc"
    assert traco.via_da_decisao == "hospedeiro"
    assert traco.params_sha256 == sha256_dos_parametros(proposta.args)
    dicionario = traco.como_dicionario()
    assert dicionario["via_da_decisao"] == "hospedeiro"
    assert dicionario["params_sha256"] == traco.params_sha256


def test_o_traco_sem_decisao_nem_execucao_tem_os_campos_vazios() -> None:
    leitura = PropostaDeAcao.nova(
        proposal_id="prop-ler",
        action_id="toc.listar_projetos",
        args={},
        risk="read",
        origem=Origem.IA,
        criada_em=AGORA,
        ttl=timedelta(minutes=10),
    )
    # o traço de recusa: a proposta nasce e é encerrada em `denied` sem passar pelo gate
    leitura.transicionar("negar", em=AGORA)
    leitura.desfecho = Desfecho(status="denied", mensagem="fora do catálogo")

    traco = TracoDeExecucao.da_proposta(
        leitura, inquilino_id="instituicao-horizonte", usuario_id="facilitadora-toc", instante=AGORA
    )

    assert traco.decisor_id == ""
    assert traco.via_da_decisao == ""
    # o hash é dos parâmetros **executados**: proposta que não chegou a executar não tem
    assert traco.params_sha256 == ""
