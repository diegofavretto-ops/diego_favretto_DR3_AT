# Publicar o projeto no GitHub com commits organizados

A publicação precisa ser feita no repositório GitHub do estudante. Estes comandos funcionam no **PowerShell do VS Code**, aberto na pasta raiz.

## 1. Configure seu Git (se ainda não fez isso)

```powershell
git --version
git config --global user.name "Diego Favretto"
git config --global user.email "SEU_EMAIL_GITHUB"
```

Substitua `SEU_EMAIL_GITHUB` pelo endereço configurado na sua conta GitHub. Também pode usar seu e-mail `noreply` do GitHub.

## 2. Crie o repositório vazio

No https://github.com/new escolha o proprietário correto da sua conta e crie um repositório público (ou com a visibilidade solicitada pela instituição) chamado:

`diego_favretto_DR3_AT`

**Não marque** a opção de criar README, .gitignore ou licença na página: esses arquivos já estão no projeto.

## 3. Faça commits organizados (um grupo de funcionalidades de cada vez)

```powershell
git init
git branch -M main

git add .gitignore .env.example requirements.txt app/__init__.py app/dados.py app/analise.py app/models.py
git commit -m "feat: consulta StatsBomb e analise de eventos e jogadores"

git add app/api.py app/llm.py
git commit -m "feat: endpoints FastAPI e textos com LLM"

git add app/agente.py app/streamlit_app.py
git commit -m "feat: interface Streamlit e agente ReAct com ferramentas"

git add README.md docs/ tests/
git commit -m "docs: documentacao, exemplos e testes automatizados"
```

Os commits acima são agrupados por funcionalidade para facilitar a revisão. Em trabalhos futuros, faça cada commit enquanto desenvolve a respectiva etapa.

## 4. Conecte ao repositório e publique

Se o repositório foi criado no proprietário `diegofavretto-ops`, utilize:

```powershell
git remote add origin https://github.com/diegofavretto-ops/diego_favretto_DR3_AT.git
git push -u origin main
```

Se criou em outra conta ou organização, **altere o proprietário no endereço `origin`** para aquele exibido na página do GitHub.

Confira:

```powershell
git status
git log --oneline -4
git remote -v
git check-ignore .env
```

O `git status` deve estar limpo; `git log` deve mostrar os commits; `git check-ignore .env` deve mostrar que o arquivo de chave está ignorado.

## 5. Atualizações e entrega

Para registrar correções:

```powershell
git add .
git commit -m "fix: ajustes apos testes locais"
git push
```

Na plataforma da disciplina, entregue o **link do repositório** (e outros formatos apenas se o enunciado da plataforma solicitar). Não envie a pasta `.venv` ou a chave `.env`.

> **Estado atual:** o código foi preparado localmente. Nenhum repositório foi criado ou publicado automaticamente por estes arquivos. Só considere o GitHub publicado após verificar a URL no navegador.
