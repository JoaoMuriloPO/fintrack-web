montarCabecalho("dashboard");

const filtroMes = document.getElementById("filtro-mes");
const form = document.getElementById("form-lancamento");
const mensagem = document.querySelector("[data-testid=mensagem]");
const hoje = new Date().toLocaleDateString("sv-SE"); // data local no formato AAAA-MM-DD

filtroMes.value = hoje.slice(0, 7); // mês atual, ex.: 2026-12
form.data.value = hoje;

async function carregarCategorias() {
  const categorias = await api("/api/categorias");
  form.categoria_id.innerHTML = categorias
    .map((c) => `<option value="${c.id}">${escaparHtml(c.nome)}</option>`)
    .join("");
}

async function carregarResumo() {
  const r = await api(`/api/resumo?mes=${filtroMes.value}`);
  document.querySelector("[data-testid=total-receitas]").textContent = formatarMoeda(r.receitas);
  document.querySelector("[data-testid=total-despesas]").textContent = formatarMoeda(r.despesas);
  const saldo = document.querySelector("[data-testid=saldo]");
  saldo.textContent = formatarMoeda(r.saldo);
  saldo.className = r.saldo < 0 ? "despesa" : "receita";

  const alertas = { ok: "", atencao: "⚠️ Atenção: 80% do limite atingido", estourado: "🚨 Limite estourado!" };
  document.getElementById("orcamentos").innerHTML = r.orcamentos.length
    ? r.orcamentos.map((o) => `
        <div class="orcamento nivel-${o.nivel}" data-testid="orcamento-${escaparHtml(o.categoria)}">
          <div class="topo">
            <strong>${escaparHtml(o.categoria)}</strong>
            <span>${formatarMoeda(o.gasto)} de ${formatarMoeda(o.limite)} (${o.percentual}%)</span>
          </div>
          <div class="barra"><div style="width:${Math.min(o.percentual, 100)}%"></div></div>
          <div class="alerta" data-testid="alerta-orcamento">${alertas[o.nivel]}</div>
        </div>`).join("")
    : `<p class="vazio">Defina limites na página de Categorias para acompanhar seu orçamento.</p>`;
}

async function carregarLancamentos() {
  const lista = await api(`/api/lancamentos?mes=${filtroMes.value}`);
  const tbody = document.getElementById("tabela-lancamentos");
  if (!lista.length) {
    tbody.innerHTML = `<tr><td colspan="5" class="vazio" data-testid="lista-vazia">Nenhum lançamento neste mês</td></tr>`;
    return;
  }
  tbody.innerHTML = lista.map((l) => `
    <tr data-testid="lancamento">
      <td>${formatarData(l.data)}</td>
      <td data-testid="lancamento-descricao">${escaparHtml(l.descricao)}</td>
      <td>${escaparHtml(l.categoria)}</td>
      <td class="valor ${l.tipo}" data-testid="lancamento-valor">${l.tipo === "despesa" ? "- " : ""}${formatarMoeda(l.valor)}</td>
      <td><button class="perigo" data-testid="botao-excluir" data-id="${l.id}">Excluir</button></td>
    </tr>`).join("");
}

function recarregar() {
  return Promise.all([carregarResumo(), carregarLancamentos()]);
}

form.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  limparMensagem(mensagem);
  try {
    await api("/api/lancamentos", {
      method: "POST",
      body: {
        tipo: form.tipo.value,
        descricao: form.descricao.value,
        valor: form.valor.value,
        data: form.data.value,
        categoria_id: form.categoria_id.value,
      },
    });
    mostrarMensagem(mensagem, "Lançamento salvo!", "sucesso");
    form.descricao.value = "";
    form.valor.value = "";
    await recarregar();
  } catch (e) {
    mostrarMensagem(mensagem, e.message);
  }
});

// Um único listener na tabela trata o clique em qualquer botão "Excluir" (event delegation).
document.getElementById("tabela-lancamentos").addEventListener("click", async (evento) => {
  const botao = evento.target.closest("[data-testid=botao-excluir]");
  if (!botao || !confirm("Excluir este lançamento?")) return;
  await api(`/api/lancamentos/${botao.dataset.id}`, { method: "DELETE" });
  await recarregar();
});

filtroMes.addEventListener("change", recarregar);

carregarCategorias().then(recarregar);
