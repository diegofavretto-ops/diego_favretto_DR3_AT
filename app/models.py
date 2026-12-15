"""Modelos Pydantic da API: definem estrutura de entrada e saída."""

from enum import Enum
from pydantic import BaseModel, Field


class Estilo(str, Enum):
    formal = "formal"
    humoristico = "humoristico"
    tecnico = "tecnico"


class PartidaRequest(BaseModel):
    match_id: int = Field(gt=0, description="Identificador positivo da partida na StatsBomb")
    usar_llm: bool = Field(default=True, description="Se falso, devolve resumo factual sem LLM")


class JogadorRequest(BaseModel):
    match_id: int = Field(gt=0)
    jogador: str = Field(min_length=1)


class NarracaoRequest(PartidaRequest):
    estilo: Estilo = Estilo.formal


class EventoResponse(BaseModel):
    minuto: int
    periodo: int
    tipo: str
    jogador: str
    equipe: str
    detalhe: str


class ResumoResponse(BaseModel):
    match_id: int
    equipes: list[str]
    placar_por_eventos: dict[str, int]
    eventos_principais: list[EventoResponse]
    resumo: str
    gerado_por_llm: bool
    fonte: str = "StatsBomb Open Data"
    aviso: str


class PerfilResponse(BaseModel):
    match_id: int
    jogador: str
    equipe: str
    passes: int
    passes_completos: int
    finalizacoes: int
    gols: int
    assistencias: int
    desarmes: int
    minutos_jogados: float | None
    fonte: str = "StatsBomb Open Data"
    aviso_minutos: str = "Minutos calculados a partir dos intervalos de escalação e evento de fim da partida, quando disponíveis; caso contrário, null."


class NarracaoResponse(BaseModel):
    match_id: int
    estilo: Estilo
    narracao: str
    gerado_por_llm: bool
    fonte: str = "StatsBomb Open Data"
    aviso: str
