"""Testa endpoints com TestClient e dados simulados, sem rede e sem chave."""

from fastapi.testclient import TestClient
import pytest
from app import api


@pytest.fixture(autouse=True)
def substituir_fontes(monkeypatch, eventos_teste, escalacoes_teste):
    monkeypatch.setattr(api, "obter_eventos_brutos", lambda match_id: eventos_teste.copy())
    monkeypatch.setattr(api, "obter_escalacoes", lambda match_id: escalacoes_teste)


@pytest.fixture
def client():
    return TestClient(api.app)


def test_home(client):
    assert client.get("/").status_code == 200
    assert client.get("/").json()["documentacao"] == "/docs"


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_docs_e_openapi(client):
    assert client.get("/docs").status_code == 200
    corpo = client.get("/openapi.json").json()
    assert "/match_summary" in corpo["paths"]
    assert "/player_profile" in corpo["paths"]
    assert "/narration" in corpo["paths"]


def test_summary_sem_llm(client):
    r = client.post("/match_summary", json={"match_id": 10, "usar_llm": False})
    assert r.status_code == 200
    assert r.json()["gerado_por_llm"] is False
    assert r.json()["placar_por_eventos"] == {"Brasil": 1, "Italia": 1}
    assert len(r.json()["eventos_principais"]) >= 4


def test_summary_llm_mock(client, monkeypatch):
    monkeypatch.setattr(api, "gerar_texto", lambda dados, tarefa, estilo="formal": "Resumo gerado em teste.")
    r = client.post("/match_summary", json={"match_id": 10})
    assert r.status_code == 200
    assert r.json()["resumo"] == "Resumo gerado em teste."
    assert r.json()["gerado_por_llm"] is True


def test_summary_llm_sem_chave(client, monkeypatch):
    def erro(*args):
        raise api.LLMIndisponivel("Configure GROQ_API_KEY no .env")
    monkeypatch.setattr(api, "gerar_texto", erro)
    assert client.post("/match_summary", json={"match_id": 10}).status_code == 503


def test_perfil(client):
    r = client.post("/player_profile", json={"match_id": 10, "jogador": "Ana"})
    assert r.status_code == 200
    assert r.json()["passes"] == 2
    assert r.json()["minutos_jogados"] == 90.0


def test_jogador_ausente(client):
    r = client.post("/player_profile", json={"match_id": 10, "jogador": "Falso"})
    assert r.status_code == 404


def test_validacao_pydantic(client):
    assert client.post("/player_profile", json={"match_id": -1, "jogador": "Ana"}).status_code == 422
    assert client.post("/match_summary", json={"match_id": "xyz"}).status_code == 422
    assert client.post("/narration", json={"match_id": 10, "estilo": "aleatorio"}).status_code == 422


def test_narracao_sem_llm(client):
    r = client.post("/narration", json={"match_id": 10, "usar_llm": False, "estilo": "tecnico"})
    assert r.status_code == 200
    assert r.json()["estilo"] == "tecnico"
    assert r.json()["gerado_por_llm"] is False


def test_narracao_llm_mock(client, monkeypatch):
    monkeypatch.setattr(api, "gerar_texto", lambda dados, tarefa, estilo="formal": f"Narração {estilo}.")
    r = client.post("/narration", json={"match_id": 10, "estilo": "humoristico"})
    assert r.json()["narracao"] == "Narração humoristico."


def test_lista_jogadores(client):
    r = client.get("/players/10")
    assert r.status_code == 200
    assert r.json()["jogadores"] == ["Ana", "Bia", "Lia"]


def test_eventos_brutos_paginados(client):
    r = client.get("/events/10?limit=3&offset=2")
    assert r.status_code == 200
    assert r.json()["total"] == 11
    assert len(r.json()["eventos"]) == 3


def test_limite_validacao(client):
    assert client.get("/events/10?limit=101").status_code == 422
