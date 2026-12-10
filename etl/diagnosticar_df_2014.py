"""Investiga a rede privada do DF no ENEM 2014 (rode na raiz do repo: python etl/diagnosticar_df_2014.py).

Compara 2014 com 2015 nos concluintes com escola em Brasília (5300108): por dependência,
pelas escolas com mais inscritos e, se existirem, por colunas de certificação e tipo de ensino.
"""
import duckdb

from mapeamentos import COLUNAS_ENEM
from transformar_enem import arquivo_enem
from utils_etl import fonte_csv, resolver_colunas

con = duckdb.connect()
EXTRAS = [("escola", ["CO_ESCOLA", "COD_ESCOLA"], False),
          ("certificado", ["IN_CERTIFICADO"], False),
          ("ensino", ["TP_ENSINO", "ID_TIPO_ENSINO", "IN_TP_ENSINO"], False),
          ("uf_prova", ["SG_UF_PROVA", "UF_PROVA"], False)]

for ano in (2014, 2015):
    caminho = arquivo_enem(ano)
    fonte = fonte_csv(caminho)
    cols = resolver_colunas(con, fonte, COLUNAS_ENEM + EXTRAS, caminho.name)
    sel = ", ".join(f'"{real}" AS {can}' for can, real in cols.items() if real)
    con.execute(f"""
        CREATE OR REPLACE TABLE df AS SELECT {sel} FROM {fonte}
        WHERE TRY_CAST({cols['st_conclusao']} AS INTEGER) = 2
          AND TRY_CAST({cols['co_municipio_esc']} AS INTEGER) = 5300108""")
    print(f"\n===== {ano}: colunas extras encontradas: "
          f"{[c for c, *_ in EXTRAS if cols[c]]}")
    print(con.sql("""SELECT tp_dependencia, count(*) AS concluintes,
                            round(avg(TRY_CAST(REPLACE(nota_mt, ',', '.') AS DOUBLE)), 1) AS media_mt
                     FROM df GROUP BY ALL ORDER BY 1"""))
    if cols["escola"]:
        print("Escolas privadas com mais concluintes:")
        print(con.sql("""SELECT escola, count(*) AS concluintes FROM df
                         WHERE TRY_CAST(tp_dependencia AS INTEGER) = 4
                         GROUP BY ALL ORDER BY 2 DESC LIMIT 10"""))
    for extra in ("certificado", "ensino", "uf_prova"):
        if cols[extra]:
            print(f"Privada por {extra}:")
            print(con.sql(f"""SELECT {extra}, count(*) AS concluintes FROM df
                              WHERE TRY_CAST(tp_dependencia AS INTEGER) = 4
                              GROUP BY ALL ORDER BY 2 DESC LIMIT 10"""))
