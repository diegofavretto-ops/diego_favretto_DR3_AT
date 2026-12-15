# Como o projeto se relaciona com as aulas e os exercícios

**Disciplina:** Desenvolvimento de Data-Driven Apps com Python.  
**Objetivo:** integrar o que foi aprendido nos TPs anteriores, usando análise de dados de futebol.

## Relação com as aulas (transcrições fornecidas)

- **06, 09 e 13/10/2026:** FastAPI, Uvicorn, rotas, organização de módulos, JSON, Pydantic e tratamentos de exceções. Aqui, esses assuntos aparecem em `app/api.py`, `app/models.py` e `app/dados.py`.
- **21/11/2026:** padrão ReAct (decidir, executar ferramentas, observar resultados) e diferença entre LLM isolada e agente com Tools. Aparece em `app/agente.py`.
- **24/11/2026:** memória conversacional e `InMemorySaver`. Aqui a memória é por `thread_id` e dura apenas enquanto o agente estiver na memória da aplicação.
- **27/11/2026:** sumarização extrativa versus abstrativa, risco de inventar informações e limites da janela de contexto. Em `app/analise.py`, primeiro extraímos fatos; em `app/llm.py`, fazemos a sumarização abstrativa com dados compactos.
- **01/12/2026:** estratégias de sumarização (*stuff*, map-reduce, refine e hierárquica) e importância de selecionar o que enviar à LLM. Neste exercício escolhemos **compactar gols, assistências, cartões e estatísticas antes da chamada**: é suficiente para um texto de partida curto; não fingimos que seja um map-reduce.
- **04/12/2026:** leitura do Assessment com as atividades de StatsBomb, sumarização, perfis de jogador, API, narração, Streamlit, agente ReAct, visualizações e GitHub.

## Como os arquivos se conectam

```text
StatsBomb Open Data
        |
        v
app/dados.py  ---> DataFrames do pandas
        |
        v
app/analise.py ---> perfis, rankings, gols, eventos principais
        |                  |
        |                  v
        |              app/llm.py ---> modelo Groq (se houver chave)
        |                  |
        +--------+---------+
                 |
           +-----+------------------+
           v                        v
       app/api.py            app/streamlit_app.py
        FastAPI                   Streamlit
                                    |
                                    v
                              app/agente.py
                          LangChain + Tools + memória
```

`models.py` é usado por `api.py` para validar dados recebidos e devolvidos. `streamlit_app.py` chama as funções compartilhadas diretamente: **não faz requisições à FastAPI**. As duas interfaces podem funcionar separadamente.

## Conceitos e exercícios

| Etapa do enunciado | Arquivo | Conceito |
|---|---|---|
| 1. StatsBombPy + ambientes | `dados.py`, `requirements.txt` | API de fonte externa, pandas DataFrame |
| 2. Organização e GitHub | `README.md`, `docs/`, `.gitignore` | Estrutura modular e versionamento |
| 3. Sumarização LLM | `analise.py`, `llm.py` | Extração de fatos + LLM abstrativa |
| 4. Perfil do jogador | `analise.py` | Filtros, agrupamentos, contagens |
| 5. FastAPI | `api.py`, `models.py` | Endpoint, POST, Pydantic, Swagger |
| 6. Três narrações | `llm.py`, `models.py` | Prompt orientado por estilo |
| 7. Interface inicial | `streamlit_app.py` | Widgets e navegação por abas |
| 8. ReAct com ferramentas | `agente.py` | @tool, create_agent, InMemorySaver |
| 9. Interface avançada | `streamlit_app.py` | Filtros, DataFrame, métricas, gráficos |
| 10. Integração | Funções compartilhadas | Interface web e API com mesmas análises |

## Definições importantes

**API:** forma de um programa solicitar processamento e receber dados de outro programa. **FastAPI:** framework Python que recebe e responde requisições HTTP. **Uvicorn:** servidor ASGI que executa a aplicação.

**DataFrame:** estrutura de linhas e colunas da biblioteca pandas utilizada na análise. **Pydantic:** define e valida quais informações uma rota espera receber e retornar.

**LLM:** modelo de linguagem que gera o texto a partir dos dados de eventos. **Agente ReAct:** utiliza um modelo de linguagem para decidir quais ferramentas chamar, observa resultados e então responde. A própria LLM não calcula os passes: as ferramentas consultam o DataFrame.

**Dados brutos versus fatos extraídos:** `obter_eventos_brutos` devolve os registros originais. `dados_resumo` seleciona somente os acontecimentos principais para diminuir o tamanho do prompt. **O resumo factual sem LLM não é apresentado como geração por LLM.**

## Métricas e limitações

- **Passes:** contagem dos eventos do tipo `Pass` de determinado jogador.
- **Passes completos:** passes sem resultado de falha em `pass_outcome` (no esquema StatsBomb, ausência de falha nesse campo indica passe bem-sucedido).
- **Finalizações:** eventos do tipo `Shot`, excluído o período 5 (disputa de pênaltis).
- **Gols:** eventos `Shot` em que `shot_outcome` é `Goal`.
- **Assistências:** passes com `pass_goal_assist=True`.
- **Desarmes:** `Duel` com `duel_type=Tackle` (definição explicitada; não representa toda possível definição de desarme).
- **Minutos jogados:** somatório dos intervalos da escalação; quando `to=null`, utiliza o evento explícito `Half End` para delimitar o fim, se houver. Se faltarem informações, o resultado é `null` e não um valor imaginado.

A API pode retornar HTTP 422 para dados inválidos, 404 para jogadores não encontrados e 503 quando o serviço LLM não estiver configurado/disponível.

## O que diferencia este trabalho dos TPs anteriores?

O TP1 criou rotas, modelos Pydantic e tratamento de erros. O TP2 integrou bibliotecas de IA. O TP3 trabalhou agente com ferramentas e memória. Este Assessment agrega esses conhecimentos a eventos reais de futebol, uma API independente e uma interface Streamlit com visualizações.
