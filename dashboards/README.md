# dashboards

Dashboards da Etapa 3, feitos no Tableau Public: arquivos `.twbx`, prints e links públicos.

## Fontes de dados

Todos os arquivos ficam em `dados/exports/` (não versionada) e são gerados pelo ETL:

```bash
python etl/run_etl.py                  # ETL completo (já exporta os marts no fim)
python etl/exportar_tableau.py         # só reexporta os marts, a partir do DW já carregado
python etl/baixar_malha_municipal.py   # malha dos municípios do IBGE, para os mapas
```

| Arquivo | Grão | Dashboards |
|---|---|---|
| `mart_municipio_rede_ano.csv` | município × rede (dependência + localização) × ano | 1, 2, 5, 6 |
| `mart_municipio_ano.csv` | município × ano, com PIB, população e quintis de IIE e de PIB per capita | 2 |
| `mart_gap_municipio_ano.csv` | município × ano, só onde há presentes das redes pública e privada | 3 |
| `mart_contexto_municipio_ano.csv` | município × tipo de rede (Todas, Pública, Privada) × ano, com PIB per capita, quintil de PIB e quintil de IIE da rede | 4 |
| `mart_perfil_ano.csv` | ano × região × tipo de rede × sexo, cor/raça, faixa etária, renda, escolaridade da mãe | 5 e painel opcional |
| `malha_municipios.geojson` | contorno de cada município (campo `codarea` = código IBGE) | mapas municipais |

Os marts guardam **somas e contagens**, nunca médias prontas. Média de médias distorce (um
município com 10 alunos pesaria igual a São Paulo), então toda média no Tableau é
`SUM(soma) / SUM(quantidade)`. Os quintis vão de 1 (20% mais baixos) a 5 (20% mais altos), por ano.

## Campos calculados (KPIs da Etapa 1)

Crie em cada fonte que tiver as colunas usadas. Use os mesmos nomes em todos os dashboards.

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

Nota por área escolhida num parâmetro `Área` (lista: Média geral, Ciências da Natureza, Ciências Humanas, Linguagens, Matemática, Redação):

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
