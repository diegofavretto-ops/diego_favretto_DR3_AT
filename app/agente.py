"""Agente ReAct LangChain: escolhe Tools para consultar os dados da partida."""

import json
from langchain.agents import create_agent
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from app.analise import comparar_jogadores, eventos_principais, estatisticas_jogadores
from app.llm import criar_modelo, texto_do_modelo


def criar_agente(eventos, match_id: int, escalacoes=None):
    """Cria um agente com três Tools vinculadas à partida selecionada."""

    @tool
    def consultar_eventos(tipo: str = "Todos", periodo: int = 0) -> str:
        """Consulta eventos reais da partida: Gol, Assistência, Cartão, Finalização ou Todos; periodo=0 para todos, 1 ou 2 para tempos."""
        if periodo not in (0, 1, 2, 3, 4):
            return "Período inválido: use 0, 1, 2, 3 ou 4."
        tipos = ("Todos", "Gol", "Gol contra", "Assistência", "Cartão", "Finalização")
        if tipo not in tipos:
            return f"Tipo inválido. Valores disponíveis: {', '.join(tipos)}"
        linhas = eventos_principais(eventos, tipo, None if periodo == 0 else periodo, limite=35)
        return json.dumps({"match_id": match_id, "total_exibido": len(linhas),
                           "eventos": linhas}, ensure_ascii=False)

    @tool
    def comparar_dois_jogadores(jogador_1: str, jogador_2: str) -> str:
        """Compara passes, finalizações, desarmes, gols, assistências e minutos de dois jogadores pelo nome exato."""
        try:
            dados = comparar_jogadores(eventos, jogador_1, jogador_2, escalacoes)
        except ValueError as exc:
            return str(exc)
        return json.dumps(dados, ensure_ascii=False)

    @tool
    def ranking_de_jogadores(metrica: str = "passes", periodo: int = 0) -> str:
        """Ranking de jogadores por passes, finalizacoes ou desarmes; periodo 0=toda a partida, 1=primeiro tempo, 2=segundo tempo."""
        if metrica not in ("passes", "finalizacoes", "desarmes"):
            return "Métrica inválida. Use passes, finalizacoes ou desarmes."
        if periodo not in (0, 1, 2, 3, 4):
            return "Período inválido."
        df = estatisticas_jogadores(eventos, None if periodo == 0 else periodo)
        df = df.sort_values([metrica, "jogador"], ascending=[False, True]).head(12)
        return json.dumps({"match_id": match_id, "metrica": metrica,
                           "periodo": periodo, "ranking": df.to_dict(orient="records")},
                          ensure_ascii=False)

    prompt = (
        "Você é um analista de dados de futebol que responde em português. "
        f"A partida selecionada é {match_id}. "
        "Para responder perguntas sobre passes, chutes, gols, assistências, desarmes, "
        "cartões ou jogadores, consulte uma ou mais das ferramentas disponibilizadas. "
        "Use apenas os resultados das ferramentas, sem inventar fatos. "
        "É permitido selecionar outra ferramenta após observar o resultado anterior, "
        "seguindo o ciclo ReAct (decisão, ação, observação). "
        "Minutos null significam que os intervalos de escalação não estavam disponíveis. "
        "Se uma pergunta não puder ser respondida com as ferramentas, explique a limitação. "
        "Não divulgue raciocínio interno; forneça apenas conclusão e números verificáveis."
    )
    return create_agent(model=criar_modelo(),
                        tools=[consultar_eventos, comparar_dois_jogadores, ranking_de_jogadores],
                        system_prompt=prompt, checkpointer=InMemorySaver())


def perguntar_ao_agente(agente, pergunta: str, thread_id: str) -> str:
    """Conserva a conversa na memória do agente por thread_id."""
    retorno = agente.invoke({"messages": [{"role": "user", "content": pergunta}]},
                           config={"configurable": {"thread_id": thread_id}})
    return texto_do_modelo(retorno["messages"][-1])
