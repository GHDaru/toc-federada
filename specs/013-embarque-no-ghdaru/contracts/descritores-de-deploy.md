# Contrato — descritores de deploy e parâmetros de produção (ciclo 013)

> Siglas: API — interface de programação de aplicações (o serviço FastAPI) · CI —
> integração contínua · CSP — Content Security Policy · CORS — Cross-Origin Resource
> Sharing · XFO — o cabeçalho `X-Frame-Options` · SPA — Single-Page Application · JSON —
> JavaScript Object Notation · eTLD+1 — *effective Top-Level Domain plus one* · PSL — Public
> Suffix List · TOC — Teoria das Restrições · ADR — Architecture Decision Record (Registro de
> Decisão Arquitetural) · RF/RNF/RI — requisitos da spec 013

- **Spec**: 013 (RF-07..RF-19, RF-57, RF-58, RNF-05; INT-03, INT-04) · **Plano**: `plan.md`,
  D-02 a D-05 · **ADR**: 0020
- **Valores**: nenhum valor secreto aparece aqui. Os valores **públicos** sugeridos estão
  marcados como sugestão; o valor concreto da origem e o domínio da API são do dono (ADR
  0017, item 4).
- **Arquivos que este contrato cria** (nenhum existe hoje; citados sem crase porque ainda não
  nasceram): apps/api/Dockerfile, apps/api/.dockerignore, apps/api/.env.example, railway.json
  (raiz), deploy/producao.json (raiz), apps/web/vercel.json, apps/web/scripts/gerar-vercel-json.mjs,
  apps/web/scripts/conferir-moldura.mjs, .github/workflows/ci.yml.

## 1. Variáveis de ambiente do serviço (Railway)

| Variável | Obrigatória em produção | Segredo | Padrão | Para quê |
|---|---|---|---|---|
| `TOC_AMBIENTE` | sim (`producao`) | não | **nenhum** (RF-07) | sem ela não existe provedor falso; com valor fora de `desenvolvimento`/`teste`, o provedor nega tudo |
| `HOST_ORIGIN` | sim | não | nenhum | origem do shell (admissão, spec 003) |
| `HOST_BASE_URL` | sim | não | nenhum | base da introspecção |
| `APP_ID` | sim (`toc`) | não | nenhum | conferido contra o `app_id` da troca (RF-51) |
| `EMBED_URL` | sim | não | nenhum | a `url` do manifesto, fora de `/toc/` (RF-58) |
| `TOC_APP_CREDENTIAL` | sim | **sim** | nenhum | a nossa `ghd_` na introspecção |
| `DATABASE_URL` | sim | **sim** | nenhum | Neon próprio |
| `TOC_TROCA_TEMPO_LIMITE_S` | não | não | 1,5 | RNF-02 |
| `TOC_BORDA_PRAZO_S` | não | não | 4,0 | RNF-02, RF-56 |
| `TOC_BORDA_P95_INICIAL_S` | não | não | 1,0 | RF-56 |
| `TOC_BORDA_JANELA_DE_REPETICAO_S` | não | não | 60 | RF-56 |
| `TOC_BORDA_TETO_GLOBAL_POR_MIN` | não | não | 120 | RNF-03 |
| `TOC_IDENTIDADES_FALSAS` | **proibida** em produção | não | — | só desenvolvimento/teste (o arranque recusa o provedor falso pelo tipo) |

O exemplo de ambiente do serviço (apps/api/.env.example, novo) lista estas variáveis **sem
valores secretos** e com `TOC_AMBIENTE=desenvolvimento` comentado como "declare para
desenvolver" (RF-10).

## 2. Serviço: Dockerfile e `railway.json`

### 2.1 Dockerfile (apps/api/Dockerfile) — regras

1. Base Python na versão que o `pyproject.toml` exige (`>=3.11`), imagem *slim*.
2. Dependências por `uv sync --frozen --no-dev` a partir do `uv.lock`: o grupo de
   desenvolvimento (onde ficam `jsonschema` e `tldextract`) **não** entra.
3. Usuário sem privilégio.
4. `.dockerignore` exclui `.env*` (inclusive `.env.example`), `.venv`, o diretório de
   testes, caches e qualquer `*.db`.
5. Comando: `sh -c "exec uvicorn --factory toc_api.http.arranque:aplicacao --host 0.0.0.0 --port ${PORT:-8000} --workers 1"`.
   O `exec` faz o código de saída 78 da recusa chegar à plataforma.
6. Nenhum `alembic upgrade` no arranque.

### 2.2 `railway.json` (raiz) — conteúdo

```json
{
  "$schema": "https://railway.com/railway.schema.json",
  "build": {
    "builder": "DOCKERFILE",
    "dockerfilePath": "apps/api/Dockerfile"
  },
  "deploy": {
    "startCommand": "sh -c \"exec uvicorn --factory toc_api.http.arranque:aplicacao --host 0.0.0.0 --port ${PORT:-8000} --workers 1\"",
    "numReplicas": 1,
    "healthcheckPath": "/saude",
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 2
  }
}
```

Conferido por `jq` na CI (DoD 9): `numReplicas == 1`, `healthcheckPath == "/saude"`,
`startCommand` contém `toc_api.http.arranque:aplicacao` e `--workers 1`, e não contém
`criar_app`. A forma exata de expansão de `${PORT}` no Railway é conferida no aceite
pós-deploy; o teste daqui confere o texto.

### 2.3 O que a CI faz com a imagem (RF-13, RF-14)

1. `docker build` em todo pull request, **sem** publicar.
2. `docker run` **sem nenhuma variável** → código de saída `78` e `ADMISSAO_` na última linha
   do log. Saída colada no `qa-report.md`.
3. `docker run` com os seis parâmetros de admissão (valores fictícios) **e**
   `TOC_AMBIENTE=desenvolvimento` → código ≠ 0 e `ARRANQUE_IDENTIDADE_FALSA` na última linha
   (RF-08, pelo tipo).
4. Varredura do sistema de arquivos da imagem (`docker export` do contêiner criado): zero
   arquivos `.env*`; zero ocorrências de `ghd_[A-Za-z0-9_-]{20,}` e de
   `postgres(ql)?(\+[a-z]+)?://[^/@ ]+:[^/@ ]+@`. O padrão de credencial é **delimitado** (exige
   corpo de 20+ caracteres), para não acusar o literal do prefixo no código.

## 3. Interface: deploy/producao.json, `vercel.json` e a conferência de moldura

### 3.1 deploy/producao.json (raiz, novo) — os parâmetros de produção

```json
{
  "estado": "sugerido",
  "origem_da_interface": "https://ghdaru-toc.vercel.app",
  "origem_da_api": "https://toc-api-production.up.railway.app",
  "origem_do_hospedeiro": "https://app.ghdaru.com.br"
}
```

- `estado` ∈ {`sugerido`, `decidido-pelo-dono`}. Os dois primeiros valores acima são
  **sugestões** desta spec e deste plano; o dono os troca e muda o `estado`, por commit e
  linha em `docs/records/decisoes.jsonl`. O gerador do manifesto de admissão em modo
  `--admissao` recusa `estado: sugerido` (contrato
  [`manifesto-de-admissao.md`](manifesto-de-admissao.md) §2).
- Validação (o mesmo validador do manifesto): as três origens `https`, sem caminho, consulta
  ou fragmento; `origem_da_interface` com eTLD+1 diferente de `ghdaru.com.br` pela PSL
  completa; `origem_do_hospedeiro` exatamente `https://app.ghdaru.com.br` neste ciclo.

### 3.2 `vercel.json` (em apps/web, gerado) — forma

Gerado por apps/web/scripts/gerar-vercel-json.mjs a partir de deploy/producao.json, e
versionado já gerado. Com os valores sugeridos, o arquivo é:

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "headers": [
    {
      "source": "/(.*)",
      "headers": [
        { "key": "Content-Security-Policy", "value": "frame-ancestors https://app.ghdaru.com.br" }
      ]
    }
  ],
  "rewrites": [
    { "source": "/aph/:path*", "has": [{ "type": "host", "value": "ghdaru-toc.vercel.app" }],
      "destination": "https://toc-api-production.up.railway.app/aph/:path*" },
    { "source": "/toc/:path*", "has": [{ "type": "host", "value": "ghdaru-toc.vercel.app" }],
      "destination": "https://toc-api-production.up.railway.app/toc/:path*" },
    { "source": "/saude", "has": [{ "type": "host", "value": "ghdaru-toc.vercel.app" }],
      "destination": "https://toc-api-production.up.railway.app/saude" },
    { "source": "/((?!aph/|toc/|saude$).*)", "destination": "/index.html" }
  ]
}
```

Regras conferidas por teste (`pytest -q -k reescrita` e `jq`, DoD 10 e 11):

| # | Regra | Requisito |
|---|---|---|
| V-1 | exatamente um cabeçalho `Content-Security-Policy`, para `/(.*)`, com exatamente uma diretiva `frame-ancestors` e exatamente uma origem, igual a `origem_do_hospedeiro`; sem `*`, sem esquema solto | RF-15 |
| V-2 | nenhum cabeçalho `X-Frame-Options` em lugar nenhum | RF-17 |
| V-3 | nenhum cabeçalho `Access-Control-Allow-*` | RF-18 |
| V-4 | as reescritas de `/aph/:path*`, `/toc/:path*` e `/saude` vêm **antes** do fallback | RF-58 |
| V-5 | cada uma das três tem `has` com `type: host` igual ao host de `origem_da_interface` | RF-57 |
| V-6 | o fallback da SPA exclui os prefixos aph, toc e saude | RF-57, RF-58 |
| V-7 | nenhuma chave `redirects`; nenhuma reescrita com destino que não seja a `origem_da_api` ou `/index.html` | RF-19 |
| V-8 | o arquivo versionado é **byte a byte** o que o gerador produz de deploy/producao.json | ADR 0020, decisão 3 |

A preservação de `Authorization` e a ausência de 3xx pela Vercel real são do aceite
pós-deploy; aqui a prova é estrutural (não há `redirects`, e reescrita externa da Vercel é
proxy, não redirecionamento).

### 3.3 Conferência de moldura antes do build (RF-16)

apps/web/scripts/conferir-moldura.mjs roda como `prebuild` do `npm run build`:

- lê o `frame-ancestors` do `vercel.json`;
- compara com `VITE_GHD_HOST_ORIGIN` do ambiente do build;
- diferente → sai 1 nomeando as duas origens;
- ausente com `VERCEL_ENV=production` → sai 1; ausente fora da Vercel → avisa e segue (o
  build local de desenvolvimento não tem hospedeiro).

Sabotagem na CI: build com `VITE_GHD_HOST_ORIGIN=https://outro.exemplo` → código 1.

### 3.4 A URL de embarque sai de `/toc/` (RF-58, L-07)

A interface não tem roteamento por caminho (o modo embarcado é decidido pelo sinal
`?embarcado=1`, §B.8.2), então nenhuma tela da SPA depende de `/toc/`. A URL de embarque
passa a ser `<origem>/embarcado?embarcado=1`: o caminho `/embarcado` cai no fallback da SPA,
e o sinal explícito continua na consulta. Mudam juntos: `EMBED_URL`, o manifesto gerado, os
exemplos de `apps/web/.env.example` e os testes da interface que citam `/toc/embarcado`. As
`screens[].route` do manifesto continuam sob `/toc/`, porque são rotas do shell do
hospedeiro (RF-02 da spec 006). A tarefa confere, no clone somente leitura do `ghdaru`, que o
hospedeiro monta a `url` do manifesto sem reescrever a consulta; se reescrever, a mudança
para e vira mensagem ao `ghdaru` (P1).

## 4. Integração contínua (RF-01..RF-06, RNF-01)

Um workflow em .github/workflows/ci.yml, em todo `push` e `pull_request`, Linux,
`permissions: contents: read`, ações fixadas por SHA de commit, **sem** segredo de provedor.

| Job | O que roda | Falha quando |
|---|---|---|
| `servico` | PostgreSQL 16 como serviço do job; `uv sync`; `pytest -q -rs` com `TOC_EXIGIR_POSTGRES=1`; `lint-imports` por `scripts/check-arquitetura.sh` | qualquer teste falha; **qualquer pulo por banco** (a fixture falha em vez de pular quando a variável está ligada); a linha de resumo do `-rs` é colada no log |
| `interface` | `npm ci`; `npx vitest run`; exportação do registro de telas; `npm run build` com `VITE_GHD_HOST_ORIGIN` fictício igual ao do `vercel.json`; varredura do `dist` (RNF-05); a sabotagem de moldura | qualquer passo |
| `imagem` | §2.3 | qualquer passo |
| `portoes` | checkout de `GHDaru/protocolos` **somente leitura**, fixado em `04eca6d4`, ao lado do repositório; `scripts/check-canal.sh`; `scripts/check-manifesto.sh`; `scripts/tests/run-sabotagem.sh`; `scripts/evidencia.sh` com o bloco publicado no resumo do job **e** no log | qualquer portão; ausência do schema → `check-manifesto.sh` sai 2 e o job fica vermelho, nunca pulado (RF-04) |

Proibidos, e conferidos por `grep` no próprio workflow (DoD 4): `continue-on-error`,
`|| true`, `-k` que exclua teste existente, marcador de pulo novo. O tempo total cabe em 10
minutos (RNF-01); a medida vai ao `qa-report.md`.

Layout do checkout: este repositório num subdiretório toc-federada e o `protocolos` num
subdiretório protocolos, os dois dentro do diretório de trabalho do job, para que o caminho
que `scripts/check-manifesto.sh` já usa (o clone irmão) funcione sem variável. Se o
`protocolos` exigir credencial (L-11), o segredo de leitura é do dono e a CI fica vermelha até
ele existir.

## 5. O que este contrato não cobre

O deploy, a criação de projeto ou domínio na Vercel e no Railway, os segredos, a migração de
produção e o aceite em produção: ciclo infra posterior, do dono.
