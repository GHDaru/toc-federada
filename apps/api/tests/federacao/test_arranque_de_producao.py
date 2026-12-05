"""A fábrica de produção recusa subir com o que é de mentira (spec 013, RF-08; plano D-03, D-27).

Siglas, uma vez: **RF** — requisito funcional da spec 013 · **APH** — Aplicação ↔ Harness.

`toc_api.http.arranque:aplicacao` é o único arranque de produção (ADR 0020). Ela já recusava
subir sem os parâmetros de admissão; o ciclo 013 acrescenta a recusa do **provedor falso de
identidade**, que aceita o token público deste repositório. A detecção é pelo **tipo**
montado, nunca pelo valor de `TOC_AMBIENTE`: o falso pode nascer por mais de um caminho
(o padrão de desenvolvimento, o registro `TOC_IDENTIDADES_FALSAS` em `teste`), e uma
conferência do valor da variável deixaria passar o caminho que ela não lista (sabotagem S-05).

Os testes de subprocesso provam o que importa: o **processo** morre, com código diferente de
zero e o código de recusa na última linha do log, antes de existir servidor. Valores de
admissão fictícios; personas fictícias (ADR 0006).
"""
from __future__ import annotations

import dataclasses
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from toc_api.http.app import compor
from toc_api.http.arranque import CODIGO_DE_SAIDA_DA_RECUSA, recusar_identidade_falsa
from toc_api.infra.identidade.falso import (
    PERSONA_DE_DESENVOLVIMENTO,
    ProvedorDeIdentidadeFalso,
    ProvedorQueNegaTudo,
)

RAIZ_DO_SERVICO = Path(__file__).resolve().parents[2]

ADMISSAO_FICTICIA = {
    "HOST_ORIGIN": "https://plataforma.exemplo",
    "HOST_BASE_URL": "https://api.plataforma.exemplo",
    "APP_ID": "toc",
    "EMBED_URL": "https://toc-federada.exemplo/embarcado?embarcado=1",
    "TOC_APP_CREDENTIAL": "ghd_credencial_sintetica",
    "DATABASE_URL": "postgresql+psycopg://toc@banco.exemplo/toc_federada",
}

REGISTRO_FALSO_VALIDO = json.dumps(
    {
        "tok-teste-facilitadora": {
            "inquilino_id": "inq-horizonte",
            "usuario_id": "usr-facilitadora",
            "capabilities": ["toc:read", "toc:write"],
        }
    }
)

#: Sobe a fábrica de produção de verdade, como o uvicorn faria (`--factory`), e só ela.
SUBIR_A_FABRICA = "from toc_api.http.arranque import aplicacao; aplicacao()"


def _subir(ambiente: dict[str, str]) -> subprocess.CompletedProcess[str]:
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "PYTHONPATH": str(RAIZ_DO_SERVICO / "src"),
        # O log de recusa tem acento; sem isto, no Windows o filho escreve na página de código
        # do console e a leitura em UTF-8 do pai perde o `stderr` inteiro (medido: `None`).
        "PYTHONIOENCODING": "utf-8",
    }
    # No Windows o interpretador não inicia sem SYSTEMROOT; no Linux a variável não existe.
    if "SYSTEMROOT" in os.environ:
        env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
    return subprocess.run(
        [sys.executable, "-c", SUBIR_A_FABRICA],
        cwd=RAIZ_DO_SERVICO,
        env={**env, **ambiente},
        capture_output=True,
        text=True,
        timeout=120,
    )


def _ultima_linha(executado: subprocess.CompletedProcess[str]) -> dict:
    return json.loads(executado.stderr.strip().splitlines()[-1])


def test_arranque_recusa_falso_do_padrao_de_desenvolvimento() -> None:
    executado = _subir({**ADMISSAO_FICTICIA, "TOC_AMBIENTE": "desenvolvimento"})

    assert executado.returncode != 0, executado.stdout + executado.stderr
    assert executado.returncode == CODIGO_DE_SAIDA_DA_RECUSA
    ultima = _ultima_linha(executado)
    assert ultima["codigo"] == "ARRANQUE_IDENTIDADE_FALSA"
    assert ultima["identidade"] == "ProvedorDeIdentidadeFalso"
    # O log de recusa não carrega segredo (RNF-05, P7).
    assert "ghd_credencial_sintetica" not in executado.stderr


def test_arranque_recusa_falso_montado_pelo_registro_em_teste() -> None:
    """O outro caminho do falso: registro legível com `TOC_AMBIENTE=teste` (S-05)."""
    executado = _subir(
        {
            **ADMISSAO_FICTICIA,
            "TOC_AMBIENTE": "teste",
            "TOC_IDENTIDADES_FALSAS": REGISTRO_FALSO_VALIDO,
        }
    )

    assert executado.returncode == CODIGO_DE_SAIDA_DA_RECUSA, executado.stderr
    assert _ultima_linha(executado)["codigo"] == "ARRANQUE_IDENTIDADE_FALSA"


def test_arranque_recusa_falso_pelo_tipo_e_nao_pela_variavel() -> None:
    """A conferência olha o objeto montado: um falso numa composição de `producao` é recusado."""
    composicao = compor({**ADMISSAO_FICTICIA, "TOC_AMBIENTE": "producao"})
    assert isinstance(composicao.identidade, ProvedorQueNegaTudo)
    token, persona = PERSONA_DE_DESENVOLVIMENTO
    com_falso = dataclasses.replace(composicao, identidade=ProvedorDeIdentidadeFalso({token: persona}))
    saida = io.StringIO()

    with pytest.raises(SystemExit) as saiu:
        recusar_identidade_falsa(com_falso, saida)

    assert saiu.value.code == CODIGO_DE_SAIDA_DA_RECUSA
    assert json.loads(saida.getvalue().strip().splitlines()[-1])["codigo"] == "ARRANQUE_IDENTIDADE_FALSA"


def test_arranque_aceita_o_provedor_que_nega_mesmo_com_ambiente_de_mentira() -> None:
    """E o inverso: o que nega tudo passa pela conferência de identidade, qualquer que seja a variável."""
    composicao = compor({**ADMISSAO_FICTICIA, "TOC_AMBIENTE": "desenvolvimento"})
    sem_falso = dataclasses.replace(composicao, identidade=ProvedorQueNegaTudo())
    saida = io.StringIO()

    recusar_identidade_falsa(sem_falso, saida)

    assert saida.getvalue() == ""


# -- D-27 (condição S1 do gate-plan-013): a fábrica recusa a superfície completa --------


@pytest.mark.parametrize("ambiente", ["teste", "desenvolvimento"])
def test_arranque_recusa_superficie_completa(ambiente: str) -> None:
    """Registro de identidades ilegível: a identidade é a que nega tudo, e a superfície é a completa.

    A conferência de tipo (T-08) passa — não há falso montado —, e quem recusa é a
    conferência de superfície: com `TOC_AMBIENTE` de desenvolvimento ou teste, a fábrica de
    produção montaria os módulos reprovados, qualquer que seja o provedor.
    """
    executado = _subir(
        {
            **ADMISSAO_FICTICIA,
            "TOC_AMBIENTE": ambiente,
            "TOC_IDENTIDADES_FALSAS": "{inválido",
        }
    )

    assert executado.returncode != 0, executado.stdout + executado.stderr
    assert executado.returncode == CODIGO_DE_SAIDA_DA_RECUSA
    ultima = _ultima_linha(executado)
    assert ultima["codigo"] == "ARRANQUE_SUPERFICIE_COMPLETA"
    assert ultima["superficie"] == "completa"


def test_arranque_recusa_superficie_completa_depois_da_identidade() -> None:
    """A ordem é declarada: com o falso montado, a recusa que aparece é a de identidade."""
    executado = _subir({**ADMISSAO_FICTICIA, "TOC_AMBIENTE": "teste", "TOC_IDENTIDADES_FALSAS": REGISTRO_FALSO_VALIDO})

    assert executado.returncode == CODIGO_DE_SAIDA_DA_RECUSA
    assert _ultima_linha(executado)["codigo"] == "ARRANQUE_IDENTIDADE_FALSA"


def test_arranque_aceita_a_superficie_restrita_em_producao() -> None:
    executado = _subir({**ADMISSAO_FICTICIA, "TOC_AMBIENTE": "producao"})

    assert executado.returncode == 0, executado.stderr
    assert "arranque_recusado" not in executado.stderr
