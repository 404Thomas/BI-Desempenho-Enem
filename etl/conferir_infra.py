"""Números do dashboard 6 (evolução da infraestrutura), direto do DW.

Rode na raiz do repo, com o DW já carregado:
    python etl/conferir_infra.py

Mostra, por ano e tipo de rede, o % de escolas de ensino médio com cada item, o IIE e a razão
alunos por docente; e aponta itens nulos e saltos bruscos de um ano para o outro (que costumam
ser mudança no questionário do Censo, não mudança real nas escolas).
"""
import duckdb

from utils_etl import ARQ_DW

ITENS = ["biblioteca", "lab_informatica", "lab_ciencias", "quadra", "internet"]
SALTO_PP = 10  # variação de um ano para o outro, em pontos percentuais, que merece conferência

con = duckdb.connect(str(ARQ_DW), read_only=True)
con.execute("""
CREATE TEMP VIEW infra AS
SELECT t.ano, r.tipo_rede, l.no_regiao, i.*
FROM fato_infraestrutura i
JOIN dim_tempo t      ON t.sk_tempo = i.sk_tempo
JOIN dim_rede r       ON r.sk_rede = i.sk_rede
JOIN dim_localidade l ON l.sk_localidade = i.sk_localidade
""")


def mostrar(titulo, sql):
    print(f"\n===== {titulo}")
    con.sql(sql).show(max_rows=200, max_width=250)


nulos = ", ".join(f"round(100.0 * count(*) FILTER (in_{c} IS NULL) / count(*), 1) AS {c}" for c in ITENS)
mostrar("1. % de escolas SEM informação do item (se passar de ~2%, me avise)",
        f"""SELECT ano, count(*) AS escolas, {nulos},
                   round(100.0 * count(*) FILTER (coalesce(qt_doc_med, 0) = 0) / count(*), 1) AS sem_docente
            FROM infra GROUP BY ano ORDER BY ano""")

pcts = ", ".join(f"round(100.0 * sum(in_{c}) / count(*), 1) AS {c}" for c in ITENS)
con.execute(f"""
CREATE TEMP TABLE serie AS
SELECT ano, tipo_rede, count(*) AS escolas, {pcts},
       round(avg(iie), 3) AS iie,
       round(sum(qt_mat_med) / nullif(sum(qt_doc_med), 0), 1) AS alunos_por_docente
FROM infra GROUP BY ALL
""")
mostrar("2. % de escolas com cada item, IIE e alunos por docente, por ano e rede",
        "SELECT * FROM serie ORDER BY tipo_rede, ano")

saltos = " UNION ALL ".join(
    f"""SELECT tipo_rede, '{c}' AS item, ano, {c} AS pct,
               round({c} - lag({c}) OVER (PARTITION BY tipo_rede ORDER BY ano), 1) AS variacao_pp
        FROM serie""" for c in ITENS)
mostrar(f"3. Saltos de {SALTO_PP} p.p. ou mais de um ano para o outro (conferir antes de usar no título)",
        f"SELECT * FROM ({saltos}) WHERE abs(variacao_pp) >= {SALTO_PP} ORDER BY tipo_rede, item, ano")

dif = ", ".join(f"round(max({c}) FILTER (ano = 2023) - max({c}) FILTER (ano = 2014), 1) AS {c}" for c in ITENS)
mostrar("4. Variação 2014 → 2023, em p.p. (IIE em pontos de 0 a 1)",
        f"""SELECT tipo_rede, {dif},
                   round(max(iie) FILTER (ano = 2023) - max(iie) FILTER (ano = 2014), 3) AS iie,
                   max(alunos_por_docente) FILTER (ano = 2014) AS alunos_doc_2014,
                   max(alunos_por_docente) FILTER (ano = 2023) AS alunos_doc_2023
            FROM serie GROUP BY tipo_rede ORDER BY tipo_rede""")

mostrar("5. IIE da rede pública por região, 2014 x 2023",
        """SELECT no_regiao,
                  round(avg(iie) FILTER (ano = 2014), 3) AS iie_2014,
                  round(avg(iie) FILTER (ano = 2023), 3) AS iie_2023,
                  round(avg(iie) FILTER (ano = 2023) - avg(iie) FILTER (ano = 2014), 3) AS variacao
           FROM infra WHERE tipo_rede = 'Pública' GROUP BY no_regiao ORDER BY variacao DESC""")
