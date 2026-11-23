"""
Exporta o DW para CSV em dados/exports/, para uso no Tableau Public
(que só lê arquivos, sem conexão com banco).

Dois formatos:
  - estrela/: uma tabela por arquivo (dimensões e fatos), para montar o modelo
    com "relacionamentos" no Tableau;
  - mart_municipio_rede_ano.csv: tabela única já agregada e com rótulos
    (município × rede × ano), leve e pronta para a maioria dos painéis.
"""

from utils_etl import DIR_EXPORT, contar

TABELAS = ["dim_tempo", "dim_localidade", "dim_rede", "dim_perfil",
           "fato_desempenho_enem", "fato_infraestrutura", "fato_municipio",
           "meta_log_etl", "meta_validacoes"]

LIMITE_TABLEAU_PUBLIC = 15_000_000

SQL_MART = """
WITH enem AS (
    SELECT sk_tempo, sk_localidade, sk_rede,
           count(*)                                   AS qt_inscritos_concluintes,
           sum(in_presente_4_provas)                  AS qt_presentes_4_provas,
           avg(in_presente_4_provas)                  AS taxa_presenca,
           avg(nota_media)                            AS nota_media,
           avg(nota_mt)                               AS nota_media_mt,
           avg(nota_redacao)                          AS nota_media_redacao
    FROM fato_desempenho_enem
    GROUP BY ALL
),
infra AS (
    SELECT sk_tempo, sk_localidade, sk_rede,
           count(*)                AS qt_escolas_em,
           avg(iie)                AS iie_medio,
           avg(in_biblioteca)      AS pct_biblioteca,
           avg(in_lab_informatica) AS pct_lab_informatica,
           avg(in_lab_ciencias)    AS pct_lab_ciencias,
           avg(in_quadra)          AS pct_quadra,
           avg(in_internet)        AS pct_internet,
           sum(qt_mat_med)         AS qt_matriculas_em
    FROM fato_infraestrutura
    GROUP BY ALL
)
SELECT t.ano, t.periodo,
       l.co_municipio_ibge, l.no_municipio, l.sg_uf, l.no_uf, l.no_regiao,
       r.dependencia_adm, r.tipo_rede, r.localizacao,
       x.qt_inscritos_concluintes, x.qt_presentes_4_provas, x.taxa_presenca,
       x.nota_media, x.nota_media_mt, x.nota_media_redacao,
       x.qt_escolas_em, x.iie_medio, x.pct_biblioteca, x.pct_lab_informatica,
       x.pct_lab_ciencias, x.pct_quadra, x.pct_internet, x.qt_matriculas_em,
       m.populacao, m.pib_per_capita_real
FROM (SELECT * FROM enem FULL OUTER JOIN infra USING (sk_tempo, sk_localidade, sk_rede)) x
JOIN dim_tempo t       ON t.sk_tempo = x.sk_tempo
JOIN dim_localidade l  ON l.sk_localidade = x.sk_localidade
JOIN dim_rede r        ON r.sk_rede = x.sk_rede
LEFT JOIN fato_municipio m ON m.sk_tempo = x.sk_tempo AND m.sk_localidade = x.sk_localidade
ORDER BY t.ano, l.co_municipio_ibge, r.sk_rede
"""


def exportar(con, reg) -> None:
    dir_estrela = DIR_EXPORT / "estrela"
    dir_estrela.mkdir(parents=True, exist_ok=True)

    for tabela in TABELAS:
        destino = (dir_estrela / f"{tabela}.csv").as_posix()
        con.execute(f"COPY {tabela} TO '{destino}' (HEADER, DELIMITER ',')")
        n = contar(con, f"SELECT count(*) FROM {tabela}")
        aviso = " ACIMA DO LIMITE DO TABLEAU PUBLIC" if n > LIMITE_TABLEAU_PUBLIC else ""
        reg.registrar("exportação", f"{tabela}.csv{aviso}", saida=n)

    con.execute(f"CREATE OR REPLACE TABLE mart_municipio_rede_ano AS {SQL_MART}")
    destino = (DIR_EXPORT / "mart_municipio_rede_ano.csv").as_posix()
    con.execute(f"COPY mart_municipio_rede_ano TO '{destino}' (HEADER, DELIMITER ',')")
    n = contar(con, "SELECT count(*) FROM mart_municipio_rede_ano")
    reg.registrar("exportação", "mart_municipio_rede_ano.csv (ENEM + infraestrutura + PIB agregados)",
                  saida=n)
