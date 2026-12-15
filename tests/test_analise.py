"""Testa cálculos estatísticos sem internet ou chamadas à LLM."""

import pytest
from app.analise import (comparar_jogadores, dados_resumo, eventos_principais,
                         estatisticas_jogadores, jogadores, narracao_sem_llm,
                         perfil_jogador, resumo_sem_llm)


def test_jogadores_encontrados(eventos_teste):
    assert jogadores(eventos_teste) == ["Ana", "Bia", "Lia"]


def test_perfil_passes_desarmes(eventos_teste, escalacoes_teste):
    p = perfil_jogador(eventos_teste, "Ana", escalacoes_teste)
    assert p["passes"] == 2
    assert p["passes_completos"] == 1
    assert p["desarmes"] == 1
    assert p["assistencias"] == 1
    assert p["minutos_jogados"] == 90.0


def test_minutos_nao_inventados(eventos_teste):
    assert perfil_jogador(eventos_teste, "Ana")["minutos_jogados"] is None


def test_jogador_inexistente(eventos_teste):
    with pytest.raises(ValueError, match="não encontrado"):
        perfil_jogador(eventos_teste, "Inexistente")


def test_finalizacoes_ignoram_penaltis_pos_jogo(eventos_teste):
    assert perfil_jogador(eventos_teste, "Lia")["finalizacoes"] == 2
    assert perfil_jogador(eventos_teste, "Lia")["gols"] == 1


def test_ranking_primeiro_tempo(eventos_teste):
    ranking = estatisticas_jogadores(eventos_teste, periodo=1)
    linha = ranking.loc[ranking["jogador"] == "Ana"].iloc[0]
    assert linha["passes"] == 2
    assert linha["finalizacoes"] == 0


def test_comparacao(eventos_teste):
    compara = comparar_jogadores(eventos_teste, "Ana", "Bia")
    assert compara["jogador_1"]["passes"] == 2
    assert compara["jogador_2"]["gols"] == 1


def test_eventos_principais(eventos_teste):
    gols = eventos_principais(eventos_teste, "Gol")
    assert len(gols) == 2
    assert {x["minuto"] for x in gols} == {13, 88}
    assert len(eventos_principais(eventos_teste, "Cartão")) == 1


def test_resumo_factual(eventos_teste):
    base = dados_resumo(eventos_teste, 10)
    assert base["placar_por_eventos"] == {"Brasil": 1, "Italia": 1}
    assert "Ana" in resumo_sem_llm(base)
    assert "Análise técnica" in narracao_sem_llm(base, "tecnico")


def test_minutos_de_titular_ate_fim(eventos_teste, escalacoes_teste):
    import pandas as pd
    escalacoes_teste["Brasil"] = pd.DataFrame([
        {"player_name": "Ana", "positions": [{"from": "00:00", "to": None}]}
    ])
    df = pd.concat([eventos_teste, pd.DataFrame([
        {"type": "Half End", "team": "Brasil", "player": None, "minute": 91,
         "second": 30, "period": 2}
    ])], ignore_index=True)
    perfil = perfil_jogador(df, "Ana", escalacoes_teste)
    assert perfil["minutos_jogados"] == 91.5
