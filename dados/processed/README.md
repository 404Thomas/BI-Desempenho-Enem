# dados/processed

Tabelas tratadas pelo ETL, em CSV, prontas para carga no DW. Não são versionadas (ver `.gitignore`).

```
dados/processed/pib_municipal.csv   # gerado por etl/extrair_pib_municipal.py
```

`pib_municipal.csv` tem uma linha por município e ano, com PIB, população (e a fonte de cada valor)
e PIB per capita deflacionado pelo IPCA. É lido por `etl/carregar_dw.py` para montar a `fato_municipio`.
