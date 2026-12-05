"""O teste de ponta do catálogo de produção (spec 013, DoD 30; T-36, fechado pela T-47).

Siglas, uma vez: **APH** — Aplicação ↔ Harness · **ARA** — Árvore da Realidade Atual.

**Nasce vermelho, de propósito.** A T-36 recorta o catálogo e o despacho (as funções de
`superficie.py` e o executor sem catálogo padrão); quem passa o recorte à composição da
federação é a T-47 (D-28, a única linha de `http/app.py` que a fatia C toca). Até lá,
`GET /aph/catalog` na superfície restrita continua compondo o `CATALOGO_TOC` inteiro, e
este teste mostra isso. A metade da borda (`POST /aph/actions/toc.suggest_udes` com a
`ghda_` trocada → 404 `ACTION_NOT_FOUND`) entra com a troca, na T-14, que tem este mesmo
teste de ponta no aceite.

Personas fictícias (ADR 0006).
"""
from __future__ import annotations

from fastapi.testclient import TestClient

from toc_api.dominio.federacao.superficie import SUPERFICIE_RESTRITA
from toc_api.http.app import criar_app
from toc_api.infra.identidade.falso import PERSONA_DE_DESENVOLVIMENTO

_, PERSONA = PERSONA_DE_DESENVOLVIMENTO
#: Um portador válido na superfície restrita, onde o provedor de identidade nega tudo: uma
#: sessão de embarque aberta direto no registro, como `POST /toc/embarque` abriria.
SESSAO = "sessao-de-embarque-sintetica"


def test_catalogo_de_producao_ponta_aph_catalog_sem_acao_de_modulo_excluido() -> None:
    app = criar_app({"TOC_AMBIENTE": "producao"})
    app.state.composicao.federacao.sessoes_de_aplicacao.abrir(SESSAO, PERSONA)
    cliente = TestClient(app)
    cliente.headers["Authorization"] = f"Bearer {SESSAO}"

    resposta = cliente.get("/aph/catalog")

    assert resposta.status_code == 200
    servidas = {acao["action_id"] for acao in resposta.json()}
    assert servidas, "o catálogo composto veio vazio — o teste não mediu nada"
    assert servidas <= SUPERFICIE_RESTRITA.acoes, (
        f"ações de módulo excluído no catálogo de produção: {sorted(servidas - SUPERFICIE_RESTRITA.acoes)}"
    )


def test_catalogo_de_producao_ponta_borda_acao_excluida_com_ghda_trocada_e_404() -> None:
    """A metade da borda (T-14): a ghda_ trocada para uma ação de módulo excluído → 404.

    A troca passa (o hospedeiro emitiu a credencial para `toc.suggest_udes`), e é o catálogo
    base de produção que não tem a ação: inexistente, logo 404 `ACTION_NOT_FOUND` (D-08).
    """
    from .hospedeiro_duplo import DuploDoHospedeiro, credencial_de_acao

    app = criar_app({"TOC_AMBIENTE": "producao"})
    duplo = DuploDoHospedeiro()
    duplo.instalar(app)
    duplo.responder("ghda_para_a_ara", credencial_de_acao("toc.suggest_udes"))

    resposta = TestClient(app).post(
        "/aph/actions/toc.suggest_udes",
        json={"params": {"projeto_id": "11111111-1111-4111-8111-111111111111", "udes": []}},
        headers={"Authorization": "Bearer ghda_para_a_ara"},
    )

    assert duplo.chamadas == ["ghda_para_a_ara"], "a troca aconteceu"
    assert resposta.status_code == 404, resposta.text
    assert resposta.json()["error"]["code"] == "ACTION_NOT_FOUND"
