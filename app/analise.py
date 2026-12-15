"""Funções de análise: trabalham só com DataFrames (sem FastAPI/Streamlit)."""

from __future__ import annotations
import json
import math
from typing import Any
import pandas as pd


def _coluna(df: pd.DataFrame, nome: str) -> pd.Series:
    """Devolve a coluna ou uma série vazia alinhada ao índice do DataFrame."""
    if nome in df.columns:
        return df[nome]
    return pd.Series([None] * len(df), index=df.index, dtype=object)


def _texto(valor: Any) -> str:
    if valor is None:
        return ""
    if isinstance(valor, (list, dict)):
        return ""
    try:
        if bool(pd.isna(valor)):
            return ""
    except (TypeError, ValueError):
        return ""
    return str(valor).strip()


def _verdadeiro(valor: Any) -> bool:
    if isinstance(valor, bool):
        return valor
    return isinstance(valor, str) and valor.lower() == "true"


def _periodo_valido(eventos: pd.DataFrame) -> pd.DataFrame:
    """Retira disputas por pênaltis (período 5), que não compõem o placar do jogo."""
    if "period" not in eventos.columns:
        return eventos.copy()
    return eventos.loc[pd.to_numeric(eventos["period"], errors="coerce") != 5].copy()


def _gols(eventos: pd.DataFrame) -> pd.DataFrame:
    resultado = eventos.loc[
        (_coluna(eventos, "type") == "Shot")
        & (_coluna(eventos, "shot_outcome") == "Goal")
    ].copy()
    return resultado


def jogadores(eventos: pd.DataFrame) -> list[str]:
    nomes = {_texto(x) for x in _coluna(eventos, "player").tolist()}
    nomes |= {_texto(x) for x in _coluna(eventos, "substitution_replacement").tolist()}
    return sorted(x for x in nomes if x)


def _minutos_escalacao(jogador: str, escalacoes: dict | None,
                       eventos: pd.DataFrame | None = None) -> float | None:
    """Soma os intervalos 'from'/'to' fornecidos pela escalação.

    Se não há intervalos suficientes, devolve None em vez de inventar minutos.
    """
    if not escalacoes:
        return None
    # A escalação às vezes marca `to=None`: o atleta foi até o fim.
    # Nesse caso, só calculamos o fim se há evento explícito "Half End".
    fim_confirmado = None
    if eventos is not None and not eventos.empty:
        df_fim = _periodo_valido(eventos)
        df_fim = df_fim.loc[_coluna(df_fim, "type") == "Half End"]
        if not df_fim.empty and "minute" in df_fim.columns:
            relogio = pd.to_numeric(df_fim["minute"], errors="coerce")
            if "second" in df_fim.columns:
                relogio = relogio + pd.to_numeric(df_fim["second"], errors="coerce").fillna(0) / 60
            if relogio.notna().any():
                fim_confirmado = float(relogio.max())
    for _, df in escalacoes.items():
        if "player_name" not in df.columns or "positions" not in df.columns:
            continue
        linhas = df.loc[df["player_name"] == jogador]
        if linhas.empty:
            continue
        total = 0.0
        encontrou = False
        for positions in linhas["positions"]:
            if not isinstance(positions, list):
                continue
            for entry in positions:
                if not isinstance(entry, dict):
                    continue
                inicio = _tempo_minutos(entry.get("from"))
                fim = _tempo_minutos(entry.get("to"))
                if fim is None and entry.get("to") is None:
                    fim = fim_confirmado
                if inicio is not None and fim is not None and fim >= inicio:
                    total += fim - inicio
                    encontrou = True
        return round(total, 1) if encontrou else None
    return None


def _tempo_minutos(tempo: Any) -> float | None:
    if not isinstance(tempo, str):
        return None
    try:
        partes = [int(p) for p in tempo.split(":")]
        if len(partes) == 2:
            m, s = partes
            return m + s / 60
        if len(partes) == 3:
            h, m, s = partes
            return 60 * h + m + s / 60
    except ValueError:
        pass
    return None


def perfil_jogador(eventos: pd.DataFrame, jogador: str, escalacoes: dict | None = None) -> dict:
    """Conta eventos StatsBomb de um jogador; 'desarmes' = duelos Tackle."""
    if jogador not in jogadores(eventos):
        raise ValueError("Jogador não encontrado nesta partida.")
    df = _periodo_valido(eventos)
    pe = df.loc[_coluna(df, "player") == jogador]
    tipos = _coluna(pe, "type")
    passes = pe.loc[tipos == "Pass"]
    finalizacoes = pe.loc[tipos == "Shot"]
    desarmes = pe.loc[(tipos == "Duel") & (_coluna(pe, "duel_type") == "Tackle")]
    assistencias = sum(_verdadeiro(x) for x in _coluna(passes, "pass_goal_assist"))
    acertos = int(_coluna(passes, "pass_outcome").isna().sum()) if len(passes) else 0
    equipe = next((_texto(x) for x in _coluna(pe, "team") if _texto(x)), "Não informada")
    return {
        "jogador": jogador,
        "equipe": equipe,
        "passes": int(len(passes)),
        "passes_completos": acertos,
        "finalizacoes": int(len(finalizacoes)),
        "gols": int((_coluna(finalizacoes, "shot_outcome") == "Goal").sum()),
        "assistencias": int(assistencias),
        "desarmes": int(len(desarmes)),
        "minutos_jogados": _minutos_escalacao(jogador, escalacoes, eventos),
    }


def estatisticas_jogadores(eventos: pd.DataFrame, periodo: int | None = None) -> pd.DataFrame:
    """Agrupa passes, chutes e desarmes por atleta, com filtro opcional de período."""
    df = _periodo_valido(eventos)
    if periodo is not None:
        df = df.loc[_coluna(df, "period") == periodo]
    df = df.loc[_coluna(df, "player").notna()].copy()
    if df.empty:
        return pd.DataFrame(columns=["jogador", "equipe", "passes", "finalizacoes", "desarmes"])
    df["passes"] = (_coluna(df, "type") == "Pass").astype(int)
    df["finalizacoes"] = (_coluna(df, "type") == "Shot").astype(int)
    df["desarmes"] = ((_coluna(df, "type") == "Duel") & (_coluna(df, "duel_type") == "Tackle")).astype(int)
    agregado = df.groupby(["player", "team"], dropna=False, as_index=False)[["passes", "finalizacoes", "desarmes"]].sum()
    return agregado.rename(columns={"player": "jogador", "team": "equipe"}).sort_values(
        ["passes", "jogador"], ascending=[False, True]
    ).reset_index(drop=True)


def comparar_jogadores(eventos: pd.DataFrame, primeiro: str, segundo: str, escalacoes: dict | None = None) -> dict:
    return {"jogador_1": perfil_jogador(eventos, primeiro, escalacoes),
            "jogador_2": perfil_jogador(eventos, segundo, escalacoes)}


def eventos_principais(eventos: pd.DataFrame, tipo: str = "Todos", periodo: int | None = None,
                       limite: int = 40) -> list[dict]:
    """Extrai gols, assistências, cartões, finalizações e/ou outros eventos."""
    df = _periodo_valido(eventos)
    if periodo is not None:
        df = df.loc[_coluna(df, "period") == periodo]
    registros = []
    for _, e in df.iterrows():
        categoria = _texto(e.get("type"))
        extra = ""
        if categoria == "Shot":
            resultado = _texto(e.get("shot_outcome"))
            if resultado == "Goal":
                categoria = "Gol"
            else:
                categoria = "Finalização"
            extra = resultado
        elif categoria == "Pass" and _verdadeiro(e.get("pass_goal_assist")):
            categoria = "Assistência"
        elif categoria in ("Foul Committed", "Bad Behaviour"):
            card = _texto(e.get("foul_committed_card")) or _texto(e.get("bad_behaviour_card"))
            if card:
                categoria = "Cartão"
                extra = card
            else:
                continue
        elif categoria == "Own Goal Against":
            categoria = "Gol contra"
        elif tipo != "Todos":
            continue
        else:
            continue  # Este painel foca eventos principais; dados brutos estão disponíveis separadamente.
        if tipo not in ("Todos", categoria):
            continue
        minuto = e.get("minute")
        minuto = int(minuto) if pd.notna(minuto) else 0
        registros.append({"minuto": minuto, "periodo": int(e.get("period", 1) or 1),
                          "tipo": categoria, "jogador": _texto(e.get("player")),
                          "equipe": _texto(e.get("team")), "detalhe": extra})
    registros.sort(key=lambda r: (r["periodo"], r["minuto"]))
    return registros[:limite]


def dados_resumo(eventos: pd.DataFrame, match_id: int) -> dict:
    """Cria informação factual compacta para o prompt da LLM."""
    df = _periodo_valido(eventos)
    times = sorted({_texto(x) for x in _coluna(df, "team") if _texto(x)})
    gols = _gols(df)
    placar = {time: int((_coluna(gols, "team") == time).sum()) for time in times}
    # Gol contra contabilizado para o adversário. Sem equipes identificáveis, não atribuir.
    for _, ev in df.loc[_coluna(df, "type") == "Own Goal Against"].iterrows():
        adversarios = [t for t in times if t != _texto(ev.get("team"))]
        if len(adversarios) == 1:
            placar[adversarios[0]] += 1
    gols_eventos = eventos_principais(df, "Gol", limite=30)
    assistencias = eventos_principais(df, "Assistência", limite=30)
    cartoes = eventos_principais(df, "Cartão", limite=30)
    ranking = estatisticas_jogadores(df).head(6)
    return {
        "match_id": match_id,
        "equipes": times,
        "placar_por_eventos": placar,
        "gols": gols_eventos,
        "gols_contra": eventos_principais(df, "Gol contra", limite=20),
        "assistencias": assistencias,
        "cartoes": cartoes,
        "estatisticas": ranking.to_dict(orient="records"),
        "aviso": "Placar derivado dos eventos; não inclui disputa de pênaltis e não substitui súmula oficial.",
    }


def resumo_sem_llm(dados: dict) -> str:
    """Resumo factual, identificado como NÃO GERADO POR LLM."""
    linhas = []
    placar = dados["placar_por_eventos"]
    if placar:
        linhas.append("Gols identificados nos eventos: " + ", ".join(f"{t} {n}" for t, n in placar.items()) + ".")
    else:
        linhas.append("Sem placar identificável nos eventos disponíveis.")
    for gol in dados["gols"][:10]:
        linhas.append(f"Gol registrado aos {gol['minuto']} min: {gol['jogador']} ({gol['equipe']}).")
    for assistencia in dados["assistencias"][:7]:
        linhas.append(f"Assistência registrada: {assistencia['jogador']} ({assistencia['equipe']}).")
    if dados["cartoes"]:
        linhas.append(f"Cartões registrados: {len(dados['cartoes'])}.")
    return " ".join(linhas)


def narracao_sem_llm(dados: dict, estilo: str) -> str:
    """Texto factual com formatação por estilo; não é geração por LLM."""
    resumo = resumo_sem_llm(dados)
    titulos = {"formal": "Resumo oficial descritivo", "humoristico": "Resumo descontraído",
               "tecnico": "Análise técnica"}
    return f"{titulos[estilo]}: {resumo}"
