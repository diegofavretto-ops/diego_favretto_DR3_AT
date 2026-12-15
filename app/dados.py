"""Acesso aos dados públicos da StatsBombPy.

Não usa chave ou dados pagos da StatsBomb: requer acesso à internet.
"""

from functools import lru_cache
import pandas as pd


class DadosIndisponiveis(Exception):
    """A partida não pôde ser obtida dos dados públicos."""

    def __init__(self, mensagem: str, status_code: int = 503):
        super().__init__(mensagem)
        self.status_code = status_code


@lru_cache(maxsize=8)
def _eventos_em_cache(match_id: int) -> pd.DataFrame:
    try:
        from statsbombpy import sb
        eventos = sb.events(match_id=match_id, flatten_attrs=True)
    except Exception as exc:
        # Uma resposta HTTP 404 da fonte informa que o ID não foi encontrado.
        # Erros de rede e outros erros da fonte são 503 (serviço indisponível).
        status_origem = getattr(getattr(exc, "response", None), "status_code", None)
        codigo = 404 if status_origem == 404 else 503
        raise DadosIndisponiveis(
            f"Não foi possível carregar a partida {match_id} na StatsBomb. "
            "Confira o ID, a conexão e a disponibilidade de dados públicos.",
            status_code=codigo,
        ) from exc
    if eventos is None or eventos.empty:
        raise DadosIndisponiveis(f"Não existem eventos disponíveis para a partida {match_id}.",
                               status_code=404)
    return eventos


def obter_eventos_brutos(match_id: int) -> pd.DataFrame:
    """Exercício 1: retorna o DataFrame bruto de eventos da partida por ID."""
    if isinstance(match_id, bool) or not isinstance(match_id, int) or match_id <= 0:
        raise ValueError("match_id deve ser um inteiro positivo")
    return _eventos_em_cache(match_id).copy()


@lru_cache(maxsize=4)
def _partidas_em_cache(competition_id: int, season_id: int) -> pd.DataFrame:
    try:
        from statsbombpy import sb
        partidas = sb.matches(competition_id=competition_id, season_id=season_id)
    except Exception as exc:
        raise DadosIndisponiveis("Não foi possível consultar a lista de partidas da StatsBomb.") from exc
    if partidas is None or partidas.empty:
        raise DadosIndisponiveis("Nenhuma partida pública foi encontrada para a competição/temporada.")
    return partidas


def listar_partidas(competition_id: int = 43, season_id: int = 272) -> pd.DataFrame:
    """Lista partidas de uma competição e temporada disponível no Open Data."""
    return _partidas_em_cache(competition_id, season_id).copy()


@lru_cache(maxsize=8)
def _escalacoes_em_cache(match_id: int) -> dict:
    try:
        from statsbombpy import sb
        return sb.lineups(match_id=match_id)
    except Exception:
        # Estatísticas de eventos continuam disponíveis se a escalação falhar.
        return {}


def obter_escalacoes(match_id: int) -> dict:
    """Retorna escalações, quando a fonte disponibiliza esse recurso."""
    retorno = _escalacoes_em_cache(match_id)
    return {nome: df.copy() for nome, df in retorno.items()}
