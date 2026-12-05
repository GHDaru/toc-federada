# Suíte de conformidade da federação — lado hospedeiro (Anexo B)

> Parte da infraestrutura do [Padrão APH v0.6](../padrao/padrao-aph.md) · 2026-08-12 · spec 034 · contrato de referência: [Anexo B](../padrao/anexo-b-federacao.md) (v0.4)

**O que é**: um programa que testa **de fora** (caixa-preta, contra uma URL) o que o Anexo B obriga do **hospedeiro** da junta federada — e responde com evidência. É a irmã da [suíte do Nível 1](README.md), com a mesma mecânica e o mesmo compromisso: todo check tem uma sabotagem que o derruba, senão não sabemos se ele funciona.

**O que ela não é**: uma suíte da junta inteira. O lado da **aplicação** federada vive em `postMessage` entre janelas, que não é observável por HTTP — precisaria de navegador. Fingir cobri-lo seria pior que declarar a ausência, e a lista `DECLARADOS` diz item a item o que fica de fora e por quê.

## Uso

```bash
cd conformidade && npm install

export APH_SESSAO="<sessão de um usuário do hospedeiro>"        # nunca em arquivo
export APH_CREDENCIAL_APP="<credencial da aplicação chamadora>" # opcional (B.6.6)

node suite-federacao.mjs https://hospedeiro.exemplo \
  --app prioridades \
  --origem https://hospedeiro.exemplo
```

`--origem` é a origem do próprio hospedeiro. **Sem ela o §B.1.2 (site distinto) não é avaliável**, e o check de fronteiras sai 🟡 dizendo isso — a suíte não afirma ter verificado o que não verificou.

## O que ela verifica

| Check | Cláusula | O que derruba |
|---|---|---|
| `manifesto-schema` | B.5 | manifesto que não casa o schema normativo |
| `manifesto-fronteiras` | B.1.1 · B.1.2 · B.1.3 · B.5.2 | embarque em claro; url fora da origin declarada; app no mesmo site do hospedeiro; id fora do namespace declarado. **Sem `--origem` o check sai 🟡**: o §B.1.2 não é avaliável, e afirmar que foi seria evidência falsa |
| `grant-nao-e-sessao` | B.6.1 | o mint devolver a credencial de sessão do usuário |
| `grant-ttl-curto` | B.6.1 | grant de vida longa |
| `grant-nao-e-bearer` | B.6.2 | rota do hospedeiro aceitar o grant como *bearer* |
| `introspeccao-forma` | B.6.3 | resposta fora das três formas |
| `grant-sem-role` | B.6.4 | `role` na resposta de grant |
| `grant-uso-unico` | B.6.1 | o mesmo grant ser aceito duas vezes |
| `inativo-nao-vaza` | B.6.5 | `{active:false}` com motivo junto; respostas **diferentes** para token inexistente e grant já consumido; qualquer status fora de 2xx |
| `introspeccao-autenticada` | B.6.6 (🧪) | introspecção respondendo a chamador não autenticado — **aviso**, não falha |

Cláusula 🧪 no anexo sai como 🟡 e **não** reprova: exigir do primeiro adotante o que nenhum laboratório implementou seria cobrar conformidade a um desenho.

## Três armadilhas que a construção desta suíte pagou

**O uso único torna o check de *bearer* falso-positivo.** Se o mesmo grant for introspectado antes do teste de *bearer*, ele já foi **consumido** — e a rota protegida o recusa por expiração, não por política. O check passaria num hospedeiro que aceita grant como *bearer*. Por isso a suíte minta **dois** grants, e o do teste de *bearer* nunca é introspectado. Quem foi pego foi o autoteste, com a sabotagem `grant-e-bearer` não derrubando o check que ela deveria derrubar.

**`null` silencioso vira conformidade.** A função de introspecção devolvia `null` para qualquer resposta fora de 2xx, e dois checks liam "não observei nada" como "está conforme": um hospedeiro que responde `404 {error, motivo}` a token inválido — o oráculo que o §B.6.5 proíbe **nomeadamente** — recebia APTO em 10/10. Hoje ela devolve sempre `{ok, status, corpo}`, e check que não observou o que precisava **falha**. Foi uma revisão independente que construiu esse hospedeiro adversário; as sabotagens `introspeccao-404` e `vaza-so-no-consumido` existem para que ele nunca mais passe.

**Colateral não declarado é defeito; colateral declarado é honestidade.** Uma sabotagem que viola duas cláusulas derruba dois checks — `manifesto-em-claro` quebra a fronteira **e** o schema. O autoteste exige que o colateral seja **declarado** e que ele **de fato** caia: declaração errada reprova tanto quanto colateral escondido.

## Matriz de obrigação por lado

Quem deve o quê está em [`padrao/matriz-obrigacoes.json`](../padrao/matriz-obrigacoes.json) — **49 obrigações**: as 44 cláusulas do Anexo B e os 5 requisitos do §4.9 do padrão. O gate `valida-matriz.mjs` a mantém honesta nos dois sentidos: cláusula ou requisito sem entrada falha; entrada sem cláusula falha; `verificacao: "suite"` apontando para check inexistente falha; **check da suíte que nenhuma cláusula reivindica também falha** (comportamento exigido sem norma é tão defeito quanto norma sem verificação); e cobertura marcada `parcial` sem dizer o que fica de fora falha. O próprio gate tem autoteste (`autoteste-matriz.mjs`), que sabota os seus 10 modos de falha numa cópia da árvore.

## Gates

```bash
node autoteste-federacao.mjs   # hospedeiro íntegro passa; cada sabotagem derruba o check certo
node valida-matriz.mjs         # a matriz não pode divergir do anexo, do §4.9 nem da suíte
node autoteste-matriz.mjs      # e o próprio Gate 4 é sabotado nos seus 10 modos de falha
```
