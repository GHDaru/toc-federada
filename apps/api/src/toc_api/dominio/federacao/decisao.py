"""A decisão humana sobre uma proposta, e a confirmação do hospedeiro (spec 013, ADR 0018).

Siglas, uma vez: **APH** — Aplicação ↔ Harness · **JSON** — *JavaScript Object Notation* ·
**SHA-256** — Secure Hash Algorithm de 256 bits · **ADR** — Architecture Decision Record.

Três objetos de valor e uma função pura (`data-model.md` §1.2, §1.3 e §1.5):

- `ConfirmacaoDoHospedeiro` — a prova, nascida **só** da troca da credencial de ação, de que
  uma pessoa confirmou a ação no hospedeiro. O único lugar do serviço que a constrói é o caso
  de uso `TrocarCredencialDeAcao`, e uma aptidão conta os construtores por árvore sintática.
- `ViaDaDecisao` e `DecisaoHumana` — quem decidiu e por onde. A via `hospedeiro` só nasce de
  `DecisaoHumana.do_hospedeiro`, que confere o **tipo** do argumento: um booleano, um texto ou
  um dicionário com a mesma forma são recusados. É isto que faz a marca vir do tipo do
  caminho, e não do texto do token (RF-52).
- `json_canonico` / `sha256_dos_parametros` — a definição única do hash dos parâmetros que o
  traço grava e que a chave de repetição da borda usa.

Nada aqui guarda nome nem e-mail: só identificadores opacos (ADR 0006).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Mapping

from ..erros import ErroDeDominio
from .esquema import ArgumentosInvalidos


class DecisaoRecusada(ErroDeDominio):
    """A decisão não pode ser construída: decisor vazio, ou via sem a prova que a exige."""


@dataclass(frozen=True, slots=True)
class ConfirmacaoDoHospedeiro:
    """A troca provou que esta pessoa, neste inquilino, confirmou **esta** ação no hospedeiro.

    `repr` só com identificadores opacos — nada de dado de pessoa (ADR 0006).
    """

    decisor_id: str
    inquilino_id: str
    action_id: str

    def __post_init__(self) -> None:
        if not self.decisor_id or not self.inquilino_id or not self.action_id:
            raise DecisaoRecusada(
                "confirmação do hospedeiro sem decisor, inquilino ou ação — a troca não "
                "provou nada"
            )


class ViaDaDecisao(str, Enum):
    HOSPEDEIRO = "hospedeiro"
    INTERFACE = "interface"


# O selo que só os dois construtores de classe conhecem. Não é segredo — é a forma de dizer,
# em código, que `DecisaoHumana(...)` direto não dá a via `hospedeiro` (invariante I-2).
_SELO = object()


@dataclass(frozen=True, slots=True)
class DecisaoHumana:
    decisor_id: str
    via: ViaDaDecisao
    _selo: object = field(default=None, compare=False, repr=False)

    def __post_init__(self) -> None:
        if not self.decisor_id:
            raise DecisaoRecusada("decisão humana sem decisor")
        if not isinstance(self.via, ViaDaDecisao):
            raise DecisaoRecusada(f"via {self.via!r} fora do vocabulário {[v.value for v in ViaDaDecisao]}")
        if self.via is ViaDaDecisao.HOSPEDEIRO and self._selo is not _SELO:
            raise DecisaoRecusada(
                "a via `hospedeiro` só nasce de `DecisaoHumana.do_hospedeiro`, com uma "
                "`ConfirmacaoDoHospedeiro` (I-2)"
            )

    def __copy__(self) -> "DecisaoHumana":
        return self

    def __deepcopy__(self, memo: dict) -> "DecisaoHumana":
        # Imutável: a cópia é ela mesma — e o selo da via `hospedeiro` sobrevive ao duplo em
        # memória, que devolve `deepcopy` do agregado.
        return self

    @classmethod
    def do_hospedeiro(cls, confirmacao: ConfirmacaoDoHospedeiro) -> "DecisaoHumana":
        if not isinstance(confirmacao, ConfirmacaoDoHospedeiro):
            raise DecisaoRecusada(
                "a decisão pelo hospedeiro exige uma `ConfirmacaoDoHospedeiro` — recebido "
                f"{type(confirmacao).__name__}"
            )
        return cls(decisor_id=confirmacao.decisor_id, via=ViaDaDecisao.HOSPEDEIRO, _selo=_SELO)

    @classmethod
    def na_interface(cls, decisor_id: str) -> "DecisaoHumana":
        return cls(decisor_id=decisor_id, via=ViaDaDecisao.INTERFACE)

    @classmethod
    def reidratada(cls, decisor_id: str, via: str) -> "DecisaoHumana":
        """Só para o adaptador de persistência: a decisão já foi provada quando foi gravada."""
        return cls(decisor_id=decisor_id, via=ViaDaDecisao(via), _selo=_SELO)


def _sem_governanca(args: Mapping[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in args.items() if not (k.startswith("__") and k.endswith("__"))}


def json_canonico(args: Mapping[str, Any]) -> str:
    """A forma canônica dos parâmetros (`data-model.md` §1.5): uma definição só."""
    return json.dumps(
        _sem_governanca(args), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )


def sha256_dos_parametros(args: Mapping[str, Any]) -> str:
    return hashlib.sha256(json_canonico(args).encode("utf-8")).hexdigest()


PREFIXO_DA_CHAVE_DO_HOSPEDEIRO = "hospedeiro:"


def chave_de_repeticao(
    *,
    inquilino_id: str,
    usuario_id: str,
    action_id: str,
    args: Mapping[str, Any],
    instante: datetime,
    janela: timedelta,
) -> str:
    """A chave de idempotência derivada da opção A (ADR 0018, decisão 6; contrato da borda §6).

    `hospedeiro:` + SHA-256 de `inquilino|usuário|action_id|JSON canônico|⌊instante ÷ janela⌋`.
    O prefixo é reservado: nenhum cliente o produz **porque** `exigir_chave_do_cliente` o
    recusa nas duas rotas de decisão (Cauda do 013, chave plantada); a mesma pessoa pedindo a mesma
    ação com os mesmos parâmetros na mesma janela produz a mesma chave, e o índice único do
    ADR 0011 garante uma execução por chave. Quem consulta a janela anterior passa
    `instante - janela`.
    """
    segundos = int(janela.total_seconds())
    if segundos <= 0:
        raise DecisaoRecusada("janela de repetição tem de ser positiva")
    indice = int(instante.timestamp()) // segundos
    material = "|".join((inquilino_id, usuario_id, action_id, json_canonico(args), str(indice)))
    return PREFIXO_DA_CHAVE_DO_HOSPEDEIRO + hashlib.sha256(material.encode("utf-8")).hexdigest()


def exigir_chave_do_cliente(idempotency_key: str | None) -> None:
    """A chave que vem do cliente não pode ter o prefixo reservado ao hospedeiro.

    Sem esta recusa, um usuário calcula a `chave_de_repeticao` da próxima ação de outro,
    confirma uma proposta **sua** com ela, e a ação do outro, confirmada no hospedeiro,
    é deduplicada para o desfecho alheio sem executar (Cauda do 013, TAIL:security).
    """
    if idempotency_key and idempotency_key.startswith(PREFIXO_DA_CHAVE_DO_HOSPEDEIRO):
        raise ArgumentosInvalidos(
            "idempotency_key",
            f"o prefixo {PREFIXO_DA_CHAVE_DO_HOSPEDEIRO!r} é reservado às chaves derivadas "
            "da confirmação do hospedeiro",
        )
