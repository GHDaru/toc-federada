"""T-24 (spec 013, D-13, RF-25..RF-27; contrato do manifesto §5 e §6): o serviço como fonte única.

Siglas: **ADR** — Architecture Decision Record · **RF** — requisito funcional da spec 013.

`paridade_de_telas`: o registro do serviço e o da interface (exportado pelo Vitest, em
`apps/web/src/telas/registro-exportado.json`) têm as mesmas telas e, em cada uma, o mesmo
conjunto de campos `ai_visible`; e a lista de exclusão é **derivada** da superfície de
produção — uma entrada por tela dos módulos excluídos, com o motivo do módulo. O teste
imprime as quatro contagens (R2): serviço 17, interface 17, manifesto 7, excluídas 10.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from toc_api.dominio.federacao.manifesto import lista_de_exclusao
from toc_api.dominio.federacao.superficie import (
    SUPERFICIE_RESTRITA,
    registro_da_superficie,
)
from toc_api.dominio.federacao.telas import REGISTRO_DE_TELAS

RAIZ = Path(__file__).resolve().parents[4]
EXPORTADO = RAIZ / "apps" / "web" / "src" / "telas" / "registro-exportado.json"
COMANDO = "cd apps/web && TOC_EXPORTAR_TELAS=1 npx vitest run src/telas/exportar.test.ts"

EXCLUSAO_ESPERADA = {
    "toc.lixeira": "módulo nucleo_generico excluído: ciclo 004 reprovado (ADR 0022)",
    "toc.ara": "módulo ara excluído: ciclo 005 reprovado (ADR 0022)",
    "toc.arf_canvas": "módulo arvores excluído: ciclo 008 reprovado (ADR 0022)",
    "toc.apr_canvas": "módulo arvores excluído: ciclo 008 reprovado (ADR 0022)",
    "toc.apr_sequencia": "módulo arvores excluído: ciclo 008 reprovado (ADR 0022)",
    "toc.at_canvas": "módulo arvores excluído: ciclo 008 reprovado (ADR 0022)",
    "toc.cadeia": "módulo cadeia excluído: ciclo 008 reprovado (ADR 0022)",
    "toc.foco_jornada": "módulo focalizacao excluído: ciclo 009 reprovado (ADR 0022)",
    "toc.foco_passo": "módulo focalizacao excluído: ciclo 009 reprovado (ADR 0022)",
    "toc.foco_linha_do_tempo": "módulo focalizacao excluído: ciclo 009 reprovado (ADR 0022)",
}


def _do_servico() -> dict[str, list[str]]:
    return {
        t.id: sorted(c.name for c in t.campos if c.ai_visible) for t in REGISTRO_DE_TELAS.telas
    }


def _da_interface() -> dict[str, list[str]]:
    if not EXPORTADO.exists():
        pytest.fail(f"registro da interface não exportado: rode `{COMANDO}`", pytrace=False)
    return {t["id"]: t["ai_visible"] for t in json.loads(EXPORTADO.read_text(encoding="utf-8"))}


def test_paridade_de_telas_servico_e_interface_iguais() -> None:
    servico, interface = _do_servico(), _da_interface()
    no_manifesto = len(registro_da_superficie(SUPERFICIE_RESTRITA).telas)
    excluidas = lista_de_exclusao(SUPERFICIE_RESTRITA)
    print(
        f"  telas no serviço: {len(servico)} · na interface: {len(interface)} · "
        f"no manifesto: {no_manifesto} · excluídas com motivo: {len(excluidas)}"
    )

    assert sorted(servico) == sorted(interface), (
        f"só no serviço: {sorted(set(servico) - set(interface))} · "
        f"só na interface: {sorted(set(interface) - set(servico))}"
    )
    divergentes = {i: (servico[i], interface[i]) for i in servico if servico[i] != interface[i]}
    assert divergentes == {}, f"campos ai_visible divergentes: {divergentes}"
    assert (len(servico), len(interface), no_manifesto, len(excluidas)) == (17, 17, 7, 10)
    assert no_manifesto + len(excluidas) == len(servico)


def test_paridade_de_telas_a_nuvem_esta_no_servico_com_campo_visivel() -> None:
    nuvem = REGISTRO_DE_TELAS.procurar("toc.nuvem")

    assert nuvem is not None, "toc.nuvem ausente do registro do serviço"
    assert any(c.ai_visible for c in nuvem.campos)


def test_paridade_de_telas_lista_de_exclusao_derivada_da_superficie() -> None:
    excluidas = lista_de_exclusao(SUPERFICIE_RESTRITA)

    assert excluidas == EXCLUSAO_ESPERADA
    assert set(excluidas) <= {t.id for t in REGISTRO_DE_TELAS.telas}
    assert all(motivo.strip() for motivo in excluidas.values())
