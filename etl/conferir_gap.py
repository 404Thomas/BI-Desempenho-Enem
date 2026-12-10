"""Confere o gap público-privado direto no CSV (rode na raiz do repo: python etl/conferir_gap.py)."""
import duckdb

CSV = "dados/exports/mart_gap_municipio_ano.csv"
GAP = """round(sum(soma_nota_media_privada) / sum(qt_presentes_privada)
            - sum(soma_nota_media_publica) / sum(qt_presentes_publica), 1)"""

print("Brasil, por ano")
print(duckdb.sql(f"""
    SELECT ano, count(*) AS municipios,
           sum(qt_presentes_publica) AS presentes_publica,
           sum(qt_presentes_privada) AS presentes_privada,
           round(sum(soma_nota_media_publica) / sum(qt_presentes_publica), 1) AS nota_publica,
           round(sum(soma_nota_media_privada) / sum(qt_presentes_privada), 1) AS nota_privada,
           {GAP} AS gap
    FROM '{CSV}' GROUP BY ano ORDER BY ano"""))

print("DF, por ano")
print(duckdb.sql(f"""
    SELECT ano, sum(qt_presentes_publica) AS presentes_publica,
           sum(qt_presentes_privada) AS presentes_privada,
           round(sum(soma_nota_media_publica) / sum(qt_presentes_publica), 1) AS nota_publica,
           round(sum(soma_nota_media_privada) / sum(qt_presentes_privada), 1) AS nota_privada,
           {GAP} AS gap
    FROM '{CSV}' WHERE sg_uf = 'DF' GROUP BY ano ORDER BY ano"""))
