# ADR 0020 — Topologia de produção: a API atrás da origem admitida, por reescrita restrita ao host de produção; descritores versionados; uma réplica, um worker e a fábrica de produção como único arranque

> Siglas: ADR — Architecture Decision Record (Registro de Decisão Arquitetural) · API —
> interface de programação de aplicações (aqui, o serviço FastAPI) · APH — Aplicação ↔
> Harness · CSP — Content Security Policy · CORS — Cross-Origin Resource Sharing · XFO — o
> cabeçalho `X-Frame-Options` · SPA — Single-Page Application · CI — integração contínua ·
> eTLD+1 — *effective Top-Level Domain plus one* · IP — Internet Protocol · HTTP — HyperText
> Transfer Protocol · JSON — JavaScript Object Notation · TOC — Teoria das Restrições

- **Status**: Aceita (`gate-plan-013`, 2026-12-05, painel delegado 3x0 com condições)
- **Data**: 2026-12-04 · **Ciclo**: 013 (embarque no GHDARU App), escrito no plano
- **Decisor**: a origem do iframe como origem admitida e a API atrás dela por reescrita
  foram decididas no `gate-spec-013` (`[DÚVIDA] 1`). O desenho dos descritores é decisão de
  plano, reversível e de baixo raio enquanto ninguém fizer deploy (regra R3), e vai ao
  `gate-plan-013`. **Ficam com o dono, fora do painel** (ADR 0017, item 4): o valor concreto
  da origem de produção, o domínio da API no Railway, o deploy e os segredos.
- **Sucede**: nenhum. Executa o ADR 0002 (Vercel + Railway + Neon próprio) e o ADR 0003
  (`mode: embedded`, site distinto) sem mudar nenhuma linha da tabela de decisões estruturais
  da constituição.
- **Princípios tocados**: **P7 (INEGOCIÁVEL)** — a credencial `ghd_` (`TOC_APP_CREDENTIAL`)
  e a cadeia de conexão vivem só nas variáveis do Railway; a imagem não carrega arquivo de
  ambiente; nenhuma variável `VITE_*` carrega credencial. **P2 (INEGOCIÁVEL)**, item 6
  (iframe com origem verificada): a CSP `frame-ancestors` passa a ser arquivo versionado, não
  intenção. **P5**: o healthcheck e o log de recusa de arranque são o que torna o deploy
  observável. **Princípio III do Maestro**: os descritores são inertes até o dono usá-los, e a
  recusa de arranque transforma um esquecimento de configuração em falha visível.

## Contexto

O repositório não tem Dockerfile, `railway.json` nem `vercel.json`. Sem eles, três condições
de segurança do ADR 0042 do hospedeiro — CSP de moldura com a origem do hospedeiro (5),
nenhum CORS aberto (5) e réplica única (6) — são promessa. E o padrão de identidade de hoje
monta um provedor falso com token público quando `TOC_AMBIENTE` falta
(`apps/api/src/toc_api/infra/configuracao.py:39` e `:58`), inclusive sob a fábrica de produção
(`apps/api/src/toc_api/http/arranque.py:77-80`) — a condição 1 do ADR 0042.

O hospedeiro chama `POST {origin}/aph/actions/{action_id}` na **origem do manifesto**, que é
a do iframe (Anexo B, `protocolos/padrao/anexo-b-federacao.md:60` e `:87`), sem seguir
redirecionamento. A interface já fala com a API pela própria origem, por proxy, em
desenvolvimento (`apps/web/vite.config.ts:43-47`).

## Decisão

**1. A API mora atrás da origem admitida, por reescrita da Vercel, e só em produção.** O
`vercel.json` reescreve `/aph/:path*`, `/toc/:path*` e `/saude` para a origem da API no
Railway. Cada uma dessas reescritas carrega a condição `has` de **host igual ao host de
produção**: as implantações de pré-visualização têm outro host e não alcançam a API de
produção (RF-57). As três vêm antes do fallback da SPA, e o fallback **exclui** os três
prefixos, para que uma pré-visualização responda 404 a `/aph/…` em vez de servir o
`index.html` com status 200. Nenhum `redirects`: o hospedeiro não segue 3xx.

**2. Uma política de moldura só.** Um cabeçalho `Content-Security-Policy` com um único
`frame-ancestors`, exatamente a origem do hospedeiro (`https://app.ghdaru.com.br`), em toda
rota servida pela interface. Nenhum `X-Frame-Options` (`DENY` e `SAMEORIGIN` recusariam o
embarque; `ALLOW-FROM` é obsoleto). Nenhum `Access-Control-Allow-Origin`, de nenhum dos
lados: o serviço não instala middleware de CORS, e um teste o prova com `Origin` estranho.

**3. O `vercel.json` é gerado, e versionado já gerado.** Ele depende de três valores, e dois
deles são do dono: a origem de produção da interface (gate do dono, `[DÚVIDA] 1`) e a
origem da API no Railway (criada pelo dono). Escrevê-lo à mão deixaria duas fontes que podem
discordar em silêncio. Por isso:

- os valores ficam num arquivo de parâmetros versionado na raiz, deploy/producao.json (nasce
  neste ciclo), sem segredo nenhum, com um campo `estado` que diz `sugerido` ou
  `decidido-pelo-dono`;
- um gerador versionado (Node, sem dependência nova) produz o `vercel.json` a partir dele, e
  recusa parâmetro ausente, não `https`, com caminho, ou com eTLD+1 igual ao do hospedeiro;
- a CI regera e compara byte a byte com o versionado: editado à mão, fica vermelho;
- neste ciclo o arquivo nasce com `estado: sugerido` e os valores sugeridos pela spec. A
  troca para `decidido-pelo-dono` é ato do dono, registrado em `docs/records/decisoes.jsonl`,
  e é pré-condição do deploy no `checklist.md` do ciclo.

**4. O build recusa moldura divergente.** Antes do `vite build`, uma conferência compara o
`frame-ancestors` do `vercel.json` com `VITE_GHD_HOST_ORIGIN` do ambiente do build; diferente,
ou ausente num build de produção, o build falha (RF-16).

**5. Serviço: Dockerfile e `railway.json` explícitos.**

- Dockerfile do serviço em `apps/api/`, imagem enxuta, dependências pelo `uv.lock` sem o
  grupo de desenvolvimento, usuário sem privilégio, e um `.dockerignore` que exclui
  `.env*` (inclusive o exemplo), `.venv`, testes e caches.
- O comando de partida é a **fábrica de produção**, com um worker:
  `uvicorn --factory toc_api.http.arranque:aplicacao --host 0.0.0.0 --port ${PORT:-8000} --workers 1`,
  executado por `sh -c "exec …"` para o código de saída 78 chegar intacto à plataforma.
- O `railway.json` repete esse comando em `deploy.startCommand` — explícito, para nenhuma
  configuração do painel trocá-lo em silêncio —, declara `numReplicas: 1`, healthcheck em
  `/saude` e política de reinício `ON_FAILURE` com **poucas** tentativas: uma recusa de
  arranque tem de aparecer como falha de deploy, não como laço de reinícios.
- O arranque **não** roda migração. A migração de produção é manual, do dono, com backup
  antes (`[DÚVIDA] 4`).

**6. A fábrica de produção é o único arranque, e ela recusa o provedor falso pelo tipo.**
`TOC_AMBIENTE` deixa de ter padrão, no campo e na leitura. Sem ele, o provedor montado é o
que nega tudo. E `aplicacao()`, depois de admitir e de compor, confere o **tipo** do provedor
de identidade montado: se for `ProvedorDeIdentidadeFalso`, escreve uma linha JSON com o código
`ARRANQUE_IDENTIDADE_FALSA` e encerra com o código 78, antes de o servidor abrir porta,
qualquer que seja o valor de `TOC_AMBIENTE` (RF-08). Condição do `gate-plan-013` (D-27 do
plano 013): depois da conferência de tipo, `aplicacao()` confere também a superfície do ADR
0022 e, se ela for a completa, escreve `ARRANQUE_SUPERFICIE_COMPLETA` e encerra com 78,
qualquer que seja o provedor montado; o ambiente é lido por um predicado só, de comparação
exata, o mesmo da superfície e da fábrica de identidade.

**7. A chave do limite de taxa nunca vem do cliente.** O limitador da borda passa a ter três
camadas: um **teto global** de trocas por janela (é ele que impede a amplificação contra a
introspecção do hospedeiro), um limite por chave de origem de rede, e o limite por inquilino
que já existe, depois da troca. A chave de origem de rede **nunca** é o `X-Forwarded-For`
enviado pelo cliente. Sobre `x-vercel-forwarded-for` e `x-real-ip`, a spec pede que sejam
aceitos "só quando a requisição chega pela reescrita". O desenho deste ciclo não tem como
**provar** que uma requisição veio pela reescrita: o domínio do Railway é público (L-14), e
um cabeçalho que a reescrita poria pode ser forjado por quem chama o Railway direto. Até
existir essa prova, os dois cabeçalhos **não** são aceitos, a chave é o endereço que o
proxy da plataforma registra para quem abriu a conexão, e o teto global é o limite que vale.
Isto vai declarado ao gate como leitura estrita do RNF-03.

**8. Prazos.** A troca da credencial de ação tem tempo-limite próprio, configurável, com
padrão de 1,5 s; a troca do grant do embarque mantém o seu. O prazo total da borda é de
cerca de 4 s, dentro dos 5 s do hospedeiro (RNF-02).

## Alternativas consideradas

| Alternativa | Por que não |
|---|---|
| API em origem própria, chamada pela interface com CORS | Descartada no `gate-spec-013`: o `origin` do manifesto é a origem do iframe, e é para ela que o hospedeiro chama as ações |
| Proxy por função da Vercel (middleware ou função de borda) lendo a origem da API de variável de ambiente | Resolveria o "valor do dono" sem arquivo gerado, ao custo de código executável novo no caminho de toda chamada, partida a frio dentro de um orçamento de 5 s e mais uma superfície a revisar |
| `vercel.json` escrito à mão | Duas fontes (o arquivo e os parâmetros) que discordam em silêncio, exatamente o que o RF-16 proíbe para a moldura |
| Aceitar `x-vercel-forwarded-for` sempre | Forjável por quem chama o domínio do Railway direto, e o limite por chave viraria escolha do atacante |
| Rodar `alembic upgrade head` no arranque | Torna o deploy uma migração implícita, que a raia infra exige manual, com backup e aprovação |
| Mais de uma réplica ou de um worker | Reabre a classe de corrida do ADR 0011 para a sessão de conversa e o estado em memória da borda, e a do ADR 0043 do hospedeiro |

## Consequências

- Um deploy sem `TOC_AMBIENTE`, ou com o provedor falso montado, morre no arranque com o
  código no log, em vez de aceitar `tok-desenvolvimento-facilitadora`.
- Os descritores existem e são conferidos na CI, mas nada sobe: o deploy é do dono, no ciclo
  infra seguinte.
- Quem desenvolve passa a declarar `TOC_AMBIENTE=desenvolvimento`, documentado no exemplo de
  ambiente do serviço.
- O limite por origem de rede é fraco atrás da Vercel (todas as chamadas chegam pelos IPs
  dela). O teto global e o limite por inquilino são os que protegem de fato, e isso fica dito.

## Verificação

| O que | Como |
|---|---|
| Sem ambiente, sem falso; falso recusado pelo tipo; token fixo dá 401 | `pytest -q -k "ambiente_ausente or arranque_recusa_falso or token_fixo_em_producao"` (DoD 5 a 7 da spec 013) |
| Imagem recusa sem admissão e não carrega segredo | job da imagem na CI: `docker run` → 78 e `ADMISSAO_` na última linha; varredura do sistema de arquivos → 0 (DoD 8 e 9) |
| `railway.json` e `vercel.json` | `jq` e `pytest -q -k reescrita` (DoD 9 a 11) |
| Moldura e build | a conferência de pré-build com `VITE_GHD_HOST_ORIGIN` divergente sai vermelha (DoD 10) |
| Limite de taxa | `pytest -q -k orcamento_da_borda` (DoD 20) |
