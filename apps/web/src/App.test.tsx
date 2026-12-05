// A casca da aplicação: modo autônomo × modo embarcado, tema, idioma e navegação.
//
// Requisitos: RI-09 e RI-10 da spec 002 (embarcada renderiza APENAS o conteúdo, dentro de
// iframe real), RI-06/RI-07/RI-08 (tema próprio com os tokens do inquilino por cima) e o
// §B.4.1 do Anexo B (recusa de subir nomeando o parâmetro de admissão que faltou).
import { describe, expect, it, vi } from "vitest";
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { act, render } from "@testing-library/react";
import { App } from "./App";
import { PROJETO, PROJETO_RESUMO, clienteFalso } from "./testes/apoio";

const ADMISSAO = {
  // O `MODE` que o Vitest entrega ao `import.meta.env` que o `main.tsx` repassa. Sem ele a
  // casca monta a superfície de produção (spec 013, RI-05: falha fechada, ver abaixo).
  MODE: "test",
  VITE_GHD_HOST_ORIGIN: "https://fundacao.exemplo",
  VITE_GHD_HOST_BASE_URL: "https://fundacao.exemplo/api",
  VITE_GHD_APP_ID: "toc",
  VITE_GHD_EMBED_URL: "https://toc.exemplo/embarcado?embarcado=1",
};

function montar(props: Partial<React.ComponentProps<typeof App>> = {}) {
  return render(
    <App
      cliente={clienteFalso()}
      ambiente={ADMISSAO}
      url="https://toc.exemplo/toc/projetos"
      pai={{}}
      enviar={vi.fn()}
      {...props}
    />,
  );
}

describe("modo autônomo", () => {
  it("mostra a casca própria: navegação, idioma e tema", async () => {
    montar();
    expect(screen.getByRole("banner")).toBeInTheDocument();
    expect(within(screen.getByRole("navigation")).getByRole("button", { name: /Projetos/ })).toBeInTheDocument();
    expect(await screen.findByText("Evasão no primeiro semestre")).toBeInTheDocument();
  });

  it("troca de idioma sem recarregar", async () => {
    montar();
    await screen.findByText("Evasão no primeiro semestre");
    await userEvent.click(screen.getByRole("button", { name: "English" }));
    expect(screen.getByRole("heading", { name: "Projects", level: 1 })).toBeInTheDocument();
  });

  it("navega para a lixeira e volta", async () => {
    montar();
    await userEvent.click(within(screen.getByRole("navigation")).getByRole("button", { name: /Lixeira/ }));
    expect(await screen.findByText(/Lixeira vazia/)).toBeInTheDocument();
    await userEvent.click(within(screen.getByRole("navigation")).getByRole("button", { name: /Projetos/ }));
    expect(await screen.findByText("Evasão no primeiro semestre")).toBeInTheDocument();
  });

  it("abre a ferramenta do projeto: ARA para projeto de ARA", async () => {
    montar();
    await userEvent.click(await screen.findByRole("button", { name: /Abrir/ }));
    expect(await screen.findByRole("button", { name: /Prazos são perdidos/ })).toBeInTheDocument();
  });

  // M4 (spec 008): as três árvores de futuro e a cadeia entram no roteamento da casca.
  // Enquanto não entravam, abrir um projeto `arf` da lista caía na Árvore da Realidade
  // Atual — a tela errada para o dado certo, que é a forma mais silenciosa de um
  // roteamento estar quebrado.
  it("abre a ferramenta do projeto: Árvore da Realidade Futura para projeto `arf`", async () => {
    const cliente = clienteFalso({
      projetos: {
        listar: async () => [
          {
            ...PROJETO_RESUMO,
            id: "p-arf",
            nome: "Futuro da conferência documental",
            ferramenta: "arf" as const,
          },
        ],
        lixeira: async () => [],
        abrir: async () => PROJETO,
        criar: async () => PROJETO,
        excluir: async () => PROJETO_RESUMO,
        restaurar: async () => PROJETO_RESUMO,
      },
    });
    montar({ cliente });
    await userEvent.click(await screen.findByRole("button", { name: /Abrir/ }));
    expect(
      await screen.findByRole("region", { name: /Ramos negativos/ }),
    ).toBeInTheDocument();
  });

  // A cadeia SEMPRE parte de um elemento encadeado — é a travessia de uma análise, não uma
  // seção do menu. Por isso ela se abre de dentro de uma ferramenta, e não da casca: um
  // item de menu teria de inventar de qual projeto a cadeia é.
  it("da ferramenta aberta se chega à cadeia da análise", async () => {
    const cliente = clienteFalso({
      projetos: {
        listar: async () => [
          { ...PROJETO_RESUMO, id: "p-arf", nome: "Futuro", ferramenta: "arf" as const },
        ],
        lixeira: async () => [],
        abrir: async () => PROJETO,
        criar: async () => PROJETO,
        excluir: async () => PROJETO_RESUMO,
        restaurar: async () => PROJETO_RESUMO,
      },
    });
    montar({ cliente });
    await userEvent.click(await screen.findByRole("button", { name: /Abrir/ }));
    await userEvent.click(await screen.findByRole("button", { name: "A cadeia" }));
    expect(await screen.findByRole("region", { name: /Percurso da análise/ })).toBeInTheDocument();
  });

  it("aplica o tema próprio como variáveis CSS, mesmo sem hospedeiro", async () => {
    const { container } = montar();
    const raiz = container.querySelector(".aplicacao") as HTMLElement;
    expect(raiz.style.getPropertyValue("--toc-color-primary")).toMatch(/#/);
    expect(raiz.style.getPropertyValue("--toc-color-text")).toMatch(/#/);
  });

  it("não fala no canal quando não está embarcada", () => {
    const enviar = vi.fn();
    montar({ enviar });
    expect(enviar).not.toHaveBeenCalled();
  });
});

describe("modo embarcado (§B.8.1: só conteúdo)", () => {
  const URL_EMBARCADA = "https://toc.exemplo/embarcado?embarcado=1";

  it("não renderiza cabeçalho, navegação nem rodapé próprios", async () => {
    montar({ url: URL_EMBARCADA });
    await waitFor(() => expect(screen.queryByRole("banner")).toBeNull());
    expect(screen.queryByRole("navigation")).toBeNull();
    expect(screen.queryByRole("contentinfo")).toBeNull();
    // O conteúdo continua lá: embarcada não quer dizer vazia.
    expect(await screen.findByText("Evasão no primeiro semestre")).toBeInTheDocument();
  });

  it("fala primeiro: emite ghd.ready com targetOrigin dirigido", () => {
    const enviar = vi.fn();
    montar({ url: URL_EMBARCADA, enviar });
    expect(enviar).toHaveBeenCalledTimes(1);
    expect(enviar.mock.calls[0]![0]).toEqual({
      protocol: "ghd",
      v: 1,
      type: "ghd.ready",
      payload: { app_id: "toc" },
    });
    expect(enviar.mock.calls[0]![1]).toBe("https://fundacao.exemplo");
  });

  it("recusa subir sem parâmetro de admissão, dizendo QUAL faltou (§B.4.1)", () => {
    montar({
      url: URL_EMBARCADA,
      ambiente: { ...ADMISSAO, VITE_GHD_HOST_BASE_URL: "" },
    });
    const alerta = screen.getByRole("alert");
    expect(alerta).toHaveTextContent(/VITE_GHD_HOST_BASE_URL/);
    expect(screen.queryByText("Evasão no primeiro semestre")).toBeNull();
  });

  it("veste os tokens do inquilino por cima do tema próprio quando o handshake chega", async () => {
    // `source` de um MessageEvent é somente-leitura no jsdom e só aceita uma janela real;
    // por isso a janela "pai" do teste é a própria `window`, que é o que o navegador
    // entrega em `event.source` quando o hospedeiro responde.
    const { container } = montar({ url: URL_EMBARCADA, pai: window });
    await act(async () => {
      window.dispatchEvent(
        new MessageEvent("message", {
          source: window,
          origin: "https://fundacao.exemplo",
          data: {
            protocol: "ghd",
            v: 1,
            type: "ghd.handshake",
            payload: {
              token: "ghdg_grant",
              tenant: { id: "inq-horizonte", name: "Instituição Horizonte" },
              capabilities: ["toc:read"],
              theme: { tokens: { "color-primary": "#7c3aed" } },
            },
          },
        }),
      );
    });
    const raiz = container.querySelector(".aplicacao") as HTMLElement;
    await waitFor(() => expect(raiz.style.getPropertyValue("--toc-color-primary")).toBe("#7c3aed"));
    // O que não veio continua vestido pelo fallback próprio (§B.4.3).
    expect(raiz.style.getPropertyValue("--toc-color-text")).toMatch(/#/);
  });

  it("descarta mensagem de origem estranha, sem efeito e sem resposta", async () => {
    const enviar = vi.fn();
    const { container } = montar({ url: URL_EMBARCADA, pai: window, enviar });
    enviar.mockClear();
    await act(async () => {
      window.dispatchEvent(
        new MessageEvent("message", {
          source: window,
          origin: "https://invasor.exemplo",
          data: {
            protocol: "ghd",
            v: 1,
            type: "ghd.handshake",
            payload: { token: "x", theme: { tokens: { "color-primary": "#ff0000" } } },
          },
        }),
      );
    });
    await waitFor(() => expect(enviar).not.toHaveBeenCalled());
    const raiz = container.querySelector(".aplicacao") as HTMLElement;
    expect(raiz.style.getPropertyValue("--toc-color-primary")).not.toBe("#ff0000");
  });
});

describe("idioma pela URL", () => {
  it("abre em inglês quando a URL de embarque pede inglês", async () => {
    montar({ url: "https://toc.exemplo/toc/projetos?idioma=en" });
    expect(await screen.findByRole("heading", { name: "Projects", level: 1 })).toBeInTheDocument();
  });
});

// Spec 013, RI-05 e T-44 (1): no build de produção a interface NÃO oferece navegação para
// os módulos excluídos da superfície — ARA, ARF, APR, AT, cadeia, focalização e lixeira —
// nem o botão de derivar a nuvem da ARA. A lista vem de `telas/superficie-de-producao.json`
// (gerado da mesma superfície do serviço), nunca de uma segunda lista escrita aqui. Em
// desenvolvimento, tudo continua oferecido. O 404 das rotas, do lado do serviço, fica.
describe("superfície de produção na navegação (spec 013, RI-05)", () => {
  const FERRAMENTAS = ["ara", "generico", "arf", "apr", "at", "focalizacao", "nc", "snt"] as const;
  const OFERECIDAS_NA_PRODUCAO = ["nc", "snt"];

  function clienteComTodasAsFerramentas() {
    return clienteFalso({
      projetos: {
        listar: async () =>
          FERRAMENTAS.map((ferramenta) => ({
            ...PROJETO_RESUMO,
            id: `p-${ferramenta}`,
            nome: `Projeto ${ferramenta}`,
            ferramenta,
          })),
        lixeira: async () => [],
        abrir: async () => PROJETO,
        criar: async () => PROJETO,
        excluir: async () => PROJETO_RESUMO,
        restaurar: async () => PROJETO_RESUMO,
      },
    });
  }

  function linhaDo(ferramenta: string) {
    const linha = screen.getByText(`Projeto ${ferramenta}`).closest("tr");
    if (!linha) throw new Error(`linha do projeto ${ferramenta} ausente`);
    return linha as HTMLElement;
  }

  async function montarNo(MODE: string | undefined) {
    montar({ cliente: clienteComTodasAsFerramentas(), ambiente: { ...ADMISSAO, MODE } });
    await screen.findByText("Projeto snt");
  }

  it("no build de produção: sem focalização nem lixeira na casca, e só NC e S&T abrem", async () => {
    await montarNo("production");
    const navegacao = screen.getByRole("navigation");
    expect(within(navegacao).getByRole("button", { name: /Projetos/ })).toBeInTheDocument();
    expect(within(navegacao).queryByRole("button", { name: /Focalização/ })).toBeNull();
    expect(within(navegacao).queryByRole("button", { name: /Lixeira/ })).toBeNull();
    const abrem = FERRAMENTAS.filter(
      (f) => within(linhaDo(f)).queryByRole("button", { name: /Abrir/ }) !== null,
    );
    expect(abrem).toEqual(OFERECIDAS_NA_PRODUCAO);
    expect(screen.queryByRole("button", { name: /Derivar da ARA/ })).toBeNull();
  });

  // Resíduo da RI-05 (§3c do qa-report): as AÇÕES cujas rotas a restrita não monta —
  // `POST /toc/ara/projetos`, `POST /toc/projetos` e `DELETE /toc/projetos/{id}` — também saem,
  // derivadas da mesma superfície: cria-se só a ferramenta cujo destino é oferecido, e a
  // exclusão (suave, vai para a lixeira) só existe onde a lixeira existe.
  it("no build de produção: cria só NC e S&T, e nenhum projeto ganha Excluir", async () => {
    await montarNo("production");
    const opcoes = within(screen.getByLabelText(/Ferramenta/)).getAllByRole("option");
    expect(opcoes.map((o) => (o as HTMLOptionElement).value)).toEqual(OFERECIDAS_NA_PRODUCAO);
    expect(screen.queryByRole("button", { name: /Excluir/ })).toBeNull();
  });

  it.each([[undefined], [""], ["staging"], ["Production"]])(
    "MODE=%j fora de desenvolvimento e teste também é produção (falha fechada)",
    async (modo) => {
      await montarNo(modo);
      expect(within(screen.getByRole("navigation")).queryByRole("button", { name: /Lixeira/ })).toBeNull();
      expect(within(linhaDo("ara")).queryByRole("button", { name: /Abrir/ })).toBeNull();
    },
  );

  it("em desenvolvimento: tudo oferecido, e a ARA aberta mostra o botão de derivar a nuvem", async () => {
    await montarNo("development");
    const navegacao = screen.getByRole("navigation");
    expect(within(navegacao).getByRole("button", { name: /Focalização/ })).toBeInTheDocument();
    expect(within(navegacao).getByRole("button", { name: /Lixeira/ })).toBeInTheDocument();
    const abrem = FERRAMENTAS.filter(
      (f) => within(linhaDo(f)).queryByRole("button", { name: /Abrir/ }) !== null,
    );
    expect(abrem).toEqual([...FERRAMENTAS]);
    const opcoes = within(screen.getByLabelText(/Ferramenta/)).getAllByRole("option");
    expect(opcoes.map((o) => (o as HTMLOptionElement).value)).toEqual(["ara", "nc", "snt", "generico"]);
    expect(screen.getAllByRole("button", { name: /Excluir/ })).toHaveLength(FERRAMENTAS.length);
    await userEvent.click(within(linhaDo("ara")).getByRole("button", { name: /Abrir/ }));
    expect(await screen.findByRole("button", { name: /Derivar da ARA/ })).toBeInTheDocument();
  });
});
