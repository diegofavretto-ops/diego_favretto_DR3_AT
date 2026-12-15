"""Interface Streamlit independente de qualquer servidor FastAPI.

Rode com: python -m streamlit run app/streamlit_app.py
"""

import uuid
import sys
from pathlib import Path

# Permite executar `streamlit run app/streamlit_app.py` a partir da pasta raiz.
RAIZ_PROJETO = str(Path(__file__).resolve().parent.parent)
if RAIZ_PROJETO not in sys.path:
    sys.path.insert(0, RAIZ_PROJETO)

import pandas as pd
import streamlit as st

from app.dados import (DadosIndisponiveis, listar_partidas,
                       obter_escalacoes, obter_eventos_brutos)
from app.analise import (comparar_jogadores, dados_resumo, eventos_principais,
                         estatisticas_jogadores, jogadores, narracao_sem_llm,
                         perfil_jogador, resumo_sem_llm)
from app.llm import LLMIndisponivel, chave_disponivel, gerar_texto


st.set_page_config(page_title="Futebol | StatsBomb + IA", page_icon="⚽", layout="wide")
st.title("⚽ Análise de partidas de futebol")
st.caption("Dados: StatsBomb Open Data | FastAPI, Streamlit e LangChain | Projeto acadêmico")


@st.cache_data(ttl=3600, show_spinner=False)
def carregar_eventos(match_id: int) -> pd.DataFrame:
    return obter_eventos_brutos(match_id)


@st.cache_data(ttl=3600, show_spinner=False)
def carregar_partidas(competicao: int, temporada: int) -> pd.DataFrame:
    return listar_partidas(competicao, temporada)


@st.cache_data(ttl=3600, show_spinner=False)
def carregar_escalacoes(match_id: int) -> dict:
    return obter_escalacoes(match_id)


if "partida_ativa" not in st.session_state:
    st.session_state.partida_ativa = 3888702  # Brasil x Itália, final da Copa de 1970.

st.sidebar.header("Selecionar partida")
st.sidebar.caption("Exemplo: Copa do Mundo 1970 (competição 43, temporada 272)")
comp_id = st.sidebar.number_input("ID da competição", min_value=1, value=43, step=1)
season_id = st.sidebar.number_input("ID da temporada", min_value=1, value=272, step=1)
if st.sidebar.button("Buscar partidas disponíveis"):
    try:
        with st.spinner("Consultando lista de partidas..."):
            st.session_state.lista_partidas = carregar_partidas(comp_id, season_id)
    except DadosIndisponiveis as exc:
        st.sidebar.error(str(exc))

if "lista_partidas" in st.session_state and not st.session_state.lista_partidas.empty:
    df_partidas = st.session_state.lista_partidas
    mapa_partidas = {}
    for _, row in df_partidas.iterrows():
        ident = int(row["match_id"])
        nome = f"{row.get('home_team', '?')} x {row.get('away_team', '?')} — {row.get('match_date', '')} (ID {ident})"
        mapa_partidas[nome] = ident
    selecionada = st.sidebar.selectbox("Partida da lista", list(mapa_partidas))
    if st.sidebar.button("Usar partida da lista"):
        st.session_state.partida_ativa = mapa_partidas[selecionada]

with st.sidebar.form("form_partida"):
    id_manual = st.number_input("Ou digite o ID da partida", min_value=1,
                                value=int(st.session_state.partida_ativa), step=1)
    aplicar = st.form_submit_button("Carregar partida por ID", use_container_width=True)
    if aplicar:
        st.session_state.partida_ativa = id_manual

match_id = int(st.session_state.partida_ativa)
st.sidebar.markdown(f"**Partida em análise:** `{match_id}`")
st.sidebar.info("Uma chave GROQ_API_KEY é necessária para sumarização e narração por LLM e para o agente ReAct.")

try:
    with st.spinner("Lendo eventos públicos da StatsBomb..."):
        eventos = carregar_eventos(match_id)
except DadosIndisponiveis as exc:
    st.error(str(exc))
    st.info("Confira sua internet, o ID e se a partida faz parte do StatsBomb Open Data.")
    st.stop()

dados = dados_resumo(eventos, match_id)
nomes = jogadores(eventos)
st.subheader(f"Partida {match_id}")
col1, col2, col3, col4 = st.columns(4)
col1.metric("Eventos brutos", len(eventos))
col2.metric("Jogadores identificados", len(nomes))
col3.metric("Gols registrados", len(dados["gols"]) + len(dados["gols_contra"]))
col4.metric("Cartões registrados", len(dados["cartoes"]))
st.caption(dados["aviso"])

aba_resumo, aba_jogadores, aba_narracao, aba_agente, aba_eventos = st.tabs(
    ["Resumo da partida", "Perfil e comparação", "Narração", "Agente ReAct", "Explorar eventos"]
)

with aba_resumo:
    st.subheader("Resumo factual dos dados")
    st.write(resumo_sem_llm(dados))
    st.caption("O texto acima é determinístico, sem uso de modelo de linguagem.")
    if st.button("Gerar sumarização com LLM"):
        try:
            with st.spinner("Gerando resumo com a LLM..."):
                st.session_state.resumo_llm = (match_id, gerar_texto(dados, "resumo"))
        except LLMIndisponivel as exc:
            st.error(str(exc))
    if st.session_state.get("resumo_llm", (None,))[0] == match_id:
        st.success("Sumarização gerada por LLM")
        st.write(st.session_state.resumo_llm[1])
    st.subheader("Eventos principais")
    st.dataframe(pd.DataFrame(eventos_principais(eventos, limite=100)), hide_index=True, use_container_width=True)

with aba_jogadores:
    if not nomes:
        st.warning("Não há jogadores identificados nos eventos.")
    else:
        atleta = st.selectbox("Selecione um jogador", nomes)
        perfil = perfil_jogador(eventos, atleta, carregar_escalacoes(match_id))
        a, b, c, d = st.columns(4)
        a.metric("Passes", perfil["passes"])
        b.metric("Finalizações", perfil["finalizacoes"])
        c.metric("Desarmes", perfil["desarmes"])
        d.metric("Minutos", perfil["minutos_jogados"] if perfil["minutos_jogados"] is not None else "N/D")
        st.dataframe(pd.DataFrame([perfil]), hide_index=True, use_container_width=True)
        st.caption("Desarmes = eventos Duel com duel_type=Tackle. Minutos indisponíveis são mostrados como N/D.")
        st.subheader("Ranking de jogadores")
        ranking = estatisticas_jogadores(eventos)
        metrica = st.selectbox("Estatística do gráfico", ["passes", "finalizacoes", "desarmes"])
        st.bar_chart(ranking.sort_values(metrica, ascending=False).head(12).set_index("jogador")[[metrica]])
        st.subheader("Comparação entre jogadores")
        c1, c2 = st.columns(2)
        j1 = c1.selectbox("Jogador 1", nomes, index=0)
        j2 = c2.selectbox("Jogador 2", nomes, index=min(1, len(nomes)-1))
        comparacao = comparar_jogadores(eventos, j1, j2, carregar_escalacoes(match_id))
        st.dataframe(pd.DataFrame([comparacao["jogador_1"], comparacao["jogador_2"]]),
                     hide_index=True, use_container_width=True)

with aba_narracao:
    estilos = {"Formal": "formal", "Humorístico": "humoristico", "Técnico": "tecnico"}
    escolha = st.selectbox("Estilo de narração", list(estilos))
    estilo = estilos[escolha]
    st.write(narracao_sem_llm(dados, estilo))
    st.caption("Prévia factual sem LLM. Para uma narrativa gerada por modelo, clique abaixo.")
    if st.button("Gerar narração com LLM"):
        try:
            with st.spinner("Gerando narração com a LLM..."):
                st.session_state.narracao_llm = (match_id, estilo, gerar_texto(dados, "narracao", estilo))
        except LLMIndisponivel as exc:
            st.error(str(exc))
    resp = st.session_state.get("narracao_llm", (None, None, None))
    if resp[0] == match_id and resp[1] == estilo:
        st.success("Narração gerada por LLM")
        st.write(resp[2])

with aba_agente:
    st.subheader("Agente LangChain com ferramentas (ReAct)")
    st.write("Ferramentas disponíveis: consulta de eventos, comparação de jogadores e ranking de passes/finalizações/desarmes por período.")
    st.caption("O agente usa memória conversacional InMemorySaver durante esta sessão. Não utiliza o servidor FastAPI.")
    if not chave_disponivel():
        st.warning("Configure GROQ_API_KEY no arquivo .env para conversar com o agente.")
    else:
        try:
            if st.session_state.get("id_agente") != match_id:
                from app.agente import criar_agente
                st.session_state.agente = criar_agente(eventos, match_id, carregar_escalacoes(match_id))
                st.session_state.id_agente = match_id
                st.session_state.thread_id = str(uuid.uuid4())
                st.session_state.historico = []
            if st.button("Nova conversa"):
                st.session_state.thread_id = str(uuid.uuid4())
                st.session_state.historico = []
            for papel, mensagem in st.session_state.historico:
                with st.chat_message(papel):
                    st.write(mensagem)
            pergunta = st.chat_input("Ex.: Quem teve mais finalizações no primeiro tempo?")
            if pergunta:
                st.session_state.historico.append(("user", pergunta))
                with st.chat_message("user"):
                    st.write(pergunta)
                with st.chat_message("assistant"):
                    with st.spinner("Consultando ferramentas..."):
                        from app.agente import perguntar_ao_agente
                        try:
                            resposta = perguntar_ao_agente(st.session_state.agente, pergunta,
                                                          st.session_state.thread_id)
                        except Exception as exc:
                            resposta = "Não foi possível consultar o agente. Verifique o modelo, a chave e os limites da API."
                        st.write(resposta)
                st.session_state.historico.append(("assistant", resposta))
        except (LLMIndisponivel, ImportError) as exc:
            st.error(f"Agente não disponível: {exc}")
    st.caption("Perguntas sugeridas: Quem deu mais passes? Quem mais finalizou no 1º tempo? Compare dois jogadores.")

with aba_eventos:
    st.subheader("Filtros de eventos")
    tipos = ["Todos", "Gol", "Gol contra", "Assistência", "Cartão", "Finalização"]
    filtro = st.selectbox("Tipo de evento", tipos)
    periodo = st.selectbox("Período", [0, 1, 2, 3, 4], format_func=lambda x: "Todos" if x == 0 else str(x))
    df_eventos = pd.DataFrame(eventos_principais(eventos, filtro,
                              None if periodo == 0 else periodo, limite=10000))
    st.dataframe(df_eventos, hide_index=True, use_container_width=True)
    if not df_eventos.empty:
        st.download_button("Baixar eventos filtrados (CSV)",
                           df_eventos.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"eventos_{match_id}.csv", mime="text/csv")
    with st.expander("Dados brutos da StatsBomb (amostra)"):
        st.dataframe(eventos.head(100), use_container_width=True)
        st.caption("A tabela bruta mostra até 100 linhas; o total aparece no cabeçalho da página.")

st.divider()
st.caption("Fonte: StatsBomb Open Data (dados públicos). Este projeto acadêmico não é afiliado à StatsBomb.")
st.markdown("[StatsBomb Open Data](https://github.com/statsbomb/open-data) · [Media Pack / logotipo oficial](https://statsbomb.com/media-pack/)")
