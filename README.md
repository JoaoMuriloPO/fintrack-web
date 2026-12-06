# 💰 FinTrack Web

Aplicação web de **controle financeiro pessoal**: receitas, despesas, categorias e orçamento mensal com alertas.

Projeto de portfólio de QA: os testes E2E dessa aplicação estão em
[fintrack-web-tests](https://github.com/JoaoMuriloPO/fintrack-web-tests).

## Funcionalidades

- Cadastro, login e logout
- Dashboard com receitas, despesas e saldo do mês
- Lançamentos com filtro por mês
- Categorias com limite mensal e alertas de orçamento (80% e 100%)

Regras e critérios de aceite em [docs/historias.md](docs/historias.md).

## Tecnologias

- **Front-end:** HTML, CSS e JavaScript puro (fetch API)
- **Back-end:** Python + Flask
- **Banco:** SQLite

## Como rodar

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
python app.py
```

Acesse http://localhost:5000 e crie uma conta.

## Estrutura

```
app.py                  # backend: páginas + rotas JSON (/api/...)
static/
├── pages/              # login, cadastro, dashboard, categorias
├── js/
│   ├── api.js          # funções comuns (fetch, formatação)
│   └── dashboard.js
└── css/style.css
```

> Os elementos da tela têm atributos `data-testid`, que deixam os seletores
> dos testes automatizados estáveis mesmo se o layout mudar.
