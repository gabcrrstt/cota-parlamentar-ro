"use strict";
const MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
const REGRAS = {
  valor_atipico: "Valor acima do típico da categoria",
  fornecedor_compartilhado: "Fornecedor usado por vários deputados da UF",
  fim_de_semana: "Emitido em fim de semana",
  possivel_repeticao: "Possível repetição",
};
const brl = (v) => v.toLocaleString("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 });
const brl2 = (v) => v.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });

function h(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === "class") e.className = v;
    else if (k === "html") e.innerHTML = v; // só com strings estáticas do próprio código
    else e.setAttribute(k, v);
  }
  for (const c of kids.flat()) if (c != null) e.append(c);
  return e;
}
const get = (u) => fetch(u).then((r) => { if (!r.ok) throw new Error(u); return r.json(); });

let R, S, ST, ano;
const sinaisPorDep = {};

function totalAno(dep, a) {
  return Object.entries(dep.meses).filter(([m]) => m.startsWith(a)).reduce((s, [, v]) => s + v, 0);
}

function chartMeses(dep, a) {
  const W = 600, H = 150, base = 120, bw = 28;
  const vals = MESES.map((_, i) => dep.meses[`${a}-${String(i + 1).padStart(2, "0")}`] || 0);
  const nac = MESES.map((_, i) => R.nacional.media_por_mes[`${a}-${String(i + 1).padStart(2, "0")}`] || 0);
  const max = Math.max(...vals, ...nac, 1);
  const y = (v) => base - (v / max) * 100;
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", `Gasto mensal de ${dep.nome} em ${a}`);
  const add = (n, at, txt) => {
    const e = document.createElementNS(ns, n);
    for (const [k, v] of Object.entries(at)) e.setAttribute(k, v);
    if (txt) e.textContent = txt;
    svg.append(e);
    return e;
  };
  vals.forEach((v, i) => {
    const x = 10 + i * 48;
    const r = add("rect", { x, y: y(v), width: bw + 8, height: Math.max(base - y(v), 0), rx: 3, fill: "#2dd4bf" });
    add("title", {}, "").textContent = `${MESES[i]}/${a}: ${brl2(v)}`;
    r.append(svg.lastChild);
    add("text", { x: x + (bw + 8) / 2, y: 140, "text-anchor": "middle", fill: "#8f9bb8", "font-size": 11 }, MESES[i]);
  });
  const pts = nac.map((v, i) => `${10 + i * 48 + (bw + 8) / 2},${y(v)}`).join(" ");
  add("polyline", { points: pts, fill: "none", stroke: "#f5c069", "stroke-width": 2, "stroke-dasharray": "4 3" });
  return svg;
}

function barrasCategorias(dep, a) {
  const cats = dep.categorias[a] || {};
  const nac = R.nacional.media_por_categoria[a] || {};
  const max = Math.max(...Object.values(cats), ...Object.keys(cats).map((c) => nac[c] || 0), 1);
  const box = h("div", { class: "barras" });
  for (const [c, v] of Object.entries(cats)) {
    const t = h("div", { class: "trilho" }, h("div", { class: "fill", style: `width:${(v / max) * 100}%` }));
    if (nac[c] != null) t.append(h("div", { class: "media", style: `left:${(nac[c] / max) * 100}%`, title: `média nacional ${brl(nac[c])}` }));
    box.append(h("div", { class: "linha" }, h("span", {}, c.toLowerCase()), t, h("span", { class: "meta" }, brl(v))));
  }
  return box;
}

function tabelaFornecedores(dep, a) {
  const t = h("table", {}, h("tr", {}, h("th", {}, "Fornecedor"), h("th", {}, "Docs"), h("th", { class: "v" }, "Total")));
  for (const f of dep.fornecedores[a] || []) {
    t.append(h("tr", {}, h("td", {}, f.nome, h("br"), h("span", { class: "cnpj" }, f.cnpj)), h("td", {}, String(f.docs)), h("td", { class: "v" }, brl(f.total))));
  }
  return t;
}

function listaSinais(dep, a) {
  const box = h("div");
  const todos = (sinaisPorDep[dep.id] || []).filter((s) => String(s.ano) === a);
  if (!todos.length) return h("p", { class: "meta" }, "Nenhum item fora do padrão pelas regras atuais neste ano.");
  const pinta = (n) => {
    box.replaceChildren();
    for (const s of todos.slice(0, n)) {
      box.append(h("div", { class: "sinal" },
        h("div", { class: "tag" }, REGRAS[s.regra] || s.regra),
        h("div", {}, s.explicacao),
        h("div", { class: "m" }, `${s.fornecedor} · ${s.cnpj} · ${s.categoria.toLowerCase()} · `,
          s.url ? h("a", { href: s.url, target: "_blank", rel: "noopener" }, "ver comprovante original") : "sem link do comprovante na fonte")));
    }
    if (todos.length > n) {
      const b = h("button", { class: "mais", type: "button" }, `Mostrar mais (${todos.length - n})`);
      b.onclick = () => pinta(n + 10);
      box.append(b);
    }
  };
  pinta(5);
  return box;
}

function cartaoDeputado(dep) {
  const tot = totalAno(dep, ano);
  const nac = R.nacional.media_por_ano[ano] || 0;
  const pct = nac ? Math.round((tot / nac - 1) * 100) : 0;
  const d = h("details", { class: "dep", id: `dep-${dep.id}` });
  const vs = h("span", { class: pct > 0 ? "vs-up" : "vs-down" }, `${pct > 0 ? "+" : ""}${pct}% vs média nacional`);
  d.append(h("summary", {},
    h("span", { class: "nome" }, dep.nome, h("span", { class: "part" }, dep.partido)),
    h("span", { class: "tot" }, brl(tot)),
    h("span", { class: "meta" }, dep.em_exercicio ? "em exercício" : "fora da lista atual (suplente ou ex-deputado)", ` · ${dep.sinais} para conferir`),
    h("span", { class: "meta r" }, vs)));
  let aberto = false;
  d.addEventListener("toggle", () => {
    if (!d.open || aberto) return;
    aberto = true;
    d.append(h("div", { class: "corpo" },
      h("h3", {}, `Gasto por mês, ${ano}`),
      chartMeses(dep, ano),
      h("div", { class: "legenda" }, h("i", { style: "background:#2dd4bf" }), "deputado", h("i", { style: "background:#f5c069" }), "média nacional por deputado"),
      h("h3", {}, "Por categoria (marca âmbar = média nacional)"),
      barrasCategorias(dep, ano),
      h("h3", {}, "Principais fornecedores"),
      tabelaFornecedores(dep, ano),
      h("h3", {}, "Fora do padrão, vale conferir"),
      listaSinais(dep, ano),
      h("p", { class: "meta" }, h("a", { href: dep.perfil, target: "_blank", rel: "noopener" }, "Perfil na Câmara"))));
  });
  return d;
}

function render() {
  const deps = R.deputados.filter((d) => totalAno(d, ano) > 0).sort((a, b) => totalAno(b, ano) - totalAno(a, ano));
  const totais = deps.map((d) => totalAno(d, ano));
  const soma = totais.reduce((s, v) => s + v, 0);
  const nac = R.nacional.media_por_ano[ano] || 0;
  const meses = new Set(Object.keys(R.nacional.media_por_mes).filter((m) => m.startsWith(ano)));
  document.getElementById("resumo").replaceChildren(
    h("div", { class: "card" }, h("div", { class: "n" }, brl(soma)), h("div", { class: "l" }, `total de ${deps.length} deputados (${meses.size} meses de ${ano} com dados)`)),
    h("div", { class: "card" }, h("div", { class: "n" }, brl(soma / (deps.length || 1))), h("div", { class: "l" }, "média por deputado de RO")),
    h("div", { class: "card" }, h("div", { class: "n" }, brl(nac)), h("div", { class: "l" }, "média por deputado no país")));
  document.getElementById("lista").replaceChildren(...deps.map(cartaoDeputado));
  const alvo = document.querySelector(location.hash.startsWith("#dep-") ? location.hash : "#sem-alvo");
  if (alvo) { alvo.open = true; alvo.scrollIntoView(); }
}

async function init() {
  try {
    [R, S, ST] = await Promise.all([get("data/resumo.json"), get("data/sinais.json"), get("data/status.json")]);
  } catch (e) {
    document.getElementById("status").textContent = "Não foi possível carregar os dados.";
    return;
  }
  for (const s of S.sinais) (sinaisPorDep[s.dep_id] ||= []).push(s);
  const st = document.getElementById("status");
  const quando = ST.atualizado_em ? new Date(ST.atualizado_em).toLocaleString("pt-BR") : "—";
  st.textContent = ST.ok ? `atualizado em ${quando}` : `Fonte indisponível na última tentativa; exibindo dados de ${quando}.`;
  st.classList.toggle("erro", !ST.ok);
  const sel = document.getElementById("ano");
  const anos = R.anos.map(String).reverse();
  ano = anos[0];
  sel.replaceChildren(...anos.map((a) => h("option", { value: a }, a)));
  sel.onchange = () => { ano = sel.value; render(); };
  render();
}
init();
