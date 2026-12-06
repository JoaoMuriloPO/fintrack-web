"""
FinTrack — controle financeiro pessoal.

Backend em Flask com duas responsabilidades:
  1. Servir as páginas HTML/CSS/JS (pasta static/).
  2. Expor rotas JSON em /api/... que o JavaScript das páginas chama com fetch().

O login usa sessão (cookie), como a maioria dos sites tradicionais.

Para rodar:  python app.py   ->  http://localhost:5000
"""
import os
import sqlite3
from datetime import date, timedelta
from functools import wraps
from pathlib import Path

from flask import Flask, g, jsonify, redirect, request, send_from_directory, session
from werkzeug.security import check_password_hash, generate_password_hash

PASTA = Path(__file__).resolve().parent
DB_PATH = os.getenv("FINTRACK_DB", str(PASTA / "fintrack.db"))

app = Flask(__name__, static_folder="static", static_url_path="/static")
app.secret_key = os.getenv("FINTRACK_SECRET", "chave-de-desenvolvimento")

LIMITE_DIAS_FUTURO = 30  # não aceita lançamento com data maior que hoje + 30 dias


# ======================================================================
# Banco de dados
# ======================================================================
def db() -> sqlite3.Connection:
    """Uma conexão por requisição, guardada no objeto `g` do Flask."""
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def fechar_db(_erro):
    conexao = g.pop("db", None)
    if conexao is not None:
        conexao.close()


def criar_tabelas():
    conexao = sqlite3.connect(DB_PATH)
    conexao.executescript(
        """
        CREATE TABLE IF NOT EXISTS usuarios (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            nome        TEXT NOT NULL,
            email       TEXT NOT NULL UNIQUE,
            senha_hash  TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS categorias (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id     INTEGER NOT NULL REFERENCES usuarios(id),
            nome           TEXT NOT NULL,
            limite_mensal  REAL,
            UNIQUE (usuario_id, nome)
        );
        CREATE TABLE IF NOT EXISTS lancamentos (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id    INTEGER NOT NULL REFERENCES usuarios(id),
            categoria_id  INTEGER NOT NULL REFERENCES categorias(id),
            tipo          TEXT NOT NULL CHECK (tipo IN ('receita', 'despesa')),
            descricao     TEXT NOT NULL,
            valor         REAL NOT NULL,
            data          TEXT NOT NULL
        );
        """
    )
    conexao.commit()
    conexao.close()


# ======================================================================
# Utilitários
# ======================================================================
def erro(mensagem: str, status: int):
    return jsonify({"erro": mensagem}), status


def login_obrigatorio(funcao):
    """Decorator: bloqueia a rota se o usuário não estiver logado."""
    @wraps(funcao)
    def interna(*args, **kwargs):
        if "usuario_id" not in session:
            return erro("Faça login para continuar", 401)
        return funcao(*args, **kwargs)
    return interna


def uid() -> int:
    return session["usuario_id"]


def ler_valor(texto) -> float | None:
    try:
        return round(float(texto), 2)
    except (TypeError, ValueError):
        return None


# ======================================================================
# Páginas (HTML)
# ======================================================================
@app.get("/")
def inicio():
    return redirect("/dashboard" if "usuario_id" in session else "/login")


@app.get("/<pagina>")
def pagina(pagina):
    if pagina not in {"login", "cadastro", "dashboard", "categorias"}:
        return erro("Página não encontrada", 404)
    if pagina in {"dashboard", "categorias"} and "usuario_id" not in session:
        return redirect("/login")
    return send_from_directory(PASTA / "static" / "pages", f"{pagina}.html")


# ======================================================================
# API: usuários
# ======================================================================
@app.post("/api/cadastro")
def cadastro():
    dados = request.get_json(silent=True) or {}
    nome = (dados.get("nome") or "").strip()
    email = (dados.get("email") or "").strip().lower()
    senha = dados.get("senha") or ""

    if len(nome) < 2:
        return erro("Informe seu nome", 400)
    if "@" not in email or "." not in email.split("@")[-1]:
        return erro("E-mail inválido", 400)
    if len(senha) < 6:
        return erro("A senha deve ter pelo menos 6 caracteres", 400)

    try:
        cursor = db().execute(
            "INSERT INTO usuarios (nome, email, senha_hash) VALUES (?, ?, ?)",
            (nome, email, generate_password_hash(senha)),
        )
        db().commit()
    except sqlite3.IntegrityError:
        return erro("E-mail já cadastrado", 409)

    # Todo usuário novo já começa com algumas categorias
    for categoria in ("Salário", "Alimentação", "Transporte", "Moradia", "Lazer"):
        db().execute(
            "INSERT INTO categorias (usuario_id, nome) VALUES (?, ?)", (cursor.lastrowid, categoria)
        )
    db().commit()
    return jsonify({"id": cursor.lastrowid, "nome": nome, "email": email}), 201


@app.post("/api/login")
def login():
    dados = request.get_json(silent=True) or {}
    email = (dados.get("email") or "").strip().lower()
    usuario = db().execute("SELECT * FROM usuarios WHERE email = ?", (email,)).fetchone()
    if usuario is None or not check_password_hash(usuario["senha_hash"], dados.get("senha") or ""):
        return erro("E-mail ou senha inválidos", 401)
    session["usuario_id"] = usuario["id"]
    session["usuario_nome"] = usuario["nome"]
    return jsonify({"id": usuario["id"], "nome": usuario["nome"]})


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify({"mensagem": "Até logo!"})


@app.get("/api/me")
@login_obrigatorio
def me():
    return jsonify({"id": uid(), "nome": session.get("usuario_nome")})


# ======================================================================
# API: categorias
# ======================================================================
@app.get("/api/categorias")
@login_obrigatorio
def listar_categorias():
    linhas = db().execute(
        "SELECT id, nome, limite_mensal FROM categorias WHERE usuario_id = ? ORDER BY nome", (uid(),)
    ).fetchall()
    return jsonify([dict(l) for l in linhas])


@app.post("/api/categorias")
@login_obrigatorio
def criar_categoria():
    dados = request.get_json(silent=True) or {}
    nome = (dados.get("nome") or "").strip()
    limite = dados.get("limite_mensal")
    if len(nome) < 2:
        return erro("O nome da categoria deve ter pelo menos 2 caracteres", 400)
    if limite not in (None, ""):
        limite = ler_valor(limite)
        if limite is None or limite <= 0:
            return erro("O limite mensal deve ser maior que zero", 400)
    else:
        limite = None
    try:
        cursor = db().execute(
            "INSERT INTO categorias (usuario_id, nome, limite_mensal) VALUES (?, ?, ?)",
            (uid(), nome, limite),
        )
        db().commit()
    except sqlite3.IntegrityError:
        return erro("Já existe uma categoria com esse nome", 409)
    return jsonify({"id": cursor.lastrowid, "nome": nome, "limite_mensal": limite}), 201


@app.delete("/api/categorias/<int:id_>")
@login_obrigatorio
def excluir_categoria(id_):
    categoria = db().execute(
        "SELECT id FROM categorias WHERE id = ? AND usuario_id = ?", (id_, uid())
    ).fetchone()
    if categoria is None:
        return erro("Categoria não encontrada", 404)
    em_uso = db().execute("SELECT 1 FROM lancamentos WHERE categoria_id = ? LIMIT 1", (id_,)).fetchone()
    if em_uso:
        return erro("Categoria possui lançamentos e não pode ser excluída", 409)
    db().execute("DELETE FROM categorias WHERE id = ?", (id_,))
    db().commit()
    return "", 204


# ======================================================================
# API: lançamentos
# ======================================================================
def validar_lancamento(dados: dict):
    """Devolve (dados_limpos, None) ou (None, mensagem_de_erro)."""
    tipo = dados.get("tipo")
    descricao = (dados.get("descricao") or "").strip()
    valor = ler_valor(dados.get("valor"))
    categoria_id = dados.get("categoria_id")

    if tipo not in ("receita", "despesa"):
        return None, "Tipo deve ser receita ou despesa"
    if len(descricao) < 3:
        return None, "A descrição deve ter pelo menos 3 caracteres"
    if valor is None or valor <= 0:
        return None, "O valor deve ser maior que zero"
    try:
        data_lanc = date.fromisoformat(dados.get("data") or "")
    except ValueError:
        return None, "Data inválida"
    if data_lanc > date.today() + timedelta(days=LIMITE_DIAS_FUTURO):
        return None, f"A data não pode passar de {LIMITE_DIAS_FUTURO} dias no futuro"
    categoria = db().execute(
        "SELECT id FROM categorias WHERE id = ? AND usuario_id = ?", (categoria_id, uid())
    ).fetchone()
    if categoria is None:
        return None, "Selecione uma categoria válida"

    return {
        "tipo": tipo, "descricao": descricao, "valor": valor,
        "data": data_lanc.isoformat(), "categoria_id": int(categoria_id),
    }, None


@app.get("/api/lancamentos")
@login_obrigatorio
def listar_lancamentos():
    """Filtros opcionais: ?mes=2026-12  ?categoria_id=3"""
    sql = """
        SELECT l.id, l.tipo, l.descricao, l.valor, l.data, l.categoria_id, c.nome AS categoria
        FROM lancamentos l JOIN categorias c ON c.id = l.categoria_id
        WHERE l.usuario_id = ?
    """
    parametros = [uid()]
    if request.args.get("mes"):
        sql += " AND substr(l.data, 1, 7) = ?"
        parametros.append(request.args["mes"])
    if request.args.get("categoria_id"):
        sql += " AND l.categoria_id = ?"
        parametros.append(request.args["categoria_id"])
    linhas = db().execute(sql + " ORDER BY l.data DESC, l.id DESC", parametros).fetchall()
    return jsonify([dict(l) for l in linhas])


@app.post("/api/lancamentos")
@login_obrigatorio
def criar_lancamento():
    dados, mensagem = validar_lancamento(request.get_json(silent=True) or {})
    if mensagem:
        return erro(mensagem, 400)
    cursor = db().execute(
        "INSERT INTO lancamentos (usuario_id, categoria_id, tipo, descricao, valor, data) VALUES (?, ?, ?, ?, ?, ?)",
        (uid(), dados["categoria_id"], dados["tipo"], dados["descricao"], dados["valor"], dados["data"]),
    )
    db().commit()
    return jsonify({"id": cursor.lastrowid, **dados}), 201


@app.delete("/api/lancamentos/<int:id_>")
@login_obrigatorio
def excluir_lancamento(id_):
    cursor = db().execute("DELETE FROM lancamentos WHERE id = ? AND usuario_id = ?", (id_, uid()))
    db().commit()
    if cursor.rowcount == 0:
        return erro("Lançamento não encontrado", 404)
    return "", 204


# ======================================================================
# API: resumo do mês (dashboard)
# ======================================================================
@app.get("/api/resumo")
@login_obrigatorio
def resumo():
    """
    Totais do mês + situação do orçamento por categoria:
      - ok:         gasto < 80% do limite
      - atencao:    gasto entre 80% e 100% do limite
      - estourado:  gasto acima de 100% do limite
    """
    mes = request.args.get("mes") or date.today().strftime("%Y-%m")
    totais = db().execute(
        """
        SELECT
          COALESCE(SUM(CASE WHEN tipo = 'receita' THEN valor END), 0) AS receitas,
          COALESCE(SUM(CASE WHEN tipo = 'despesa' THEN valor END), 0) AS despesas
        FROM lancamentos WHERE usuario_id = ? AND substr(data, 1, 7) = ?
        """,
        (uid(), mes),
    ).fetchone()

    orcamentos = []
    linhas = db().execute(
        """
        SELECT c.nome, c.limite_mensal,
               COALESCE(SUM(CASE WHEN l.tipo = 'despesa' THEN l.valor END), 0) AS gasto
        FROM categorias c
        LEFT JOIN lancamentos l ON l.categoria_id = c.id AND substr(l.data, 1, 7) = ?
        WHERE c.usuario_id = ? AND c.limite_mensal IS NOT NULL
        GROUP BY c.id ORDER BY c.nome
        """,
        (mes, uid()),
    ).fetchall()
    for l in linhas:
        # Compara com o valor EXATO; arredondar antes faria 79,99% virar 80% (alerta indevido).
        proporcao = l["gasto"] / l["limite_mensal"]
        nivel = "estourado" if proporcao > 1 else "atencao" if proporcao >= 0.8 else "ok"
        percentual = round(proporcao * 100, 1)
        orcamentos.append({
            "categoria": l["nome"], "limite": l["limite_mensal"], "gasto": round(l["gasto"], 2),
            "percentual": percentual, "nivel": nivel,
        })

    return jsonify({
        "mes": mes,
        "receitas": round(totais["receitas"], 2),
        "despesas": round(totais["despesas"], 2),
        "saldo": round(totais["receitas"] - totais["despesas"], 2),
        "orcamentos": orcamentos,
    })


criar_tabelas()

if __name__ == "__main__":
    app.run(port=int(os.getenv("PORT", "5000")), debug=True)
