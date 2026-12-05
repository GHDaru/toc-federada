# Revisão em contexto fresco dos ciclos 003–012 e o caminho do embarque

- **Data**: 2026-12-04 · **Ciclo**: 013 (embarque no GHDARU App)
- **O que é**: a Cauda (`TAIL:review` e `TAIL:security`) que os ciclos 003–012 fecharam sem
  rodar. Cada ciclo foi lido por um revisor de correção e um de segurança, em contexto fresco,
  contra a própria spec e o próprio `qa-report.md`. Nenhum desses ciclos foi promovido.
- **Decisão que sai daqui**: o dono escolheu o caminho (b), com as palavras "vai pela (b),
  siga" (registro `dono-caminho-b-embarque` em `docs/records/decisoes.jsonl`).

## Vereditos

| Ciclo | Veredito | Achados que pesam |
|---|---|---|
| 003 esqueleto federado | aprova com ressalvas | o grant de embarque não confere o `app_id`; sessões sem validade nem teto; limite de taxa só em `/aph/actions`; `httpx` bloqueante dentro de rota assíncrona; estados da interface fundidos |
| 004 núcleo de diagramas | **reprova** | o `qa-report.md` omite requisitos não entregues: RF-23 e RF-25 (reverter e evento compensatório), RF-22 (desfazer com teto 30, sem excluir), RF-04 (editar metadados do projeto); a DoD 9 mede outra coisa; PATCH parcial; 403 sem traço nem log; isolamento só por inquilino |
| 005 Árvore da Realidade Atual | **reprova** | eventos de domínio nunca persistidos; excluir ou desmarcar um EI apaga o registro e os pareceres em cascata; RN-10 aceita parecer vencido ou contrariado; "Falta de treinamento" passa como EI; léxico `idioma="en"` dá `KeyError` (500); o evento de status grava o dono do projeto, não o ator |
| 006 ações governadas | aprova com ressalvas | **B1**: `GET /aph/traco` sem caso de uso nem capability (vazamento dentro do inquilino; corrigir antes de `main`); confirmar de novo uma proposta terminal duplica linhas do traço; exceção fora do domínio deixa a proposta presa em `executing`; validade preguiçosa; a guarda de `context_hash` falha aberta quando omitida; decisão não amarrada a quem propôs; `origem` escolhida pelo cliente |
| 007 nuvem de conflito | aprova com ressalvas | gerar (RF-23) sobrescreve os cinco textos humanos de uma vez |
| 008 árvores de futuro | **reprova** | a interface deriva a nuvem por `POST /toc/nc/derivacoes`, pulando a validação do EI e a `ReferenciaCruzada`; semear de uma injeção arquivada; `mudar_papel` deixa dependência inválida |
| 009 focalização | **reprova** | o autor vem do corpo da requisição (falsificável); rejulgar uma herança sobrescreve o veredito anterior; a origem da restrição não é validada; o `qa-report.md` diz código 0 onde o portão sai 1 |
| 010 Estratégia e Táticas | aprova com ressalvas | a importação aceita ciclos e `pai` negativo ou fora do intervalo (perda silenciosa ou 500); autoria de status não persistida; tabela só leitura; reordenar impossível pela interface |
| 011 fundações | **reprova** | **S-01 (alta)**: sobrescrita entre inquilinos pela importação (ids de 32 hex pulam a renomeação; `ON CONFLICT(id) DO UPDATE` troca `projeto_id` sem conferir o inquilino e apaga pareceres); S-02: teto de tamanho controlado pelo cliente e nenhum para o formato consolidado; sem tela de importar e exportar |
| 012 autodeclaração | **reprova** | nenhum ADR da autodeclaração do Nível 2; APH-5.4 marcado atendido mas falha aberto; linhas da matriz sem teste; âncoras vencidas |

Fora dos ciclos: CVEs de desenvolvimento em `vite` e `undici` (S-05).

## Os dois caminhos e a escolha

- **(a)** um ciclo de correção de tudo antes do embarque.
- **(b)** embarcar primeiro o subconjunto sólido — esqueleto federado (003), ações governadas
  (006), nuvem de conflito (007) e Estratégia e Táticas (010) — com as ressalvas que tocam o
  caminho do embarque corrigidas, e os módulos reprovados **fora do manifesto e fora da
  superfície HTTP de produção** até um ciclo de correção próprio.

O dono escolheu **(b)**.

## O que (b) exige para não ser só cosmético

Tirar uma tela do manifesto não fecha a rota dela. A importação do 011 continuaria aberta e a
sobrescrita entre inquilinos continuaria possível. Por isso (b) só vale com:

1. **Superfície por módulo**: em produção, a API monta só os roteadores do subconjunto
   (projetos, nuvem, S&T, propostas, APH, saúde). ARA, ARF, APR, AT, cadeia, focalização e
   portabilidade não são montados, e o catálogo de ações não oferece ações desses módulos.
   Um teste prova que essas rotas dão 404 em produção.
2. **Rotas do subconjunto que herdam defeito de módulo reprovado ficam fechadas**:
   `POST /toc/nc/derivacoes` (achado do 008) não é montado.
3. **Ressalvas no caminho do embarque corrigidas no 013**: B1 do 006 (`/aph/traco` passa a
   exigir capability e a ler por caso de uso), confirmar de novo uma proposta terminal não
   duplica traço, proposta não fica presa em `executing`, `context_hash` omitido falha
   fechado, `app_id` do grant conferido (003), sobrescrita dos textos humanos na geração da
   nuvem (007) e validação da importação do S&T (010) — ou a importação do S&T fica fechada.
4. **Os reprovados ganham um ciclo de correção próprio** depois do embarque, com a lista
   acima como entrada.

O painel decide, no gate do plano, o que de 3 entra no 013 e o que fica fechado.
