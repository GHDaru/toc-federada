"""T-14 (spec 013, D-06, D-11, D-15; contrato da borda §2 a §7): a borda com a credencial de ação.

Siglas: **APH** — Aplicação ↔ Harness · **US** — história de usuário · **RF/RNF** — requisitos
da spec 013 · **IP** — Internet Protocol.

Um teste por linha da tabela do §3 do contrato da borda, com o duplo do hospedeiro que conta
chamadas (`tests/federacao/hospedeiro_duplo.py`), sobre a aplicação **restrita**
(`TOC_AMBIENTE=producao`): é a de produção, e a credencial de ação só existe lá.

- `credencial_de_acao`: ativa → 200; inativa, `action_id` divergente e ausente, `app_id`
  divergente, `role` com e sem `app_id` → 401; nenhum caso de uso invocado nos 401;
- `credencial_de_acao_hospedeiro`: 401 à nossa credencial → 502 e sinal de rotação no log;
  5xx e tempo esgotado → 503; nada executado;
- `borda_recusas`: `ghdg_` → 401 com **zero** chamadas ao duplo;
- `orcamento_da_borda`: rajada de `ghda_` inválidas → 429 pelo teto global, com a contagem
  de chamadas ao duplo impressa; `X-Forwarded-For` forjado não muda a chave;
- eco: logs, spans e corpos de todos os casos com **zero** `ghda_`;
- traço com usuário, inquilino e `action_id` da troca; span com os dois filhos; o `result`
  cortado em 2 000 caracteres;
- a chave `ghda_teste` do provedor falso, em `teste`, segue o caminho falso: a mutadora
  para em `awaiting_approval` (sabotagem S-10).
"""
from __future__ import annotations

import json
import logging

import httpx
import pytest
from fastapi.testclient import TestClient

from toc_api.http.app import criar_app

from ..aplicacao.fakes import RastreadorFalso
from .hospedeiro_duplo import INQUILINO, USUARIO, DuploDoHospedeiro, credencial_de_acao

LEITURA = "toc.listar_projetos"


def _app(**extra: str):
    app = criar_app({"TOC_AMBIENTE": "producao", **extra})
    duplo = DuploDoHospedeiro()
    duplo.instalar(app)
    return app, duplo


def _borda(cliente: TestClient, action_id: str, token: str, params: dict | None = None, **cab):
    return cliente.post(
        f"/aph/actions/{action_id}",
        json={"params": params or {}},
        headers={"Authorization": f"Bearer {token}", **cab},
    )


def _nada_executado(app) -> bool:
    fed = app.state.composicao.federacao
    return fed.propostas.itens == {} and fed.tracos.linhas == []


# -- credencial_de_acao ----------------------------------------------------------------


def test_credencial_de_acao_ativa_executa() -> None:
    app, duplo = _app()
    duplo.responder("ghda_ativa", credencial_de_acao(LEITURA))

    resposta = _borda(TestClient(app), LEITURA, "ghda_ativa")

    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["result"].startswith("executed: ")
    assert duplo.chamadas == ["ghda_ativa"]


@pytest.mark.parametrize(
    "resposta_do_hospedeiro",
    [
        {"active": False},
        credencial_de_acao("toc.exportar_projeto"),
        {k: v for k, v in credencial_de_acao(LEITURA).items() if k != "action_id"},
        credencial_de_acao(LEITURA, app_id="outra-app"),
        credencial_de_acao(LEITURA, role="admin"),
        {**{k: v for k, v in credencial_de_acao(LEITURA).items() if k != "app_id"}, "role": "admin"},
    ],
    ids=["inativa", "action_id-divergente", "action_id-ausente", "app_id-divergente", "role-com-app_id", "role-sem-app_id"],
)
def test_credencial_de_acao_recusada_e_401_sem_caso_de_uso(resposta_do_hospedeiro) -> None:
    app, duplo = _app()
    duplo.responder("ghda_recusada", resposta_do_hospedeiro)

    resposta = _borda(TestClient(app), LEITURA, "ghda_recusada")

    assert resposta.status_code == 401, resposta.text
    assert resposta.json()["error"]["code"] == "UNAUTHENTICATED"
    assert _nada_executado(app)


# -- credencial_de_acao_hospedeiro ----------------------------------------------------


def test_credencial_de_acao_hospedeiro_recusou_a_nossa_e_502_com_sinal_de_rotacao(caplog) -> None:
    app, duplo = _app()
    duplo.responder("ghda_qualquer", {"error": "unauthorized"}, status=401)

    with caplog.at_level(logging.WARNING):
        resposta = _borda(TestClient(app), LEITURA, "ghda_qualquer")

    assert resposta.status_code == 502, resposta.text
    assert resposta.json()["error"]["code"] == "CREDENCIAL_RECUSADA"
    assert any("rotacao" in r.getMessage() for r in caplog.records)
    assert len(duplo.chamadas) == 1, "sem retry"
    assert _nada_executado(app)


@pytest.mark.parametrize(
    "falha", ["5xx", "tempo-esgotado", "rede"],
)
def test_credencial_de_acao_hospedeiro_fora_do_ar_e_503(falha: str) -> None:
    app, duplo = _app()
    if falha == "5xx":
        duplo.responder("ghda_qualquer", {}, status=503)
    elif falha == "tempo-esgotado":
        duplo.erro = httpx.ReadTimeout("tempo esgotado")
    else:
        duplo.erro = httpx.ConnectError("recusada")

    resposta = _borda(TestClient(app), LEITURA, "ghda_qualquer")

    assert resposta.status_code == 503, resposta.text
    assert resposta.json()["error"]["code"] == "FUNDACAO_INDISPONIVEL"
    assert _nada_executado(app)


# -- borda_recusas ---------------------------------------------------------------------


@pytest.mark.parametrize("token", ["ghdg_grant_sintetico", "ghdg_"])
def test_borda_recusas_grant_como_portador_e_401_sem_chamar_o_hospedeiro(token: str) -> None:
    app, duplo = _app()

    resposta = _borda(TestClient(app), LEITURA, token)

    print(f"  ghdg_ na borda: {resposta.status_code} · chamadas ao duplo: {len(duplo.chamadas)}")
    assert resposta.status_code == 401
    assert resposta.json()["error"]["code"] == "UNAUTHENTICATED"
    assert duplo.chamadas == []


def test_borda_recusas_forma_errada_do_cabecalho_e_401() -> None:
    app, duplo = _app()

    resposta = TestClient(app).post(
        f"/aph/actions/{LEITURA}", json={"params": {}}, headers={"Authorization": "Basic ghda_x"}
    )

    assert resposta.status_code == 401
    assert duplo.chamadas == []


# -- orcamento_da_borda (limite de taxa) ------------------------------------------------


def test_orcamento_da_borda_rajada_de_invalidas_para_no_teto_global() -> None:
    app, duplo = _app(TOC_BORDA_TETO_GLOBAL_POR_MIN="5")
    cliente = TestClient(app)

    status = [_borda(cliente, LEITURA, f"ghda_invalida_{i}").status_code for i in range(12)]

    print(f"  rajada: 12 pedidos · chamadas ao duplo: {len(duplo.chamadas)} · 429: {status.count(429)}")
    assert len(duplo.chamadas) == 5, "o número de chamadas ao hospedeiro é o teto, não a rajada"
    assert status.count(429) == 7
    assert status[:5] == [401] * 5


def test_orcamento_da_borda_x_forwarded_for_forjado_nao_muda_a_chave() -> None:
    app, duplo = _app(TOC_BORDA_TETO_GLOBAL_POR_MIN="1000")
    cliente = TestClient(app)
    limite = app.state.composicao.federacao.limitador_por_origem.limite

    status = [
        _borda(cliente, LEITURA, f"ghda_x_{i}", **{"X-Forwarded-For": f"203.0.113.{i % 250}"}).status_code
        for i in range(limite + 3)
    ]

    print(f"  X-Forwarded-For variando: {limite + 3} pedidos · chamadas ao duplo: {len(duplo.chamadas)}")
    assert len(duplo.chamadas) == limite
    assert status[-3:] == [429, 429, 429]


# -- eco, traço, span e corte ----------------------------------------------------------


def test_credencial_de_acao_eco_zero_ghda_em_logs_spans_e_corpos(caplog) -> None:
    app, duplo = _app()
    rastreador = RastreadorFalso()
    _ligar_rastreador(app, rastreador)
    duplo.responder("ghda_ativa", credencial_de_acao(LEITURA))
    duplo.responder("ghda_inativa", {"active": False})
    duplo.responder("ghda_outra_acao", credencial_de_acao("toc.exportar_projeto"))
    duplo.responder("ghda_rotacao", {}, status=401)
    duplo.responder("ghda_5xx", {}, status=500)
    cliente = TestClient(app)

    with caplog.at_level(logging.DEBUG):
        corpos = [
            _borda(cliente, LEITURA, token).text
            for token in ("ghda_ativa", "ghda_inativa", "ghda_outra_acao", "ghda_rotacao", "ghda_5xx", "ghdg_x")
        ]
        corpos.append(_borda(cliente, "toc.inexistente", "ghda_ativa").text)

    logs = "\n".join(r.getMessage() for r in caplog.records)
    spans = repr(rastreador.spans)
    contagem = sum(texto.count("ghda_") for texto in (*corpos, logs, spans))
    print(f"  eco: {len(corpos)} corpos, {len(caplog.records)} logs, {len(rastreador.spans)} spans · 'ghda_' = {contagem}")
    assert contagem == 0


def _ligar_rastreador(app, rastreador: RastreadorFalso) -> None:
    composicao = app.state.composicao
    object.__setattr__(composicao, "rastreador", rastreador)  # a composição é imutável
    composicao.federacao.trocar_credencial._rastreador = rastreador
    composicao.federacao.propor_acao._rastreador = rastreador


def test_credencial_de_acao_traco_com_usuario_inquilino_e_acao_da_troca() -> None:
    app, duplo = _app()
    duplo.responder("ghda_ativa", credencial_de_acao(LEITURA))

    _borda(TestClient(app), LEITURA, "ghda_ativa")

    (linha,) = app.state.composicao.federacao.tracos.listar(INQUILINO)
    assert (linha.usuario_id, linha.inquilino_id, linha.action_id) == (USUARIO, INQUILINO, LEITURA)


def test_credencial_de_acao_span_com_os_dois_filhos_separados() -> None:
    app, duplo = _app()
    rastreador = RastreadorFalso()
    _ligar_rastreador(app, rastreador)
    duplo.responder("ghda_ativa", credencial_de_acao(LEITURA))

    _borda(TestClient(app), LEITURA, "ghda_ativa")

    nomes = rastreador.nomes
    assert nomes[0] == "toc.borda_de_acao", nomes
    assert "toc.troca_da_credencial" in nomes and "toc.execucao" in nomes
    assert nomes.index("toc.troca_da_credencial") < nomes.index("toc.execucao")
    borda = rastreador.spans[0]
    assert borda.atributos.get("toc.usuario_id") == USUARIO
    assert borda.atributos.get("toc.inquilino_id") == INQUILINO
    assert borda.atributos.get("toc.action_id") == LEITURA


def test_credencial_de_acao_result_cortado_em_2000_caracteres() -> None:
    app, duplo = _app()
    duplo.responder("ghda_ativa", credencial_de_acao(LEITURA))

    class ExecutorProlixo:
        def executar(self, *, action_id, args, principal):
            return ("executed", "x" * 5000)

    app.state.composicao.federacao.propor_acao._executor = ExecutorProlixo()

    resultado = _borda(TestClient(app), LEITURA, "ghda_ativa").json()["result"]

    assert len(resultado) <= 2000
    assert resultado.startswith("executed: ") and resultado.endswith("…")


# -- o provedor falso, em teste (CT-3) ---------------------------------------------------


def test_credencial_de_acao_chave_do_provedor_falso_segue_o_caminho_falso_sem_marca() -> None:
    """S-10: a marca vem do tipo do caminho, nunca do prefixo do texto."""
    registro = {
        "ghda_teste": {
            "inquilino_id": "inq-horizonte",
            "usuario_id": "usr-facilitadora",
            "capabilities": ["toc:read", "toc:write"],
        }
    }
    app = criar_app({"TOC_AMBIENTE": "teste", "TOC_IDENTIDADES_FALSAS": json.dumps(registro)})
    duplo = DuploDoHospedeiro()
    duplo.instalar(app)

    resposta = TestClient(app).post(
        "/aph/actions/toc.criar_nos",
        json={"params": {"projeto_id": "11111111-1111-4111-8111-111111111111", "nos": [{"titulo": "UDE 1", "tipo": "ude"}]}},
        headers={"Authorization": "Bearer ghda_teste"},
    )

    assert resposta.status_code == 200, resposta.text
    assert "aguardando confirmação" in resposta.json()["result"]
    assert duplo.chamadas == [], "o caminho falso não troca"


# -- borda_recusas: 403 × 404 (T-15, D-08, ADR 0019) -------------------------------------

NUVEM_SEM_ESCRITA = {"projeto_id": "11111111-1111-4111-8111-111111111111", "aresta": "A_B", "texto": "Premissa"}


def test_borda_recusas_ghda_sem_a_capability_de_acao_existente_e_403() -> None:
    app, duplo = _app()
    duplo.responder("ghda_so_leitura", credencial_de_acao("toc.suggest_assumptions", capabilities=["toc:read"]))

    resposta = _borda(TestClient(app), "toc.suggest_assumptions", "ghda_so_leitura", NUVEM_SEM_ESCRITA)

    assert resposta.status_code == 403, resposta.text
    assert resposta.json()["error"]["code"] == "UNAUTHORIZED"
    linhas = app.state.composicao.federacao.tracos.listar(INQUILINO)
    assert [t.desfecho for t in linhas] == ["denied"], "a recusa deixa traço"


@pytest.mark.parametrize("action_id", ["toc.inexistente", "toc.suggest_udes"], ids=["inexistente", "de-modulo-excluido"])
def test_borda_recusas_ghda_para_acao_fora_do_catalogo_base_e_404(action_id: str) -> None:
    app, duplo = _app()
    duplo.responder("ghda_fora", credencial_de_acao(action_id))

    resposta = _borda(TestClient(app), action_id, "ghda_fora", {})

    assert resposta.status_code == 404, resposta.text
    assert resposta.json()["error"]["code"] == "ACTION_NOT_FOUND"


def test_borda_recusas_action_id_divergente_e_401_mesmo_sem_capability() -> None:
    app, duplo = _app()
    duplo.responder("ghda_outra", credencial_de_acao("toc.exportar_projeto", capabilities=[]))

    resposta = _borda(TestClient(app), "toc.suggest_assumptions", "ghda_outra", NUVEM_SEM_ESCRITA)

    assert resposta.status_code == 401, resposta.text


def test_borda_recusas_o_catalogo_continua_por_ausencia_e_a_sessao_continua_404() -> None:
    from .hospedeiro_duplo import grant_ativo

    app, duplo = _app()
    duplo.responder("ghdg_so_leitura", {**grant_ativo(), "capabilities": ["toc:read"]})
    cliente = TestClient(app)
    sessao = cliente.post("/toc/embarque", json={"token": "ghdg_so_leitura"}).json()["sessao"]

    catalogo = cliente.get("/aph/catalog", headers={"Authorization": f"Bearer {sessao}"}).json()
    pela_sessao = _borda(cliente, "toc.suggest_assumptions", sessao, NUVEM_SEM_ESCRITA)

    assert "toc.suggest_assumptions" not in {a["action_id"] for a in catalogo}
    assert pela_sessao.status_code == 404, pela_sessao.text
    assert pela_sessao.json()["error"]["code"] == "ACTION_NOT_FOUND"


def test_orcamento_do_embarque_rajada_anonima_para_no_teto_global() -> None:
    """Cauda do 013 (TAIL:security, MÉDIA): `POST /toc/embarque` é anônimo e chama a
    introspecção do hospedeiro; sem teto, quem chama amplifica chamadas ao hospedeiro e
    esgota threads. O mesmo teto global da borda `ghda_` vale aqui."""
    app, duplo = _app(TOC_BORDA_TETO_GLOBAL_POR_MIN="5")
    cliente = TestClient(app)

    status = [
        cliente.post("/toc/embarque", json={"token": f"ghdg_invalido_{i}"}).status_code
        for i in range(12)
    ]

    print(f"  embarque: 12 pedidos · chamadas ao duplo: {len(duplo.chamadas)} · 429: {status.count(429)}")
    assert len(duplo.chamadas) == 5, "o número de introspecções é o teto, não a rajada"
    assert status.count(429) == 7
    assert 429 not in status[:5]
