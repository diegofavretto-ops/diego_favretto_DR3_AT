# Roteiro de testes antes da entrega

Este roteiro distingue **testes automatizados com dados fictícios** de **verificação manual com dados reais e LLM**.

## A. Testes automatizados

No terminal VS Code (na raiz):

```powershell
python -m pytest -ra
```

Os testes usam um pequeno DataFrame criado em `tests/conftest.py` apenas para avaliar funções e endpoints. **Os nomes fictícios dos testes não são nomes de atletas de 1970.**

## B. Testar conexão real StatsBomb

Inicie:

```powershell
python -m uvicorn app.api:app --reload
```

Abra http://127.0.0.1:8000/docs e execute:

- `GET /health` — deve retornar `{"status":"ok"}`;
- `GET /matches?competition_id=43&season_id=272` — deve retornar uma lista da Copa de 1970;
- `GET /events/3888702?limit=5` — deve retornar `total` e 5 eventos brutos da final Brasil x Itália;
- `GET /players/3888702` — copie um nome real do JSON;
- `POST /player_profile`, enviando `{"match_id":3888702,"jogador":"NOME_REAL_COPIADO"}` — verifique se números são inteiros não negativos e minutos têm valor ou `null`.

## C. Resumo, narração e Pydantic

- `POST /match_summary` com `{"match_id":3888702,"usar_llm":false}`: resultado factual e `gerado_por_llm=false`.
- `POST /match_summary` com `{"match_id":3888702,"usar_llm":true}`: com chave válida, resultado em português e `gerado_por_llm=true`.
- `POST /narration` com os três estilos e `usar_llm=true`: confirmar que as respostas mudam de redação, **sem acrescentar gols ou jogadores**.
- `POST /player_profile` com `{"match_id":-1,"jogador":"abc"}`: HTTP 422.
- `POST /player_profile` com um nome que não exista: HTTP 404.
- Remova temporariamente a chave de IA e teste `usar_llm=true`: a API deve retornar HTTP 503, **não um falso resultado de LLM**.

## D. Testar Streamlit de forma independente

Você pode encerrar o servidor FastAPI com `Ctrl+C`, depois abrir:

```powershell
python -m streamlit run app/streamlit_app.py
```

Confirme:

- Seleção manual da partida e busca de partidas por competição/temporada;
- Resumo factual, botão de sumarização LLM e tabela de eventos;
- Filtro de atletas, perfil, comparação de dois jogadores e gráfico;
- Narração nos estilos formal, humorístico e técnico;
- Filtros de tipo e período, CSV para baixar;
- Agente respondendo `Quem deu mais passes nesta partida?` e `Quem teve mais finalizações no primeiro tempo?`;
- Troca da partida deve iniciar nova conversa, para não misturar contexto.

## E. Evidências úteis para avaliação

Capture a tela do Swagger com endpoints, a resposta do `/match_summary`, o perfil do jogador, as abas do Streamlit (gráficos/filtros), a narração e o diálogo do agente mostrando uma pergunta de ranking. Não compartilhe sua chave Groq em capturas.

## F. Limitações de verificação

Na preparação da entrega foi possível executar `pytest` com dados sintéticos e verificar a compilação. **Não foi possível consultar StatsBomb ou Groq ao vivo no ambiente de preparação sem rede/chave.** Portanto, os testes B, C com LLM e D precisam ser realizados no computador do estudante antes de afirmar que o fluxo real está totalmente validado.
