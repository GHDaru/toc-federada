"""T-20 e T-21 (spec 013, D-04; contrato de descritores §2): Dockerfile, `.dockerignore` e `railway.json`.

Siglas: **CI** — integração contínua · **JSON** — *JavaScript Object Notation*.

A parte estrutural, que roda em qualquer máquina: as regras do §2.1 lidas do Dockerfile e do
`.dockerignore`, e o `railway.json` lido como JSON (é o `jq` da DoD 9, em Python). O que só a
imagem prova — `docker run` sem variáveis → 78 e `ADMISSAO_`; com o provedor falso →
`ARRANQUE_IDENTIDADE_FALSA`; a varredura do sistema de arquivos — roda no job `imagem` da CI
(`.github/workflows/ci.yml`), que não existe sem `docker` (a máquina desta bateria não tem).
"""
from __future__ import annotations

import fnmatch
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
API = RAIZ / "apps" / "api"
INICIO = "toc_api.http.arranque:aplicacao"


def _instrucoes(dockerfile: Path) -> list[tuple[str, str]]:
    linhas: list[tuple[str, str]] = []
    for bruta in dockerfile.read_text(encoding="utf-8").splitlines():
        linha = bruta.strip()
        if not linha or linha.startswith("#"):
            continue
        comando, _, resto = linha.partition(" ")
        linhas.append((comando.upper(), resto))
    return linhas


def test_dockerfile_segue_as_regras_do_contrato() -> None:
    instrucoes = _instrucoes(API / "Dockerfile")
    texto = "\n".join(f"{c} {r}" for c, r in instrucoes)

    bases = [r for c, r in instrucoes if c == "FROM"]
    assert bases and all(re.match(r"python:3\.1[1-9][\w.-]*-slim", b) for b in bases), bases
    assert "uv sync --frozen --no-dev" in texto
    usuario = [r for c, r in instrucoes if c == "USER"]
    assert usuario and usuario[-1] not in {"root", "0"}, "a imagem roda sem privilégio"
    (comando,) = [r for c, r in instrucoes if c == "CMD"]
    assert "exec uvicorn --factory" in comando and INICIO in comando and "--workers 1" in comando
    assert "${PORT:-8000}" in comando
    assert "criar_app" not in texto
    assert "alembic" not in texto, "nenhuma migração no arranque"


def test_dockerfile_nao_copia_ambiente_para_a_imagem() -> None:
    """S-22 (a parte estrutural): nenhum COPY/ADD traz `.env*` para dentro da imagem."""
    for comando, resto in _instrucoes(API / "Dockerfile"):
        if comando in {"COPY", "ADD"}:
            assert ".env" not in resto, f"{comando} {resto}"


def test_dockerignore_exclui_ambiente_testes_e_caches() -> None:
    padroes = [
        linha.strip()
        for linha in (API / ".dockerignore").read_text(encoding="utf-8").splitlines()
        if linha.strip() and not linha.startswith("#")
    ]
    excluidos = {".env", ".env.example", ".env.local", ".venv", "tests", "dados.db", ".pytest_cache"}
    for nome in excluidos:
        assert any(fnmatch.fnmatch(nome, p.rstrip("/")) for p in padroes if not p.startswith("!")), nome
    assert not any(p.startswith("!") and ".env" in p for p in padroes), "nenhuma exceção reabre o .env"


def test_railway_json_com_uma_replica_um_worker_e_saude() -> None:
    railway = json.loads((RAIZ / "railway.json").read_text(encoding="utf-8"))

    assert railway["build"] == {"builder": "DOCKERFILE", "dockerfilePath": "apps/api/Dockerfile"}
    implantacao = railway["deploy"]
    assert implantacao["numReplicas"] == 1
    assert implantacao["healthcheckPath"] == "/saude"
    assert INICIO in implantacao["startCommand"] and "--workers 1" in implantacao["startCommand"]
    assert "criar_app" not in implantacao["startCommand"]
    assert implantacao["startCommand"].startswith('sh -c "exec ')
    assert implantacao["restartPolicyType"] == "ON_FAILURE"
    assert implantacao["restartPolicyMaxRetries"] <= 3


def test_railway_e_dockerfile_iniciam_igual() -> None:
    (comando,) = [r for c, r in _instrucoes(API / "Dockerfile") if c == "CMD"]
    inicio = json.loads((RAIZ / "railway.json").read_text(encoding="utf-8"))["deploy"]["startCommand"]

    assert json.loads(comando) == ["sh", "-c", inicio[len('sh -c "') : -1]]


def _fecho_de_producao(lock: dict) -> set[str]:
    """Os pacotes que `uv sync --frozen --no-dev` instala: o fecho das dependências do projeto
    (com os extras pedidos), sem o grupo `dev`. É o que a imagem tem, e nada mais."""
    pacotes = {p["name"]: p for p in lock["package"]}
    fecho: set[str] = set()
    pendentes: list[tuple[str, tuple[str, ...]]] = [
        (d["name"], tuple(d.get("extra", ()))) for d in pacotes["toc-api"]["dependencies"]
    ]
    while pendentes:
        nome, extras = pendentes.pop()
        pacote = pacotes[nome]
        if nome not in fecho:
            fecho.add(nome)
            pendentes += [(d["name"], tuple(d.get("extra", ()))) for d in pacote.get("dependencies", [])]
        for extra in extras:
            pendentes += [
                (d["name"], tuple(d.get("extra", ())))
                for d in pacote.get("optional-dependencies", {}).get(extra, [])
            ]
    return fecho


def test_todo_import_de_terceiro_do_servico_esta_no_grupo_de_producao() -> None:
    """Guarda do defeito da CI 47497171399: `httpx` importado em `infra/federacao/introspeccao.py`
    estava só no grupo `dev`, e a imagem (`--no-dev`) caía com `ModuleNotFoundError` em vez de
    recusar com 78. Todo import absoluto de terceiro sob `src/` precisa de uma distribuição no
    fecho de produção do `uv.lock`."""
    import ast
    import sys
    import tomllib
    from importlib.metadata import packages_distributions

    lock = tomllib.loads((API / "uv.lock").read_text(encoding="utf-8"))
    fecho = _fecho_de_producao(lock)
    distribuicoes = packages_distributions()
    normaliza = lambda n: re.sub(r"[-_.]+", "-", n).lower()  # noqa: E731

    faltando: dict[str, str] = {}
    for arquivo in sorted((API / "src").rglob("*.py")):
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
        for no in ast.walk(arvore):
            if isinstance(no, ast.Import):
                nomes = [a.name for a in no.names]
            elif isinstance(no, ast.ImportFrom) and no.level == 0 and no.module:
                nomes = [no.module]
            else:
                continue
            for nome in nomes:
                topo = nome.split(".")[0]
                if topo in sys.stdlib_module_names or topo in {"toc_api", "__future__"}:
                    continue
                donos = {normaliza(d) for d in distribuicoes.get(topo, [])}
                if not donos & fecho:
                    faltando[topo] = str(arquivo.relative_to(API))
    assert not faltando, f"import de terceiro fora do grupo de produção: {faltando}"


def test_nada_do_que_a_imagem_copia_tem_forma_de_segredo() -> None:
    """A varredura do job `imagem` (RF-14, DoD 9), rodada aqui sobre o que o Dockerfile copia
    para `/app` (`pyproject.toml`, `uv.lock`, `src/`). Mesmas expressões da CI: quem achou o
    exemplo `usuario:senha@` de uma docstring foi a CI 47503758601; isto o acha antes do push."""
    formas = {
        "credencial": re.compile(r"ghd_[A-Za-z0-9_-]{20,}"),
        "cadeia com senha": re.compile(r"postgres(ql)?(\+[a-z]+)?://[^/@ ]+:[^/@ ]+@"),
    }
    copiados = [API / "pyproject.toml", API / "uv.lock", *(API / "src").rglob("*.py")]
    achados = [
        f"{nome}: {arquivo.relative_to(API).as_posix()}"
        for arquivo in copiados
        for nome, forma in formas.items()
        if forma.search(arquivo.read_text(encoding="utf-8"))
    ]
    assert not achados, achados
