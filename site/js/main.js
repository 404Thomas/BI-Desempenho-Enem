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
    view: "BiEnemxCensoxPibDashboard3/Panorama",
    // achado: uma frase para o topo do site; leitura: 2 ou 3 frases acima do dashboard;
    // notas: bastidores da análise, abaixo do dashboard (o texto aceita <em>, <strong> e <a>).
    // Os textos repetem o que o dashboard publicado mostra; atualize junto com ele.
    achado: "Sul e Sudeste possuem as melhores notas. Na década, a nota média foi 520,9 e a presença, 78,4%.",
    leitura: [
      "Sul e Sudeste possuem as melhores notas.",
      "De 2014 a 2023, a nota média dos concluintes presentes nas 4 provas foi 520,9, a presença foi 78,4% e 18,2% tiveram alto desempenho.",
      "A nota subiu ao longo da década; a presença caiu em 2020 e não voltou ao nível de antes da pandemia.",
    ],
    notas: [
      {
        t: "Por que dois gráficos, e não um com eixo duplo",
        p: "A primeira versão tinha nota e presença no mesmo gráfico, com eixo duplo. As linhas se cruzavam em 2020, e esse cruzamento não significava nada: dependia só de onde cada eixo começava. Por isso viraram dois gráficos empilhados com o mesmo eixo de anos.",
      },
    ],
  },
  {
    id: "infraestrutura",
    nome: "Infraestrutura e nota",
    titulo: "Infraestrutura e desempenho",
    pergunta: "Municípios e redes com maior IIE têm desempenho maior?",
    kpis: ["IIE", "Nota média por área"],
    view: "BiEnemxCensoxPibDashboard3/Infraestruturaedesempenho",
    achado: "Mais infraestrutura acompanha notas maiores, mas explica pouco da diferença: R² = 4% em 2023.",
    leitura: [
      "Mais infraestrutura acompanha notas maiores, mas explica pouco da diferença: em 2023, passar o IIE de 0,5 para 1,0 equivale a cerca de +26 pontos, com R² = 4%.",
      "Em todas as regiões, a nota sobe com a infraestrutura até o 3º ou 4º quintil de IIE; no topo, o ganho desaparece.",
    ],
    notas: [
      {
        t: "Por que a nota cai no 5º quintil de IIE",
        p: "Duas hipóteses foram testadas e descartadas. <em>“No Q5 estão municípios com uma escola só, que por acaso tem todos os itens”</em>: não, o Q5 tinha em média 6,8 escolas por município (373 municípios em 2023). <em>“O Q5 tem muito Nordeste, de renda menor”</em>: em parte, sim (cerca de 45% dos municípios do Q5 são do Nordeste, contra 31% no Q4), mas a queda acontece <strong>dentro de cada região</strong>, então a mistura de regiões não a explica.",
      },
      {
        t: "O teto do índice",
        p: "A explicação que sobrou é o próprio IIE. Ele tem 5 itens de sim/não; quando a escola tem todos, bate no teto e deixa de diferenciar. A partir daí pesam coisas que ele não mede: uso dos espaços, professores e renda. A pergunta que fica, “quanto disso é renda?”, é a que o <a href=\"#dash-economia\">painel 4</a> responde.",
      },
    ],
  },
  {
    id: "gap",
    nome: "Gap público-privado",
    titulo: "Gap público-privado no ENEM",
    pergunta: "O gap diminuiu entre 2014 e 2023? Em quais UFs?",
    kpis: ["Gap público-privado"],
    view: "BiEnemxCensoxPibDashboard3/Gappblico-privado",
    achado: "O gap não diminuiu: foi de 84 para 91 pontos entre 2015 e 2023, e caiu em só 6 UFs.",
    leitura: [
      "O gap cresceu até 2019 (100 pontos), caiu na pandemia (82 em 2021) e voltou a subir: na média geral, a privada ficou 84 pontos acima da pública em 2015 e 91 em 2023.",
      "Entre 2015 e 2023, o gap caiu em só 6 UFs: MG, RR, ES, BA, SP e RN.",
    ],
    notas: [
      {
        t: "A anomalia do DF em 2014",
        p: "O gap do DF em 2014 saía em −30, com a pública 30 pontos acima da privada. Nos microdados brutos, 70.087 concluintes aparecem ligados a escolas privadas de Brasília, mas só 9.525 fizeram a prova no DF; os outros fizeram em todo o país (9.880 em SP, 6.581 em MG, 5.332 na BA etc.). Em 2015 o padrão é normal: 8.977 concluintes, 8.813 com prova no DF. Uns 60 mil alunos do país inteiro foram registrados numa escola de Brasília em 2014.",
      },
      {
        t: "Por que o painel começa em 2015",
        p: "Havia uma correção pronta no ETL (manter só quem fez a prova na UF da escola), mas a decisão foi <strong>não aplicá-la</strong>: os dados ficam como o INEP publicou e a anomalia é explicada no painel. Para o DF não dominar a escala, o ano inicial padrão é 2015; quem quiser ainda pode escolher 2014.",
      },
      {
        t: "O aumento não vale para todas as áreas",
        p: "Entre 2015 e 2023 o gap <strong>caiu</strong> em Ciências da Natureza (de 74 para 68) e em Linguagens (de 60 para 49). O aumento da média geral vem de Matemática (106 → 113) e, sobretudo, da Redação (121 → 164). Isso aparece trocando o parâmetro Área no painel.",
      },
    ],
  },
  {
    id: "economia",
    nome: "Contexto econômico",
    titulo: "Contexto econômico",
    pergunta: "A relação infraestrutura e nota se mantém entre municípios de PIB per capita parecido?",
    kpis: ["PIB per capita real", "IIE", "Nota média"],
    view: "BiEnemxCensoxPibDashboard3/Contextoeconmico",
    achado: "Na rede pública, o PIB do município pesa mais na nota do que a infraestrutura.",
    leitura: [
      "Na rede pública, o PIB do município pesa mais na nota do que a infraestrutura: em 2023, do quintil mais pobre ao mais rico de PIB per capita a nota sobe 51 pontos (481 → 532); do pior ao 4º quintil de IIE, 32 pontos (492 → 524).",
      "Com PIB parecido, a infraestrutura acrescenta pouco: de 11 a 37 pontos por 1,0 de IIE, conforme a faixa de PIB, e diferente de zero (p < 0,05) só no Q3 e no Q5.",
    ],
    notas: [
      {
        t: "Por que um mart próprio",
        p: "Município rico tem, proporcionalmente, mais alunos de escola privada. Juntando as redes, parte do “efeito do PIB” seria só a mistura de redes. Por isso o painel compara uma rede de cada vez, com a pública como padrão, e o quintil de IIE é calculado entre as escolas da rede escolhida.",
      },
      {
        t: "Lendo o mapa de calor célula a célula",
        p: "Em 2023, na rede pública, com municípios de 50+ presentes: na mesma linha (PIB parecido), ir do pior ao 4º quintil de IIE acrescenta de 12 a 28 pontos; na mesma coluna (infraestrutura parecida), ir do quintil mais pobre ao mais rico acrescenta de 34 a 56. Nenhuma média vem de poucos casos: a menor célula tem 27 municípios.",
      },
      {
        t: "O teto do IIE de novo",
        p: "Por quintil de IIE, a nota sobe até o Q4 (524) e cai no Q5 (502), como no <a href=\"#dash-infraestrutura\">painel 2</a>.",
      },
    ],
  },
  {
    id: "pandemia",
    nome: "Efeito da pandemia",
    titulo: "Efeito da pandemia",
    pergunta: "Qual foi o efeito de 2020 e 2021 na presença e nas notas, por rede?",
    kpis: ["Taxa de presença", "Nota média"],
    view: "BiEnemxCensoxPibDashboard3/Efeitodapandemia",
    achado: "A presença despencou em 2020 e não voltou; a nota dos presentes subiu, em todas as faixas de renda.",
    leitura: [
      "A presença despencou em 2020 e não voltou; a nota dos presentes subiu. De 2019 para 2020, a presença da rede pública caiu de 81% para 53%, e a da privada de 95% para 81%.",
      "No Brasil a queda foi de 23,7 p.p. em 2020, e em 2023 a presença ainda estava 7,9 p.p. abaixo de 2019. O Norte teve a maior queda (−32,6 p.p.).",
    ],
    notas: [
      {
        t: "A hipótese que não se confirmou",
        p: "O ENEM 2020 foi aplicado em janeiro e fevereiro de 2021, com abstenção acima de 50% (<a href=\"https://agenciabrasil.ebc.com.br/educacao/noticia/2021-01/segundo-dia-de-enem-tem-abstencao-de-55%2C3\" target=\"_blank\" rel=\"noopener\">Agência Brasil</a>). A hipótese inicial: faltaram mais os alunos de renda baixa, e por isso a média subiu sem ninguém ter aprendido mais. O gráfico por faixa de renda foi feito para testar isso, e mostrou que a nota subiu <strong>também dentro de cada faixa</strong>. A renda sozinha não explica a alta.",
      },
      {
        t: "A privada também caiu",
        p: "A presença da privada caiu bastante (de 95% para 81%), só que partindo de mais alto. Na pública, a queda foi de 81% para 53%.",
      },
      {
        t: "Por que o gráfico de renda começa em 2015",
        p: "Em 2014, a renda parece ter outra codificação: a faixa “Até 1 SM” tem nota 500 em 2014 e 470 em 2015, e a faixa “3 a 10 SM” quase não aparece em 2014.",
      },
    ],
  },
  {
    id: "evolucao",
    nome: "Evolução da infraestrutura",
    titulo: "Evolução da infraestrutura",
    pergunta: "Como a infraestrutura das escolas de ensino médio evoluiu entre 2014 e 2023?",
    kpis: ["IIE", "Itens de infraestrutura", "Razão aluno/docente"],
    view: "BiEnemxCensoxPibDashboard3/Evoluodainfraestrutura",
    achado: "Em dez anos, só a internet avançou; na rede pública, o laboratório de informática perdeu 17 p.p.",
    leitura: [
      "Em dez anos, só a internet avançou: na rede pública, foi de 93% para 98% das escolas de ensino médio, enquanto o laboratório de informática caiu de 90% para 73% e o de ciências ficou parado em cerca de 44%.",
      "O Norte tem a pior infraestrutura e foi a região que mais piorou (IIE da pública de 0,65 para 0,59). Cada docente atende menos alunos do que em 2014: de 14,5 para 13,2 na pública e de 8,2 para 7,3 na privada.",
    ],
    notas: [
      {
        t: "A diferença entre as redes diminuiu pelo motivo errado",
        p: "O IIE da pública foi de 0,74 para 0,72 entre 2014 e 2023, e o da privada de 0,81 para 0,77. A distância diminuiu porque a privada piorou mais, não porque a pública melhorou.",
      },
      {
        t: "A pública não perde em tudo",
        p: "Em 2023, a pública tem mais laboratório de informática que a privada (73% × 61%). Mas mais da metade das públicas não tem laboratório de ciências (45% têm, contra 62% na privada).",
      },
      {
        t: "As tendências não são mudança de questionário",
        p: "Antes de escrever os títulos, uma conferência no DW procurou escolas sem informação e saltos de 10 p.p. ou mais de um ano para o outro em cada item. Um salto assim costuma ser mudança no questionário do Censo, não obra nas escolas. Não apareceu nenhum dos dois, então as quedas e altas são das séries mesmo.",
      },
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
// Imagem estática gerada pelo Tableau Public a partir da view publicada. (As miniaturas em
// /static/images/ podem demorar a ser geradas e vêm como um PNG vazio de 1×1 px.)
const previewImg = (view) => `${viewUrl(view)}.png?:display_static_image=y&:showVizHome=n`;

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
      renderNotas(d),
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

// Bastidores da análise: hipóteses testadas, anomalias e decisões por trás do painel.
// O texto das notas é escrito neste arquivo (não vem de fora), por isso pode levar HTML simples.
function renderNotas(d) {
  if (!d.notas || !d.notas.length) return null;
  return el("aside", { class: "dash-notes", "aria-label": `Bastidores da análise: ${d.nome}` }, [
    el("h4", { text: "Bastidores da análise" }),
    el("div", { class: "dash-notes-grid" }, d.notas.map(({ t, p }) => {
      const body = el("p");
      body.innerHTML = p;
      return el("div", { class: "dash-note" }, [el("h5", { text: t }), body]);
    })),
  ]);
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
