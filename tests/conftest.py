"""Dados artificiais APENAS para testar a lógica, não para demonstrar resultados reais."""

import pytest
import pandas as pd


@pytest.fixture
def eventos_teste():
    linhas = [
        {"type": "Starting XI", "team": "Brasil", "player": None, "minute": 0, "period": 1},
        {"type": "Starting XI", "team": "Italia", "player": None, "minute": 0, "period": 1},
        {"type": "Pass", "team": "Brasil", "player": "Ana", "minute": 10, "period": 1,
         "pass_goal_assist": True, "pass_outcome": None},
        {"type": "Pass", "team": "Brasil", "player": "Ana", "minute": 12, "period": 1,
         "pass_outcome": "Incomplete"},
        {"type": "Shot", "team": "Brasil", "player": "Bia", "minute": 13, "period": 1,
         "shot_outcome": "Goal"},
        {"type": "Duel", "team": "Brasil", "player": "Ana", "minute": 20, "period": 1,
         "duel_type": "Tackle"},
        {"type": "Shot", "team": "Italia", "player": "Lia", "minute": 33, "period": 1,
         "shot_outcome": "Off T"},
        {"type": "Foul Committed", "team": "Italia", "player": "Lia", "minute": 40,
         "period": 1, "foul_committed_card": "Yellow Card"},
        {"type": "Pass", "team": "Brasil", "player": "Bia", "minute": 55, "period": 2,
         "pass_outcome": None},
        {"type": "Shot", "team": "Italia", "player": "Lia", "minute": 88, "period": 2,
         "shot_outcome": "Goal"},
        # Pênaltis pós-jogo não entram no placar do tempo normal/prorrogação.
        {"type": "Shot", "team": "Italia", "player": "Lia", "minute": 121, "period": 5,
         "shot_outcome": "Goal"},
    ]
    return pd.DataFrame(linhas)


@pytest.fixture
def escalacoes_teste():
    return {"Brasil": pd.DataFrame([{"player_name": "Ana", "positions": [{"from": "00:00", "to": "90:00"}]}]),
            "Italia": pd.DataFrame([{"player_name": "Lia", "positions": [{"from": "00:00", "to": "60:00"}]}])}
