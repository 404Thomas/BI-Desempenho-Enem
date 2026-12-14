# dashboards

Dashboards da Etapa 3, feitos no Tableau Public.

- `Bi Enem x Censo x Pib (Dashboard 3).twbx`: pasta de trabalho com os seis dashboards e os extratos de dados.
- `<dashboard>.png` e `<dashboard>.svg`: prints de cada dashboard.

| # | Dashboard | Link no Tableau Public | Fontes de dados |
|---|---|---|---|
| 1 | Panorama | [abrir](https://public.tableau.com/views/BiEnemxCensoxPibDashboard3/Panorama) | `mart_municipio_rede_ano` |
| 2 | Infraestrutura e desempenho | [abrir](https://public.tableau.com/views/BiEnemxCensoxPibDashboard3/Infraestruturaedesempenho) | `mart_municipio_rede_ano`, `mart_municipio_ano` |
| 3 | Gap público-privado | [abrir](https://public.tableau.com/views/BiEnemxCensoxPibDashboard3/Gappblico-privado) | `mart_gap_municipio_ano` |
| 4 | Contexto econômico | [abrir](https://public.tableau.com/views/BiEnemxCensoxPibDashboard3/Contextoeconmico) | `mart_contexto_municipio_ano` |
| 5 | Efeito da pandemia | [abrir](https://public.tableau.com/views/BiEnemxCensoxPibDashboard3/Efeitodapandemia) | `mart_pandemia_uf_ano` |
| 6 | Evolução da infraestrutura | [abrir](https://public.tableau.com/views/BiEnemxCensoxPibDashboard3/Evoluodainfraestrutura) | `mart_municipio_rede_ano`, `malha_municipios.geojson` |

## Fontes de dados

Todos os arquivos ficam em `dados/exports/` (não versionada) e são gerados pelo ETL:

```bash
python etl/run_etl.py                  # ETL completo (já exporta os marts no fim)
python etl/exportar_tableau.py         # só reexporta os marts, a partir do DW já carregado
python etl/baixar_malha_municipal.py   # malha dos municípios do IBGE, para o mapa do dashboard 6
```

| Arquivo | Grão | Dashboards |
|---|---|---|
| `mart_municipio_rede_ano.csv` | município × rede (dependência + localização) × ano | 1, 2, 6 |
| `mart_municipio_ano.csv` | município × ano, com PIB, população e quintis de IIE e de PIB per capita | 2 |
| `mart_gap_municipio_ano.csv` | município × ano, só onde há presentes das redes pública e privada | 3 |
| `mart_contexto_municipio_ano.csv` | município × tipo de rede (Todas, Pública, Privada) × ano, com PIB per capita, quintil de PIB e quintil de IIE da rede | 4 |
| `mart_pandemia_uf_ano.csv` | ano × UF × rede (dependência + localização) × faixa de renda (4 faixas + não informado) | 5 |
| `mart_perfil_ano.csv` | ano × região × tipo de rede × sexo, cor/raça, faixa etária, renda, escolaridade da mãe | nenhum (exportado para análises de perfil) |
| `malha_municipios.geojson` | contorno de cada município (campo `codarea` = código IBGE) | 6 |

Os marts guardam **somas e contagens**, nunca médias prontas. Média de médias distorce (um
município com 10 alunos pesaria igual a São Paulo), então as médias sobre alunos são
`SUM(soma) / SUM(quantidade)`. A exceção são as comparações entre municípios dos dashboards 2 e 4:
neles a nota é calculada linha a linha (`[soma_nota_media] / [qt_presentes_4_provas]`) e cada
município pesa igual.

Os quintis dividem os municípios em 5 faixas dentro de cada ano, de 1 (mais baixos) a 5 (mais altos),
com `ceil(5 × cume_dist)`. Valores empatados ficam no mesmo quintil, então os grupos não têm exatamente
20% cada.

## Campos calculados (KPIs da Etapa 1)

Fórmulas dos KPIs nas fontes agregadas por SUM (os nomes dos campos variam entre as fontes do `.twbx`):

| KPI | Fórmula no Tableau |
|---|---|
| Nota média geral | `SUM([soma_nota_media]) / SUM([qt_presentes_4_provas])` |
| Nota média por área | `SUM([soma_nota_mt]) / SUM([qt_presentes_4_provas])` (troque `mt` por `cn`, `ch`, `lc`, `redacao`) |
| Taxa de presença | `SUM([qt_presentes_4_provas]) / SUM([qt_inscritos_concluintes])` |
| % de alto desempenho | `SUM([qt_alto_desempenho]) / SUM([qt_presentes_4_provas])` |
| IIE | `SUM([soma_iie]) / SUM([qt_escolas_com_iie])` |
| % de escolas com biblioteca | `SUM([qt_com_biblioteca]) / SUM([qt_escolas_em])` (idem para os outros itens) |
| Razão aluno/docente | `SUM([qt_matriculas_em]) / SUM([qt_docentes_em])` |
| Gap público-privado | `SUM([soma_nota_media_privada]) / SUM([qt_presentes_privada]) - SUM([soma_nota_media_publica]) / SUM([qt_presentes_publica])` |
| PIB per capita real (agregado) | `SUM([pib_real]) * 1000 / SUM([populacao])` (só no `mart_municipio_ano`; `pib_real` está em R$ mil) |

Nos dashboards 3, 4 e 5, a nota segue a área escolhida no parâmetro `Área` (Média geral, Ciências da Natureza, Ciências Humanas, Linguagens, Matemática, Redação). No dashboard 5, por exemplo:

```
CASE [Área]
WHEN "Ciências da Natureza" THEN SUM([soma_nota_cn])
WHEN "Ciências Humanas"     THEN SUM([soma_nota_ch])
WHEN "Linguagens"           THEN SUM([soma_nota_lc])
WHEN "Matemática"           THEN SUM([soma_nota_mt])
WHEN "Redação"              THEN SUM([soma_nota_redacao])
ELSE SUM([soma_nota_media])
END / SUM([qt_presentes_4_provas])
```

## Cuidados

- `pib_per_capita_real` no `mart_municipio_rede_ano` é atributo do município: use como dimensão ou com `AVG`/`ATTR` num único município, nunca some entre redes.
- No `mart_municipio_rede_ano`, há linhas só com escolas (sem participantes do ENEM) e o contrário. Nas dispersões nota × IIE, filtre `qt_presentes_4_provas > 0` e `qt_escolas_em > 0`.
- O ENEM se liga ao Censo por município, rede e ano, não por escola. As comparações nota × infraestrutura são sempre entre grupos.
- `co_municipio_ibge` é texto de 7 dígitos, para relacionar com `codarea` da malha. Se o Tableau o ler como número, mude o tipo para Texto.
- Se os decimais aparecerem errados (ex.: 512.3 lido como 5123), na página Fonte de dados abra as propriedades do arquivo de texto e troque a localidade para Inglês (Estados Unidos).
