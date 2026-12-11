"""
Exporta o DW para CSV em dados/exports/, para uso no Tableau Public
(que só lê arquivos, sem conexão com banco, e aceita até 15 mi linhas por pasta de trabalho).

Os dashboards usam os MARTS (tabelas já agregadas, com rótulos):

  mart_municipio_rede_ano.csv   município × rede (dependência + localização) × ano
  mart_municipio_ano.csv        município × ano, com PIB per capita e quintis de IIE e de PIB per capita
  mart_gap_municipio_ano.csv    município × ano, só onde há presentes da rede pública E da privada
  mart_perfil_ano.csv           ano × região × tipo de rede × perfil socioeconômico do participante
  mart_contexto_municipio_ano.csv  município × tipo de rede (Todas, Pública, Privada) × ano, com
                                PIB per capita e quintis (dashboard 4)
  mart_pandemia_uf_ano.csv      ano × UF × rede (dependência + localização) × faixa de renda (dashboard 5)

Regra dos marts: eles guardam SOMAS e CONTAGENS, nunca médias prontas. Média de médias distorce
(um município com 10 alunos pesaria igual a São Paulo), então no Tableau toda média é
SUM(soma_...) / SUM(qt_...). Os campos calculados estão em dashboards/README.md.

A pasta estrela/ (uma tabela do DW por arquivo) é opcional (--estrela), porque a fato do ENEM
sozinha tem ~13 mi linhas e os dashboards não precisam dela.

Uso:
  python etl/run_etl.py                     # ETL completo; já chama esta exportação no fim
  python etl/exportar_tableau.py            # só reexporta os marts a partir do DW existente
  python etl/exportar_tableau.py --estrela  # idem, e também exporta as tabelas da estrela
"""

import argparse
import sys

from utils_etl import ARQ_DW, DIR_EXPORT, RAIZ, RegistroETL, configurar_log, contar, log

TABELAS_ESTRELA = ["dim_tempo", "dim_localidade", "dim_rede", "dim_perfil",
                   "fato_desempenho_enem", "fato_infraestrutura", "fato_municipio",
                   "meta_log_etl", "meta_validacoes"]

LIMITE_TABLEAU_PUBLIC = 15_000_000
NOTA_ALTO_DESEMPENHO = 600  # KPI "% de alto desempenho": média >= 600

# Medidas do ENEM em somas e contagens. Notas só de quem esteve presente nas 4 provas
# (a validação garante que todo presente nas 4 provas tem nota média).
ENEM_MEDIDAS = f"""
    count(*)                                                    AS qt_inscritos_concluintes,
    sum(f.in_presente_4_provas)                                 AS qt_presentes_4_provas,
    sum(f.nota_media)   FILTER (f.in_presente_4_provas = 1)     AS soma_nota_media,
    sum(f.nota_cn)      FILTER (f.in_presente_4_provas = 1)     AS soma_nota_cn,
    sum(f.nota_ch)      FILTER (f.in_presente_4_provas = 1)     AS soma_nota_ch,
    sum(f.nota_lc)      FILTER (f.in_presente_4_provas = 1)     AS soma_nota_lc,
    sum(f.nota_mt)      FILTER (f.in_presente_4_provas = 1)     AS soma_nota_mt,
    sum(f.nota_redacao) FILTER (f.in_presente_4_provas = 1)     AS soma_nota_redacao,
    count(*) FILTER (f.in_presente_4_provas = 1
                     AND f.nota_media >= {NOTA_ALTO_DESEMPENHO})  AS qt_alto_desempenho
"""

# Medidas do Censo em somas e contagens (IIE e itens: % = qt_com_x / qt_escolas_em).
INFRA_MEDIDAS = """
    count(*)                        AS qt_escolas_em,
    count(i.iie)                    AS qt_escolas_com_iie,
    sum(i.iie)                      AS soma_iie,
    sum(i.in_biblioteca)            AS qt_com_biblioteca,
    sum(i.in_lab_informatica)       AS qt_com_lab_informatica,
    sum(i.in_lab_ciencias)          AS qt_com_lab_ciencias,
    sum(i.in_quadra)                AS qt_com_quadra,
    sum(i.in_internet)              AS qt_com_internet,
    sum(i.qt_mat_med)               AS qt_matriculas_em,
    sum(i.qt_doc_med)               AS qt_docentes_em
"""

COLS_ENEM = """qt_inscritos_concluintes, qt_presentes_4_provas, soma_nota_media, soma_nota_cn,
       soma_nota_ch, soma_nota_lc, soma_nota_mt, soma_nota_redacao, qt_alto_desempenho"""
COLS_INFRA = """qt_escolas_em, qt_escolas_com_iie, soma_iie, qt_com_biblioteca, qt_com_lab_informatica,
       qt_com_lab_ciencias, qt_com_quadra, qt_com_internet, qt_matriculas_em, qt_docentes_em"""

# Código IBGE como texto de 7 dígitos: é a chave para relacionar com a malha municipal (GeoJSON).
COLS_LOCAL = """lpad(l.co_municipio_ibge::VARCHAR, 7, '0') AS co_municipio_ibge, l.no_municipio,
       l.sg_uf, l.no_uf, l.no_regiao"""

SQL_MUNICIPIO_REDE_ANO = f"""
WITH enem AS (
    SELECT f.sk_tempo, f.sk_localidade, f.sk_rede, {ENEM_MEDIDAS}
    FROM fato_desempenho_enem f
    GROUP BY ALL
),
infra AS (
    SELECT i.sk_tempo, i.sk_localidade, i.sk_rede, {INFRA_MEDIDAS}
    FROM fato_infraestrutura i
    GROUP BY ALL
)
SELECT t.ano, t.periodo, {COLS_LOCAL},
       r.dependencia_adm, r.tipo_rede, r.localizacao,
       {COLS_ENEM},
       {COLS_INFRA},
       m.pib_per_capita_real   -- atributo do município: não somar entre redes
FROM (SELECT * FROM enem FULL OUTER JOIN infra USING (sk_tempo, sk_localidade, sk_rede)) x
JOIN dim_tempo t       ON t.sk_tempo = x.sk_tempo
JOIN dim_localidade l  ON l.sk_localidade = x.sk_localidade
JOIN dim_rede r        ON r.sk_rede = x.sk_rede
LEFT JOIN fato_municipio m ON m.sk_tempo = x.sk_tempo AND m.sk_localidade = x.sk_localidade
ORDER BY t.ano, l.co_municipio_ibge, r.sk_rede
"""

# Quintis calculados por ano entre os municípios que têm o indicador (1 = 20% mais baixos).
# Usa cume_dist em vez de NTILE: muitos municípios têm o MESMO IIE (ex.: 1,0 quando há uma só
# escola com todos os itens), e o NTILE espalharia esses empates por quintis diferentes de forma
# arbitrária. Com cume_dist, valores iguais caem sempre no mesmo quintil (os grupos podem ficar
# com tamanhos um pouco diferentes de 20%).
SQL_MUNICIPIO_ANO = f"""
WITH enem AS (
    SELECT f.sk_tempo, f.sk_localidade, {ENEM_MEDIDAS}
    FROM fato_desempenho_enem f
    GROUP BY ALL
),
infra AS (
    SELECT i.sk_tempo, i.sk_localidade, {INFRA_MEDIDAS}
    FROM fato_infraestrutura i
    GROUP BY ALL
),
base AS (
    SELECT m.sk_tempo, m.sk_localidade, m.populacao, m.pib_real, m.pib_per_capita_real,
           e.* EXCLUDE (sk_tempo, sk_localidade),
           i.* EXCLUDE (sk_tempo, sk_localidade),
           i.soma_iie / nullif(i.qt_escolas_com_iie, 0) AS iie_municipio
    FROM fato_municipio m
    LEFT JOIN enem e  USING (sk_tempo, sk_localidade)
    LEFT JOIN infra i USING (sk_tempo, sk_localidade)
)
SELECT t.ano, t.periodo, {COLS_LOCAL},
       b.populacao, b.pib_real, b.pib_per_capita_real,
       {COLS_ENEM},
       {COLS_INFRA},
       CASE WHEN b.pib_per_capita_real IS NOT NULL THEN
            ceil(5 * cume_dist() OVER (PARTITION BY b.sk_tempo, b.pib_per_capita_real IS NOT NULL
                                      ORDER BY b.pib_per_capita_real))::INTEGER END AS quintil_pib_per_capita,
       CASE WHEN b.iie_municipio IS NOT NULL THEN
            ceil(5 * cume_dist() OVER (PARTITION BY b.sk_tempo, b.iie_municipio IS NOT NULL
                                      ORDER BY b.iie_municipio))::INTEGER END AS quintil_iie
FROM base b
JOIN dim_tempo t      ON t.sk_tempo = b.sk_tempo
JOIN dim_localidade l ON l.sk_localidade = b.sk_localidade
ORDER BY t.ano, l.co_municipio_ibge
"""

# Gap público-privado (KPI da Etapa 1): média da privada − média da pública, no mesmo município e ano.
# Só entram municípios com presentes das duas redes; qt_presentes_* permite filtrar amostras pequenas.
AREAS = ["media", "cn", "ch", "lc", "mt", "redacao"]
_somas_gap = ",\n       ".join(
    f"sum(f.nota_{a}) FILTER (f.in_presente_4_provas = 1 AND r.tipo_rede = '{rede}') AS soma_nota_{a}_{suf}"
    for a in AREAS for rede, suf in (("Pública", "publica"), ("Privada", "privada")))
SQL_GAP_MUNICIPIO_ANO = f"""
WITH g AS (
    SELECT f.sk_tempo, f.sk_localidade,
       count(*) FILTER (f.in_presente_4_provas = 1 AND r.tipo_rede = 'Pública') AS qt_presentes_publica,
       count(*) FILTER (f.in_presente_4_provas = 1 AND r.tipo_rede = 'Privada') AS qt_presentes_privada,
       {_somas_gap}
    FROM fato_desempenho_enem f
    JOIN dim_rede r ON r.sk_rede = f.sk_rede
    GROUP BY ALL
)
SELECT t.ano, t.periodo, {COLS_LOCAL},
       g.* EXCLUDE (sk_tempo, sk_localidade),
       g.soma_nota_media_privada / g.qt_presentes_privada
         - g.soma_nota_media_publica / g.qt_presentes_publica AS gap_nota_media_municipio
FROM g
JOIN dim_tempo t      ON t.sk_tempo = g.sk_tempo
JOIN dim_localidade l ON l.sk_localidade = g.sk_localidade
WHERE g.qt_presentes_publica > 0 AND g.qt_presentes_privada > 0
ORDER BY t.ano, l.co_municipio_ibge
"""

# Contexto econômico (dashboard 4): uma linha por município × tipo de rede × ano, em que tipo_rede é
# "Todas" (soma das redes), "Pública" ou "Privada". Assim a nota do município pode ser comparada só
# entre escolas públicas, sem o efeito de composição (municípios ricos têm mais alunos da rede privada).
# No Tableau, filtre UM valor de tipo_rede por vez: "Todas" já contém as outras duas.
# quintil_pib_per_capita é do município (igual em todas as redes, igual ao mart_municipio_ano);
# quintil_iie_rede é calculado por ano E por tipo de rede, com o IIE das escolas daquela rede.
SQL_CONTEXTO_MUNICIPIO_ANO = f"""
WITH enem AS (
    SELECT f.sk_tempo, f.sk_localidade, coalesce(r.tipo_rede, 'Todas') AS tipo_rede, {ENEM_MEDIDAS}
    FROM fato_desempenho_enem f
    JOIN dim_rede r ON r.sk_rede = f.sk_rede
    GROUP BY GROUPING SETS ((f.sk_tempo, f.sk_localidade, r.tipo_rede), (f.sk_tempo, f.sk_localidade))
),
infra AS (
    SELECT i.sk_tempo, i.sk_localidade, coalesce(r.tipo_rede, 'Todas') AS tipo_rede, {INFRA_MEDIDAS}
    FROM fato_infraestrutura i
    JOIN dim_rede r ON r.sk_rede = i.sk_rede
    GROUP BY GROUPING SETS ((i.sk_tempo, i.sk_localidade, r.tipo_rede), (i.sk_tempo, i.sk_localidade))
),
municipio AS (
    SELECT m.sk_tempo, m.sk_localidade, m.populacao, m.pib_per_capita_real,
           CASE WHEN m.pib_per_capita_real IS NOT NULL THEN
                ceil(5 * cume_dist() OVER (PARTITION BY m.sk_tempo, m.pib_per_capita_real IS NOT NULL
                                          ORDER BY m.pib_per_capita_real))::INTEGER END AS quintil_pib_per_capita
    FROM fato_municipio m
),
x AS (
    SELECT *, soma_iie / nullif(qt_escolas_com_iie, 0) AS iie_rede
    FROM enem FULL OUTER JOIN infra USING (sk_tempo, sk_localidade, tipo_rede)
)
SELECT t.ano, t.periodo, {COLS_LOCAL}, x.tipo_rede,
       m.populacao, m.pib_per_capita_real, m.quintil_pib_per_capita,
       {COLS_ENEM},
       {COLS_INFRA},
       CASE WHEN x.iie_rede IS NOT NULL THEN
            ceil(5 * cume_dist() OVER (PARTITION BY x.sk_tempo, x.tipo_rede, x.iie_rede IS NOT NULL
                                      ORDER BY x.iie_rede))::INTEGER END AS quintil_iie_rede
FROM x
JOIN dim_tempo t      ON t.sk_tempo = x.sk_tempo
JOIN dim_localidade l ON l.sk_localidade = x.sk_localidade
LEFT JOIN municipio m ON m.sk_tempo = x.sk_tempo AND m.sk_localidade = x.sk_localidade
ORDER BY t.ano, l.co_municipio_ibge, x.tipo_rede
"""

SQL_PERFIL_ANO = f"""
SELECT t.ano, t.periodo, l.no_regiao, r.tipo_rede,
       p.sexo, p.cor_raca, p.faixa_etaria, p.faixa_renda, p.escolaridade_mae,
       count(*)                                                      AS qt_inscritos_concluintes,
       sum(f.in_presente_4_provas)                                   AS qt_presentes_4_provas,
       sum(f.nota_media) FILTER (f.in_presente_4_provas = 1)         AS soma_nota_media,
       count(*) FILTER (f.in_presente_4_provas = 1
                        AND f.nota_media >= {NOTA_ALTO_DESEMPENHO})    AS qt_alto_desempenho
FROM fato_desempenho_enem f
JOIN dim_tempo t      ON t.sk_tempo = f.sk_tempo
JOIN dim_localidade l ON l.sk_localidade = f.sk_localidade
JOIN dim_rede r       ON r.sk_rede = f.sk_rede
JOIN dim_perfil p     ON p.sk_perfil = f.sk_perfil
GROUP BY ALL
ORDER BY ALL
"""

# Efeito da pandemia (dashboard 5): presença e nota por UF, rede e faixa de renda, numa fonte só,
# para que os filtros de região, UF, rede, localização e renda valham para todos os gráficos.
# A renda (Q006, em salários mínimos do ano da prova) vai agrupada em 4 faixas + "Não informado":
# com as 17 faixas originais o arquivo e os gráficos ficariam fragmentados demais.
SQL_PANDEMIA_UF_ANO = f"""
SELECT t.ano, t.periodo, l.sg_uf, l.no_uf, l.no_regiao,
       r.dependencia_adm, r.tipo_rede, r.localizacao,
       CASE WHEN p.cd_faixa_renda IN ('A', 'B')                          THEN '1. Até 1 SM'
            WHEN p.cd_faixa_renda IN ('C', 'D', 'E', 'F')                THEN '2. De 1 a 3 SM'
            WHEN p.cd_faixa_renda IN ('G', 'H', 'I', 'J', 'K', 'L', 'M') THEN '3. De 3 a 10 SM'
            WHEN p.cd_faixa_renda IN ('N', 'O', 'P', 'Q')                THEN '4. Mais de 10 SM'
            ELSE '5. Não informado' END AS faixa_renda_grupo,
       {ENEM_MEDIDAS}
FROM fato_desempenho_enem f
JOIN dim_tempo t      ON t.sk_tempo = f.sk_tempo
JOIN dim_localidade l ON l.sk_localidade = f.sk_localidade
JOIN dim_rede r       ON r.sk_rede = f.sk_rede
JOIN dim_perfil p     ON p.sk_perfil = f.sk_perfil
GROUP BY ALL
ORDER BY ALL
"""

MARTS = [
    ("mart_municipio_rede_ano", SQL_MUNICIPIO_REDE_ANO, "município × rede × ano (dashboards 1, 2, 5, 6)"),
    ("mart_municipio_ano", SQL_MUNICIPIO_ANO, "município × ano com quintis (dashboard 2)"),
    ("mart_gap_municipio_ano", SQL_GAP_MUNICIPIO_ANO, "gap público-privado por município (dashboard 3)"),
    ("mart_perfil_ano", SQL_PERFIL_ANO, "perfil socioeconômico (painel opcional)"),
    ("mart_contexto_municipio_ano", SQL_CONTEXTO_MUNICIPIO_ANO,
     "município × rede (Todas/Pública/Privada) × ano, com quintis (dashboard 4)"),
    ("mart_pandemia_uf_ano", SQL_PANDEMIA_UF_ANO, "UF × rede × faixa de renda × ano (dashboard 5)"),
]


def _copiar(con, tabela: str, destino) -> None:
    con.execute(f"COPY {tabela} TO '{destino.as_posix()}' (HEADER, DELIMITER ',')")


def exportar(con, reg, estrela: bool = False) -> None:
    DIR_EXPORT.mkdir(parents=True, exist_ok=True)

    if estrela:
        dir_estrela = DIR_EXPORT / "estrela"
        dir_estrela.mkdir(parents=True, exist_ok=True)
        for tabela in TABELAS_ESTRELA:
            _copiar(con, tabela, dir_estrela / f"{tabela}.csv")
            n = contar(con, f"SELECT count(*) FROM {tabela}")
            aviso = " ACIMA DO LIMITE DO TABLEAU PUBLIC" if n > LIMITE_TABLEAU_PUBLIC else ""
            reg.registrar("exportação", f"estrela/{tabela}.csv{aviso}", saida=n)

    for nome, sql, descricao in MARTS:
        con.execute(f"CREATE OR REPLACE TABLE {nome} AS {sql}")
        _copiar(con, nome, DIR_EXPORT / f"{nome}.csv")
        n = contar(con, f"SELECT count(*) FROM {nome}")
        reg.registrar("exportação", f"{nome}.csv: {descricao}", saida=n)

    conferir_marts(con)


def conferir_marts(con) -> None:
    """Os totais dos marts precisam bater com as fatos (garante que nenhuma linha se perdeu nos joins)."""
    checagens = [
        ("inscritos", "SELECT count(*) FROM fato_desempenho_enem",
         ["mart_municipio_rede_ano", "mart_municipio_ano", "mart_perfil_ano",
          "mart_contexto_municipio_ano", "mart_pandemia_uf_ano"], "qt_inscritos_concluintes"),
        ("escolas", "SELECT count(*) FROM fato_infraestrutura",
         ["mart_municipio_rede_ano", "mart_municipio_ano", "mart_contexto_municipio_ano"], "qt_escolas_em"),
    ]
    for rotulo, sql_fato, marts, coluna in checagens:
        esperado = contar(con, sql_fato)
        for mart in marts:
            # no mart de contexto, "Todas" já soma as redes: confere só essas linhas
            filtro = " WHERE tipo_rede = 'Todas'" if mart == "mart_contexto_municipio_ano" else ""
            obtido = contar(con, f"SELECT coalesce(sum({coluna}), 0) FROM {mart}{filtro}")
            if obtido != esperado:
                log.warning(f"AVISO {mart}: total de {rotulo} {obtido:,} difere da fato ({esperado:,})")
            else:
                log.info(f"OK    {mart}: total de {rotulo} confere com a fato ({esperado:,})")


def main():
    import duckdb

    p = argparse.ArgumentParser(description="Reexporta os CSVs do Tableau a partir do DW já carregado.")
    p.add_argument("--estrela", action="store_true", help="também exporta as tabelas da estrela")
    args = p.parse_args()

    if not ARQ_DW.exists():
        sys.exit(f"DW não encontrado em {ARQ_DW.relative_to(RAIZ)}. Rode antes: python etl/run_etl.py")
    configurar_log()
    con = duckdb.connect(str(ARQ_DW))
    reg = RegistroETL(con)
    exportar(con, reg, estrela=args.estrela)
    con.execute("CHECKPOINT")
    con.close()
    log.info(f"CSVs em {DIR_EXPORT.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
