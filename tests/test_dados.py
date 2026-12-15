"""Testes de acesso StatsBombPy com mock para não exigir conexão externa."""

import sys
import types
import pytest
import pandas as pd
from app import dados


def test_obter_eventos_brutos_com_biblioteca_simulada(monkeypatch):
    class FakeStatsBomb:
        def events(self, match_id, flatten_attrs):
            assert match_id == 77
            assert flatten_attrs is True
            return pd.DataFrame([{"type": "Shot", "shot_outcome": "Goal"}])
    monkeypatch.setitem(sys.modules, "statsbombpy", types.SimpleNamespace(sb=FakeStatsBomb()))
    dados._eventos_em_cache.cache_clear()
    eventos = dados.obter_eventos_brutos(77)
    assert len(eventos) == 1
    assert eventos.iloc[0]["type"] == "Shot"
    eventos.loc[0, "type"] = "ALTERADO"
    assert dados.obter_eventos_brutos(77).iloc[0]["type"] == "Shot"  # cópia defensiva
    dados._eventos_em_cache.cache_clear()


@pytest.mark.parametrize("valor", [0, -4, "abc", None, True])
def test_id_invalido(valor):
    with pytest.raises(ValueError):
        dados.obter_eventos_brutos(valor)


def test_erro_fonte_externa(monkeypatch):
    class FakeStatsBomb:
        def events(self, match_id, flatten_attrs):
            raise OSError("sem acesso")
    monkeypatch.setitem(sys.modules, "statsbombpy", types.SimpleNamespace(sb=FakeStatsBomb()))
    dados._eventos_em_cache.cache_clear()
    with pytest.raises(dados.DadosIndisponiveis) as erro:
        dados.obter_eventos_brutos(999)
    assert erro.value.status_code == 503
    dados._eventos_em_cache.cache_clear()


def test_partida_sem_eventos(monkeypatch):
    class FakeStatsBomb:
        def events(self, match_id, flatten_attrs):
            return pd.DataFrame()
    monkeypatch.setitem(sys.modules, "statsbombpy", types.SimpleNamespace(sb=FakeStatsBomb()))
    dados._eventos_em_cache.cache_clear()
    with pytest.raises(dados.DadosIndisponiveis) as erro:
        dados.obter_eventos_brutos(101)
    assert erro.value.status_code == 404
    dados._eventos_em_cache.cache_clear()
