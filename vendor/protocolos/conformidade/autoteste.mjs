// Autoteste da suíte de conformidade (Gate 3 do CI). Spec 026.
// Prova que a suíte funciona nos dois sentidos, no mesmo desenho do gate de wire:
//   1. servidor de referência ÍNTEGRO -> todos os checks passam (zero falha, zero aviso);
//   2. cada SABOTAGEM (um defeito deliberado) -> derruba EXATAMENTE o check alvo.
// Qualquer desvio termina com exit != 0 e o pipeline falha.
// Uso: node autoteste.mjs

import { iniciar, SABOTAGENS } from "./servidor-referencia.mjs";
import { rodarSuite } from "./suite.mjs";

// Todo check executável tem ao menos uma sabotagem que o derruba — se um check
// regredir para "sempre-ok", o gate percebe. `esperado: "aviso"` exercita o
// caminho 🟡 (DEVERIA não bloqueia: o veredito deve permanecer APTO).
const ALVO_DA_SABOTAGEM = {
  "seq-duplicado": { check: "seq-monotonico", esperado: "falha" },
  "replay-perde-evento": { check: "replay-integral", esperado: "falha" },
  "cancelamento-silencioso": { check: "cancelamento", esperado: "falha" },
  "evento-malformado": { check: "vocabulario-schema", esperado: "falha" },
  "erro-sem-codigo": { check: "erro-envelope", esperado: "falha" },
  "content-type-errado": { check: "transporte-sse", esperado: "falha" },
  "sessao-sem-id": { check: "superficie-sessao", esperado: "falha" },
  "terminador-ausente": { check: "terminador", esperado: "falha" },
  "esquece-apos-queda": { check: "replay-reconexao", esperado: "falha" },
  "snapshot-recusado": { check: "snapshot-aceito", esperado: "falha" },
  "snapshot-aberto": { check: "snapshot-fechado", esperado: "aviso", aptoEsperado: true },
};

let problemas = 0;
const reprovar = (msg) => { problemas++; console.error(`AUTOTESTE FALHOU: ${msg}`); };
// timeout de replay encurtado: o turno lento do servidor local leva ~1,2 s;
// 5 s dão folga de 4× sem arrastar o gate (só a sabotagem esquece-apos-queda o esgota)
const silencio = { log: () => {}, timeoutReplayMs: 5000 };

// 1) íntegro: tudo verde
{
  const srv = await iniciar({});
  const { resultados, apto } = await rodarSuite(srv.url, silencio);
  await srv.fechar();
  const naoOk = resultados.filter((r) => r.status !== "ok");
  if (!apto || naoOk.length) {
    reprovar(`servidor íntegro deveria passar em tudo; desvios: ${naoOk.map((r) => `${r.id}=${r.status} (${r.detalhe})`).join(" | ") || "veredito não-apto sem check reprovado"}`);
  } else {
    console.log(`íntegro ok: ${resultados.length}/${resultados.length} checks verificados`);
  }
}

// 2) sabotagens: cada uma derruba exatamente o check alvo
if (JSON.stringify([...SABOTAGENS].sort()) !== JSON.stringify(Object.keys(ALVO_DA_SABOTAGEM).sort())) {
  reprovar("lista de sabotagens do servidor diverge do mapa de alvos do autoteste");
}
for (const sabotagem of SABOTAGENS) {
  const { check, esperado, aptoEsperado } = ALVO_DA_SABOTAGEM[sabotagem];
  const srv = await iniciar({ sabotagem });
  const { resultados, apto } = await rodarSuite(srv.url, silencio);
  await srv.fechar();
  const doAlvo = resultados.find((r) => r.id === check);
  if (!doAlvo) { reprovar(`sabotagem ${sabotagem}: check alvo ${check} não rodou`); continue; }
  if (doAlvo.status !== esperado) {
    reprovar(`sabotagem ${sabotagem}: check alvo ${check} deveria obter "${esperado}", obteve "${doAlvo.status}" (${doAlvo.detalhe})`);
    continue;
  }
  if (aptoEsperado !== undefined && apto !== aptoEsperado) {
    reprovar(`sabotagem ${sabotagem}: veredito apto=${apto}, esperado ${aptoEsperado} (AVISO não pode bloquear)`);
    continue;
  }
  // efeitos colaterais em outros checks são aceitáveis (um defeito real também os teria);
  // o que o gate exige é que o check alvo detecte o defeito com o status certo.
  console.log(`sabotagem ${sabotagem} ok: ${check} → ${esperado} — "${doAlvo.detalhe}"`);
}

// 3) camada de perfis (spec 027): traduz sem afrouxar.
//    (a) alvo CONFORME que fala dialeto local + perfil correspondente -> passa em tudo.
const PERFIL_DIALETO_LOCAL = {
  nome: "dialeto local (teste)",
  operacoes: {
    criarSessao: { metodo: "POST", path: "/chat/sessions", corpo: {} },
    enviarMensagem: { metodo: "POST", path: "/chat/sessions/{sessao}/messages" },
    replay: { metodo: "GET", path: "/chat/sessions/{sessao}/events", paramAfter: "after" },
    cancelar: { metodo: "DELETE", path: "/chat/sessions/{sessao}/stream" },
  },
  campos: { sessaoId: "id", texto: "text", snapshot: "snapshot" },
  kinds: { thinking: "thought", done: "finished" },
};
{
  const srv = await iniciar({ dialeto: "local" });
  const { resultados, apto } = await rodarSuite(srv.url, { ...silencio, perfil: PERFIL_DIALETO_LOCAL });
  await srv.fechar();
  const naoOk = resultados.filter((r) => r.status !== "ok");
  if (!apto || naoOk.length) reprovar(`alvo conforme em dialeto local deveria passar com o perfil; desvios: ${naoOk.map((r) => `${r.id}=${r.status} (${r.detalhe})`).join(" | ")}`);
  else console.log(`perfil traduz ok: dialeto local (prefixo /chat, id, thought/finished) → ${resultados.length}/${resultados.length} verificados`);

  // (b) o MESMO alvo sem perfil (nomes/paths canônicos esperados) tem de reprovar —
  //     prova que o verde acima veio da tradução, não de leniência da suíte.
  const srv2 = await iniciar({ dialeto: "local" });
  const semPerfil = await rodarSuite(srv2.url, silencio);
  await srv2.fechar();
  if (semPerfil.apto) reprovar("alvo em dialeto local passou SEM perfil — a suíte está lenient demais");
  else console.log(`perfil é necessário ok: sem perfil o mesmo alvo reprova (${semPerfil.resultados.filter((r) => r.status === "falha").length} falha[s])`);
}

// (c) perfil NÃO isenta, eixo das OPERAÇÕES: declarar ausente derruba o check.
{
  const srv = await iniciar({});
  const perfilSemCancelamento = { nome: "sem cancelamento (teste)", operacoes: { cancelar: null } };
  const { resultados, apto } = await rodarSuite(srv.url, { ...silencio, perfil: perfilSemCancelamento });
  await srv.fechar();
  const cancel = resultados.find((r) => r.id === "cancelamento");
  if (cancel?.status !== "falha" || apto) {
    reprovar(`perfil que declara cancelamento ausente deveria FALHAR o check (obteve "${cancel?.status}", apto=${apto}) — perfil não pode virar isenção`);
  } else {
    console.log(`perfil não isenta (operações) ok: operação declarada ausente → cancelamento falha ("${cancel.detalhe.slice(0, 60)}…")`);
  }
}

// (d) perfil NÃO isenta, eixo do VOCABULÁRIO: o mapa de nomes não pode lavar
//     conformidade. Achado crítico da revisão independente da spec 027 — sem a
//     guarda, `{done: "content"}` fazia um alvo SEM terminador passar 11/11.
{
  const ataques = [
    { nome: "roubo de nome canônico", kinds: { done: "content" }, alvo: "terminador-ausente" },
    { nome: "fusão de dois tipos num nome", kinds: { done: "thought", thinking: "thought" }, alvo: "terminador-ausente" },
  ];
  for (const ataque of ataques) {
    const srv = await iniciar({ sabotagem: ataque.alvo });
    let recusado = false, detalhe = "";
    try {
      const { apto } = await rodarSuite(srv.url, { ...silencio, perfil: { nome: `ataque: ${ataque.nome}`, kinds: ataque.kinds } });
      detalhe = `a suíte ACEITOU o perfil e devolveu apto=${apto}`;
    } catch (e) {
      recusado = /perfil inválido/.test(e.message);
      detalhe = e.message;
    } finally {
      await srv.fechar();
    }
    if (!recusado) reprovar(`ataque de vocabulário "${ataque.nome}" não foi barrado: ${detalhe}`);
    else console.log(`perfil não isenta (vocabulário) ok: ${ataque.nome} recusado na carga`);
  }
  // e o contraponto: tradução legítima (nome local que não é canônico) segue passando —
  // provado por (a) acima, que usa thought/finished com o servidor em dialeto local.
}

if (problemas) {
  console.error(`\nautoteste: ${problemas} problema(s) — a suíte NÃO está provando o que promete.`);
  process.exit(1);
}
console.log(`\nautoteste ok: íntegro passa em tudo; ${SABOTAGENS.length}/${SABOTAGENS.length} sabotagens detectadas pelo check certo; camada de perfis traduz, é necessária e não isenta.`);
