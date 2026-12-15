# Análise de futebol com StatsBomb, FastAPI, Streamlit e LangChain

Projeto acadêmico — **Desenvolvimento de Data-Driven Apps com Python (DR3 — AT)**.

## 1. O que o projeto faz

A aplicação recebe o **ID de uma partida** do conjunto público **StatsBomb Open Data** e permite:

- Obter os eventos da partida pela biblioteca `statsbombpy`;
- Mostrar gols, assistências, cartões e finalizações identificados nos eventos;
- Calcular perfis individuais com passes, passes completos, finalizações, gols, assistências, desarmes e minutos, quando a escalação permite;
- Gerar um resumo factual sem IA e um **resumo por LLM**, quando a chave Groq está configurada;
- Criar narrações com LLM nos estilos **formal, humorístico e técnico**;
- Consultar as análises via **FastAPI** ou via **Streamlit**, sem que uma aplicação precise chamar a outra;
- Fazer perguntas ao agente **ReAct com LangChain**, que dispõe de ferramentas de eventos, comparação e ranking por período.

O trabalho segue as aulas do professor Tiago Xavier sobre FastAPI/Pydantic, sumarização com LLM, ReAct, Tools e memória conversacional.

## 2. Tecnologias e organização

```
app/
    __init__.py        # marca o pacote Python
    dados.py            # acesso ao StatsBomb Open Data
    analise.py          # métricas, resumo factual e comparações
    models.py           # modelos Pydantic da API
    llm.py              # sumarização e narração com Groq + LangChain
    agente.py           # agente ReAct, 3 Tools e memória
    api.py              # endpoints FastAPI
    streamlit_app.py    # interface Streamlit (independente da API)
tests/
    conftest.py         # eventos FICTÍCIOS usados apenas em testes
    test_analise.py     # testes das métricas
    test_api.py         # testes dos endpoints
    test_dados.py       # testes de obtenção de dados via mock
docs/
    AULAS_E_EXERCICIOS.md
    ROTEIRO_TESTES.md
    PUBLICACAO_GITHUB.md
requirements.txt
.env.example
.gitignore
README.md
```

**Separação de responsabilidades:** `api.py` só expõe HTTP; `streamlit_app.py` só cuida da interface; ambos reutilizam as mesmas funções de `dados.py`, `analise.py` e `llm.py`. Os dados não são inventados pelo agente: as estatísticas são calculadas com `pandas` e repassadas como entrada da LLM.

## 3. Requisitos e instalação no Windows (VS Code)

- **Python 3.11 ou 3.12** (o enunciado exige Python 3.8+, e essa versão atende ao requisito e às bibliotecas modernas).
- Internet para consultar os eventos públicos da StatsBomb.
- Para utilizar as funções de IA, uma chave pessoal `GROQ_API_KEY` do provedor Groq. Verifique os planos, limites e possíveis cobranças na sua conta.

Abra a pasta raiz do projeto no VS Code, abra o terminal PowerShell e execute:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Se o PowerShell bloquear a ativação, é possível usar diretamente `.\.venv\Scripts\python.exe` no lugar de `python` (verifique/corrija o caminho no terminal) ou ativar pelo Prompt de Comando (`.venv\Scripts\activate.bat`).

**Atenção:** a pasta `.venv` e o arquivo `.env` não podem ser enviados ao GitHub.

### Configurar IA (necessário para LLM e agente ReAct)

Crie uma cópia do arquivo `.env.example` com o nome `.env`:

```powershell
Copy-Item .env.example .env
```

Abra `.env` e substitua o campo `GROQ_API_KEY` pela sua chave real. Não escreva a chave em arquivos Python nem no README.

Modelo configurado por padrão: `openai/gpt-oss-20b` (o mesmo modelo de família abordada nas aulas, via Groq). Se ele não estiver acessível na sua conta, configure outro modelo compatível no `GROQ_MODEL`.

Sem essa chave, o Streamlit mostra **resumos factuais sem LLM**, e as rotas de LLM do FastAPI devolvem **HTTP 503** em vez de fingir que uma LLM foi utilizada.

## 4. Executar o FastAPI

No terminal, na pasta raiz:

```powershell
python -m uvicorn app.api:app --reload
```

Abra a documentação automática:

**http://127.0.0.1:8000/docs**

Rotas disponíveis:

| Método | Rota | Objetivo |
|---|---|---|
| GET | `/` | Mensagem da API |
| GET | `/health` | Teste de disponibilidade da API |
| GET | `/matches?competition_id=43&season_id=272` | Lista de partidas da Copa 1970 |
| GET | `/events/3888702?limit=10` | Dados brutos paginados da final |
| GET | `/players/3888702` | Jogadores identificados nos eventos |
| POST | `/match_summary` | Resumo da partida |
| POST | `/player_profile` | Estatísticas de um jogador |
| POST | `/narration` | Narração com estilo selecionado |

**Entrada 1: resumo da final Brasil x Itália de 1970** (`POST /match_summary`):

```json
{"match_id": 3888702, "usar_llm": true}
```

O campo `resumo` será escrito pela LLM, e `gerado_por_llm` será `true`. Para testar sem chave:

```json
{"match_id": 3888702, "usar_llm": false}
```

Nesse caso, `gerado_por_llm` será `false`, e `resumo` será montado a partir das estatísticas sem geração por modelo. **O texto final varia conforme os eventos disponíveis**; nenhum resultado real foi embutido no projeto.

**Entrada 2: perfil** (`POST /player_profile`):

```json
{"match_id": 3888702, "jogador": "NOME EXATO DO JOGADOR"}
```

Para descobrir os nomes exatos, utilize `GET /players/3888702`. Exemplo de **estrutura de saída**, com valores ilustrativos (não representa um jogador real):

```json
{
  "match_id": 3888702,
  "jogador": "Jogador Exemplo",
  "equipe": "Equipe Exemplo",
  "passes": 20,
  "passes_completos": 18,
  "finalizacoes": 2,
  "gols": 1,
  "assistencias": 0,
  "desarmes": 3,
  "minutos_jogados": null,
  "fonte": "StatsBomb Open Data",
  "aviso_minutos": "Minutos calculados a partir dos intervalos de escalação e evento de fim da partida, quando disponíveis; caso contrário, null."
}
```

**Entrada 3: narração** (`POST /narration`):

```json
{"match_id": 3888702, "estilo": "tecnico", "usar_llm": true}
```

Valores de `estilo`: `formal`, `humoristico`, `tecnico`.

## 5. Executar o Streamlit

Abra **outro terminal** na raiz do projeto (o FastAPI pode continuar rodando, mas **não é necessário** para o Streamlit):

```powershell
python -m streamlit run app/streamlit_app.py
```

O Streamlit deve abrir em **http://localhost:8501**.

1. Utilize o ID de exemplo `3888702`, correspondente à final de 1970, ou pesquise partidas da competição 43, temporada 272;
2. Abra a aba **Resumo da partida** para ver eventos principais e gerar sumarização;
3. Na aba **Perfil e comparação**, escolha um jogador e compare estatísticas;
4. Na aba **Narração**, escolha o estilo;
5. Na aba **Agente ReAct**, faça perguntas sobre passes, chutes ou jogadores;
6. Na aba **Explorar eventos**, use filtros, tabela e download CSV.

### Exemplos de perguntas ao agente

- `Quem deu mais passes nesta partida?`
- `Qual jogador teve mais finalizações no primeiro tempo?`
- `Compare os passes de dois jogadores desta partida.` (Use os nomes retornados pela aplicação.)

O agente contém três ferramentas decoradas com `@tool`: `consultar_eventos`, `comparar_dois_jogadores`, `ranking_de_jogadores`. O `create_agent` gerencia a escolha e as chamadas às ferramentas. `InMemorySaver` mantém o histórico no contexto de uma conversa do Streamlit, usando `thread_id`. Ao trocar de partida, o histórico é reiniciado.

## 6. Testar o projeto

```powershell
python -m pytest -ra
```

Os testes automatizados usam **eventos sintéticos** para verificar a lógica sem depender de internet, disponibilidade da StatsBomb ou chave Groq. Para comprovar acesso a dados reais e o modelo de IA, execute também o roteiro em `docs/ROTEIRO_TESTES.md` no seu PC.

## 7. Limitações e cuidados

- A disponibilidade de eventos depende do catálogo público StatsBomb e da conexão à internet.
- `desarmes` é a contagem de eventos `Duel` cujo `duel_type` é `Tackle`. Não equivale necessariamente a todos os conceitos estatísticos de desarme.
- `minutos_jogados` usa os intervalos presentes nas posições das escalações e, quando necessário, o evento de fim de partida (`Half End`); `null` significa que não foi possível calcular essa métrica. Não substituímos o valor por uma estimativa não verificada.
- O placar da análise é calculado a partir de gols e gols contra encontrados nos eventos (exclui a disputa de pênaltis). Pode não coincidir com a súmula oficial em conjuntos incompletos.
- A sumarização e a narração **por LLM são opcionais no modo de demonstração**, mas para cumprir completamente o exercício devem ser testadas **com chave válida**. Sem chave, os textos gerados pelo código são explicitamente marcados como `gerado_por_llm=false`.
- A memória do agente é temporária, não persistindo após encerramento do servidor/sessão.
- Os valores de exemplos do README que usam nomes fictícios são ilustrativos; não foram apresentados como estatísticas reais.

## 8. GitHub e entrega

Veja `docs/PUBLICACAO_GITHUB.md` para criar o repositório e realizar commits identificáveis. **O GitHub só estará publicado depois que você executar `git push` e confirmar a página do repositório.**

## 9. Fontes e créditos

**Dados: StatsBomb Open Data.** Fonte de dados e direitos pertencem à StatsBomb. Atribuição pública conforme orientações do repositório oficial:

- https://github.com/statsbomb/open-data
- https://statsbomb.com/media-pack/ (logo oficial indicado pela fonte para publicação)
- https://github.com/hudl/statsbombpy
- https://docs.langchain.com/oss/python/langchain/overview
- https://console.groq.com/docs/models

Projeto acadêmico independente, sem vínculo comercial com a StatsBomb. **Nota para publicação:** a StatsBomb solicita a utilização do logotipo oficial juntamente com os créditos; obtenha a arte aprovada no Media Pack antes de publicar capturas ou material externo.
