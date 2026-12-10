/*
 * Lista dos dashboards do site.
 * Para publicar um novo: preencha `view` com "Pasta/Planilha" do link do Tableau Public
 * (o trecho depois de /views/ e antes do "?") e preencha `achado` e `leitura` com o que o dashboard mostra.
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
    // achado: uma frase para o topo do site; leitura: 2 ou 3 frases acima do dashboard.
    // Os textos repetem o que o dashboard publicado mostra; atualize junto com ele.
    achado: "Sul e Sudeste possuem as melhores notas. Na década, a nota média foi 520,9 e a presença, 78,4%.",
    leitura: [
      "Sul e Sudeste possuem as melhores notas.",
      "De 2014 a 2023, a nota média dos concluintes presentes nas 4 provas foi 520,9, a presença foi 78,4% e 18,2% tiveram alto desempenho.",
      "A nota subiu ao longo da década; a presença caiu em 2020 e não voltou ao nível de antes da pandemia.",
    ],
  },
  {
    id: "infraestrutura",
    nome: "Infraestrutura e nota",
    titulo: "Infraestrutura e desempenho",
    pergunta: "Municípios e redes com maior IIE têm desempenho maior?",
    kpis: ["IIE", "Nota média por área"],
    view: "BiEnemxCensoxPib/Infraestruturaedesempenho",
    achado: "Mais infraestrutura acompanha notas maiores, mas explica pouco da diferença: R² = 4% em 2023.",
    leitura: [
      "Mais infraestrutura acompanha notas maiores, mas explica pouco da diferença: em 2023, passar o IIE de 0,5 para 1,0 equivale a cerca de +26 pontos, com R² = 4%.",
      "Em todas as regiões, a nota sobe com a infraestrutura até o 3º ou 4º quintil de IIE; no topo, o ganho desaparece.",
    ],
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

/* ---------- Tableau: a biblioteca só é baixada no primeiro clique ---------- */
const TABLEAU_LIB = "https://public.tableau.com/javascripts/api/tableau.embedding.3.latest.min.js";
const LIB_TIMEOUT = 12000;  // ms para a biblioteca do Tableau ficar disponível
const VIZ_TIMEOUT = 30000;  // ms para o dashboard ficar interativo

let tableauReady = null;
function ensureTableau() {
  if (customElements.get("tableau-viz")) return Promise.resolve();
  if (!tableauReady) {
    tableauReady = new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.type = "module";
      s.src = TABLEAU_LIB;
      s.onerror = () => reject(new Error("biblioteca bloqueada"));
      document.head.append(s);
      customElements.whenDefined("tableau-viz").then(resolve);
      setTimeout(() => reject(new Error("tempo esgotado")), LIB_TIMEOUT);
    }).catch((err) => { tableauReady = null; throw err; });
  }
  return tableauReady;
}

/* ---------- render ---------- */
function renderDashboard(d, i) {
  const n = String(i + 1).padStart(2, "0");
  const titleRow = el("div", { class: "dash-title" }, [
    el("h3", { text: d.pergunta }),
    d.view ? null : el("span", { class: "badge-soon", text: "Em breve" }),
  ]);
  const meta = el("p", { class: "dash-meta" }, [
    el("span", { class: "dash-name", text: d.nome }),
    ` · KPIs: ${d.kpis.join(", ")}`,
  ]);
  const head = el("header", { class: "dash-head" }, [
    el("span", { class: "dash-num", "aria-hidden": "true", text: n }),
    el("div", {}, [titleRow, meta]),
  ]);

  let body;
  if (d.view) {
    const reading = d.leitura && d.leitura.length
      ? el("div", { class: "dash-reading" }, [
          el("h4", { text: "O que os dados mostram" }),
          el("p", { text: d.leitura.join(" ") }),
        ])
      : null;
    const frame = el("div", { class: "viz-frame", "data-view": d.view, "data-nome": d.nome }, previewButton(d));
    const status = el("p", { class: "visually-hidden viz-status", role: "status", "aria-live": "polite" });
    body = el("div", {}, [
      reading,
      frame,
      status,
      el("div", { class: "viz-meta" }, [
        el("span", { text: "Fonte: INEP e IBGE · Tableau Public" }),
        el("a", { href: viewUrl(d.view), target: "_blank", rel: "noopener", text: "Abrir no Tableau Public ↗" }),
      ]),
    ]);
  } else {
    const resumo = d.previa.filter(([t]) => t !== "Filtros").map(([t]) => t[0].toLowerCase() + t.slice(1)).join(", ");
    body = el("div", { class: "soon-card" }, [
      el("p", { class: "soon-line" }, [el("strong", { text: "Em construção." }), ` Previsto: ${resumo}.`]),
      el("details", {}, [
        el("summary", { text: "O que este dashboard vai mostrar" }),
        el("ul", {}, d.previa.map(([t, desc]) => el("li", {}, [el("strong", { text: t + ": " }), desc]))),
      ]),
    ]);
  }
  return el("article", { class: "dash", id: `dash-${d.id}` }, [head, body]);
}

function previewButton(d) {
  const btn = el("button", { class: "viz-preview", type: "button" },
    el("span", { class: "viz-cta", text: "Carregar dashboard interativo" }));
  btn.style.backgroundImage = `url("${previewImg(d.view)}")`;
  btn.addEventListener("click", () => loadViz(btn.closest(".viz-frame")));
  return btn;
}

async function loadViz(frame) {
  if (frame.dataset.state === "loading" || frame.dataset.state === "ready") return;
  frame.dataset.state = "loading";
  const d = DASHBOARDS.find((x) => x.view === frame.dataset.view);
  const status = frame.parentNode.querySelector(".viz-status");
  const say = (msg) => { if (status) status.textContent = msg; };

  frame.querySelector(".viz-fallback")?.remove();
  let btn = frame.querySelector(".viz-preview");
  if (!btn) { btn = previewButton(d); frame.append(btn); }
  btn.setAttribute("aria-busy", "true");
  btn.querySelector(".viz-cta").textContent = "Carregando dashboard…";
  say(`Carregando o dashboard ${d.nome}.`);

  let viz = null;
  let timer = null;
  const fail = () => {
    if (frame.dataset.state !== "loading") return;
    frame.dataset.state = "error";
    clearTimeout(timer);
    viz?.remove();
    btn.replaceWith(fallback(d, frame));
    say(`Não foi possível carregar o dashboard ${d.nome} nesta página.`);
  };

  try {
    await ensureTableau();
  } catch {
    fail();
    return;
  }

  viz = document.createElement("tableau-viz");
  viz.setAttribute("src", viewUrl(d.view));
  viz.setAttribute("width", "1200");
  viz.setAttribute("height", "827");
  viz.setAttribute("toolbar", "bottom");
  viz.setAttribute("hide-tabs", "");
  viz.setAttribute("device", "desktop");
  viz.setAttribute("aria-label", `Dashboard interativo: ${d.nome}`);
  viz.addEventListener("firstinteractive", () => {
    if (frame.dataset.state !== "loading") return;
    frame.dataset.state = "ready";
    clearTimeout(timer);
    btn.remove();
    say(`Dashboard ${d.nome} carregado.`);
  });
  viz.addEventListener("vizloaderror", fail);
  timer = setTimeout(fail, VIZ_TIMEOUT);
  frame.prepend(viz);
}

function fallback(d, frame) {
  const retry = el("button", { type: "button", class: "btn-link", text: "Tentar de novo" });
  retry.addEventListener("click", () => loadViz(frame));
  const box = el("div", { class: "viz-fallback" }, [
    el("div", { class: "viz-fallback-panel" }, [
      el("p", {}, [el("strong", { text: "O dashboard não carregou aqui." }),
        " Um bloqueador de anúncios, o proxy da rede ou a conexão pode estar impedindo o Tableau Public."]),
      el("p", { class: "viz-fallback-actions" }, [
        el("a", { class: "btn btn-primary", href: viewUrl(d.view), target: "_blank", rel: "noopener", text: "Abrir no Tableau Public ↗" }),
        retry,
      ]),
    ]),
  ]);
  box.style.backgroundImage = `url("${previewImg(d.view)}")`;
  return box;
}

function init() {
  const list = document.getElementById("dash-list");
  const index = document.getElementById("dash-index-list");
  const findings = document.getElementById("findings-list");

  DASHBOARDS.forEach((d, i) => {
    list.append(renderDashboard(d, i));
    const a = el("a", { href: `#dash-${d.id}` }, [el("span", { class: "idx-n", text: String(i + 1) }), d.nome]);
    if (!d.view) a.classList.add("is-soon");
    index.append(el("li", {}, a));
    if (d.view && d.achado) {
      findings.append(el("li", {}, [
        el("a", { href: `#dash-${d.id}`, class: "finding-name", text: d.nome }),
        el("p", { text: d.achado }),
      ]));
    }
  });

  const publicados = DASHBOARDS.filter((d) => d.view).length;
  document.getElementById("pub-count").textContent = `${publicados} de ${DASHBOARDS.length} publicados`;
  if (publicados === DASHBOARDS.length) document.querySelector(".pub-status").hidden = true;
  if (!findings.children.length) document.querySelector(".findings").hidden = true;

  // índice dos dashboards: marca o item que está na tela
  const idxLinks = [...index.querySelectorAll("a")];
  const dashSpy = new IntersectionObserver((entries) => {
    for (const e of entries) if (e.isIntersecting) {
      idxLinks.forEach((a) => {
        const on = a.getAttribute("href") === `#${e.target.id}`;
        a.classList.toggle("active", on);
        if (on) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current");
      });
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
