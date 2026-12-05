"""T-11 (spec 013, D-07; contrato da troca §3): as conferências puras da resposta da troca.

Siglas: **APH** — Aplicação ↔ Harness · **RF** — requisito funcional da spec 013.

`conferir_resposta_da_troca` roda ANTES da mesma `principal_de_introspeccao` de sempre (um
construtor só de identidade): `role` recusado **sempre** (RF-31, mesmo sem `app_id`; hoje
`principal.py` só o recusa com `app_id`), `action_id` presente e igual ao do caminho (RF-30),
`app_id` presente e igual ao da admissão (RF-51). Os códigos `TROCA_*` vivem em log e span;
na resposta HTTP todos viram o mesmo 401. Usuário e inquilino fictícios (ADR 0006).
"""
from __future__ import annotations

import pytest

from toc_api.dominio.federacao.principal import (
    IntrospeccaoInvalida,
    conferir_resposta_da_troca,
)

ACAO = "toc.suggest_assumptions"
APP = "toc"
ATIVA = {
    "active": True,
    "user": {"id": "u-horizonte-01", "name": "Facilitadora TOC", "email": "facilitadora@exemplo.invalid"},
    "tenant_id": "instituicao-horizonte",
    "capabilities": ["toc:read"],
    "app_id": APP,
    "action_id": ACAO,
    "expires_at": "2026-09-05T12:05:00Z",
}


def _sem(chave: str) -> dict:
    return {k: v for k, v in ATIVA.items() if k != chave}


def test_troca_ativa_valida_passa_e_nasce_o_principal() -> None:
    principal = conferir_resposta_da_troca(ATIVA, action_id=ACAO, app_id=APP)

    assert principal.usuario_id == "u-horizonte-01"
    assert principal.inquilino_id == "instituicao-horizonte"
    assert [c.valor for c in principal.capabilities] == ["toc:read"]


@pytest.mark.parametrize(
    ("resposta", "codigo"),
    [
        ({"active": False}, "GRANT_INATIVO"),
        ({**_sem("app_id"), "role": "admin"}, "TROCA_COM_ROLE"),
        ({**ATIVA, "role": "admin"}, "TROCA_COM_ROLE"),
        ({**ATIVA, "action_id": "toc.generate_conflict_cloud"}, "TROCA_ACAO_DIVERGENTE"),
        (_sem("action_id"), "TROCA_ACAO_AUSENTE"),
        ({**ATIVA, "app_id": "outra-app"}, "TROCA_APP_DIVERGENTE"),
        (_sem("app_id"), "TROCA_APP_DIVERGENTE"),
        ({**ATIVA, "user": {"name": "sem id"}}, "INTROSPECCAO_SEM_USUARIO"),
        (_sem("tenant_id"), "INTROSPECCAO_SEM_TENANT"),
        (_sem("capabilities"), "INTROSPECCAO_SEM_CAPABILITIES"),
    ],
    ids=[
        "inativa",
        "role-sem-app_id",
        "role-com-app_id",
        "action_id-divergente",
        "action_id-ausente",
        "app_id-divergente",
        "app_id-ausente",
        "sem-user.id",
        "sem-tenant_id",
        "sem-capabilities",
    ],
)
def test_troca_recusada_com_o_codigo_de_dominio(resposta: dict, codigo: str) -> None:
    with pytest.raises(IntrospeccaoInvalida) as erro:
        conferir_resposta_da_troca(resposta, action_id=ACAO, app_id=APP)

    assert erro.value.codigo == codigo


def test_troca_action_id_vem_antes_da_capability() -> None:
    """Credencial de outra ação é 401 mesmo sem capability nenhuma (ADR 0019)."""
    with pytest.raises(IntrospeccaoInvalida) as erro:
        conferir_resposta_da_troca(
            {**ATIVA, "capabilities": [], "action_id": "toc.outra"}, action_id=ACAO, app_id=APP
        )

    assert erro.value.codigo == "TROCA_ACAO_DIVERGENTE"


def test_troca_nao_guarda_nome_nem_email_no_repr() -> None:
    principal = conferir_resposta_da_troca(ATIVA, action_id=ACAO, app_id=APP)

    assert "facilitadora@" not in repr(principal)
    assert "Facilitadora TOC" not in repr(principal)
