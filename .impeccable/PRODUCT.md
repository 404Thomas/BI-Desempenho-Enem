# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Leitor principal: profissionais de dados e BI e recrutadores que veem o projeto como portfólio profissional de Thomas. Chegam com pouco tempo e querem avaliar, primeiro de relance e depois a fundo, se o autor sabe levar uma pergunta analítica real dos dados públicos brutos até uma resposta confiável. Leem o site (`site/index.html`) principalmente no desktop, muitas vezes vindos de um link do GitHub.

O projeto nasceu como trabalho da disciplina COM11075 – Tópicos Especiais em Banco de Dados II (UFES), então o professor e a banca também o leem. As necessidades deles (método, rastreabilidade, cumprimento das etapas) se sobrepõem às do leitor de portfólio, mas, em caso de conflito, o leitor de portfólio vem primeiro.

## Product Purpose

Projeto de Business Intelligence de ponta a ponta que responde a uma pergunta de negócio: **em que medida a infraestrutura das escolas e o contexto econômico do município explicam o desempenho no ENEM (2014–2023)?**

O site é a vitrine pública do projeto. Apresenta seis dashboards interativos no Tableau Public, os bastidores de cada análise (hipóteses testadas, anomalias encontradas, decisões tomadas), como o pipeline foi construído e as limitações dos dados.

Sucesso: o leitor sai com os achados e com confiança em como eles foram obtidos.

## Positioning

O diferencial é a cadeia completa e reexecutável por trás dos gráficos: extração dos microdados do INEP e do IBGE, ETL em Python que padroniza dez anos de layouts, DW em modelo estrela no DuckDB com dimensões conformadas, marts agregados validados contra as fatos e dashboards no Tableau por cima. O site documenta decisões metodológicas reais e os erros corrigidos no caminho (por exemplo, NTILE trocado por `ceil(5 × cume_dist)` e média ponderada ou simples conforme a pergunta). Um projeto só de dashboards não poderia afirmar o mesmo com verdade.

## Operating Context

- Superfície de leitura: uma página única e longa em português (pt-BR), com as seções Início, Dashboards, Como foi feito, Dados e limitações e Sobre.
- Os dashboards são incorporados do Tableau Public (API de embedding v3). São interativos: filtros de ano, região e rede, e cliques nos mapas filtram o resto do painel.
- Pipeline de dados: `etl/` (Python) → `dados/` (não versionada) → `dw/` (DuckDB) → marts em CSV em `dados/exports/` → Tableau Public.
- Entrega em três etapas; os slides de cada uma ficam em `apresentacoes/`.

## Capabilities and Constraints

- Stack: HTML, CSS e JS puros em `site/`, sem framework nem etapa de build. Restrição obrigatória.
- Publicação: GitHub Pages (estático).
- Idioma: português do Brasil.
- Dependências externas: embeds do Tableau Public e Google Fonts. A página precisa continuar utilizável quando um embed do Tableau demora ou falha.
- Terminologia fixa: Nota média (média das 4 provas objetivas e da redação, de quem esteve presente nas 4), IIE (Índice de Infraestrutura Escolar, de 0 a 1, média de 5 itens), Alto desempenho (nota média ≥ 600), Gap público-privado (privada menos pública, só em municípios com as duas redes), PIB per capita real (preços de 2023, deflacionado pelo IPCA), quintis de 1 a 5 por ano.

## Brand Commitments

- Tom acadêmico e sóbrio, sem linguagem de marketing. A cautela com as conclusões é central na voz: correlação não é causalidade, as comparações são entre grupos e nunca entre escolas, e as limitações são ditas com clareza.
- O contexto institucional é creditado como fato (COM11075, UFES), com autoria "Thomas". Não há exigência de logo nem de identidade visual institucional.

## Evidence on Hand

- Números reais já no site: 13,3 mi de inscritos concluintes no ENEM (13.289.905), 287.515 registros escola-ano do Censo Escolar, 5.570 municípios e 10 anos (2014–2023), além da contagem de linhas de cada mart.
- Dashboards publicados no Tableau Public (6 de 6). As imagens estáticas de prévia vêm do Tableau.
- Diagrama do modelo dimensional: `site/img/modelo.png` (também em `referencias/modelo.png`).
- Slides das etapas: `apresentacoes/ApresentacaoEtapa1.pdf` e `apresentacoes/ApresentacaoEtapa2.pdf`.
- Limitações documentadas: o ENEM se liga ao Censo só por município, rede e ano; o ENEM não é censitário; o IIE bate no teto no 5º quintil; a anomalia de 2014 em Brasília (~60 mil inscritos) faz o painel do gap abrir em 2015.
- Não existem e não devem ser inventados: depoimentos, validação externa, imprensa, métricas de alcance do site e afirmações causais.

## Product Principles

1. **O método é a prova.** Todo achado mostra como foi obtido. Processo e decisões são conteúdo, não apêndice.
2. **Honestidade sobre os limites.** Ressalvas, anomalias e erros corrigidos aparecem junto dos resultados que afetam. Nunca exagerar a causalidade.
3. **Respeito ao tempo do leitor.** Em segundos, um recrutador entende a pergunta, o escopo e os achados mais fortes, e a profundidade continua lá para quem seguir lendo.
4. **Números confiáveis.** Valores exatos, terminologia consistente e agregação correta (somas e contagens, nunca média de médias) valem para o texto tanto quanto para os dados.
5. **Simples de manter.** Arquivos estáticos no GitHub Pages, sem build e sem dependências além das que já existem.

## Accessibility & Inclusion

Meta: WCAG 2.2 AA. Isso inclui contraste de texto e das visualizações, navegação completa por teclado (inclusive para pular os embeds do Tableau), texto alternativo no diagrama do modelo e nas prévias dos dashboards, e informação que não dependa só da cor.
