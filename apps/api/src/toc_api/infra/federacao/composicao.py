"""A composição da federação — um lugar só monta a fronteira inteira.

Siglas, uma vez: **APH** — Aplicação ↔ Harness · **TTL** — *Time To Live* (tempo de vida) ·
**HTTP** — *HyperText Transfer Protocol* · **ARA** — Árvore da Realidade Atual.

Existe pelo mesmo motivo da `Composicao` do `http/app.py`: a borda é o único lugar
autorizado a conhecer as quatro camadas, e concentrar a montagem num objeto torna óbvio o
que a fronteira precisa para funcionar. Um caso de uso que passe a exigir uma porta nova
quebra **aqui**, na composição, e não numa rota em produção.

A escolha do adaptador de introspecção segue a regra da admissão: **com** os parâmetros do
§B.4, o adaptador é o de verdade (HTTP servidor a servidor); **sem** eles, o serviço está
em modo de desenvolvimento e não há introspecção nenhuma — toda sessão é anônima, e o
catálogo composto é vazio. Fail-closed também no modo de desenvolvimento: nunca existe um
"principal de mentira" com capabilities.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from ...aplicacao.federacao.acoes import DecidirProposta, ProporAcao
from ...aplicacao.federacao.catalogo import ComporCatalogo
from ...aplicacao.federacao.consultar_traco import ConsultarTraco
from ...aplicacao.federacao.identidade import EstabelecerIdentidade
from ...aplicacao.federacao.troca import TrocarCredencialDeAcao
from ...aplicacao.politica import PoliticaDeAutorizacao, PoliticaPorCapability
from ...dominio.federacao.admissao import Admissao
from ...dominio.federacao.catalogo import Catalogo
from ...dominio.federacao.telas import RegistroDeTelas
from ...dominio.portas import Rastreador, Relogio, RepositorioDeARA, RepositorioDeProjetos
from .estimador import EstimadorDeLatenciaEmMemoria
from .executor import ExecutorDoCatalogo
from .introspeccao import IntrospeccaoHttp
from .limitador import LimitadorDeTaxa
from .memoria import (
    IdentificadoresUuid,
    RegistroDeSessoesDeAplicacao,
    RepositorioDePropostasEmMemoria,
    RepositorioDeSessoesEmMemoria,
    RepositorioDeTracoEmMemoria,
)
from .motor_local import MotorDeConversaLocal
from .repositorio_sql import RepositorioDePropostasSQL, RepositorioDeTracoSQL

# TTL da proposta em `awaiting_approval` (DÚVIDA 2 da spec 006, proposta a aprovar no gate):
# dez minutos — tempo de ler um lote de oito com calma sem deixar gate pendurado.
TTL_DA_PROPOSTA = timedelta(minutes=10)


class IntrospeccaoAusente:
    """Modo de desenvolvimento: não há fundação, logo não há identidade — e ponto.

    Ela levanta em vez de devolver um principal de mentira, porque um principal de mentira
    com capabilities seria exatamente a "janela de acesso sem dono" que a RF-10 fecha.
    """

    def trocar_grant(self, grant: str):  # noqa: ANN201
        from ...dominio.federacao.principal import IntrospeccaoInvalida

        raise IntrospeccaoInvalida(
            "FUNDACAO_INDISPONIVEL",
            "serviço em modo de desenvolvimento (sem parâmetros de admissão do §B.4): "
            "não há introspecção configurada, então não há identidade",
        )

    def trocar_credencial_de_acao(  # noqa: ANN201
        self, credencial: str, *, action_id: str, app_id: str, tempo_limite: float
    ):
        """Sem admissão não há hospedeiro com quem trocar — a credencial de ação não vale."""
        from ...dominio.federacao.principal import IntrospeccaoInvalida

        raise IntrospeccaoInvalida(
            "FUNDACAO_INDISPONIVEL",
            "serviço sem parâmetros de admissão do §B.4: não há troca da credencial de ação",
        )


@dataclass
class ComposicaoDaFederacao:
    """Tudo o que a superfície APH precisa, montado uma vez."""

    catalogo: Catalogo
    registro_de_telas: RegistroDeTelas
    sessoes: RepositorioDeSessoesEmMemoria
    propostas: Any
    tracos: Any
    identificadores: IdentificadoresUuid
    motor: MotorDeConversaLocal
    limitador: LimitadorDeTaxa
    estabelecer_identidade: EstabelecerIdentidade
    trocar_credencial: TrocarCredencialDeAcao
    compor_catalogo: ComporCatalogo
    propor_acao: ProporAcao
    decidir_proposta: DecidirProposta
    consultar_traco: ConsultarTraco
    sessoes_de_aplicacao: Any
    intervalo_do_turno: float
    # A borda da credencial de ação (spec 013, D-10 e D-11): o teto global de trocas e o
    # limite por origem de rede vêm ANTES da troca; o por inquilino (`limitador`), depois.
    limitador_global: LimitadorDeTaxa
    limitador_por_origem: LimitadorDeTaxa
    prazo_da_borda_s: float
    janela_de_repeticao_s: int
    turnos: dict[str, Any] = field(default_factory=dict)


def compor_federacao(
    *,
    rastreador: Rastreador,
    relogio: Relogio,
    projetos: RepositorioDeProjetos,
    aras: RepositorioDeARA | None,
    admissao: Admissao | None,
    nuvens: Any | None = None,
    motor_de_geracao: Any | None = None,
    intervalo_do_turno: float,
    motor_do_banco: Any | None = None,
    politica: PoliticaDeAutorizacao | None = None,
    propostas=None,
    tracos=None,
    tempo_limite_da_troca: float,
    catalogo: Catalogo,
    registro_de_telas: RegistroDeTelas,
    prazo_da_borda_s: float = 4.0,
    p95_inicial_s: float = 1.0,
    janela_de_repeticao_s: int = 60,
    teto_global_de_trocas: int = 120,
) -> ComposicaoDaFederacao:
    """Monta a fronteira com o catálogo e o registro de telas **recebidos**, sem padrão (D-28).

    Os dois chegam recortados pela superfície de produção (`catalogo_da_superficie` e
    `registro_da_superficie`), e o MESMO objeto vai a todo lugar que os usa: o executor, os
    casos de uso, `ComporCatalogo` e a sanitização do snapshot. Um padrão aqui seria o
    caminho para o catálogo inteiro voltar à produção sem ninguém decidir.
    """
    introspeccao = (
        IntrospeccaoHttp(
            url=admissao.url_de_introspeccao, credencial=admissao.credencial_da_aplicacao
        )
        if admissao is not None
        else IntrospeccaoAusente()
    )
    # A governança é persistida quando há banco — proposta e traço têm tabela e migração
    # (0004). Sem `DATABASE_URL` o serviço roda em memória, e o `/saude` já declara isso.
    if propostas is None or tracos is None:
        if motor_do_banco is not None:
            from ..persistencia.motor import criar_fabrica_de_sessao

            fabrica = criar_fabrica_de_sessao(motor_do_banco)
            propostas = propostas if propostas is not None else RepositorioDePropostasSQL(fabrica)
            tracos = tracos if tracos is not None else RepositorioDeTracoSQL(fabrica)
        else:
            propostas = propostas if propostas is not None else RepositorioDePropostasEmMemoria()
            tracos = tracos if tracos is not None else RepositorioDeTracoEmMemoria()
    identificadores = IdentificadoresUuid()
    executor = ExecutorDoCatalogo(
        rastreador=rastreador,
        projetos=projetos,
        aras=aras,
        # O mesmo adaptador atende as três portas (M1, M2 e M3); o domínio continua com
        # três, que é o que impede a assinatura do núcleo de mencionar premissa e injeção.
        nuvens=nuvens if nuvens is not None else aras,
        # E as três portas do M4 (ARF, APR e AT). O mesmo adaptador atende as seis; o
        # domínio continua com seis, que é o que impede a assinatura do núcleo de
        # mencionar ramo negativo, par obstáculo↔objetivo e ficha de passo.
        arvores=aras,
        # E a porta do M6 (spec 009). O mesmo adaptador atende as sete; o domínio continua
        # com sete, que é o que impede a assinatura do núcleo de mencionar ciclo de
        # focalização, restrição e decisão herdada.
        focalizacoes=aras,
        motor_de_geracao=motor_de_geracao,
        relogio=relogio,
        # Sem padrão no executor desde a T-36, e o recorte chega aqui desde a T-47 (D-28):
        # o mesmo objeto que os casos de uso usam.
        catalogo=catalogo,
    )
    comum = dict(
        rastreador=rastreador,
        catalogo=catalogo,
        propostas=propostas,
        tracos=tracos,
        executor=executor,
        relogio=relogio,
        identificadores=identificadores,
        politica=politica or PoliticaPorCapability(),
        ttl=TTL_DA_PROPOSTA,
    )
    return ComposicaoDaFederacao(
        catalogo=catalogo,
        registro_de_telas=registro_de_telas,
        sessoes=RepositorioDeSessoesEmMemoria(),
        propostas=propostas,
        tracos=tracos,
        identificadores=identificadores,
        motor=MotorDeConversaLocal(),
        limitador=LimitadorDeTaxa(),
        estabelecer_identidade=EstabelecerIdentidade(
            rastreador=rastreador,
            introspeccao=introspeccao,
            relogio=relogio,
            app_id=admissao.app_id if admissao is not None else "",
        ),
        # A troca da credencial de ação (D-07): o mesmo adaptador de introspecção, o
        # tempo-limite configurado (1,5 s por padrão, RNF-02) e o `APP_ID` da admissão.
        trocar_credencial=TrocarCredencialDeAcao(
            rastreador=rastreador,
            introspeccao=introspeccao,
            app_id=admissao.app_id if admissao is not None else "",
            tempo_limite=tempo_limite_da_troca,
        ),
        compor_catalogo=ComporCatalogo(rastreador=rastreador, catalogo=catalogo),
        propor_acao=ProporAcao(
            **comum,
            estimador=EstimadorDeLatenciaEmMemoria(p95_inicial=p95_inicial_s),
            janela_de_repeticao=timedelta(seconds=janela_de_repeticao_s),
        ),
        decidir_proposta=DecidirProposta(**comum),
        consultar_traco=ConsultarTraco(
            rastreador=rastreador, tracos=tracos, politica=politica or PoliticaPorCapability()
        ),
        sessoes_de_aplicacao=RegistroDeSessoesDeAplicacao(),
        intervalo_do_turno=intervalo_do_turno,
        limitador_global=LimitadorDeTaxa(limite=teto_global_de_trocas, janela_s=60.0),
        limitador_por_origem=LimitadorDeTaxa(),
        prazo_da_borda_s=prazo_da_borda_s,
        janela_de_repeticao_s=janela_de_repeticao_s,
    )
