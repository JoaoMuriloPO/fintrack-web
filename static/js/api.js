// Funções comuns a todas as páginas.

/** Chama a API do backend e devolve o JSON. Lança erro com a mensagem da API se falhar. */
async function api(caminho, opcoes = {}) {
  const resposta = await fetch(caminho, {
    headers: { "Content-Type": "application/json" },
    ...opcoes,
    body: opcoes.body ? JSON.stringify(opcoes.body) : undefined,
  });

  if (resposta.status === 401 && !caminho.startsWith("/api/login")) {
    window.location.href = "/login";
    return;
  }
  if (resposta.status === 204) return null;

  const dados = await resposta.json();
  if (!resposta.ok) throw new Error(dados.erro || "Erro inesperado");
  return dados;
}

/** Mostra uma mensagem de erro ou sucesso no elemento informado. */
function mostrarMensagem(elemento, texto, tipo = "erro") {
  elemento.textContent = texto;
  elemento.className = `mensagem ${tipo}`;
}

function limparMensagem(elemento) {
  elemento.textContent = "";
  elemento.className = "mensagem";
}

/** Evita que um texto digitado pelo usuário vire HTML na página (proteção contra XSS). */
function escaparHtml(texto) {
  const div = document.createElement("div");
  div.textContent = texto;
  return div.innerHTML;
}

/** 1234.5 -> "R$ 1.234,50" */
function formatarMoeda(valor) {
  return valor.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

/** "2026-12-06" -> "06/12/2026" */
function formatarData(iso) {
  const [ano, mes, dia] = iso.split("-");
  return `${dia}/${mes}/${ano}`;
}

/** Monta o cabeçalho com navegação e botão de sair. */
function montarCabecalho(paginaAtiva) {
  const header = document.querySelector("header");
  header.innerHTML = `
    <span class="logo">💰 FinTrack</span>
    <nav>
      <a href="/dashboard" data-testid="menu-dashboard" class="${paginaAtiva === "dashboard" ? "ativo" : ""}">Dashboard</a>
      <a href="/categorias" data-testid="menu-categorias" class="${paginaAtiva === "categorias" ? "ativo" : ""}">Categorias</a>
    </nav>
    <span data-testid="usuario-logado"></span>
    <button data-testid="botao-sair">Sair</button>
  `;
  header.querySelector("[data-testid=botao-sair]").addEventListener("click", async () => {
    await api("/api/logout", { method: "POST" });
    window.location.href = "/login";
  });
  api("/api/me").then((usuario) => {
    header.querySelector("[data-testid=usuario-logado]").textContent = `Olá, ${usuario.nome}`;
  });
}
