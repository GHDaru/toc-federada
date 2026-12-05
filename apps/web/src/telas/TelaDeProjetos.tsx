/**
 * A lista de projetos — a porta de entrada da aplicação (RI-01 da spec 004).
 *
 * Siglas, uma vez: **ARA** — Árvore da Realidade Atual · **NC** — Nuvem de Conflito ·
 * **RI** — requisito de interface.
 *
 * A exclusão é **suave** e a confirmação **nomeia o projeto**: quem confirma "excluir?" sem
 * ver o nome confirma o projeto errado uma vez a cada tantas. O item vai para a lixeira,
 * que é uma vista separada (RI-02), e volta de lá.
 */
import { useCallback, useState } from "react";
import type { Cliente } from "../api/cliente";
import type { ProjetoResumo } from "../dominio/tipos";

/** As ferramentas que a lista sabe criar. Uma a mais aqui é uma linha a mais em `criar`. */
type Ferramenta = "generico" | "ara" | "nc" | "snt";

/** A ordem em que o formulário oferece as ferramentas; a primeira permitida vem escolhida. */
const FERRAMENTAS_CRIAVEIS: readonly Ferramenta[] = ["ara", "nc", "snt", "generico"];
import { Carregando, EstadoDeErro, EstadoVazio } from "../componentes/Estados";
import { mensagemDeErro } from "../componentes/mensagemDeErro";
import { useRecurso } from "../estado/useRecurso";
import { useI18n } from "../i18n";

export interface TelaDeProjetosProps {
  cliente: Cliente;
  aoAbrir(projeto: ProjetoResumo): void;
  /**
   * Se o projeto tem para onde abrir neste build (spec 013, RI-05): no de produção, projeto
   * de módulo excluído da superfície não ganha o botão. Ausente = todos abrem.
   */
  podeAbrir?(projeto: ProjetoResumo): boolean;
  /**
   * Se a ferramenta pode nascer neste build (spec 013, resíduo da RI-05): no de produção, só
   * a ferramenta cujo destino a superfície oferece — as outras rotas de criação não existem
   * lá. Ausente = todas.
   */
  podeCriar?(ferramenta: Ferramenta): boolean;
  /**
   * Se a exclusão (suave, para a lixeira) existe neste build. Na produção a lixeira e o
   * `DELETE /toc/projetos/{id}` não são montados. Ausente = existe.
   */
  podeExcluir?: boolean;
}

export function TelaDeProjetos({
  cliente,
  aoAbrir,
  podeAbrir = () => true,
  podeCriar = () => true,
  podeExcluir = true,
}: TelaDeProjetosProps) {
  const { t, tc, idioma } = useI18n();
  const buscar = useCallback(() => cliente.projetos.listar(), [cliente]);
  const { dado, carregando, erro, recarregar } = useRecurso<ProjetoResumo[]>(buscar, [cliente]);
  const [nome, setNome] = useState("");
  const [problema, setProblema] = useState("");
  const criaveis = FERRAMENTAS_CRIAVEIS.filter((f) => podeCriar(f));
  const [ferramenta, setFerramenta] = useState<Ferramenta>(criaveis[0] ?? "ara");
  // RF-01 do M5: a árvore de Estratégia & Táticas **não nasce sem meta global**. O campo
  // aparece só quando a ferramenta é a S&T — pedir meta global para uma Nuvem de
  // Conflito seria campo órfão, e campo órfão é o que ensina a preencher qualquer coisa.
  const [metaGlobal, setMetaGlobal] = useState("");
  const [excluindo, setExcluindo] = useState<ProjetoResumo | null>(null);
  const [erroDeAcao, setErroDeAcao] = useState<unknown>(null);
  const [ocupado, setOcupado] = useState(false);

  async function criar(evento: React.FormEvent) {
    evento.preventDefault();
    if (!nome.trim()) return;
    setOcupado(true);
    setErroDeAcao(null);
    try {
      if (ferramenta === "ara") await cliente.ara.criarProjeto(nome.trim(), problema.trim());
      else if (ferramenta === "nc") await cliente.nc.criarProjeto(nome.trim(), problema.trim());
      else if (ferramenta === "snt")
        await cliente.snt.criarProjeto(nome.trim(), metaGlobal.trim(), problema.trim());
      else await cliente.projetos.criar(nome.trim(), problema.trim());
      setNome("");
      setProblema("");
      setMetaGlobal("");
      await recarregar();
    } catch (falha) {
      setErroDeAcao(falha);
    } finally {
      setOcupado(false);
    }
  }

  async function confirmarExclusao() {
    if (!excluindo) return;
    const alvo = excluindo;
    setExcluindo(null);
    setOcupado(true);
    try {
      await cliente.projetos.excluir(alvo.id);
      await recarregar();
    } catch (falha) {
      setErroDeAcao(falha);
    } finally {
      setOcupado(false);
    }
  }

  return (
    <section className="tela tela-de-projetos">
      <div className="cabecalho-da-tela">
        <h1>{t("projetos.titulo")}</h1>
        <p>{t("projetos.descricao")}</p>
      </div>

      {criaveis.length > 0 ? (
        <form className="formulario-de-projeto" onSubmit={criar}>
          <label htmlFor="nome-do-projeto">{t("projetos.nome")}</label>
          <input
            id="nome-do-projeto"
            value={nome}
            placeholder={t("projetos.nome_placeholder")}
            onChange={(e) => setNome(e.target.value)}
          />
          <label htmlFor="problema-do-projeto">{t("projetos.problema")}</label>
          <input
            id="problema-do-projeto"
            value={problema}
            placeholder={t("projetos.problema_placeholder")}
            onChange={(e) => setProblema(e.target.value)}
          />
          <label htmlFor="ferramenta-do-projeto">{t("projetos.ferramenta")}</label>
          <select
            id="ferramenta-do-projeto"
            value={ferramenta}
            onChange={(e) => setFerramenta(e.target.value as Ferramenta)}
          >
            {criaveis.map((f) => (
              <option key={f} value={f}>
                {t(`ferramenta.${f}`)}
              </option>
            ))}
          </select>
          {ferramenta === "snt" ? (
            <>
              <label htmlFor="meta-global-do-projeto">{t("snt.meta_global")}</label>
              <input
                id="meta-global-do-projeto"
                value={metaGlobal}
                placeholder={t("snt.meta_global_placeholder")}
                onChange={(e) => setMetaGlobal(e.target.value)}
              />
            </>
          ) : null}
          <button
            type="submit"
            disabled={ocupado || !nome.trim() || (ferramenta === "snt" && !metaGlobal.trim())}
          >
            {ocupado ? t("projetos.criando") : t("projetos.criar")}
          </button>
        </form>
      ) : null}

      {erroDeAcao ? (
        <p role="alert" className="erro">
          {mensagemDeErro(erroDeAcao, t)}
        </p>
      ) : null}

      {carregando ? <Carregando /> : null}
      {erro ? <EstadoDeErro erro={erro} aoTentarDeNovo={() => void recarregar()} /> : null}

      {!carregando && !erro && dado ? (
        dado.length === 0 ? (
          <EstadoVazio titulo={t("projetos.vazio_titulo")} texto={t("projetos.vazio_texto")} />
        ) : (
          <>
            <p className="contagem">{t("projetos.contagem", { n: dado.length })}</p>
            <table className="tabela">
              <thead>
                <tr>
                  <th scope="col">{t("projetos.nome")}</th>
                  <th scope="col">{t("projetos.ferramenta")}</th>
                  <th scope="col">{t("projetos.alterado_em")}</th>
                  <th scope="col">{t("projetos.acoes")}</th>
                </tr>
              </thead>
              <tbody>
                {dado.map((projeto) => (
                  <tr key={projeto.id}>
                    <th scope="row">{projeto.nome}</th>
                    <td>{tc("ferramenta", projeto.ferramenta, projeto.ferramenta)}</td>
                    <td>{new Date(projeto.alterado_em).toLocaleDateString(idioma)}</td>
                    <td className="acoes">
                      {podeAbrir(projeto) ? (
                        <button type="button" onClick={() => aoAbrir(projeto)}>
                          {t("projetos.abrir")}
                        </button>
                      ) : null}
                      {podeExcluir ? (
                        <button type="button" className="perigo" onClick={() => setExcluindo(projeto)}>
                          {t("projetos.excluir")}
                        </button>
                      ) : null}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        )
      ) : null}

      {excluindo ? (
        <div className="dialogo" role="dialog" aria-modal="true" aria-label={t("projetos.excluir")}>
          <p>{t("projetos.confirmar_exclusao", { nome: excluindo.nome })}</p>
          <div className="dialogo-acoes">
            <button type="button" onClick={() => setExcluindo(null)}>
              {t("app.cancelar")}
            </button>
            <button type="button" className="perigo" onClick={() => void confirmarExclusao()}>
              {t("app.confirmar")}
            </button>
          </div>
        </div>
      ) : null}
    </section>
  );
}
