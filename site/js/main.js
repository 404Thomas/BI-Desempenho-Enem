/*
 * Lista dos dashboards do site.
 * Para publicar um novo: preencha `view` com "Pasta/Planilha" do link do Tableau Public
 * (o trecho depois de /views/ e antes do "?") e, se quiser, troque o título pelo achado.
 */
const TABLEAU_BASE = "https://public.tableau.com";

const DASHBOARDS = [
  {
    id: "panorama",
    nome: "Panorama do ENEM",
    titulo: "ENEM 2014–2023: desempenho, presença e infraestrutura",
    pergunta: "Como estão desempenho, presença e infraestrutura no Brasil, de 2014 a 2023?",
    kpis: ["Nota média", "Taxa de presença", "% alto desempenho", "IIE"],
    view: "BiEnemxCensoxPibDashboard1/Panorama",
  },
  {
    id: "infraestrutura",
    nome: "Infraestrutura e nota",
    titulo: "Infraestrutura e desempenho",
    pergunta: "Municípios e redes com maior IIE têm desempenho maior?",
    kpis: ["IIE", "Nota média por área"],
    view: "BiEnemxCensoxPib/Infraestruturaedesempenho",
  },
  {
    id: "gap",
    nome: "Gap público-privado",
    titulo: "Gap entre as redes pública e privada",
    pergunta: "O gap diminuiu entre 2014 e 2023? Em quais UFs?",
    kpis: ["Gap público-privado"],
    view: null,
    previa: [
      ["Linha do gap nacional", "por ano, só em municípios com as duas redes"],
      ["Halteres por UF", "gap de 2014 contra o de 2023, ordenado pela variação"],
      ["Mapa", "UFs coloridas pela variação do gap"],
      ["Filtros", "área do conhecimento, região e faixa de anos"],
    ],
  },
  {
    id: "economia",
    nome: "Contexto econômico",
    titulo: "Infraestrutura e nota com renda parecida",
    pergunta: "A relação infraestrutura e nota se mantém entre municípios de PIB per capita parecido?",
    kpis: ["PIB per capita real", "IIE", "Nota média"],
    view: null,
    previa: [
      ["Mapa de calor", "quintil de PIB per capita × quintil de IIE, com a nota média em cada célula"],
      ["Pequenos múltiplos", "uma dispersão IIE × nota por quintil de PIB per capita"],
      ["Filtros", "ano, região e rede"],
    ],
  },
  {
    id: "pandemia",
    nome: "Efeito da pandemia",
    titulo: "O efeito da pandemia",
    pergunta: "Qual foi o efeito de 2020 e 2021 na presença e nas notas, por rede?",
    kpis: ["Taxa de presença", "Nota média"],
    view: null,
    previa: [
      ["Presença por ano", "uma linha por rede, com 2020–2021 destacados"],
      ["Variação por período", "nota e presença antes, durante e depois da pandemia"],
      ["Tabela por região", "queda de 2019 para 2021 e recuperação até 2023"],
      ["Filtros", "região, UF, localização e faixa de renda"],
    ],
  },
  {
    id: "evolucao",
    nome: "Evolução da infraestrutura",
    titulo: "Como a infraestrutura evoluiu na década",
    pergunta: "Como a infraestrutura das escolas de ensino médio evoluiu entre 2014 e 2023?",
    kpis: ["IIE", "Itens de infraestrutura", "Razão aluno/docente"],
    view: null,
    previa: [
      ["Itens por ano", "% de escolas com cada item, separado por rede"],
      ["Mapa municipal", "IIE médio por município, com o ano como filtro"],
      ["Razão aluno/docente", "por rede e ano"],
      ["Filtros", "ano, UF, rede e localização"],
    ],
  },
];

/* ---------- helpers ---------- */
const el = (tag, attrs = {}, children = []) => {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") node.className = v;
    else if (k === "text") node.textContent = v;
    else node.setAttribute(k, v);
  }
  for (const c of [].concat(children)) if (c) node.append(c);
  return node;
};
const viewUrl = (view) => `${TABLEAU_BASE}/views/${view}`;
const previewImg = (view) => `${TABLEAU_BASE}/static/images/${view.slice(0, 2)}/${view}/1.png`;

/* ---------- render ---------- */
function renderDashboard(d, i) {
  const n = String(i + 1).padStart(2, "0");
  const chips = el("div", { class: "chips" }, [
    ...d.kpis.map((k) => el("span", { class: "chip", text: k })),
    d.view ? null : el("span", { class: "chip status-soon", text: "Em breve" }),
  ]);
  const q = el("p", { class: "dash-q" }, [el("strong", { text: "Pergunta: " }), d.pergunta]);
  const head = el("header", { class: "dash-head" }, [
    el("span", { class: "dash-num", text: n }),
    el("div", {}, [el("h3", { text: d.titulo }), q]),
    chips,
  ]);

  let body;
  if (d.view) {
    const preview = el("button", { class: "viz-preview", type: "button", "aria-label": `Carregar o dashboard ${d.nome}` },
      el("span", { text: "Carregar dashboard interativo" }));
    preview.style.backgroundImage = `url("${previewImg(d.view)}")`;
    const frame = el("div", { class: "viz-frame", "data-view": d.view }, preview);
    preview.addEventListener("click", () => loadViz(frame));
    body = el("div", {}, [
      frame,
      el("div", { class: "viz-meta" }, [
        el("span", { text: "Fonte: INEP e IBGE · Tableau Public" }),
        el("a", { href: viewUrl(d.view), target: "_blank", rel: "noopener", text: "Abrir no Tableau Public ↗" }),
      ]),
    ]);
  } else {
    body = el("div", { class: "soon-card" }, [
      el("h4", { text: "Em construção · o que este dashboard vai mostrar" }),
      el("ul", {}, d.previa.map(([t, desc]) => el("li", {}, [el("strong", { text: t + ": " }), desc]))),
    ]);
  }
  return el("article", { class: "dash", id: `dash-${d.id}` }, [head, body]);
}

function loadViz(frame) {
  if (frame.dataset.loaded) return;
  frame.dataset.loaded = "1";
  const viz = document.createElement("tableau-viz");
  viz.setAttribute("src", viewUrl(frame.dataset.view));
  viz.setAttribute("width", "1200");
  viz.setAttribute("height", "827");
  viz.setAttribute("toolbar", "bottom");
  viz.setAttribute("hide-tabs", "");
  viz.setAttribute("device", "desktop");
  const preview = frame.querySelector(".viz-preview");
  // mantém a prévia até o dashboard terminar de carregar
  viz.addEventListener("firstinteractive", () => preview && preview.remove());
  setTimeout(() => preview && preview.remove(), 15000);
  frame.prepend(viz);
}

function init() {
  const list = document.getElementById("dash-list");
  const toc = document.getElementById("dash-toc-list");
  DASHBOARDS.forEach((d, i) => {
    list.append(renderDashboard(d, i));
    const a = el("a", { href: `#dash-${d.id}` }, [`${i + 1}. ${d.nome}`]);
    if (!d.view) a.append(el("span", { class: "soon", text: " · em breve" }));
    toc.append(el("li", {}, a));
  });

  // carrega cada dashboard quando ele se aproxima da tela
  const lazy = new IntersectionObserver((entries) => {
    for (const e of entries) if (e.isIntersecting) { loadViz(e.target); lazy.unobserve(e.target); }
  }, { rootMargin: "300px 0px" });
  document.querySelectorAll(".viz-frame").forEach((f) => lazy.observe(f));

  // sumário lateral: aparece só dentro da seção de dashboards e marca o item atual
  const tocBox = document.querySelector(".dash-toc");
  const section = document.getElementById("dashboards");
  new IntersectionObserver(([e]) => tocBox.classList.toggle("visible", e.isIntersecting), { threshold: 0.05 })
    .observe(section);
  const tocLinks = [...toc.querySelectorAll("a")];
  const dashSpy = new IntersectionObserver((entries) => {
    for (const e of entries) if (e.isIntersecting) {
      tocLinks.forEach((a) => a.classList.toggle("active", a.getAttribute("href") === `#${e.target.id}`));
    }
  }, { rootMargin: "-40% 0px -55% 0px" });
  document.querySelectorAll(".dash").forEach((d) => dashSpy.observe(d));

  // menu do topo: marca a seção atual
  const navLinks = [...document.querySelectorAll(".nav a[href^='#']")];
  const navSpy = new IntersectionObserver((entries) => {
    for (const e of entries) if (e.isIntersecting) {
      navLinks.forEach((a) => a.classList.toggle("active", a.getAttribute("href") === `#${e.target.id}`));
    }
  }, { rootMargin: "-45% 0px -50% 0px" });
  document.querySelectorAll("main > section").forEach((s) => navSpy.observe(s));
}

document.addEventListener("DOMContentLoaded", init);
