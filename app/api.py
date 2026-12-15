"""Aplicação FastAPI; execute com: python -m uvicorn app.api:app --reload."""

from fastapi import FastAPI, HTTPException, Query
from app.analise import (dados_resumo, eventos_principais, jogadores,
                         narracao_sem_llm, perfil_jogador, resumo_sem_llm)
from app.dados import DadosIndisponiveis, listar_partidas, obter_escalacoes, obter_eventos_brutos
from app.llm import LLMIndisponivel, gerar_texto
from app.models import (JogadorRequest, NarracaoRequest, NarracaoResponse,
                        PartidaRequest, PerfilResponse, ResumoResponse)
import json

app = FastAPI(title="Futebol StatsBomb — FastAPI + LLM",
              description="Análise de partidas com StatsBomb Open Data, Pydantic e LangChain/Groq.",
              version="1.0.0")


def eventos_da_partida(match_id: int):
    try:
        return obter_eventos_brutos(match_id)
    except DadosIndisponiveis as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@app.get("/", tags=["Geral"])
def inicio():
    return {"mensagem": "API de análise de futebol funcionando", "documentacao": "/docs"}


@app.get("/health", tags=["Geral"])
def health():
    return {"status": "ok"}


@app.get("/matches", tags=["Dados StatsBomb"])
def partidas(competition_id: int = Query(43, gt=0), season_id: int = Query(272, gt=0)):
    try:
        df = listar_partidas(competition_id, season_id)
    except DadosIndisponiveis as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    campos = [x for x in ("match_id", "match_date", "home_team", "away_team", "home_score", "away_score") if x in df.columns]
    return json.loads(df[campos].to_json(orient="records", date_format="iso"))


@app.get("/players/{match_id}", tags=["Dados StatsBomb"])
def listar_jogadores(match_id: int):
    return {"match_id": match_id, "jogadores": jogadores(eventos_da_partida(match_id))}


@app.get("/events/{match_id}", tags=["Dados StatsBomb"])
def eventos_brutos(match_id: int, offset: int = Query(0, ge=0), limit: int = Query(40, ge=1, le=100)):
    """Retorna registros do DataFrame bruto em JSON, com paginação."""
    df = eventos_da_partida(match_id)
    fatia = df.iloc[offset:offset + limit]
    # to_json converte NaN para null e datas para texto serializável.
    registros = json.loads(fatia.to_json(orient="records", date_format="iso"))
    return {"match_id": match_id, "total": int(len(df)), "offset": offset,
            "limit": limit, "eventos": registros}


@app.post("/match_summary", response_model=ResumoResponse, tags=["Análises"])
def match_summary(entrada: PartidaRequest):
    df = eventos_da_partida(entrada.match_id)
    dados = dados_resumo(df, entrada.match_id)
    if entrada.usar_llm:
        try:
            texto = gerar_texto(dados, "resumo")
        except LLMIndisponivel as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
    else:
        texto = resumo_sem_llm(dados)
    return {"match_id": entrada.match_id, "equipes": dados["equipes"],
            "placar_por_eventos": dados["placar_por_eventos"],
            "eventos_principais": eventos_principais(df, limite=40),
            "resumo": texto, "gerado_por_llm": entrada.usar_llm,
            "aviso": dados["aviso"]}


@app.post("/player_profile", response_model=PerfilResponse, tags=["Análises"])
def player_profile(entrada: JogadorRequest):
    df = eventos_da_partida(entrada.match_id)
    try:
        perfil = perfil_jogador(df, entrada.jogador, obter_escalacoes(entrada.match_id))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"match_id": entrada.match_id, **perfil}


@app.post("/narration", response_model=NarracaoResponse, tags=["Análises"])
def narration(entrada: NarracaoRequest):
    df = eventos_da_partida(entrada.match_id)
    dados = dados_resumo(df, entrada.match_id)
    if entrada.usar_llm:
        try:
            texto = gerar_texto(dados, "narracao", entrada.estilo.value)
        except LLMIndisponivel as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
    else:
        texto = narracao_sem_llm(dados, entrada.estilo.value)
    return {"match_id": entrada.match_id, "estilo": entrada.estilo.value,
            "narracao": texto, "gerado_por_llm": entrada.usar_llm,
            "aviso": dados["aviso"]}
