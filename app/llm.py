"""Geração de textos com um modelo LLM via Groq e LangChain.

Usa dados resumidos antes de chamar o modelo para reduzir tokens e alucinações.
"""

import json
import os
from dotenv import load_dotenv

load_dotenv()


class LLMIndisponivel(Exception):
    """O recurso de IA não foi configurado ou falhou."""


def chave_disponivel() -> bool:
    chave = os.getenv("GROQ_API_KEY", "").strip()
    return bool(chave and chave not in {"COLOQUE_SUA_CHAVE_AQUI", "SUA_CHAVE_AQUI"})


def criar_modelo():
    """Cria um ChatGroq sob demanda. Não exige a chave para analisar os dados."""
    if not chave_disponivel():
        raise LLMIndisponivel("Configure GROQ_API_KEY no arquivo .env para utilizar a LLM.")
    from langchain_groq import ChatGroq
    return ChatGroq(model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"), temperature=0)


def texto_do_modelo(resposta) -> str:
    conteudo = resposta.content
    if isinstance(conteudo, str):
        return conteudo.strip()
    if isinstance(conteudo, list):
        return " ".join(str(x.get("text", "")) for x in conteudo if isinstance(x, dict)).strip()
    return str(conteudo).strip()


def gerar_texto(dados: dict, tarefa: str, estilo: str = "formal") -> str:
    """Faz uma chamada real à LLM; nunca simula sucesso se a chave faltar."""
    modelo = criar_modelo()
    instrucoes = {
        "resumo": "Produza em português uma sumarização clara da partida em um parágrafo de até 130 palavras.",
        "narracao": {
            "formal": "Escreva uma narração formal e objetiva em português, em até 140 palavras.",
            "humoristico": "Escreva narração humorística leve em português, em até 140 palavras. Humor sem inventar jogadas.",
            "tecnico": "Escreva narração técnica em português, em até 170 palavras, citando métricas disponíveis."
        }[estilo] if tarefa == "narracao" else "",
    }
    prompt_sistema = (
        "Você é um analista de futebol. Use exclusivamente os dados estruturados fornecidos. "
        "Não crie gols, assistências, jogadores, placares, datas, ações ou estatísticas. "
        "Não atribua resultado oficial quando ele não estiver comprovado. "
        "O placar informado é derivado dos eventos e pode não representar uma súmula oficial. "
        "Não considere informações externas aos dados. Se faltar informação, diga que não está disponível."
    )
    texto_usuario = (
        instrucoes[tarefa] + "\nDados da partida (JSON):\n" +
        json.dumps(dados, ensure_ascii=False, default=str)
    )
    try:
        resposta = modelo.invoke([("system", prompt_sistema), ("human", texto_usuario)])
        texto = texto_do_modelo(resposta)
        if not texto:
            raise ValueError("O modelo não retornou texto")
        return texto
    except Exception as exc:
        raise LLMIndisponivel(
            "Falha na geração com a LLM. Verifique a chave, o modelo configurado e os limites da API Groq."
        ) from exc
