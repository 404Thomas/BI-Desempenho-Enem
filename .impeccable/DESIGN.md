---
name: ENEM × Infraestrutura × PIB
description: Página única editorial, como a primeira página de um jornal, para um projeto de BI sobre o ENEM de 2014 a 2023
colors:
  paper: "#ffffff"
  paper-soft: "#f7f7f7"
  ink: "#121212"
  ink-2: "#363636"
  ink-3: "#5a5a5a"
  hairline: "#dfdfdf"
  rule: "#121212"
  link-blue: "#326891"
  tableau-blue: "#4e79a7"
  tableau-teal: "#76b7b2"
  tableau-mint: "#bfe3da"
  warn-ochre: "#8a4f0f"
typography:
  display:
    fontFamily: "Source Serif 4, Georgia, Times New Roman, serif"
    fontSize: "56px"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "-0.02em"
  headline-hero:
    fontFamily: "Source Serif 4, Georgia, Times New Roman, serif"
    fontSize: "52px"
    fontWeight: 700
    lineHeight: 1.1
    letterSpacing: "-0.02em"
  headline:
    fontFamily: "Source Serif 4, Georgia, Times New Roman, serif"
    fontSize: "42px"
    fontWeight: 700
    lineHeight: 1.12
    letterSpacing: "-0.015em"
  title:
    fontFamily: "Source Serif 4, Georgia, Times New Roman, serif"
    fontSize: "32px"
    fontWeight: 700
    lineHeight: 1.18
    letterSpacing: "-0.012em"
  stat:
    fontFamily: "Source Serif 4, Georgia, Times New Roman, serif"
    fontSize: "38px"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "-0.02em"
    fontFeature: "lnum"
  lead:
    fontFamily: "Source Serif 4, Georgia, Times New Roman, serif"
    fontSize: "20px"
    fontWeight: 400
    lineHeight: 1.55
  body:
    fontFamily: "Source Serif 4, Georgia, Times New Roman, serif"
    fontSize: "18px"
    fontWeight: 400
    lineHeight: 1.6
  label:
    fontFamily: "Libre Franklin, Helvetica Neue, Arial, sans-serif"
    fontSize: "13px"
    fontWeight: 600
    lineHeight: 1
  kicker:
    fontFamily: "Libre Franklin, Helvetica Neue, Arial, sans-serif"
    fontSize: "11px"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "0.07em"
  caption:
    fontFamily: "Libre Franklin, Helvetica Neue, Arial, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.45
rounded:
  none: "0px"
  sm: "3px"
  pill: "999px"
spacing:
  xs: "8px"
  sm: "16px"
  md: "24px"
  lg: "40px"
  xl: "56px"
  section: "72px"
  gutter: "48px"
components:
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "11px 20px"
  button-primary-hover:
    backgroundColor: "#3a3a3a"
  button-ghost:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "11px 20px"
  button-ghost-hover:
    backgroundColor: "{colors.paper-soft}"
  nav-floating:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink-3}"
    typography: "{typography.label}"
    rounded: "{rounded.pill}"
    height: "48px"
    padding: "0 8px"
  dash-index:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink-2}"
    typography: "{typography.label}"
    height: "46px"
  badge-soon:
    textColor: "{colors.warn-ochre}"
    typography: "{typography.kicker}"
    rounded: "{rounded.none}"
    padding: "4px 7px"
---

# Design System: ENEM × Infraestrutura × PIB

## Overview

**Creative North Star: "A Primeira Página"**

O site é diagramado como a primeira página de um jornal impresso de referência. Tem um masthead com fio duplo, uma manchete em serifa forte, uma coluna lateral com os achados e uma faixa de números. Abaixo, as seções são separadas por fios de tinta, não por caixas. A hierarquia vem do tipo, do fio e do espaço em branco. Papel branco e tinta preta fazem quase todo o trabalho.

A cor pertence aos dados. A paleta Tableau 10 dos dashboards entra na página só em marcas de dados (número de etapa, marcador de lista, seleção) e no anel de foco, de modo que o olho associa cor a informação. A interface ao redor fica em preto, cinza e branco, precisa e contida, para não competir com os painéis incorporados.

A densidade é de jornal: colunas largas no desktop (1200px de conteúdo, a largura exata dos dashboards), texto corrido com medida de 68ch e muitos fios finos organizando tabelas, glossário e índices. O sistema não usa cartões arredondados, gradientes decorativos nem ilustração.

**Key Characteristics:**
- Masthead centrado com fio duplo grosso e fino (`3px double`), repetido no rodapé.
- Serifa (Source Serif 4) para manchetes, números e texto corrido; sans (Libre Franklin) para rótulos, metadados, tabelas e navegação.
- Estrutura por fios: tinta (#121212) para abrir blocos, cinza claro (#dfdfdf) para subdividir.
- Cor só em dados e foco; a interface é monocromática.
- Superfícies planas. Só o que flutua sobre o conteúdo leva sombra.

## Colors

Monocromia de papel e tinta, com a paleta Tableau 10 dos dashboards reservada às marcas de dados.

### Primary
- **Tinta de Jornal** (ink): texto principal, manchetes, botão primário, fios estruturais e sublinhado do item ativo. É a "cor primária" do sistema.

### Secondary
- **Azul de Link** (link-blue): todos os links e o `summary` dos blocos recolhíveis. Contraste de 5,9:1 sobre o branco. Links ficam sem sublinhado em repouso e ganham sublinhado fino de 1px no hover.

### Tertiary
- **Azul Tableau** (tableau-blue): anel de foco (`2px solid`, offset 3px), números das etapas do pipeline e marcadores quadrados de lista. É a ponte visual entre a página e os dashboards.
- **Verde-água Tableau** (tableau-teal) e **Menta Tableau** (tableau-mint): da paleta dos dashboards. A menta é a cor de seleção de texto.
- **Ocre de Aviso** (warn-ochre): só o selo "em construção" e o destaque de status pendente.

### Neutral
- **Papel** (paper): fundo de toda a página e das superfícies flutuantes (a 96% de opacidade, com `blur(10px)`).
- **Papel Suave** (paper-soft): só para `code` e estados de hover dos botões fantasma. Não é usado como fundo de seção.
- **Tinta 2** (ink-2): texto de apoio, linha fina do masthead, lead e corpo das notas.
- **Tinta 3** (ink-3): texto secundário, metadados, legendas e números de painel. Contraste de 6,9:1 sobre o branco.
- **Fio Fino** (hairline): divisões internas (linhas de tabela, separação entre itens e colunas).
- **Fio de Tinta** (rule): abertura de seção e de bloco, cabeçalho de tabela e fio duplo do masthead.

### Named Rules
**The Color Is Data Rule.** As cores da paleta Tableau aparecem só em marcas de dados e no foco, nunca em fundos, botões ou títulos. Se um elemento colorido não representa um dado nem um foco, ele deve ser em tinta.

**The No Tinted Section Rule.** Não existem faixas de fundo coloridas ou cinzas para separar seções. A separação é sempre um fio (`border-top: 1px solid` tinta) mais espaço.

## Typography

**Display Font:** Source Serif 4 (com Georgia, Times New Roman)
**Body Font:** Source Serif 4, com tamanho óptico automático
**Label Font:** Libre Franklin (com Helvetica Neue, Arial)

**Character:** Uma serifa de texto com tamanho óptico, firme nas manchetes e confortável no corpo, contra uma grotesca americana de jornal para todo o aparato: rótulos, tabelas, navegação. O par reproduz a divisão clássica de redação entre texto e paratexto.

### Hierarchy
- **Display** (700, 56px, 1): só o nome do projeto no masthead. A segunda parte do nome vai em itálico 400, em Tinta 3.
- **Headline Hero** (700, 52px, 1.1): a pergunta de negócio na primeira dobra. Ênfase em itálico 600.
- **Headline** (700, 42px, 1.12): título de cada seção.
- **Title** (700, 32px, 1.18): título de cada dashboard, precedido do número do painel em serifa 400 de 48px em Tinta 3.
- **Stat** (700, 38px, 1, algarismos alinhados): os números da faixa de destaques.
- **Lead** (400, 20px, 1.5–1.55): parágrafo de abertura das seções, em Tinta 2, com medida máxima de 68ch.
- **Body** (400, 18px, 1.6): texto corrido. Leituras dos dashboards em 19px e notas em 16px.
- **Achado** (serifa 600, 21px, 1.3): as frases da coluna de achados.
- **Label** (Libre Franklin 600–700, 12–15px): navegação, subtítulos de bloco (`.sub`, 15px, com fio de tinta em cima), termos do glossário, metadados.
- **Kicker** (Libre Franklin 700, 11–12px, maiúsculas, espaçamento de 0.06–0.07em): cabeçalhos de tabela, títulos dos bastidores e o selo de status. Só aqui se usa caixa-alta.

### Named Rules
**The Serif Carries Meaning Rule.** Tudo o que é conteúdo (manchete, número, frase de achado, texto) é serifado. A sans fica com o que é aparato (rótulo, tabela, navegação, legenda). Um número em destaque nunca vai em sans.

**The Tabular Numbers Rule.** Números em colunas usam `tabular-nums` e alinhamento à direita. Números de destaque usam `lining-nums`. Os valores seguem o formato pt-BR (13,3 mi; 287.515).

## Layout

Coluna de conteúdo de 1200px dentro de um envoltório de 1296px (`48px` de margem de cada lado), igual à largura dos dashboards do Tableau, com `min-width: 1200px` no `body`. O desktop é o alvo principal: os embeds do Tableau têm largura fixa.

- **Primeira página:** grade de duas colunas, lead flexível + coluna de achados de 380px, separadas por um fio fino vertical. Logo abaixo, uma faixa de 4 números com fio de tinta em cima e fio fino embaixo.
- **Seções:** 72px de respiro em cima e 96px embaixo, abertas por um fio de tinta. Cabeçalho de seção com até 780px de largura.
- **Dashboards:** título com grade de 72px para o número + texto. Leitura e bastidores recuados 80px, alinhados ao título. O frame do viz tem 1200 × 827px.
- **Grades internas:** pipeline em 5 colunas, glossário em 5 colunas, blocos de "Como foi feito" e "Dados" em 2 colunas com espaço de 56px, "Sobre" em 2fr/1fr. As colunas são separadas por fios finos verticais, não por espaço vazio sozinho.
- **Ritmo:** múltiplos de 8 (8, 16, 24, 40, 56, 72) com ajustes finos (14px, 20px) para alinhamento óptico de texto.
- **Navegação fixa no rodapé:** o rodapé reserva 112px livres para que o menu nunca cubra conteúdo. O índice dos dashboards fica fixo no topo (46px), e as âncoras compensam essa altura.

## Elevation & Depth

O sistema é plano. A profundidade vem dos fios e do contraste entre tinta e papel, não de sombra. Sombra existe só em elementos que flutuam sobre o conteúdo.

### Shadow Vocabulary
- **Flutuante** (`box-shadow: 0 8px 28px rgba(18,18,18,.14), 0 1px 3px rgba(18,18,18,.08)`): o menu fixo no rodapé.
- **Sobreposição** (`box-shadow: 0 10px 32px rgba(18,18,18,.1)`): o painel de aviso quando um dashboard não carrega.
- **Chamada sobre imagem** (`box-shadow: 0 8px 24px rgba(18,18,18,.2)`): o botão "carregar dashboard" sobre a prévia estática.

### Named Rules
**The Only What Floats Rule.** Uma superfície só ganha sombra se estiver de fato sobre outro conteúdo (fixa, sobreposta ou sobre imagem). Blocos, tabelas, cartões e seções no fluxo da página são planos e se separam por fios.

## Shapes

Geometria de impressão: retângulos de canto vivo, fios de 1px e o fio duplo de 3px. O único arredondamento estrutural é de 3px, nos botões. A exceção deliberada é o menu flutuante em pílula (999px), que se diferencia como objeto de interface sobre a página. Os marcadores de lista são quadrados de 7px, e as setas do pipeline são desenhadas em CSS com dois traços de 1,5px.

## Components

Preciso e contido: tinta sólida, cantos quase retos, estados discretos. A interface não compete com os dados.

### Buttons
- **Shape:** canto quase reto (3px).
- **Primary:** fundo Tinta de Jornal, texto branco, Libre Franklin 700 14px, padding de 11px 20px. No hover, escurece para cinza-carvão (#3a3a3a).
- **Ghost:** borda de 1px em tinta, fundo papel. No hover, o fundo passa a Papel Suave.
- **Link button:** sem caixa, azul de link, Libre Franklin 700 14px, sublinhado no hover.
- **Transições:** 0.2s com `cubic-bezier(.16, 1, .3, 1)` em cor e fundo. Nunca há deslocamento nem escala.

### Navigation
- **Menu flutuante:** pílula centrada, fixa a 24px do rodapé, 48px de altura, fundo papel translúcido com blur e borda de tinta. Itens em Libre Franklin 600 13px, em Tinta 3. No hover e no estado ativo, viram tinta. O ativo ganha um sublinhado de 2px que cresce da esquerda (`scaleX`, 0.35s). O link do GitHub fica separado por um fio fino vertical.
- **Índice dos dashboards:** barra fixa no topo, com o número em serifa tabular e o nome em sans. O ativo é marcado com um fio interno de 3px em tinta na base. Os itens ainda não publicados ficam em Tinta 3, peso 500.

### Data Tables
- Libre Franklin 14px, com linhas separadas por fio fino e cabeçalho em kicker (11px, maiúsculas, Tinta 3) sobre fio de tinta. Números alinhados à direita, em tabular. Não há zebra nem fundo.

### Masthead
- Linha de meta em sans de 12px numa grade de 3 colunas (disciplina · descrição · GitHub). Abaixo, o nome do projeto em display, centrado entre um fio fino em cima e o fio duplo embaixo.

### Viz Frame (dashboard incorporado)
- Moldura de 1200 × 827px com fio fino. Antes de carregar, mostra a prévia estática do Tableau com um esmaecimento para branco nos 30% inferiores e o botão primário centrado embaixo. Durante o carregamento, `aria-busy`, um spinner no botão e o cursor de progresso. Se falhar, um painel de aviso com fio de tinta e sombra de sobreposição, sobre a prévia velada a 90% de branco.

### Findings Column
- Coluna de 380px com título em sans sobre fio de tinta. Cada achado tem um rótulo em sans de 12px (link para o painel) e a frase em serifa 600 de 21px, separados por fios finos.

### Selo de status
- Sans 700 11px em maiúsculas, Ocre de Aviso, com borda de 1px na cor do texto e canto vivo, alinhado ao título.

## Do's and Don'ts

### Do:
- **Do** separar seções e blocos com um fio de tinta de 1px (#121212) e subdividir com fio fino (#dfdfdf).
- **Do** manter manchetes, números e texto em Source Serif 4, e rótulos, tabelas e navegação em Libre Franklin.
- **Do** usar a paleta Tableau só em marcas de dados e no anel de foco azul (`2px solid`, offset 3px).
- **Do** alinhar tudo à coluna de 1200px dos dashboards e recuar leitura e notas em 80px sob o título do painel.
- **Do** manter o texto corrido em no máximo 68ch e usar `tabular-nums` em colunas numéricas.
- **Do** respeitar `prefers-reduced-motion`: sem rolagem suave e sem transições.

### Don't:
- **Don't** usar cartões com cantos arredondados, fundos cinzas ou coloridos para agrupar conteúdo; o agrupamento é feito por fio e espaço.
- **Don't** pôr sombra em elementos que estão no fluxo da página (The Only What Floats Rule).
- **Don't** usar azul, verde-água ou menta em botões, títulos ou fundos de seção.
- **Don't** pôr números de destaque ou manchetes em sans.
- **Don't** usar caixa-alta fora dos kickers (cabeçalho de tabela, título dos bastidores, selo).
- **Don't** animar com deslocamento, escala ou bounce; as transições mudam só cor e sublinhado.
