// Autoteste da suíte da federação (Gate 5 do CI). Spec 034.
// Mesma mecânica do autoteste do Nível 1:
//   1. hospedeiro de referência ÍNTEGRO -> todos os checks passam;
//   2. cada SABOTAGEM -> derruba EXATAMENTE o check alvo.
// Uso: node autoteste-federacao.mjs

import { iniciar, SABOTAGENS, ORIGEM_HOSPEDEIRO } from "./servidor-hospedeiro.mjs";
import { rodarSuiteFederacao, CHECK_IDS } from "./suite-federacao.mjs";

const ALVO_DA_SABOTAGEM = {
  "grant-e-bearer": { check: "grant-nao-e-bearer", esperado: "falha" },
  // colateral legítimo: se o grant não é consumido, a sonda do "já consumido" do
  // inativo-nao-vaza encontra um grant ativo — é a mesma violação vista de outro ângulo
  "grant-reutilizavel": { check: "grant-uso-unico", esperado: "falha", tambem: ["inativo-nao-vaza"] },
  // colaterais DECLARADOS: uma sabotagem que viola duas cláusulas derruba dois
  // checks, e isso é correto — o que o autoteste proíbe é colateral não declarado.
  "grant-com-role": { check: "grant-sem-role", esperado: "falha", tambem: ["introspeccao-forma"] },
  "inativo-fala-demais": { check: "inativo-nao-vaza", esperado: "falha" },
  "grant-e-sessao": { check: "grant-nao-e-sessao", esperado: "falha", tambem: ["grant-nao-e-bearer"] },
  "ttl-longo": { check: "grant-ttl-curto", esperado: "falha" },
  "manifesto-fora-da-origem": { check: "manifesto-fronteiras", esperado: "falha" },
  "manifesto-em-claro": { check: "manifesto-fronteiras", esperado: "falha", tambem: ["manifesto-schema"] },
  "manifesto-same-site": { check: "manifesto-fronteiras", esperado: "falha" },
  "manifesto-sem-namespace": { check: "manifesto-fronteiras", esperado: "falha" },
  // 🧪 no anexo: o caminho 🟡 é exercitado — avisa, mas o veredito continua APTO
  "introspeccao-aberta": { check: "introspeccao-autenticada", esperado: "aviso", aptoEsperado: true },
  // as duas sabotagens que nasceram da revisão da 034: sem elas, hospedeiros
  // adversários reais recebiam APTO violando B.6.3/B.6.5
  // 404 só no token que não vale: a resposta ao grant VÁLIDO segue conforme, então
  // `introspeccao-forma` passa — e passa certo. Quem tem de morder são os checks dos
  // casos negativos, que antes liam a resposta engolida como conformidade.
  "introspeccao-404": { check: "inativo-nao-vaza", esperado: "falha", tambem: ["grant-uso-unico"] },
  "vaza-so-no-consumido": { check: "inativo-nao-vaza", esperado: "falha" },
};

let problemas = 0;
const reprovar = (msg) => { problemas++; console.error(`AUTOTESTE FALHOU: ${msg}`); };
const silencio = { log: () => {} };

async function rodar(sabotagem) {
  const srv = await iniciar({ sabotagem });
  process.env.APH_SESSAO = srv.sessao;
  process.env.APH_CREDENCIAL_APP = srv.credencialApp;
  try {
    return await rodarSuiteFederacao(srv.url, { appId: srv.appId, origemHospedeiro: ORIGEM_HOSPEDEIRO, ...silencio });
  } finally {
    await srv.fechar();
  }
}

// 1) íntegro: tudo verde, exceto o que a caixa-preta declaradamente não alcança.
// `manifesto-fronteiras` sai SEMPRE em aviso, mesmo contra o hospedeiro íntegro:
// ele lê o manifesto de uma app já admitida, e a obrigação do B.1.2 é o hospedeiro
// RECUSAR uma app same-site. Sondar a recusa exige rota de admissão normativa, que
// não existe (lacuna 19). Enquanto isso, aviso é o veredito honesto — e a exceção
// fica nomeada aqui, com motivo, em vez de o teste aceitar aviso em qualquer check.
// Só entra aqui o check cujo aviso é limite ESTRUTURAL da caixa-preta, não estado
// do alvo. `introspeccao-autenticada` não entra: o hospedeiro de referência cumpre
// o B.6.6 e sai ok com razão — foi este teste que provou isso.
const AVISO_ESPERADO = {
  "manifesto-fronteiras": "B.1.2 obriga o hospedeiro a RECUSAR same-site; a suíte só lê o manifesto do já admitido (lacuna 19)",
};
{
  const { resultados, apto } = await rodar(null);
  const naoOk = resultados.filter((r) => r.status !== "ok" && !(r.status === "aviso" && AVISO_ESPERADO[r.id]));
  // A exceção é testada nos DOIS sentidos: um check que saia "ok" onde o aviso é o
  // veredito honesto é a leniência voltando pela porta dos fundos.
  const afirmouDemais = Object.entries(AVISO_ESPERADO)
    .filter(([id]) => resultados.find((x) => x.id === id)?.status === "ok")
    .map(([id, porque]) => `${id} saiu "ok" e deveria avisar: ${porque}`);

  if (!apto || naoOk.length)
    reprovar(`hospedeiro íntegro deveria passar em tudo; desvios: ${naoOk.map((r) => `${r.id}=${r.status} (${r.detalhe})`).join(" | ") || "veredito não-apto sem check reprovado"}`);
  else if (afirmouDemais.length) reprovar(afirmouDemais.join(" | "));
  else console.log(`íntegro ok: ${resultados.length}/${resultados.length} checks verificados (${Object.keys(AVISO_ESPERADO).length} avisam por limite declarado)`);
}

// 2) o mapa de alvos não pode divergir das sabotagens do servidor
if (JSON.stringify([...SABOTAGENS].sort()) !== JSON.stringify(Object.keys(ALVO_DA_SABOTAGEM).sort()))
  reprovar("lista de sabotagens do hospedeiro de referência diverge do mapa de alvos do autoteste");

// 3) todo check tem ao menos uma sabotagem que o derruba (regra 4 do repositório)
{
  const alvejados = new Set(Object.values(ALVO_DA_SABOTAGEM).flatMap((a) => [a.check, ...(a.tambem || [])]));
  const semSabotagem = CHECK_IDS.filter((id) => !alvejados.has(id));
  if (semSabotagem.length)
    reprovar(`check(s) sem sabotagem que os derrube: ${semSabotagem.join(", ")} — check nunca exercitado no negativo é check que não sabemos se funciona`);
}

// 4) cada sabotagem derruba EXATAMENTE o check alvo
for (const sabotagem of SABOTAGENS) {
  const { check, esperado, aptoEsperado } = ALVO_DA_SABOTAGEM[sabotagem];
  const { resultados, apto } = await rodar(sabotagem);
  const doAlvo = resultados.find((r) => r.id === check);
  if (!doAlvo) { reprovar(`sabotagem ${sabotagem}: check alvo ${check} não rodou`); continue; }
  if (doAlvo.status !== esperado) {
    reprovar(`sabotagem ${sabotagem}: check alvo ${check} deveria obter "${esperado}", obteve "${doAlvo.status}" (${doAlvo.detalhe})`);
    continue;
  }
  const declarados = new Set([check, ...(ALVO_DA_SABOTAGEM[sabotagem].tambem || [])]);
  const colaterais = resultados.filter((r) => !declarados.has(r.id) && r.status === "falha");
  if (colaterais.length)
    reprovar(`sabotagem ${sabotagem}: derrubou também ${colaterais.map((r) => r.id).join(", ")} sem declarar — o check alvo precisa ser específico, ou o colateral precisa ser declarado`);
  for (const extra of ALVO_DA_SABOTAGEM[sabotagem].tambem || [])
    if (resultados.find((r) => r.id === extra)?.status !== "falha")
      reprovar(`sabotagem ${sabotagem}: colateral declarado ${extra} NÃO caiu — a declaração está errada`);
  const aptoOk = aptoEsperado === undefined ? apto === false : apto === aptoEsperado;
  if (!aptoOk)
    reprovar(`sabotagem ${sabotagem}: veredito apto=${apto}, esperado ${aptoEsperado === undefined ? false : aptoEsperado}`);
  if (!problemas || doAlvo.status === esperado)
    console.log(`sabotagem ${sabotagem} ok: derrubou ${check} (${doAlvo.status})`);
}

// 5) o caminho SEM --origem: o check não pode AFIRMAR o que não avaliou (B.1.2)
{
  const srv = await iniciar({ sabotagem: "manifesto-same-site" });
  process.env.APH_SESSAO = srv.sessao;
  process.env.APH_CREDENCIAL_APP = srv.credencialApp;
  const { resultados, apto } = await rodarSuiteFederacao(srv.url, { appId: srv.appId, ...silencio });
  await srv.fechar();
  const r = resultados.find((x) => x.id === "manifesto-fronteiras");
  if (r?.status !== "aviso")
    reprovar(`sem --origem, manifesto-fronteiras deveria sair "aviso" (o B.1.2 não é avaliável), obteve "${r?.status}" (${r?.detalhe})`);
  else if (/site distinto do hospedeiro, ids/.test(r.detalhe))
    reprovar("sem --origem, o detalhe do check afirma ter verificado site distinto — evidência falsa");
  else if (!apto)
    reprovar("sem --origem, o alvo não deveria ser reprovado por algo que não foi avaliado");
  else console.log("sem --origem ok: o check avisa em vez de afirmar o que não avaliou");
}

// 6) o caminho COM --origem: ele também não pode afirmar o que não avaliou.
// Reportado pelo laboratório A (mensagem 003, §5): ele PASSAVA neste check e
// declarava não implementar o B.1.2. O check lê o manifesto de uma aplicação já
// admitida — ausência de colisão naquele par não é prova de que o hospedeiro
// recuse. Enquanto não houver rota de admissão normativa para sondar (lacuna 19),
// o veredito honesto é aviso, e o detalhe precisa dizer o que ficou de fora.
{
  const srv = await iniciar();
  process.env.APH_SESSAO = srv.sessao;
  process.env.APH_CREDENCIAL_APP = srv.credencialApp;
  // Origem de site comprovadamente distinto do da aplicação do hospedeiro íntegro.
  const { resultados } = await rodarSuiteFederacao(srv.url, { appId: srv.appId, origemHospedeiro: "https://hospedeiro-de-outro-site.example", ...silencio });
  await srv.fechar();
  const r = resultados.find((x) => x.id === "manifesto-fronteiras");
  if (r?.status === "ok")
    reprovar(`com --origem, manifesto-fronteiras saiu "ok" — ausência de colisão neste manifesto não prova que o hospedeiro RECUSE um same-site; detalhe: ${r.detalhe}`);
  else if (!/não prova que o hospedeiro recuse/i.test(r?.detalhe || ""))
    reprovar(`com --origem, o detalhe não diz que a recusa (B.1.2) ficou por verificar; detalhe: ${r?.detalhe}`);
  else console.log("com --origem ok: o check distingue 'esta app não colide' de 'o hospedeiro recusa'");
}

if (problemas) { console.error(`\nautoteste da federação: ${problemas} problema(s)`); process.exit(1); }
console.log(`\nautoteste da federação ok: hospedeiro íntegro passa em tudo; ${SABOTAGENS.length}/${SABOTAGENS.length} sabotagens detectadas pelo check certo; todo check tem sabotagem.`);
