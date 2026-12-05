#!/usr/bin/env bash
# run-sabotagem.sh — the second law of `verifiable-dod`: a check that nothing can make fail
# is not a check. Every gate of this project is run twice — once against a VALID fixture
# (it must pass) and once per declared sabotage (it must fail, and fail for the right
# reason).
#
# Por que as duas metades: um portão que reprova tudo é tão inútil quanto um que aprova
# tudo, e a irmã `gestaodeprioridades` já pagou pelas duas pontas — quatro portões verdes
# que não olhavam para o que se supunha que olhassem (regra R2), e um portão que respondia
# verde sobre 43 links enquanto o arquivo citado não existia (regra R4). Por isso aqui:
#
#   1. **Base verde** — cada fixture em `scripts/tests/sabotagem/<portão>/` é uma entrada
#      VÁLIDA mínima. Se o portão reprovar a base, ele não sabe reconhecer o certo.
#   2. **Sabotagem vermelha, e vermelha pelo motivo declarado** — cada mutação é uma linha
#      da tabela abaixo, com o **trecho que a saída tem de conter**. Só "saiu ≠ 0" não
#      basta: um portão pode reprovar por acidente (um caminho errado, um arquivo faltando)
#      e o teste passaria sem nada ter sido provado. Exigir o motivo é o que impede a suíte
#      de ser leniente.
#
# A mutação nunca toca o repositório: cada execução copia o fixture para um diretório
# temporário e sabota a cópia (`mktemp -d`, apagado no fim).
#
# Uso:  scripts/tests/run-sabotagem.sh [-v]      (-v mostra a saída de cada execução)
set -uo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
FIXTURES="$RAIZ/scripts/tests/sabotagem"
VERBOSE=0
[[ "${1:-}" == "-v" ]] && VERBOSE=1

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# ── as bases válidas ────────────────────────────────────────────────────────────
# portão · fixture (par por linha)
BASES=(
  "scripts/check-caminhos.sh"       "caminhos"
  "scripts/check-adrs-sucessao.sh"  "adrs-sucessao"
  "scripts/check-rounds.sh"         "rounds"
  "scripts/check-specs.sh"          "specs"
  "scripts/check-vazamento.sh"      "vazamento"
  "scripts/check-jornadas.sh"       "jornadas"
  "scripts/check-raiz-do-agregado.sh" "raiz-do-agregado"
  "scripts/check-trava-otimista.sh"   "trava-otimista"
  "scripts/check-trava-da-proposta.sh" "trava-da-proposta"
  "scripts/check-evidencia-colada.sh" "evidencia-colada"
  "scripts/check-i18n.sh"             "i18n"
  "scripts/check-documentacao.sh"     "documentacao"
  "scripts/check-acao-de-catalogo.sh" "acao-de-catalogo"
  "scripts/check-versao-do-agregado.sh" "versao-do-agregado"
)

# ── as sabotagens ───────────────────────────────────────────────────────────────
# Cinco campos por sabotagem, nesta ordem:
#   portão · fixture · nome · mutação (roda com cwd = cópia) · trecho exigido na saída
SABOTAGENS=(
  # --- check-caminhos.sh (regra R4) ---
  "scripts/check-caminhos.sh" "caminhos" "caminho-nosso-inexistente"
  "sed -i 's,docs/produto/visao.md,docs/produto/inexistente.md,' docs/jornada.md"
  "caminho(s) citado(s) que não existem"

  "scripts/check-caminhos.sh" "caminhos" "isencao-nao-declarada"
  "sed -i 's,gestaodeprioridades/docs/produto/rounds.md,repo-desconhecido/docs/rounds.md,' docs/jornada.md"
  "caminho(s) citado(s) que não existem"

  # A isenção por prefixo `apps/` era um falso verde: `apps/api/` e `apps/web/` são a
  # aplicação INTEIRA deste repositório, e o portão nunca conferia nenhuma delas. Esta
  # sabotagem é a prova de que a isenção deixou de existir em bloco.
  "scripts/check-caminhos.sh" "caminhos" "caminho-da-aplicacao-inexistente"
  "sed -i 's,apps/api/src/toc_api/http/app.py,apps/api/src/toc_api/http/inexistente.py,' docs/jornada.md"
  "caminho(s) citado(s) que não existem"

  # --- check-adrs-sucessao.sh (regra R5) ---
  "scripts/check-adrs-sucessao.sh" "adrs-sucessao" "antigo-sem-superseded-by"
  "sed -i 's,^- \*\*Status\*\*:.*,- **Status**: Aceita,' docs/adr/0001-decisao-base.md"
  'não declara "Superseded by" nomeando 0002'

  "scripts/check-adrs-sucessao.sh" "adrs-sucessao" "sem-campo-principios-tocados"
  "sed -i '/Princípios tocados/d' docs/adr/0002-decisao-que-sucede.md"
  'não declara o campo "- **Princípios tocados**:"'

  "scripts/check-adrs-sucessao.sh" "adrs-sucessao" "sem-campo-sucede"
  "sed -i '/^- \*\*Sucede\*\*:/d' docs/adr/0002-decisao-que-sucede.md"
  'não declara o campo "- **Sucede**:"'

  "scripts/check-adrs-sucessao.sh" "adrs-sucessao" "fora-do-registro-jsonl"
  "sed -i '/adr-0002/d' docs/records/decisoes.jsonl"
  "não tem linha em docs/records/decisoes.jsonl"

  "scripts/check-adrs-sucessao.sh" "adrs-sucessao" "fora-do-indice"
  "sed -i '/0002-decisao-que-sucede.md/d' docs/adr/README.md"
  "não tem linha em docs/adr/README.md"

  "scripts/check-adrs-sucessao.sh" "adrs-sucessao" "sucede-adr-inexistente"
  "sed -i 's,\*\*Sucede\*\*: ADR 0001,**Sucede**: ADR 0009,' docs/adr/0002-decisao-que-sucede.md"
  "declara suceder o ADR 0009, que não existe"

  # --- check-rounds.sh ---
  "scripts/check-rounds.sh" "rounds" "campo-obrigatorio-ausente"
  "sed -i '/Aptidão executável/d' docs/produto/rounds.md"
  'não declara o campo obrigatório "- **Aptidão executável**:"'

  "scripts/check-rounds.sh" "rounds" "dependencia-circular"
  "sed -i 's,\*\*Depende de\*\*: nenhum,**Depende de**: 003,' docs/produto/rounds.md"
  "ciclo de dependência entre rounds"

  "scripts/check-rounds.sh" "rounds" "dependencia-inexistente"
  "sed -i 's,\*\*Depende de\*\*: 002,**Depende de**: 099,' docs/produto/rounds.md"
  "depende do round 099, que não tem seção"

  "scripts/check-rounds.sh" "rounds" "defeito-sem-destino"
  "sed -i '/^- \*\*D-02 · /d' docs/produto/rounds.md"
  "não foi alocado a round algum"

  "scripts/check-rounds.sh" "rounds" "defeito-em-dois-destinos"
  "sed -i 's,\*\*Defeitos\*\*: nenhum,**Defeitos**: **D-01** outra vez — nenhum,' docs/produto/rounds.md"
  "está alocado em 2 lugares"

  # --- check-specs.sh ---
  "scripts/check-specs.sh" "specs" "artefato-do-ciclo-ausente"
  "rm specs/004-modulo-sintetico/qa-report.md"
  "falta qa-report.md"

  "scripts/check-specs.sh" "specs" "secao-obrigatoria-renomeada"
  "sed -i 's,^## Fontes$,## Referências,' specs/004-modulo-sintetico/spec.md"
  'falta a seção obrigatória "## Fontes"'

  "scripts/check-specs.sh" "specs" "sem-requisito-de-interface"
  "sed -i '/^RI-01:/d' specs/004-modulo-sintetico/spec.md"
  "nenhum RI- (requisito de interface)"

  "scripts/check-specs.sh" "specs" "sem-status"
  "sed -i '/^- \*\*Status\*\*:/d' specs/004-modulo-sintetico/spec.md"
  'não declara "- **Status**:"'

  "scripts/check-specs.sh" "specs" "dod-sem-coluna-de-verificacao"
  "sed -i 's,Verificação executável,Observação,' specs/004-modulo-sintetico/spec.md"
  'a DoD não tem a coluna "Verificação executável"'

  "scripts/check-specs.sh" "specs" "plano-com-uma-tabela-so"
  "sed -i 's,^### Project Constitution Check.*,### Conformidade do projeto,' specs/004-modulo-sintetico/plan.md"
  'esperava 1 cabeçalho "Project Constitution Check"'

  "scripts/check-specs.sh" "specs" "linha-de-principio-vazia"
  "sed -i 's,^. P4. TDD .*,| P4. TDD | ✅ |,' specs/004-modulo-sintetico/plan.md"
  "célula de conformidade vazia"

  "scripts/check-specs.sh" "specs" "artefato-condicional-nao-declarado"
  "sed -i 's,ART:checklist=no,decidido adiante,' specs/004-modulo-sintetico/plan.md"
  'não declara `ART:checklist='

  "scripts/check-specs.sh" "specs" "cauda-incompleta"
  "sed -i 's,TAIL:mutation,revisão por mutação,' specs/004-modulo-sintetico/tasks.md"
  'não carrega `TAIL:mutation`'

  # A régua de prontidão (DoR — Definition of Ready, definição de pronto para começar) do
  # ADR 0004 §5. A mutação apaga as LINHAS da tabela de critérios de aceite e deixa o
  # cabeçalho: a spec continua passando no piso mecânico (a coluna "Verificação
  # executável" segue lá) e cai só na nota, por Testabilidade — que é exatamente a
  # divergência que a régua existe para pegar.
  "scripts/check-specs.sh" "specs" "dod-sem-linha-executavel-cai-na-regua"
  "sed -i '/^| [0-9]\+ | /d' specs/004-modulo-sintetico/spec.md"
  "dimensão mais baixa: Testabilidade"

  # --- check-vazamento.sh (RNF-03 · ADR 0006) ---
  # As quatro mutações plantam um vazamento DE VERDADE numa cópia da base válida. Os nomes
  # são inventados (verificado contra a base da irmã: nenhum token em comum) e o caminho é
  # o da base real, que só aqui aparece fora de um bloco de documentação. Cada linha que
  # carrega o dado plantado traz o marcador que a isenta do próprio portão — e o marcador
  # só isenta dentro de scripts/tests/.
  "scripts/check-vazamento.sh" "vazamento" "vazamento-nome-de-pessoa-em-campo-de-pessoa"
  "echo '{ \"id\": \"T-08\", \"responsavel\": \"Marina Solano\", \"texto\": \"Fechar o relatorio mensal de faturamento\", \"data_conclusao\": \"2026-05-09\" }' >> docs/produto/dados/base-sintetica.json"  # SABOTAGEM-SINTETICA — dado fictício plantado de propósito nesta linha
  "[V1] docs/produto/dados/base-sintetica.json"

  "scripts/check-vazamento.sh" "vazamento" "vazamento-nome-de-pessoa-em-coluna-de-tabela"
  "sed -i 's,| Participante |,| Otavio Brandao |,' docs/produto/jornada.md"  # SABOTAGEM-SINTETICA — dado fictício plantado de propósito nesta linha
  "[V1] docs/produto/jornada.md"

  "scripts/check-vazamento.sh" "vazamento" "vazamento-registro-no-formato-da-base-da-irma"
  "echo '{ \"id\": \"T-07\", \"texto\": \"Revisar o plano de aulas\", \"responsavel\": \"P-01\", \"data_inclusao\": \"2026-03-02\", \"data_conclusao\": \"2026-04-11\", \"duracao_real\": 40 }' >> docs/produto/dados/base-sintetica.json"  # SABOTAGEM-SINTETICA — dado fictício plantado de propósito nesta linha
  "[V2] docs/produto/dados/base-sintetica.json"

  "scripts/check-vazamento.sh" "vazamento" "vazamento-base-real-lida-por-codigo"
  "sed -i 's,docs/produto/dados/base-sintetica.json,/home/user/gestaodeprioridades/prototipo/dados/fixture.json,' scripts/gera-base.py"  # SABOTAGEM-SINTETICA — dado fictício plantado de propósito nesta linha
  "[V3] scripts/gera-base.py"

  # --- check-jornadas.sh (P6 · Iron Law da skill `living-journey`) ---
  # As cinco mutações atacam uma invariante cada. A quarta é a que a própria skill chama
  # de "o passo que todo mundo esquece": capturas novas com heurística velha.
  "scripts/check-jornadas.sh" "jornadas" "jornada-captura-orfa"
  "cp docs/jornadas/capturas/001-jornada-sintetica/01-tela.png docs/jornadas/capturas/001-jornada-sintetica/02-ninguem-cita.png"
  "J1 captura órfã"

  "scripts/check-jornadas.sh" "jornadas" "jornada-imagem-citada-inexistente"
  "rm docs/jornadas/capturas/001-jornada-sintetica/01-tela.png"
  "J2 imagem citada e inexistente"

  "scripts/check-jornadas.sh" "jornadas" "jornada-sem-heuristica-datada"
  "sed -i 's,^## Avaliação heurística — 2026-09-06$,## Avaliação heurística,' docs/jornadas/001-jornada-sintetica.md"
  "J3 001-jornada-sintetica.md: sem seção"

  "scripts/check-jornadas.sh" "jornadas" "jornada-heuristica-mais-velha-que-a-captura"
  "sed -i 's,^## Avaliação heurística — 2026-09-06$,## Avaliação heurística — 2026-08-01,' docs/jornadas/001-jornada-sintetica.md"
  "é ANTERIOR às capturas"

  "scripts/check-jornadas.sh" "jornadas" "jornada-sem-comando-de-regeneracao"
  "sed -i '/capturar-telas.mjs/d' docs/jornadas/001-jornada-sintetica.md"
  "J4 001-jornada-sintetica.md: não declara o comando"

  # --- check-raiz-do-agregado.sh (DDD · operação só pela raiz do agregado) ---
  # As três mutações reabrem, cada uma à sua maneira, a porta dos fundos que o crítico
  # achou: uma camada de fora pegando a chave do núcleo, uma mutação de grafo que perde a
  # guarda, e uma ferramenta que deixa de se registrar como raiz.
  "scripts/check-raiz-do-agregado.sh" "raiz-do-agregado" "chave-da-raiz-vazando-para-a-aplicacao"
  "sed -i 's,return projeto.adicionar_no,with projeto.sob_a_raiz() as n: return n.adicionar_no,' apps/api/src/toc_api/aplicacao/grafo.py"
  "alcançado fora de dominio/"

  "scripts/check-raiz-do-agregado.sh" "raiz-do-agregado" "mutacao-de-grafo-sem-guarda"
  "sed -i 's,self._exigir_raiz(.excluir_aresta.),pass,' apps/api/src/toc_api/dominio/projeto.py"
  "mutação de grafo sem guarda de raiz: excluir_aresta"

  "scripts/check-raiz-do-agregado.sh" "raiz-do-agregado" "ferramenta-que-nao-registra-a-raiz"
  "sed -i '/^registrar_raiz_de_ferramenta(FERRAMENTA_NC/d' apps/api/src/toc_api/dominio/nuvem.py"
  "esperava ao menos duas raízes registradas"

  # --- check-trava-otimista.sh (perda de atualização) ---
  # Cada mutação reabre UMA peça da correção — e cada peça sozinha já devolve a perda de
  # atualização inteira, que foi medida em 20 escritas concorrentes aceitas e 1 nó no
  # banco. A quarta é a que separa fechar a CLASSE de fechar o caso: a trava continua no
  # M1 (Núcleo de Diagramas Lógicos) e some da Nuvem de Conflito, que grava pelo MESMO
  # adaptador.
  "scripts/check-trava-otimista.sh" "trava-otimista" "escrita-sem-where-de-versao"
  "sed -i '/tabela_projeto.c.versao == projeto.versao_lida,/d' apps/api/src/toc_api/infra/persistencia/repositorio_projetos.py"
  "grava sem condicionar à versão lida"

  "scripts/check-trava-otimista.sh" "trava-otimista" "reidratacao-sem-versao-lida"
  "sed -i '/projeto.versao_lida = linha.versao/d' apps/api/src/toc_api/infra/persistencia/repositorio_projetos.py"
  "reidratação sem \`versao_lida\`"

  "scripts/check-trava-otimista.sh" "trava-otimista" "rowcount-ignorado"
  "sed -i 's/if resultado.rowcount == 0:/if False:/' apps/api/src/toc_api/infra/persistencia/repositorio_projetos.py"
  "não confere o \`rowcount\`"

  "scripts/check-trava-otimista.sh" "trava-otimista" "nuvem-grava-por-fora-da-trava"
  "sed -i '/def salvar_nuvem/,/confirmar_gravacao/{/_gravar_projeto(s, projeto)/d}' apps/api/src/toc_api/infra/persistencia/repositorio_projetos.py"
  "caminho de escrita que não passa pela trava: salvar_nuvem"

  "scripts/check-trava-otimista.sh" "trava-otimista" "escrita-que-nao-confirma-a-gravacao"
  "sed -i '/def salvar_ara/,/def salvar_nuvem/{/confirmar_gravacao/d}' apps/api/src/toc_api/infra/persistencia/repositorio_projetos.py"
  "não confirma a gravação: salvar_ara"

  "scripts/check-trava-otimista.sh" "trava-otimista" "duplo-em-memoria-mais-permissivo"
  "sed -i '/self._exigir_versao_lida(ara.projeto)/d' apps/api/src/toc_api/infra/persistencia/memoria.py"
  "duplo em memória é mais permissivo"

  "scripts/check-trava-otimista.sh" "trava-otimista" "codigo-fora-do-registro-do-a7"
  "sed -i '/\"VERSION_CONFLICT\": (/,+3d' apps/api/src/toc_api/dominio/federacao/wire.py"
  "fora do registro único"

  # As três abaixo nascem com o M4 (spec 008): três caminhos de escrita novos e um
  # agregado novo — a referência cruzada, que tem versão PRÓPRIA. Sem elas, o portão
  # continuaria verde sobre metade dos caminhos que ele agora conhece.
  "scripts/check-trava-otimista.sh" "trava-otimista" "arvore-de-futuro-grava-por-fora-da-trava"
  "sed -i '/def salvar_arf/,/confirmar_gravacao/{/_gravar_projeto(s, projeto)/d}' apps/api/src/toc_api/infra/persistencia/repositorio_projetos.py"
  "caminho de escrita que não passa pela trava: salvar_arf"

  "scripts/check-trava-otimista.sh" "trava-otimista" "referencia-cruzada-sem-where-de-versao"
  "sed -i '/tabela_referencia.c.versao == referencia.versao_lida,/d' apps/api/src/toc_api/infra/persistencia/repositorio_projetos.py"
  "grava sem condicionar à versão lida"

  "scripts/check-trava-otimista.sh" "trava-otimista" "duplo-em-memoria-solta-a-referencia"
  "sed -i '/self._exigir_versao_lida_da_referencia(referencia)/d' apps/api/src/toc_api/infra/persistencia/memoria.py"
  "duplo em memória é mais permissivo"

  "scripts/check-trava-otimista.sh" "trava-otimista" "409-sem-a-versao-atual"
  "sed -i '/\"versao_atual\": erro.versao_atual,/d' apps/api/src/toc_api/http/erros.py"
  "não carrega \`details.versao_atual\`"

  # --- check-trava-da-proposta.sh (o gate humano multiplicado por uma corrida) ---
  # Dez mutações, cada uma reabrindo UMA peça da correção — e cada peça sozinha devolve a
  # execução múltipla, que foi medida em oito confirmações simultâneas, 50 nós para 30
  # pedidos e oito linhas de traço para uma proposta só. A quarta é a peça central: mover a
  # reserva para DEPOIS do efeito deixa a trava intacta e inútil, porque quando a corrida
  # se resolve os 30 nós já estão no banco.
  "scripts/check-trava-da-proposta.sh" "trava-da-proposta" "proposta-gravada-sem-where-de-estado"
  "sed -i '/proposta_de_acao.c.estado == proposta.estado_lido,/d' apps/api/src/toc_api/infra/federacao/repositorio_sql.py"
  "grava a proposta sem condicionar ao estado lido"

  "scripts/check-trava-da-proposta.sh" "trava-da-proposta" "rowcount-da-proposta-ignorado"
  "sed -i 's/if resultado.rowcount == 0:/if False:/' apps/api/src/toc_api/infra/federacao/repositorio_sql.py"
  "não confere o \`rowcount\`"

  "scripts/check-trava-da-proposta.sh" "trava-da-proposta" "reidratacao-da-proposta-sem-estado-lido"
  "sed -i '/proposta.estado_lido = proposta.estado/d' apps/api/src/toc_api/infra/federacao/repositorio_sql.py"
  "reidratação sem \`estado_lido\` no adaptador SQL"

  # A peça central: a ordem. A trava continua toda lá; só o efeito passa na frente dela.
  "scripts/check-trava-da-proposta.sh" "trava-da-proposta" "efeito-antes-da-reserva"
  "python3 -c \"p='apps/api/src/toc_api/aplicacao/federacao/acoes.py';s=open(p).read();s=s.replace('        if reservar:\n            self._reservar(proposta, principal)\n','');s=s.replace('        proposta.concluir(','        self._reservar(proposta, principal)\n        proposta.concluir(');open(p,'w').write(s)\""
  "a reserva acontece DEPOIS do efeito"

  "scripts/check-trava-da-proposta.sh" "trava-da-proposta" "caso-de-uso-sem-reserva-nenhuma"
  "sed -i '/self._reservar(proposta, principal)/d' apps/api/src/toc_api/aplicacao/federacao/acoes.py"
  "não reserva a proposta antes de executar"

  "scripts/check-trava-da-proposta.sh" "trava-da-proposta" "duplo-da-proposta-sem-trava"
  "sed -i '/def _exigir_estado_lido/,+12d' apps/api/src/toc_api/infra/federacao/memoria.py"
  "duplo em memória é mais permissivo que o adaptador real"

  "scripts/check-trava-da-proposta.sh" "trava-da-proposta" "duplo-da-proposta-devolve-a-linha-guardada"
  "sed -i 's/            copia = deepcopy(achada)/            copia = achada/' apps/api/src/toc_api/infra/federacao/memoria.py"
  "devolve o objeto guardado na leitura"

  "scripts/check-trava-da-proposta.sh" "trava-da-proposta" "chave-de-idempotencia-nunca-consultada"
  "sed -i '/mesma_chave(idempotency_key)/d' apps/api/src/toc_api/aplicacao/federacao/acoes.py"
  "chave de idempotência não é consultada"

  "scripts/check-trava-da-proposta.sh" "trava-da-proposta" "indice-unico-da-chave-removido"
  "sed -i '/uq_proposta_de_acao_tenant_id_idempotency_key/d' apps/api/src/toc_api/infra/persistencia/tabelas.py"
  "sem índice único de (tenant_id, idempotency_key)"

  "scripts/check-trava-da-proposta.sh" "trava-da-proposta" "traco-deixa-de-ser-somente-acrescimo"
  "sed -i 's/            sessao.execute(insert(traco_de_execucao).values(\*\*valores))/            sessao.execute(update(traco_de_execucao).values(**valores))/' apps/api/src/toc_api/infra/federacao/repositorio_sql.py"
  "traço deixou de ser somente-acréscimo"

  # --- check-evidencia-colada.sh (regra R1 depois que o número já entrou) ---
  # As cinco primeiras mutações atacam as duas metades do portão: a saída que envelheceu (o defeito
  # que o criou) e as três formas de desligá-lo por dentro — registro sem destino, molde
  # que casaria com qualquer valor, e documento citado que não existe.
  "scripts/check-evidencia-colada.sh" "evidencia-colada" "numero-que-saiu-do-lugar"
  "sed -i 's,arquivos de dados: 3,arquivos de dados: 2,' docs/nota.md"
  "o comando devolve '3' e o documento não traz o molde"

  "scripts/check-evidencia-colada.sh" "evidencia-colada" "saida-colada-que-envelheceu"
  "sed -i 's,^conteudo um$,conteudo outro,' docs/nota.md"
  "o comando devolve 'conteudo um' e o documento não traz o molde"

  "scripts/check-evidencia-colada.sh" "evidencia-colada" "registro-sem-documento-de-destino"
  "python3 -c \"import json;p='scripts/evidencia-colada.json';r=json.load(open(p));r['afirmacoes'][0]['esperado']=[];json.dump(r,open(p,'w'))\""
  "um registro que não aponta nenhum documento passaria"

  "scripts/check-evidencia-colada.sh" "evidencia-colada" "molde-que-casa-com-qualquer-valor"
  "python3 -c \"import json;p='scripts/evidencia-colada.json';r=json.load(open(p));r['afirmacoes'][0]['esperado'][0]['molde']='arquivos de dados:';json.dump(r,open(p,'w'))\""
  "o molde não contém"

  "scripts/check-evidencia-colada.sh" "evidencia-colada" "documento-citado-e-inexistente"
  "rm docs/nota.md"
  "o arquivo citado não existe"

  # A base declara uma afirmação sobre um repositório de FORA cujo insumo não existe: ela
  # sai "não mensurável aqui", que não é número errado (CI 47552904398: a linhagem ausente
  # devolvia 0 e o portão dizia que o 16 colado "saiu do lugar" — e as quatro afirmações
  # de valor 0 passavam em silêncio, sobre diretório nenhum). As duas mutações provam que
  # a declaração não vira porta dos fundos: com o insumo presente o número volta a ser
  # conferido, e insumo dentro do repositório não é externo — arquivo nosso ausente é falha.
  "scripts/check-evidencia-colada.sh" "evidencia-colada" "insumo-externo-presente-e-numero-errado"
  "python3 -c \"import json;p='scripts/evidencia-colada.json';r=json.load(open(p));a=r['afirmacoes'][2];a['insumos']=['/'];a['comando']='echo 8';json.dump(r,open(p,'w'))\""
  "o comando devolve '8' e o documento não traz o molde"

  "scripts/check-evidencia-colada.sh" "evidencia-colada" "insumo-declarado-dentro-do-repositorio"
  "python3 -c \"import json;p='scripts/evidencia-colada.json';r=json.load(open(p));r['afirmacoes'][0]['insumos']=['dados/inexistente'];json.dump(r,open(p,'w'))\""
  "insumo dentro do repositório"

  # Revisão fresca do 013, achado R1: um insumo fictício, que o comando não lê, calava
  # uma afirmação interna (ela saía "não mensurável" e o número errado passava).
  "scripts/check-evidencia-colada.sh" "evidencia-colada" "insumo-ficticio-cala-afirmacao-interna"
  "python3 -c \"import json;p='scripts/evidencia-colada.json';r=json.load(open(p));r['afirmacoes'][0]['insumos']=['/nao-existe-xyz'];json.dump(r,open(p,'w'))\""
  "insumo ausente que não aparece no comando"

  # --- check-i18n.sh (E8.3 da spec 011) ---
  # Sete mutações, e cada uma reabre um pedaço EXATO do que a quarta geração da linhagem
  # pagou: literal esquecido no componente (`SnTView.tsx:182`), dicionários que divergem
  # em silêncio (`pt.ts` com 465 linhas e `en.ts` com 464) e a chave crua na tela
  # (`I18nProvider.tsx:41`). As duas da lista de exceções vêm da lacuna L-05 da spec: uma
  # lista de exceções sem motivo é exatamente como um portão passa a mentir.
  "scripts/check-i18n.sh" "i18n" "literal-plantado-no-componente"
  "sed -i 's|<span>×</span>|<span>Salvar</span>|' apps/web/src/componentes/Barra.tsx"
  "literal(is) visível(is) fora do dicionário"

  "scripts/check-i18n.sh" "i18n" "literal-plantado-em-atributo-visivel"
  "sed -i 's|aria-label={t(\"app.titulo\")}|aria-label=\"Barra de projetos\"|' apps/web/src/componentes/Barra.tsx"
  "atributo visível"

  "scripts/check-i18n.sh" "i18n" "excecao-sem-motivo"
  "sed -i 's| # endônimo.*||' scripts/i18n/excecoes.txt"
  "exceção sem motivo"

  "scripts/check-i18n.sh" "i18n" "excecao-que-nao-corresponde-a-nada"
  "rm apps/web/src/componentes/Rodape.tsx"
  "exceção que não corresponde a literal nenhum"

  "scripts/check-i18n.sh" "i18n" "chave-sem-traducao"
  "sed -i '/salvar: \"Save\",/d' apps/web/src/i18n/en.ts"
  "chave da língua-fonte sem tradução"

  "scripts/check-i18n.sh" "i18n" "chave-orfa-so-na-traducao"
  "sed -i 's|salvar: \"Save\",|salvar: \"Save\", inventada: \"Orphan\",|' apps/web/src/i18n/en.ts"
  "chave só na tradução"

  "scripts/check-i18n.sh" "i18n" "traducao-vazia"
  "sed -i 's|cancelar: \"Cancel\",|cancelar: \"\",|' apps/web/src/i18n/en.ts"
  "tradução vazia"

  "scripts/check-i18n.sh" "i18n" "chave-ausente-deixa-de-falhar-alto"
  "sed -i 's|if ((opcoes.modo ?? \"estrito\") === \"estrito\") throw new ChaveDeTraducaoAusente(chave);||' apps/web/src/i18n/index.tsx"
  "não LANÇA em chave ausente"

  "scripts/check-i18n.sh" "i18n" "a-chave-crua-volta-para-a-tela"
  "sed -i 's|const achado = buscar(dicionario, chave);|const achado = buscar(dicionario, chave); if (achado === undefined) return chave;|' apps/web/src/i18n/index.tsx"
  "devolve a CHAVE CRUA"

  # --- check-documentacao.sh (E8.4 da spec 011) ---
  # Seis mutações. A primeira é o defeito medido da linhagem em pessoa: o `DocsView` da
  # quarta geração documentava duas ferramentas de seis, e nada reprovava. As outras
  # cobrem as maneiras de o acervo mentir sem ficar vazio — verbete de ferramenta que não
  # existe, procedência que não resolve, âncora que abre no lugar errado.
  "scripts/check-documentacao.sh" "documentacao" "ferramenta-registrada-sem-verbete"
  "rm apps/web/src/documentacao/verbetes/nc.ts"
  "ferramenta registrada SEM verbete: nc"

  "scripts/check-documentacao.sh" "documentacao" "verbete-orfao-sem-ferramenta"
  "cp apps/web/src/documentacao/verbetes/nc.ts apps/web/src/documentacao/verbetes/inventada.ts"
  "verbete órfão, sem ferramenta registrada: inventada"

  "scripts/check-documentacao.sh" "documentacao" "procedencia-que-nao-resolve"
  "sed -i 's|specs/005-arvore-da-realidade-atual/spec.md|specs/999-inexistente/spec.md|' apps/web/src/documentacao/verbetes/ara.ts"
  "procedência que não resolve"

  "scripts/check-documentacao.sh" "documentacao" "verbete-sem-procedencia-nenhuma"
  "sed -i '/procedencia: \[/d' apps/web/src/documentacao/verbetes/ara.ts"
  "verbete sem campo"

  "scripts/check-documentacao.sh" "documentacao" "ancora-de-ajuda-que-nao-existe"
  "sed -i 's|ancora: \"premissa-sustentada\"|ancora: \"outra-coisa\"|' apps/web/src/documentacao/verbetes/nc.ts"
  "não existe no verbete"

  "scripts/check-documentacao.sh" "documentacao" "verbete-sem-exemplo-sintetico"
  "sed -i '/exemplo:/d' apps/web/src/documentacao/verbetes/ara.ts"
  "verbete sem exemplo sintético"

  # --- check-acao-de-catalogo.sh (ADR 0015) ---
  # A regressão em pessoa: a ação de uma ferramenta com raiz volta a apontar para o caso
  # de uso genérico do M1. Antes da guarda da raiz isso mutilava a ferramenta; depois
  # dela, falha para sempre. Nenhum portão via a LIGAÇÃO — agora vê.
  "scripts/check-acao-de-catalogo.sh" "acao-de-catalogo" "acao-de-ferramenta-no-caso-de-uso-generico"
  "sed -i 's/\"toc.suggest_udes\": self._acao_registrar_ude,/\"toc.suggest_udes\": self._acao_criar_no,/' apps/api/src/toc_api/infra/federacao/executor.py"
  "ferramenta com raiz acionando caso de uso genérico do M1"

  # O inverso, com os papéis trocados: a ação do projeto genérico passa a escrever pela
  # raiz de uma ferramenta. O desencontro é o mesmo e o portão tem de ver os dois lados.
  "scripts/check-acao-de-catalogo.sh" "acao-de-catalogo" "acao-generica-no-caso-de-uso-de-ferramenta"
  "sed -i 's/\"toc.criar_nos\": self._acao_criar_no,/\"toc.criar_nos\": self._acao_registrar_ude,/' apps/api/src/toc_api/infra/federacao/executor.py"
  "ação genérica acionando caso de uso de ferramenta"

  # Omissão é o sintoma (regra R3): a ação mutadora que não diz de que ferramenta é volta
  # a poder apontar para qualquer camada sem ninguém notar.
  "scripts/check-acao-de-catalogo.sh" "acao-de-catalogo" "acao-mutadora-sem-ferramenta-declarada"
  "sed -i '/ferramenta=FERRAMENTA_ARA,/d' apps/api/src/toc_api/dominio/federacao/catalogo.py"
  "ação mutadora sem \`ferramenta\` declarada"

  # Declarada e inexecutável: a fundação recebe a ferramenta, propõe, e a proposta morre
  # no despacho. É dívida silenciosa — o catálogo prometendo o que não entrega.
  "scripts/check-acao-de-catalogo.sh" "acao-de-catalogo" "acao-mutadora-sem-despacho"
  "sed -i '/\"toc.suggest_udes\": self._acao_registrar_ude,/d' apps/api/src/toc_api/infra/federacao/executor.py"
  "sem execução declarada no despacho"

  # Mão que não chama caso de uso nenhum: devolveria \`executed\` sem ter escrito nada.
  "scripts/check-acao-de-catalogo.sh" "acao-de-catalogo" "mao-mutadora-que-nao-aciona-caso-de-uso"
  "sed -i 's/no = self._adicionar_efeito.rodar(dono=principal, titulo=args\[\"texto\"\])/no = None/' apps/api/src/toc_api/infra/federacao/executor.py"
  "não aciona caso de uso nenhum"

  # --- check-versao-do-agregado.sh (a metade de DOMÍNIO da trava do ADR 0010) ---
  #
  # As quatro cobrem as duas direções do mesmo defeito. A primeira é a Árvore da Realidade
  # Atual em pessoa: mutação de estado próprio sem `_avancar`, que é como 20 pareceres
  # concorrentes viravam 1 no banco sem conflito para ninguém. As três seguintes fecham o
  # inverso — agregado que avança versão e grava sem condição, raiz registrada sem caminho
  # de escrita, e o caso que mata a classe: caminho de escrita novo para um agregado que
  # não entrou no registro.
  "scripts/check-versao-do-agregado.sh" "versao-do-agregado" "mutacao-propria-sem-avanco-de-versao"
  "sed -i '/self.projeto._avancar(em)/d' apps/api/src/toc_api/dominio/ferramenta.py"
  "muta estado próprio e NÃO avança a versão"

  "scripts/check-versao-do-agregado.sh" "versao-do-agregado" "raiz-registrada-sem-caminho-de-escrita"
  "sed -i 's/agregado: ProjetoSintetico/agregado: Projeto/' apps/api/src/toc_api/infra/persistencia/repositorio_projetos.py"
  "está registrada e não tem \`salvar_*\` que a receba"

  "scripts/check-versao-do-agregado.sh" "versao-do-agregado" "escrita-de-agregado-sem-a-trava"
  "sed -i 's/self._gravar_projeto(s, agregado.projeto)/s.execute(agregado.projeto)/' apps/api/src/toc_api/infra/persistencia/repositorio_projetos.py"
  "sem passar por \`_gravar_*\`"

  # O auxiliar privado é a única indulgência do portão, e esta sabotagem é o preço dela:
  # `_arquivar` deixa de ser chamado por quem avança e passa a ser chamado por um método
  # que só lê. Se a regra fosse "o chamador não deve nada" em vez de "o chamador avança",
  # o auxiliar seria perdoado por um método que nunca moveu versão nenhuma.
  "scripts/check-versao-do-agregado.sh" "versao-do-agregado" "auxiliar-privado-perdoado-por-chamador-que-nao-avanca"
  "sed -i 's/^        self\._arquivar(titulo)$/        pass/' apps/api/src/toc_api/dominio/ferramenta.py && sed -i 's/^        return len(self\._marcados)$/        self._arquivar(\"orfao\")\n        return len(self._marcados)/' apps/api/src/toc_api/dominio/ferramenta.py"
  "muta estado próprio e NÃO avança a versão"

  "scripts/check-versao-do-agregado.sh" "versao-do-agregado" "agregado-novo-nascido-fora-do-registro"
  "sed -i 's/^class RepositorioDeProjetosSQL:/class RepositorioDeProjetosSQL:\n    def salvar_terceiro(self, agregado: ProjetoTerceiro) -> None:\n        self._gravar_projeto(None, agregado.projeto)\n/' apps/api/src/toc_api/infra/persistencia/repositorio_projetos.py"
  "não está registrada como raiz de ferramenta"
)

falhas=0
bases_ok=0
sabotagens_ok=0
n_bases=$(( ${#BASES[@]} / 2 ))
n_sabotagens=$(( ${#SABOTAGENS[@]} / 5 ))

ok()  { printf '  ✓ %s\n' "$1"; }
bad() { printf '  ✗ %s\n' "$1"; falhas=$((falhas + 1)); }

copia() {  # $1 = fixture -> imprime o caminho da cópia
  local destino="$TMP/$1.$RANDOM"
  cp -r "$FIXTURES/$1" "$destino"
  printf '%s' "$destino"
}

echo "── Primeira metade: cada portão ACEITA a base válida ──"
for ((i = 0; i < ${#BASES[@]}; i += 2)); do
  portao="${BASES[i]}"; fixture="${BASES[i+1]}"
  if [[ ! -f "$RAIZ/$portao" ]]; then
    bad "$portao não existe"
    continue
  fi
  if [[ ! -d "$FIXTURES/$fixture" ]]; then
    bad "$portao: fixture scripts/tests/sabotagem/$fixture/ não existe"
    continue
  fi
  alvo="$(copia "$fixture")"
  saida="$(cd "$RAIZ" && bash "$portao" "$alvo" 2>&1)"
  codigo=$?
  [[ $VERBOSE -eq 1 ]] && printf '%s\n' "$saida"
  if [[ $codigo -eq 0 ]]; then
    ok "$(basename "$portao") aceita a base $fixture/ (saída 0)"
    bases_ok=$((bases_ok + 1))
  else
    bad "$(basename "$portao") REPROVA a própria base válida $fixture/ (saída $codigo) — um portão que reprova tudo não prova nada"
    printf '%s\n' "$saida" | sed 's/^/      /'
  fi
done

echo
echo "── Segunda metade: cada sabotagem faz o portão REPROVAR, pelo motivo declarado ──"
for ((i = 0; i < ${#SABOTAGENS[@]}; i += 5)); do
  portao="${SABOTAGENS[i]}"
  fixture="${SABOTAGENS[i+1]}"
  nome="${SABOTAGENS[i+2]}"
  mutacao="${SABOTAGENS[i+3]}"
  esperado="${SABOTAGENS[i+4]}"

  if [[ ! -f "$RAIZ/$portao" || ! -d "$FIXTURES/$fixture" ]]; then
    bad "$nome: portão ou fixture ausente"
    continue
  fi

  alvo="$(copia "$fixture")"
  if ! ( cd "$alvo" && eval "$mutacao" ) 2>/dev/null; then
    bad "$nome: a mutação não pôde ser aplicada — a sabotagem não chegou a acontecer"
    continue
  fi

  saida="$(cd "$RAIZ" && bash "$portao" "$alvo" 2>&1)"
  codigo=$?
  [[ $VERBOSE -eq 1 ]] && printf '%s\n' "$saida"

  if [[ $codigo -eq 0 ]]; then
    bad "$nome: $(basename "$portao") saiu 0 sobre a base sabotada — o portão não vê o defeito que existe para ver"
  elif ! printf '%s' "$saida" | grep -qF -- "$esperado"; then
    bad "$nome: $(basename "$portao") reprovou (saída $codigo) mas por OUTRO motivo; esperava a saída conter: $esperado"
    printf '%s\n' "$saida" | sed 's/^/      /'
  else
    ok "$nome → $(basename "$portao") saiu $codigo pelo motivo declarado"
    sabotagens_ok=$((sabotagens_ok + 1))
  fi
done

# ── Terceira metade: o portão que não tem fixture de arquivo ─────────────────────────
# `check-conformidade-aph.sh` não lê um diretório: ele SOBE o serviço e mede pela rede. A
# sabotagem dele, portanto, é de AMBIENTE — apontar a cadeia do banco para um banco que
# não existe. Sem o conserto deste ciclo o portão respondia "11/11, APTO" nessa situação,
# porque a suíte é caixa-preta e o serviço cai em `persistencia: memoria` sozinho: verde
# legítimo sobre alvo errado, que é a regra R2 em pessoa. Agora ele recusa e diz por quê.
#
# Cinco campos, como as outras: nome · ambiente · argumentos · trecho exigido · código.
echo
echo "── Terceira metade: sabotagem por AMBIENTE (portão sem fixture de arquivo) ──"
n_ambiente=0
ambiente_ok=0

sabota_ambiente() {  # $1 nome · $2 env · $3 args · $4 trecho exigido · $5 código exigido
  n_ambiente=$((n_ambiente + 1))
  local saida codigo
  saida="$(cd "$RAIZ" && env $2 bash scripts/check-conformidade-aph.sh $3 2>&1)"
  codigo=$?
  [[ $VERBOSE -eq 1 ]] && printf '%s\n' "$saida"
  if [[ "$codigo" != "$5" ]]; then
    bad "$1: esperava saída $5, veio $codigo"
    printf '%s\n' "$saida" | tail -12 | sed 's/^/      /'
  elif ! printf '%s' "$saida" | grep -qF -- "$4"; then
    bad "$1: saiu $codigo mas por OUTRO motivo; esperava a saída conter: $4"
    printf '%s\n' "$saida" | tail -12 | sed 's/^/      /'
  else
    ok "$1 → check-conformidade-aph.sh saiu $codigo pelo motivo declarado"
    ambiente_ok=$((ambiente_ok + 1))
  fi
}

if [[ -f "$RAIZ/scripts/check-conformidade-aph.sh" ]]; then
  sabota_ambiente "aph-alvo-em-memoria-recusado" \
    "DATABASE_URL=postgresql+psycopg://toc@/banco_que_nao_existe?host=/var/run/postgresql&port=5433" \
    "8121" \
    "o alvo mediria em MEMÓRIA" \
    3

  sabota_ambiente "aph-alvo-em-memoria-carimbado-quando-pedido" \
    "DATABASE_URL=postgresql+psycopg://toc@/banco_que_nao_existe?host=/var/run/postgresql&port=5433" \
    "8122 --permitir-memoria" \
    "MAS contra alvo em memória" \
    1
else
  bad "scripts/check-conformidade-aph.sh não existe"
fi

# Regra R2: o verde diz QUANTO examinou.
echo
echo "── Sabotagem: quanto foi examinado ──"
echo "  portões cobertos: $n_bases  ·  bases válidas aceitas: $bases_ok/$n_bases"
echo "  sabotagens declaradas: $n_sabotagens  ·  reprovadas pelo motivo certo: $sabotagens_ok/$n_sabotagens"
echo "  sabotagens de ambiente: $n_ambiente  ·  recusadas pelo motivo certo: $ambiente_ok/$n_ambiente"
echo "  cada sabotagem roda sobre uma cópia em $TMP — o repositório não é tocado"

if [[ $falhas -ne 0 ]]; then
  echo
  echo "✗ $falhas falha(s) na suíte de sabotagem." >&2
  exit 1
fi
echo
echo "✓ os $n_bases portões aceitam a base válida e reprovam as $n_sabotagens sabotagens,"
echo "  cada uma pelo motivo que a tabela declara."
