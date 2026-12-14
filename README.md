# Business Intelligence: ENEM × Infraestrutura Escolar × PIB Municipal (2014–2023)

Trabalho da disciplina COM11075 – Tópicos Especiais em Banco de Dados II (UFES).

**Pergunta de negócio:** em que medida a infraestrutura das escolas e o contexto econômico do município explicam o desempenho no ENEM (2014–2023)?

**Site do projeto:** https://404thomas.github.io/BI-Desempenho-Enem/ (os seis dashboards, com as análises, a metodologia e as limitações)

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
Fontes (INEP, IBGE) → Python (etl/) → dados/raw → dados/processed → DW em DuckDB (dw/)
  → marts em CSV (dados/exports) → Tableau Public (dashboards/) → site (site/, GitHub Pages)
```

## Estrutura do repositório

| Pasta | Conteúdo |
|---|---|
| `dados/` | Dados brutos (`raw/`), tratados (`processed/`) e marts exportados para o Tableau (`exports/`); não versionados |
| `etl/` | Scripts Python de extração, transformação, carga, validação e exportação |
| `dw/` | Script SQL do Data Warehouse (DuckDB) e log da última execução |
| `dashboards/` | Pasta de trabalho do Tableau (`.twbx`) e prints dos seis dashboards |
| `site/` | Site do projeto (HTML, CSS e JS), publicado no GitHub Pages por `.github/workflows/pages.yml` a cada push em `site/` |
| `apresentacoes/` | Slides das Etapas 1 e 2 |
| `referencias/` | Diagrama do modelo multidimensional do DW |
| `.impeccable/` | Regras de produto e de design do site |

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

Scripts de diagnóstico, usados para investigar e conferir números durante as análises (rodam na raiz do repositório):

```bash
python etl/perfilar_bases_2023.py \
    --enem dados/raw/enem/MICRODADOS_ENEM_2023.csv \
    --censo dados/raw/censo/microdados_ed_basica_2023.csv   # perfilamento da Etapa 1 (docs/perfilamento_2023.md)
python etl/conferir_gap.py            # gap público-privado por ano, Brasil e DF, lido do mart exportado
python etl/conferir_infra.py          # itens de infraestrutura por ano e rede; aponta nulos e saltos bruscos
python etl/diagnosticar_df_2014.py    # anomalia da rede privada do DF no ENEM 2014
```

Os relatórios gerados pelos scripts (perfilamento, resumo da carga, exemplos antes/depois) são gravados em `docs/`, que é criada localmente e não é versionada.

## Etapas

- [x] Etapa 1: bases, KPIs e modelo dimensional (`apresentacoes/ApresentacaoEtapa1.pdf`)
- [x] Etapa 2: Data Warehouse e ETL (`apresentacoes/ApresentacaoEtapa2.pdf`)
- [x] Etapa 3: dashboards e documentação final (`dashboards/` e o site)
