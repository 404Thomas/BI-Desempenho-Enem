# dw

Data Warehouse em **DuckDB**.

- `criar_dw.sql`: criação das dimensões, fatos e tabelas de metadados do ETL.
- `bi_enem.duckdb`: o banco, gerado do zero por `python etl/run_etl.py` (não versionado).
- `logs/ultima_execucao.log`: log da última execução do ETL.

Para consultar o DW:

```python
import duckdb
con = duckdb.connect("dw/bi_enem.duckdb", read_only=True)
con.sql("SELECT * FROM meta_validacoes").show()
```

O modelo multidimensional está em `referencias/modelo.png`; as regras de transformação e a demonstração da carga estão em `apresentacoes/ApresentacaoEtapa2.pdf`.
