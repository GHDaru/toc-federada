#!/usr/bin/env bash
# check-evidencia-colada.sh — a regra R1 virada portão executável.
#
# R1 diz: "nunca transcreva um ✓: copie a linha que o script imprimiu". Ela protege o
# momento em que o número ENTRA no documento — e não protege nada depois disso. Um número
# colado com honestidade em março é uma afirmação falsa em setembro se o artefato que ele
# conta cresceu, e o documento continua parecendo evidência: tem bloco de código, tem
# cifrão, tem saída. É a pior espécie de mentira num repositório que promete "prove, não
# declare", porque veste a roupa da prova.
#
# Três achados de um crítico independente, todos deste tipo, motivaram este portão:
#
#   1. `apps/api/README.md` colava `40 passed, 786 deselected` — o mesmo comando devolve
#      hoje `42 passed, 797 deselected`;
#   2. o CHANGELOG anunciava `33 capturas` — `find docs/jornadas/capturas -name '*.png'`
#      devolve 36;
#   3. `docs/produto/visao.md` colava `0` para quatro buscas na linhagem TOC-Builder —
#      hoje devolvem 122, 212, 33 e 53, porque `tocbuilderv3/node_modules/` passou a
#      existir na máquina e as buscas não o excluíam. Aqui a AFIRMAÇÃO continuava certa
#      (a linhagem não tem instrumentação) e o COMANDO tinha deixado de ser a testemunha
#      dela — que é o caso mais traiçoeiro dos três.
#
# ## O que ele mede
#
# `scripts/evidencia-colada.json` é um registro de afirmações. Cada afirmação tem um
# COMANDO que produz um valor e a lista dos lugares onde esse valor está colado, com o
# MOLDE literal em que ele aparece. O portão roda o comando e exige o molde, já preenchido,
# dentro do arquivo. Número que saiu do lugar derruba o portão.
#
# ## O que ele NÃO mede — limite declarado, não escondido
#
# Ele não varre o repositório atrás de números; ele confere os que o registro declara.
# Um número não registrado não é conferido, e o portão diz quantos registrou — quem lê
# sabe o tamanho do que foi examinado (regra R2). Saída cara ou instável (uma suíte de
# 839 testes, um tempo em segundos, um identificador universal sorteado a cada corrida)
# fica de fora de propósito: o registro é para o que é reproduzível e barato, e o que
# muda a cada execução tem de estar DITO ao lado da saída, no documento.
#
# ## Afirmação sobre repositório de fora: "não mensurável aqui" não é "número errado"
#
# Algumas afirmações contam coisas de FORA deste repositório (a linhagem TOC-Builder, lida
# na máquina de quem mediu). Na CI esses diretórios não existem, e o comando, em vez de
# falhar, devolvia `0` — o `grep` reclama no stderr e o `wc -l` conta zero linhas (CI
# 47552904398). Resultado duplo e errado: o `16` colado aparecia como "número que saiu do
# lugar", e as quatro afirmações de valor `0` passavam verdes sobre diretório nenhum.
# Insumo ausente não é número errado — e muito menos número certo.
#
# Por isso a afirmação que lê fora daqui DECLARA seus `insumos` (caminhos absolutos de
# fora do repositório). Se algum não existe, ela não roda: sai como "não mensurável aqui",
# com o insumo que faltou, e a contagem vai na linha do denominador (R2) — quem lê vê que
# ela NÃO foi conferida. Com os insumos presentes, ela é conferida como qualquer outra.
# Insumo dentro do repositório é recusado: arquivo nosso ausente é falha, não ausência.
#
# Uso:  scripts/check-evidencia-colada.sh [raiz]     (padrão: a raiz do repositório)
# Prova de que reprova: as sabotagens de `scripts/tests/run-sabotagem.sh`.
set -uo pipefail
RAIZ="${1:-$(cd "$(dirname "$0")/.." && pwd)}"
cd "$RAIZ" || { echo "✗ raiz inexistente: $RAIZ" >&2; exit 2; }

python3 - <<'PY'
import json
import os
import subprocess
import sys

REGISTRO = "scripts/evidencia-colada.json"

print("── Evidência colada: o comando ainda devolve o número que o documento afirma (R1) ──")

if not os.path.exists(REGISTRO):
    print(f"\n✗ {REGISTRO} não existe — sem registro o portão não examinaria nada.")
    sys.exit(1)

try:
    registro = json.load(open(REGISTRO, encoding="utf-8"))
except json.JSONDecodeError as erro:
    print(f"\n✗ {REGISTRO} não é JSON válido: {erro}")
    sys.exit(1)

afirmacoes = registro.get("afirmacoes")
if not isinstance(afirmacoes, list) or not afirmacoes:
    print(f"\n✗ {REGISTRO} não declara nenhuma afirmação — um portão sem entrada é um portão desligado.")
    sys.exit(1)

problemas = []
ocorrencias = 0
comandos_ok = 0
nao_mensuraveis = []   # (id, primeiro insumo ausente)
RAIZ_ABS = os.path.realpath(os.getcwd())
arquivos = set()
vistos = set()

for i, af in enumerate(afirmacoes):
    ident = af.get("id") or f"(afirmação #{i + 1} sem id)"
    if ident in vistos:
        problemas.append(f"{ident}: id repetido — dois registros com o mesmo nome escondem qual falhou")
    vistos.add(ident)

    comando = af.get("comando")
    esperado = af.get("esperado")
    if not comando:
        problemas.append(f"{ident}: sem `comando` — afirmação sem comando não é evidência, é declaração")
        continue
    if not isinstance(esperado, list) or not esperado:
        problemas.append(
            f"{ident}: sem `esperado` — um registro que não aponta nenhum documento passaria "
            "sempre, e um portão que passa sempre não é portão"
        )
        continue

    insumos = af.get("insumos")
    if insumos is not None:
        if not isinstance(insumos, list) or not insumos:
            problemas.append(
                f"{ident}: `insumos` declarado e vazio — ou a afirmação lê fora daqui e diz "
                "o quê, ou não declara o campo"
            )
            continue
        def _dentro_do_repositorio(caminho):
            try:
                alvo = os.path.realpath(os.path.join(RAIZ_ABS, caminho))
                return os.path.commonpath([RAIZ_ABS, alvo]) == RAIZ_ABS
            except ValueError:  # outra unidade de disco (Windows): fora, por definição
                return False
        dentro = [c for c in insumos if _dentro_do_repositorio(c)]
        if dentro:
            problemas.append(
                f"{ident}: insumo dentro do repositório ({', '.join(dentro)}) — `insumos` é "
                "para o que fica FORA daqui; arquivo nosso ausente é falha, não ausência"
            )
            continue
        ausentes = [c for c in insumos if not os.path.exists(c)]
        # Insumo ausente tira a afirmação da conferência; então ele tem de ser o que o
        # comando lê de fato. Sem esta amarra, declarar um caminho fictício calava qualquer
        # afirmação interna (revisão fresca do 013, achado R1).
        soltos = [
            c for c in ausentes
            if (os.path.basename(c.rstrip("/\\")) or c) not in comando
        ]
        if soltos:
            problemas.append(
                f"{ident}: insumo ausente que não aparece no comando ({', '.join(soltos)}) — "
                "um insumo que o comando não lê não pode tirar a afirmação da conferência"
            )
            continue
        if ausentes:
            nao_mensuraveis.append((ident, ausentes[0]))
            continue

    processo = subprocess.run(
        ["bash", "-c", comando], capture_output=True, text=True
    )
    if processo.returncode != 0:
        problemas.append(
            f"{ident}: o comando saiu {processo.returncode} — "
            f"`{comando}`\n      {processo.stderr.strip()[:200]}"
        )
        continue
    valor = processo.stdout.strip()
    if valor == "":
        problemas.append(f"{ident}: o comando não imprimiu nada — `{comando}`")
        continue
    comandos_ok += 1

    for alvo in esperado:
        arquivo = alvo.get("arquivo")
        molde = alvo.get("molde")
        if not arquivo or molde is None:
            problemas.append(f"{ident}: entrada de `esperado` sem `arquivo` ou `molde`")
            continue
        if "{v}" not in molde:
            problemas.append(
                f"{ident} → {arquivo}: o molde não contém `{{v}}` — um molde sem o valor "
                "casaria mesmo com o número errado"
            )
            continue
        if not os.path.exists(arquivo):
            problemas.append(f"{ident} → {arquivo}: o arquivo citado não existe")
            continue
        arquivos.add(arquivo)
        ocorrencias += 1
        texto = open(arquivo, encoding="utf-8").read()
        procurado = molde.replace("{v}", valor)
        if procurado not in texto:
            # Diz o que o documento traz no lugar, quando dá para saber: o molde com
            # qualquer outro valor é a pista mais útil que este portão pode dar.
            prefixo, _, sufixo = molde.partition("{v}")
            achado = ""
            if prefixo and prefixo in texto:
                inicio = texto.index(prefixo) + len(prefixo)
                fim = texto.find(sufixo, inicio) if sufixo else inicio + 40
                if fim > inicio:
                    achado = f" — o documento traz {texto[inicio:fim][:60]!r}"
            problemas.append(
                f"{ident} → {arquivo}: o comando devolve {valor!r} e o documento não traz "
                f"o molde preenchido com ele{achado}\n"
                f"      comando: {comando}\n"
                f"      molde:   {molde!r}"
            )

print(f"  afirmações registradas: {len(afirmacoes)}  ·  comandos executados com sucesso: {comandos_ok}/{len(afirmacoes)}"
      f"  ·  não mensuráveis aqui (insumo externo ausente): {len(nao_mensuraveis)}")
print(f"  ocorrências conferidas: {ocorrencias}  ·  arquivos alcançados: {len(arquivos)}")
print("  limite declarado: confere o que o registro declara; número não registrado não é conferido")
for ident, ausente in nao_mensuraveis:
    print(f"  ∅ {ident}: NÃO conferida — insumo ausente nesta máquina: {ausente}")

if problemas:
    print()
    for p in problemas:
        print(f"  ✗ {p}")
    print(f"\n✗ {len(problemas)} problema(s): saída colada que o comando não reproduz mais.")
    sys.exit(1)

print(
    f"\n✓ as {comandos_ok} afirmações mensuráveis aqui foram re-executadas e as {ocorrencias}"
    "\n  ocorrências coladas nos documentos batem com o que os comandos devolvem hoje."
    + (
        f"\n  {len(nao_mensuraveis)} afirmação(ões) NÃO foram conferidas (insumo externo "
        "ausente, listadas acima) — este verde não fala por elas."
        if nao_mensuraveis else ""
    )
)
PY
