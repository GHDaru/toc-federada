"""Cauda do 013 (TAIL:security, MÉDIA): a chave `hospedeiro:` plantada por outro usuário.

Siglas: **APH** — Aplicação ↔ Harness · **ADR** — Architecture Decision Record.

O ataque, reproduzido pela sonda da revisão em contexto fresco: o usuário B, do mesmo
inquilino, calcula `chave_de_repeticao(...)` da próxima ação de A pela borda do hospedeiro
(a fórmula é pública, os insumos são adivinháveis) e confirma uma proposta **sua** com essa
chave. Quando A chega pela borda com a confirmação do hospedeiro, `_repeticao` acha a
proposta de B pela chave e devolve o desfecho dela — `executed` — sem executar nada de A.

Duas defesas, cada uma com o seu teste:

1. a chave com o prefixo reservado ao hospedeiro é recusada quando vem do cliente;
2. a repetição só vale para a proposta que **é** a repetição: mesma ação, decidida pelo
   hospedeiro pela mesma pessoa, com o mesmo hash de parâmetros.
"""
from __future__ import annotations

from datetime import timedelta

import pytest

from toc_api.dominio.federacao.decisao import (
    PREFIXO_DA_CHAVE_DO_HOSPEDEIRO,
    ConfirmacaoDoHospedeiro,
    DecisaoHumana,
    chave_de_repeticao,
)
from toc_api.dominio.federacao.esquema import ArgumentosInvalidos
from toc_api.dominio.federacao.principal import principal_de_introspeccao
from toc_api.dominio.federacao.proposta import Desfecho, OrcamentoEsgotado, Origem

from .fakes import RESPOSTA_ATIVA
from .test_casos_de_uso_da_federacao import UUID_SINTETICO, _montar

INQUILINO = "instituicao-horizonte"
VITIMA_ID = "u-horizonte-01"
VITIMA = principal_de_introspeccao(RESPOSTA_ATIVA)
ATACANTE = principal_de_introspeccao(
    {**RESPOSTA_ATIVA, "user": {"id": "u-atacante", "name": "Pessoa Sintética"}}
)
ARGS_DA_VITIMA = {"projeto_id": UUID_SINTETICO, "nos": [{"titulo": "UDE vítima", "tipo": "ude"}]}
ARGS_DO_ATACANTE = {"projeto_id": UUID_SINTETICO, "nos": [{"titulo": "lixo", "tipo": "ude"}]}


def _chave_da_vitima(m) -> str:
    return chave_de_repeticao(
        inquilino_id=INQUILINO,
        usuario_id=VITIMA_ID,
        action_id="toc.criar_nos",
        args=ARGS_DA_VITIMA,
        instante=m["propor"]._relogio.agora(),
        janela=timedelta(seconds=60),
    )


def _confirmacao_da_vitima() -> ConfirmacaoDoHospedeiro:
    return ConfirmacaoDoHospedeiro(
        decisor_id=VITIMA_ID, inquilino_id=INQUILINO, action_id="toc.criar_nos"
    )


def test_a_decisao_do_cliente_recusa_a_chave_com_o_prefixo_do_hospedeiro() -> None:
    m = _montar()
    p = m["propor"].rodar(
        principal=ATACANTE, action_id="toc.criar_nos", args=ARGS_DO_ATACANTE, origem=Origem.IA
    )

    with pytest.raises(ArgumentosInvalidos):
        m["decidir"].rodar(
            principal=ATACANTE,
            proposal_id=p.proposta.proposal_id,
            aprovado=True,
            idempotency_key=_chave_da_vitima(m),
        )

    assert m["executor"].executados == []
    assert m["propostas"].por_chave_de_idempotencia(INQUILINO, _chave_da_vitima(m)) is None


def test_a_acao_da_vitima_nao_e_deduplicada_para_o_desfecho_de_outra_pessoa() -> None:
    """A segunda defesa, isolada: a chave chega ao repositório por outro caminho qualquer."""
    m = _montar()
    p = m["propor"].rodar(
        principal=ATACANTE, action_id="toc.criar_nos", args=ARGS_DO_ATACANTE, origem=Origem.IA
    )
    proposta = p.proposta
    # Planta direto no repositório — simula qualquer rota futura que deixe a chave passar.
    agora = m["propor"]._relogio.agora()
    proposta.confirmar(
        em=agora,
        idempotency_key=_chave_da_vitima(m),
        decisao=DecisaoHumana.na_interface("u-atacante"),
    )
    proposta.transicionar("executar", em=agora)
    proposta.concluir(desfecho=Desfecho(status="executed"), em=agora)
    m["propostas"].salvar(INQUILINO, "u-atacante", proposta)
    assert PREFIXO_DA_CHAVE_DO_HOSPEDEIRO and proposta.idempotency_key.startswith(
        PREFIXO_DA_CHAVE_DO_HOSPEDEIRO
    )

    try:
        r = m["propor"].rodar(
            principal=VITIMA,
            action_id="toc.criar_nos",
            args=ARGS_DA_VITIMA,
            origem=Origem.IA,
            confirmacao_do_hospedeiro=_confirmacao_da_vitima(),
        )
    except OrcamentoEsgotado:
        # Fail-closed aceito: a chave está ocupada por outra proposta, e a resposta honesta
        # é "não executei" — nunca o `executed` de outra pessoa.
        return
    assert not r.deduplicada
    assert r.proposta.proposal_id != proposta.proposal_id


def test_a_repeticao_legitima_continua_deduplicada() -> None:
    """O que a defesa não pode quebrar: a mesma pessoa, a mesma ação, os mesmos parâmetros."""
    m = _montar()
    primeira = m["propor"].rodar(
        principal=VITIMA,
        action_id="toc.criar_nos",
        args=ARGS_DA_VITIMA,
        origem=Origem.IA,
        confirmacao_do_hospedeiro=_confirmacao_da_vitima(),
    )
    segunda = m["propor"].rodar(
        principal=VITIMA,
        action_id="toc.criar_nos",
        args=ARGS_DA_VITIMA,
        origem=Origem.IA,
        confirmacao_do_hospedeiro=_confirmacao_da_vitima(),
    )

    assert segunda.deduplicada
    assert segunda.proposta.proposal_id == primeira.proposta.proposal_id
    assert len(m["executor"].executados) == 1


# -- as duas rotas de decisão --------------------------------------------------------------

CHAVE_PLANTADA = "hospedeiro:" + "0" * 64


def _cliente():
    from fastapi.testclient import TestClient

    from toc_api.http.app import criar_app

    return TestClient(criar_app({"TOC_INTERVALO_DO_TURNO_MS": "1", "TOC_AMBIENTE": "teste"}))


def test_a_rota_da_interface_recusa_a_chave_do_hospedeiro() -> None:
    from .test_superficie_aph import CABECALHO, UUID_INEXISTENTE

    cliente = _cliente()
    criada = cliente.post(
        "/toc/propostas",
        json={
            "action_id": "toc.criar_nos",
            "args": {"projeto_id": UUID_INEXISTENTE, "nos": [{"titulo": "UDE 1", "tipo": "ude"}]},
        },
        headers=CABECALHO,
    )
    assert criada.status_code == 201, criada.text
    pid = criada.json()["proposal_id"]

    resposta = cliente.post(
        f"/toc/propostas/{pid}/decisao",
        json={"aprovado": True, "idempotency_key": CHAVE_PLANTADA},
        headers=CABECALHO,
    )

    assert resposta.status_code == 400, resposta.text
    assert resposta.json()["error"]["code"] == "INVALID_ARGUMENT"
    assert cliente.app.state.composicao.federacao.tracos.linhas == []


def test_o_decidir_do_aph_recusa_a_chave_do_hospedeiro() -> None:
    from .test_superficie_aph import CABECALHO, _abrir, _propor_com_snapshot

    cliente = _cliente()
    sessao = _abrir(cliente, CABECALHO)
    pid, hash_original = _propor_com_snapshot(cliente, sessao)

    resposta = cliente.post(
        f"/aph/sessions/{sessao}/proposals/{pid}",
        json={"approved": True, "context_hash": hash_original, "idempotency_key": CHAVE_PLANTADA},
        headers=CABECALHO,
    )

    assert resposta.status_code == 400, resposta.text
    assert resposta.json()["error"]["code"] == "INVALID_ARGUMENT"
