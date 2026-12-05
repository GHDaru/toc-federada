# Contrato — o manifesto de admissão gerado e a lista de exclusão de telas (ciclo 013)

> Siglas: APH — Aplicação ↔ Harness · TOC — Teoria das Restrições · PSL — Public Suffix List
> · eTLD+1 — *effective Top-Level Domain plus one* · JSON — JavaScript Object Notation · CI —
> integração contínua · ADR — Architecture Decision Record (Registro de Decisão Arquitetural)
> · RF/RN — requisitos da spec 013 · S&T — Estratégia e Táticas

- **Spec**: 013 (RF-20..RF-27, RF-62, RF-67; RN-04; INT-05) · **Plano**: `plan.md`, D-12, D-13
  e D-16 · **ADR**: 0021, emendado na decisão 3 pelo 0022
- **Fonte normativa** (somente leitura, P1): `protocolos/padrao/schemas/federacao-manifesto.schema.json`
  em `04eca6d4`; o validador do hospedeiro (`validate_manifest` e a checagem de namespace) no
  clone do `ghdaru`.
- **Arquivos que este contrato cria** (citados sem crase porque ainda não nasceram): o
  gerador puro apps/api/src/toc_api/dominio/federacao/manifesto.py, a ferramenta de linha de
  comando apps/api/ferramentas/produzir_manifesto.py e a superfície de produção
  apps/api/src/toc_api/dominio/federacao/superficie.py (ADR 0022), de onde a lista de exclusão
  é **derivada**. O arquivo à parte telas_fora_do_manifesto.json da versão anterior deste
  contrato **não nasce**: uma segunda fonte para a mesma fronteira é a divergência que o ADR
  0022 fecha.

## 1. A função

```python
def produzir_manifesto(
    *, telas: RegistroDeTelas, catalogo: Catalogo, superficie: Superficie,
    origem: str, etld1: Callable[[str], str],
) -> dict: ...
```

Pura (P3): sem rede, sem disco, sem relógio. A função de eTLD+1 é **injetada**; a
ferramenta de linha de comando injeta a do `tldextract` (§3), o teste injeta uma tabela. A
`superficie` é sempre a **restrita** (a de produção): a ferramenta não aceita parâmetro que
produza manifesto da superfície completa.

## 2. Parâmetros e recusas

| Entrada | Regra | Recusa (código, nomeando o motivo) |
|---|---|---|
| `origem` ausente ou vazia | sem valor padrão | `MANIFESTO_ORIGEM_AUSENTE` (nomeia o parâmetro) |
| `origem` não `https` | `url` e `origin` exigem `https` no schema | `MANIFESTO_ORIGEM_SEM_HTTPS` |
| `origem` com caminho, consulta ou fragmento | origem é `esquema://host[:porta]` | `MANIFESTO_ORIGEM_COM_CAMINHO` |
| eTLD+1 de `origem` igual ao do hospedeiro (`ghdaru.com.br`) | site distinto (§B.1.2, ADR 0003) | `MANIFESTO_MESMO_SITE` (cita o eTLD+1) |
| modo `--admissao` com deploy/producao.json em `estado: sugerido` | o valor é gate do dono | `MANIFESTO_ORIGEM_NAO_DECIDIDA` |
| tela ou ação sem módulo na superfície | toda tela e toda ação pertencem a exatamente um módulo (ADR 0022, decisão 2) | `MANIFESTO_SEM_MODULO` (nomeia o `id`) |

Não existe caminho de código que escreva `.example`: o texto não aparece no gerador, e um
teste confere a ausência no gerado.

Casos fixos do teste (DoD 12): sem parâmetro → recusa nomeando-o; `https://toc.ghdaru.com.br`
→ `MANIFESTO_MESMO_SITE` citando `ghdaru.com.br`; `https://ghdaru-toc.vercel.app` → aceito;
`http://ghdaru-toc.vercel.app` → recusa; `https://ghdaru-toc.vercel.app/x` → recusa.

## 3. eTLD+1 pela PSL (RF-21, RNF-08)

- Biblioteca `tldextract`, no grupo de desenvolvimento do serviço (fora da imagem).
- Lista **embarcada** no pacote, sem busca de rede: `TLDExtract(suffix_list_urls=(),
  include_psl_private_domains=True)`. A seção **privada** é obrigatória: sem ela, `vercel.app`
  não é sufixo, e o cálculo diverge do navegador.
- Atualização: subir a versão da biblioteca por pull request, com o teste de site distinto
  rodando. A versão usada é impressa pela ferramenta junto com o manifesto (R2).

## 4. O que o gerado contém

| Campo | Valor |
|---|---|
| `app_id` | `toc` |
| `name` | "TOC Federada" |
| `description` | sem a palavra "Rascunho" (RF-22) |
| `mode` / `mount` | `embedded` / `iframe` |
| `origin` | a origem |
| `url` | `<origem>/embarcado?embarcado=1` (fora de `/toc/`, RF-58) |
| `endpoints.introspect` | `/auth/introspect` |
| `endpoints.openapi` | `<origem>/aph/openapi.json`, alcançado pela reescrita; a tarefa confere que o serviço o serve nesse caminho, ou ajusta o campo ao caminho real |
| `capabilities_required` | exatamente `["toc:read", "toc:write"]` (RF-23) |
| `screens[]` | as telas dos módulos **embarcados** da superfície (7: `toc.projetos`, `toc.nuvem`, as quatro `toc.snt_*` e `toc.configuracao`); `route` sob `/toc/` (rota do shell do hospedeiro); todo `id` começa por `toc.` |
| `actions[]` | as ações dos módulos **embarcados** (5: `toc.listar_projetos`, `toc.exportar_projeto` e as três da Nuvem de Conflito); todo `action_id` começa por `toc.` |
| `theme` | o de hoje, com `fallback: true` |

O prefixo é o que vem antes do primeiro ponto, como o hospedeiro confere (F-12).

## 5. A lista de exclusão, derivada da superfície

A lista não é mais um arquivo mantido à mão. É a projeção dos módulos `excluido` da superfície
de produção: uma entrada por tela, com o motivo do módulo. A ferramenta a imprime junto com o
manifesto, e a CI a compara byte a byte com a versão gerada e versionada ao lado do manifesto
de teste. O conteúdo esperado neste ciclo:

```json
{
  "toc.lixeira":              "módulo nucleo_generico excluído: ciclo 004 reprovado (ADR 0022)",
  "toc.ara":                  "módulo ara excluído: ciclo 005 reprovado (ADR 0022)",
  "toc.arf_canvas":           "módulo arvores excluído: ciclo 008 reprovado (ADR 0022)",
  "toc.apr_canvas":           "módulo arvores excluído: ciclo 008 reprovado (ADR 0022)",
  "toc.apr_sequencia":        "módulo arvores excluído: ciclo 008 reprovado (ADR 0022)",
  "toc.at_canvas":            "módulo arvores excluído: ciclo 008 reprovado (ADR 0022)",
  "toc.cadeia":               "módulo cadeia excluído: ciclo 008 reprovado (ADR 0022)",
  "toc.foco_jornada":         "módulo focalizacao excluído: ciclo 009 reprovado (ADR 0022)",
  "toc.foco_passo":           "módulo focalizacao excluído: ciclo 009 reprovado (ADR 0022)",
  "toc.foco_linha_do_tempo":  "módulo focalizacao excluído: ciclo 009 reprovado (ADR 0022)"
}
```

Regras: toda chave existe no registro do serviço; todo valor é motivo não vazio; toda tela do
registro pertence a exatamente um módulo, e por isso nenhuma fica fora do manifesto **e** fora
da lista (RF-27). As quatro `toc.snt_*` saíram da lista pela decisão do dono (caminho b, ADR
0022) e entram no manifesto condicionadas ao `gate-merge-013`.

## 6. Paridade das telas (RF-25, RF-26)

- O serviço passa a declarar `toc.nuvem`, com ao menos um campo `ai_visible`.
- A interface exporta o seu registro (`apps/web/src/telas/registro.ts`) em JSON por um teste
  exportador do Vitest, ligado por variável de ambiente, sem dependência nova. O pytest
  `paridade_de_telas` lê esse JSON e o registro do serviço, e compara `id` e o conjunto de
  campos `ai_visible` de cada tela. Sem o JSON exportado, o pytest **falha** nomeando o
  comando que o produz (nunca pula).
- Saída obrigatória (R2): `telas no serviço: N · na interface: N · no manifesto: M ·
  excluídas com motivo: E`, com `M + E = N`. Neste ciclo: N = 17, M = 7, E = 10.

## 7. Portões

- `scripts/check-manifesto.sh` passa a validar o **gerado** (produzido com a origem
  `https://ghdaru-toc.vercel.app` em modo de teste) e não mais o arquivo do ciclo 006, que fica
  como registro histórico. Às sete sabotagens de hoje somam-se quatro: `screens[].id` sem
  `toc.`; capability extra em `capabilities_required` (a recusa vem da nossa checagem de
  igualdade, porque o schema aceita qualquer lista válida); "Rascunho" na descrição;
  `.example` na origem. A contagem de repelidas é impressa.
- O validador do hospedeiro roda **localmente**, no clone somente leitura do `ghdaru`, com o
  commit lido colado no `qa-report.md` (L-08). Não roda na CI, porque exigiria segredo de
  leitura do dono.
