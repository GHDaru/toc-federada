"""Os cenários de ponta a ponta do ciclo 013 (T-27), escritos uma vez e rodados duas.

Siglas: **APH** — Aplicação ↔ Harness · **US** — história de usuário da spec 013 · **ARA** —
Árvore da Realidade Atual · **NC** — Nuvem de Conflito.

Cada cenário recebe uma aplicação **restrita** (`TOC_AMBIENTE=producao`) já com o duplo do
hospedeiro instalado. Quem a monta decide o armazenamento: em memória
(`tests/federacao/test_ponta_a_ponta_013.py`, que roda em qualquer máquina) ou no PostgreSQL
real (`tests/integracao/test_ponta_a_ponta_013_no_postgres.py`, o juiz no job `servico`).

- US-08: leitura pela credencial de ação → 200, escopada ao `tenant_id` da troca, traço com
  o `user.id` dela;
- US-11: mutadora pela opção A → executada uma vez, decisor e via gravados;
- RF-39: a mesma mutadora pela sessão do embarque → `awaiting_approval`;
- US-09: credencial de outra ação → 401;
- US-10: `ghdg_` na borda → 401, sem chamar o hospedeiro;
- US-15: na restrita, a ação da ARA → 404 e a rota da derivação → 404.
"""
from __future__ import annotations

from fastapi.testclient import TestClient

from .hospedeiro_duplo import INQUILINO, USUARIO, DuploDoHospedeiro, credencial_de_acao, grant_ativo

GRANT = "ghdg_grant_sintetico_horizonte"
GRANT_DE_OUTRA = "ghdg_grant_sintetico_outra"


def _embarcar(cliente: TestClient, duplo: DuploDoHospedeiro, grant: str = GRANT, **quem) -> str:
    duplo.responder(grant, grant_ativo(**quem))
    resposta = cliente.post("/toc/embarque", json={"token": grant})
    assert resposta.status_code == 201, resposta.text
    return resposta.json()["sessao"]


def _nuvem(cliente: TestClient, sessao: str, nome: str) -> str:
    resposta = cliente.post(
        "/toc/nc/projetos", json={"nome": nome}, headers={"Authorization": f"Bearer {sessao}"}
    )
    assert resposta.status_code == 201, resposta.text
    return resposta.json()["id"]


def _borda(cliente: TestClient, action_id: str, token: str, params: dict) -> object:
    return cliente.post(
        f"/aph/actions/{action_id}", json={"params": params}, headers={"Authorization": f"Bearer {token}"}
    )


def leitura_pela_credencial_de_acao(app, duplo: DuploDoHospedeiro) -> None:
    cliente = TestClient(app)
    sessao = _embarcar(cliente, duplo)
    _nuvem(cliente, sessao, "Horizonte — NC")
    outra = _embarcar(cliente, duplo, GRANT_DE_OUTRA, usuario="u-outra-01", inquilino="outra-instituicao")
    _nuvem(cliente, outra, "Outra instituição — NC")
    duplo.responder("ghda_leitura", credencial_de_acao("toc.listar_projetos"))

    resposta = _borda(cliente, "toc.listar_projetos", "ghda_leitura", {})

    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["result"].startswith("executed: 1 projeto(s)"), resposta.json()
    linhas = [
        t
        for t in app.state.composicao.federacao.tracos.listar(INQUILINO)
        if t.action_id == "toc.listar_projetos"
    ]
    assert [t.usuario_id for t in linhas] == [USUARIO]


def mutadora_pela_opcao_a(app, duplo: DuploDoHospedeiro) -> None:
    cliente = TestClient(app)
    sessao = _embarcar(cliente, duplo)
    projeto = _nuvem(cliente, sessao, "Horizonte — NC")
    duplo.responder("ghda_premissa", credencial_de_acao("toc.suggest_assumptions"))
    params = {"projeto_id": projeto, "aresta": "A_B", "texto": "Premissa sintética da Gestora"}

    resposta = _borda(cliente, "toc.suggest_assumptions", "ghda_premissa", params)

    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["result"].startswith("executed"), resposta.json()
    fed = app.state.composicao.federacao
    executadas = [
        t for t in fed.tracos.listar(INQUILINO)
        if t.action_id == "toc.suggest_assumptions" and t.desfecho == "executed"
    ]
    assert len(executadas) == 1
    assert executadas[0].decisor_id == USUARIO
    assert executadas[0].via_da_decisao == "hospedeiro"
    assert len(executadas[0].params_sha256) == 64


def mutadora_pela_sessao_do_embarque_espera(app, duplo: DuploDoHospedeiro) -> None:
    cliente = TestClient(app)
    sessao = _embarcar(cliente, duplo)
    projeto = _nuvem(cliente, sessao, "Horizonte — NC")
    params = {"projeto_id": projeto, "aresta": "A_B", "texto": "Premissa sintética"}

    resposta = _borda(cliente, "toc.suggest_assumptions", sessao, params)

    assert resposta.status_code == 200, resposta.text
    assert "aguardando confirmação" in resposta.json()["result"], resposta.json()


def credencial_de_outra_acao_e_401(app, duplo: DuploDoHospedeiro) -> None:
    cliente = TestClient(app)
    duplo.responder("ghda_de_outra", credencial_de_acao("toc.exportar_projeto"))

    resposta = _borda(cliente, "toc.listar_projetos", "ghda_de_outra", {})

    assert resposta.status_code == 401, resposta.text


def grant_na_borda_e_401_sem_chamar_o_hospedeiro(app, duplo: DuploDoHospedeiro) -> None:
    cliente = TestClient(app)
    duplo.responder(GRANT, grant_ativo())

    resposta = _borda(cliente, "toc.listar_projetos", GRANT, {})

    assert resposta.status_code == 401, resposta.text
    assert duplo.chamadas == [], f"o grant foi ao hospedeiro: {len(duplo.chamadas)} chamada(s)"


def restrita_recusa_ara_e_derivacao(app, duplo: DuploDoHospedeiro) -> None:
    cliente = TestClient(app)
    sessao = _embarcar(cliente, duplo)
    duplo.responder("ghda_ara", credencial_de_acao("toc.suggest_udes"))

    da_ara = _borda(
        cliente, "toc.suggest_udes", "ghda_ara", {"projeto_id": "11111111-1111-4111-8111-111111111111", "udes": []}
    )
    derivacao = cliente.post(
        "/toc/nc/derivacoes", json={}, headers={"Authorization": f"Bearer {sessao}"}
    )

    assert da_ara.status_code == 404, da_ara.text
    assert da_ara.json()["error"]["code"] == "ACTION_NOT_FOUND"
    assert derivacao.status_code == 404, derivacao.text


CENARIOS = (
    leitura_pela_credencial_de_acao,
    mutadora_pela_opcao_a,
    mutadora_pela_sessao_do_embarque_espera,
    credencial_de_outra_acao_e_401,
    grant_na_borda_e_401_sem_chamar_o_hospedeiro,
    restrita_recusa_ara_e_derivacao,
)
