# Etapa 2: Data Warehouse e ETL

## Visão geral do pipeline

```
INEP (ENEM, Censo) ─┐                                   ┌─> dw/bi_enem.duckdb (modelo estrela)
                    ├─> dados/raw ─> staging (DuckDB) ──┤
IBGE (PIB, pop.) ───┘   dados/processed                 └─> dados/exports/*.csv ─> Tableau Public
```

| Script | Papel |
|---|---|
| `etl/baixar_microdados.py` | Extração: baixa e descompacta ENEM e Censo Escolar (2014–2023) |
| `etl/extrair_pib_municipal.py` | Extração + transformação: PIB, população, PIB per capita, deflação pelo IPCA |
| `etl/transformar_enem.py` | Transformação do ENEM para a staging (`stg_enem`) |
| `etl/transformar_censo.py` | Transformação do Censo Escolar para a staging (`stg_censo`) |
| `etl/carregar_dw.py` | Carga das dimensões e fatos |
| `etl/validar_dw.py` | Validações de qualidade após a carga |
| `etl/exportar_tableau.py` | Exportação dos CSVs para o Tableau Public |
| `etl/run_etl.py` | Orquestra transformação, carga, validação e exportação |
| `etl/mapeamentos.py` | Nomes de colunas por layout e rótulos dos códigos |

O `run_etl.py` é **reexecutável**: cada execução apaga o banco e o reconstrói do zero (carga total), então rodar duas vezes produz o mesmo resultado.

## Modelo dimensional

Esquema estrela com 3 fatos que compartilham as dimensões Tempo, Localidade e Rede (dimensões conformadas). A chave substituta `-1` representa "Não informado".

| Tabela | Grão | Volume aproximado |
|---|---|---|
| `fato_desempenho_enem` | 1 inscrito concluinte do EM, com o município da escola informado, por ano | ~1 mi linhas/ano |
| `fato_infraestrutura` | 1 escola em atividade com ensino médio, por ano | ~30 mil linhas/ano |
| `fato_municipio` | 1 município por ano | 5.570 linhas/ano |
| `dim_tempo` | ano, período (pré-pandemia, pandemia, pós-pandemia) | 10 |
| `dim_localidade` | município → UF → região | 5.571 |
| `dim_rede` | dependência administrativa × localização | 9 |
| `dim_perfil` | combinação de sexo, cor/raça, faixa etária, renda, escolaridade do pai e da mãe | algumas dezenas de milhares |

### Mudança em relação à Etapa 1: grão da fato do ENEM

Na Etapa 1 o grão era "1 participante concluinte **presente nas 4 provas**". Com ele não era possível calcular a **taxa de presença**, porque os ausentes ficavam fora da fato.

O grão foi ampliado para "1 **inscrito** concluinte com o município da escola informado, por ano". Os ausentes entram com as notas nulas, e a fato ganhou os indicadores `in_presente_cn`, `in_presente_ch`, `in_presente_lc`, `in_presente_mt` e `in_presente_4_provas`. Assim:

- taxa de presença = `AVG(in_presente_4_provas)`;
- desempenho = `AVG(nota_media)`, que só é preenchida para os presentes nas 4 provas (equivale ao grão antigo).

## Regras de transformação

**ENEM** (`transformar_enem.py`)
1. Mantém concluintes do ensino médio no ano da prova (`TP_ST_CONCLUSAO = 2`).
2. Mantém quem tem o município da escola informado (`CO_MUNICIPIO_ESC` não nulo).
3. Presença: `1` = presente; `0` (faltou) e `2` (eliminado) viram ausente.
4. `nota_media` = média das notas de CN, CH, LC, MT e redação, só para presentes nas 4 provas.
5. Atributos de perfil sem resposta viram o código `NI` ("Não informado"). Nos layouts sem `TP_FAIXA_ETARIA`, a faixa é derivada da idade.

**Censo Escolar** (`transformar_censo.py`)
1. Mantém escolas em atividade (`TP_SITUACAO_FUNCIONAMENTO = 1`) que oferecem ensino médio (`IN_MED = 1`).
2. `iie` (índice de infraestrutura escolar) = média de 5 itens presentes em toda a série: biblioteca, laboratório de informática, laboratório de ciências, quadra de esportes e internet. Vai de 0 a 1.

**PIB e população** (`extrair_pib_municipal.py`)
1. PIB a preços correntes (SIDRA 5938), deflacionado pela média anual do IPCA (SIDRA 1737) para preços de 2023.
2. População: estimativas do IBGE (SIDRA 6579) até 2021, Censo 2022 (SIDRA 4709) em 2022 e interpolação linear em 2023, que não teve estimativa. A origem fica em `fonte_populacao`.

## Log e validações

Cada execução grava:
- `meta_log_etl`: cada etapa, com linhas de entrada e de saída (dá para seguir quantos registros cada filtro removeu);
- `meta_validacoes`: resultado de cada validação (OK, AVISO ou ERRO);
- `dw/logs/ultima_execucao.log`: o mesmo conteúdo em texto.

Validações: unicidade do grão das 3 fatos, notas não negativas e redação até 1000 (notas objetivas acima de 1000 geram só aviso, porque a escala TRI não tem teto: matemática 2015 chegou a 1008,3), coerência entre presença e nota, `iie` entre 0 e 1, PIB per capita e população positivos, registros que caíram em "Não informado", integração entre as fatos (inscritos sem escola correspondente no Censo, sem PIB do município) e volume por ano dentro de uma faixa plausível. Qualquer ERRO faz o `run_etl.py` terminar com falha.

## Exportação para o Tableau Public

O Tableau Public só lê arquivos, com limite de 15 milhões de linhas por fonte. O ETL gera:
- `dados/exports/estrela/*.csv`: cada tabela do DW, para montar o modelo com relacionamentos no Tableau;
- `dados/exports/mart_municipio_rede_ano.csv`: tabela única agregada por município × rede × ano, com taxa de presença, nota média, iie, percentual de escolas com cada item e PIB per capita real.
