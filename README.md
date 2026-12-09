# Business Intelligence: ENEM × Infraestrutura Escolar × PIB Municipal (2014–2023)

Trabalho da disciplina COM11075 – Tópicos Especiais em Banco de Dados II (UFES).

**Pergunta de negócio:** em que medida a infraestrutura das escolas e o contexto econômico do município explicam o desempenho no ENEM (2014–2023)?

## Fontes de dados

| Fonte | Origem | Formato |
|---|---|---|
| Microdados do ENEM | INEP | CSV |
| Censo Escolar (Educação Básica) | INEP | CSV |
| PIB dos Municípios (tabela 5938) | IBGE / SIDRA | API JSON |
| IPCA (tabela 1737), para deflacionar o PIB | IBGE / SIDRA | API JSON |
| Estimativas de População (6579) e Censo 2022 (4709) | IBGE / SIDRA | API JSON |

## Arquitetura

```
Fontes (INEP, IBGE) → Python (etl/) → dados/raw → dados/processed → DW em DuckDB (dw/) → CSVs agregados → Tableau Public
```

## Estrutura do repositório

| Pasta | Conteúdo |
|---|---|
| `dados/` | Dados brutos (`raw/`) e tratados (`processed/`); não versionados |
| `etl/` | Scripts Python de extração, transformação e carga |
| `dw/` | Scripts SQL do Data Warehouse (DuckDB) |
| `dashboards/` | Dashboards (Tableau Public) |
| `apresentacoes/` | Slides de cada etapa |
| `referencias/` | Dicionários de dados, referências e o diagrama do modelo multidimensional |

## Como executar

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt   # requer Python 3.10+

python etl/baixar_microdados.py       # ENEM e Censo Escolar 2014-2023 (INEP, ~25 GB em disco)
python etl/extrair_pib_municipal.py   # PIB, população e PIB per capita deflacionado
python etl/run_etl.py                 # transforma, carrega o DW, valida e exporta os CSVs
python etl/run_etl.py --anos 2023     # teste rápido com um ano
python etl/exportar_tableau.py        # só reexporta os CSVs do Tableau a partir do DW
python etl/baixar_malha_municipal.py  # malha dos municípios do IBGE para os mapas
python etl/demonstrar_carga.py        # resumo da carga (docs/etapa2/carga_resultado.md)
python etl/gerar_exemplos.py          # exemplos antes/depois (docs/etapa2/exemplos_antes_depois.md)
```

Os relatórios gerados pelos scripts (perfilamento, resumo da carga, exemplos antes/depois) são gravados em `docs/`, que é criada localmente e não é versionada.

## Etapas

- [x] Etapa 1: bases, KPIs e modelo dimensional (`apresentacoes/ApresentacaoEtapa1.pdf`)
- [x] Etapa 2: Data Warehouse e ETL (`apresentacoes/ApresentacaoEtapa2.pdf`)
- [ ] Etapa 3: dashboards e documentação final
