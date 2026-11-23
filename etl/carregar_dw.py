"""
Carga das dimensões e das fatos a partir das tabelas de staging (stg_enem,
stg_censo) e do PIB municipal tratado (dados/processed/pib_municipal.csv).
"""

import mapeamentos as M
from utils_etl import DIR_PROC, case_rotulo, contar

ARQ_PIB = DIR_PROC / "pib_municipal.csv"


# --------------------------------------------------------------------------- #
# Dimensões
# --------------------------------------------------------------------------- #
def carregar_dim_tempo(con, anos: list[int], reg) -> None:
    con.executemany("INSERT INTO dim_tempo VALUES (?, ?, ?)",
                    [(ano, ano, M.periodo(ano)) for ano in anos])
    reg.registrar("carga", "dim_tempo: um registro por ano, com o período da pandemia",
                  saida=len(anos))


def carregar_dim_localidade(con, reg) -> None:
    """Municípios vêm do PIB (IBGE); UF e região são derivadas do código do município."""
    con.execute("CREATE TEMP TABLE lk_uf (co_uf INTEGER, sg_uf VARCHAR, no_uf VARCHAR, no_regiao VARCHAR)")
    con.executemany("INSERT INTO lk_uf VALUES (?, ?, ?, ?)",
                    [(cod, *dados) for cod, dados in M.UFS.items()])
    con.execute(f"""
        INSERT INTO dim_localidade
        SELECT -1, -1, '{M.NAO_INFORMADO}', NULL, NULL, NULL, NULL
    """)
    con.execute(f"""
        INSERT INTO dim_localidade
        SELECT row_number() OVER (ORDER BY m.co_municipio),
               m.co_municipio, m.no_municipio, u.co_uf, u.sg_uf, u.no_uf, u.no_regiao
        FROM (
            -- nome mais recente de cada município (alguns mudaram de grafia na série)
            SELECT co_municipio, arg_max(no_municipio, ano) AS no_municipio
            FROM read_csv('{ARQ_PIB.as_posix()}', header=true)
            GROUP BY co_municipio
        ) m
        LEFT JOIN lk_uf u ON u.co_uf = m.co_municipio // 100000
    """)
    n = contar(con, "SELECT count(*) - 1 FROM dim_localidade")
    reg.registrar("carga", "dim_localidade: municípios do PIB + UF/região pelo código IBGE "
                  "(+ registro -1 'Não informado')", saida=n)


def carregar_dim_rede(con, reg) -> None:
    linhas = [(-1, None, M.NAO_INFORMADO, M.NAO_INFORMADO, None, M.NAO_INFORMADO)]
    for dep, nome_dep in M.DEPENDENCIA.items():
        for loc, nome_loc in M.LOCALIZACAO.items():
            tipo = "Privada" if dep == 4 else "Pública"
            linhas.append((dep * 10 + loc, dep, nome_dep, tipo, loc, nome_loc))
    con.executemany("INSERT INTO dim_rede VALUES (?, ?, ?, ?, ?, ?)", linhas)
    reg.registrar("carga", "dim_rede: dependência administrativa × localização "
                  "(sk_rede = dependência*10 + localização)", saida=len(linhas) - 1)


def carregar_dim_perfil(con, reg) -> None:
    ni = M.NAO_INFORMADO
    con.execute(f"""
        INSERT INTO dim_perfil
        SELECT row_number() OVER (ORDER BY cd_sexo, cd_cor_raca, cd_faixa_etaria, cd_faixa_renda,
                                         cd_escolaridade_pai, cd_escolaridade_mae),
               cd_sexo,             {case_rotulo('cd_sexo', M.SEXO, ni)},
               cd_cor_raca,         {case_rotulo('cd_cor_raca', M.COR_RACA, ni)},
               cd_faixa_etaria,     {case_rotulo('cd_faixa_etaria', M.FAIXA_ETARIA, ni)},
               cd_faixa_renda,      {case_rotulo('cd_faixa_renda', M.FAIXA_RENDA, ni)},
               cd_escolaridade_pai, {case_rotulo('cd_escolaridade_pai', M.ESCOLARIDADE, ni)},
               cd_escolaridade_mae, {case_rotulo('cd_escolaridade_mae', M.ESCOLARIDADE, ni)}
        FROM (SELECT DISTINCT cd_sexo, cd_cor_raca, cd_faixa_etaria, cd_faixa_renda,
                              cd_escolaridade_pai, cd_escolaridade_mae
              FROM stg_enem)
    """)
    n = contar(con, "SELECT count(*) FROM dim_perfil")
    reg.registrar("carga", "dim_perfil: combinações distintas de sexo, cor/raça, faixa etária, "
                  "renda e escolaridade dos pais, com rótulos do dicionário do INEP", saida=n)


# --------------------------------------------------------------------------- #
# Fatos
# --------------------------------------------------------------------------- #
SQL_SK_REDE = """
CASE WHEN s.tp_dependencia BETWEEN 1 AND 4 AND s.tp_localizacao BETWEEN 1 AND 2
     THEN s.tp_dependencia * 10 + s.tp_localizacao ELSE -1 END"""


def carregar_fato_desempenho(con, reg) -> None:
    entrada = contar(con, "SELECT count(*) FROM stg_enem")
    con.execute(f"""
        INSERT INTO fato_desempenho_enem
        SELECT s.ano,
               COALESCE(l.sk_localidade, -1),
               {SQL_SK_REDE},
               p.sk_perfil,
               s.nu_inscricao,
               s.in_presente_cn, s.in_presente_ch, s.in_presente_lc, s.in_presente_mt,
               s.in_presente_4_provas,
               s.nota_cn, s.nota_ch, s.nota_lc, s.nota_mt, s.nota_redacao, s.nota_media
        FROM stg_enem s
        LEFT JOIN dim_localidade l ON l.co_municipio_ibge = s.co_municipio
        JOIN dim_perfil p USING (cd_sexo, cd_cor_raca, cd_faixa_etaria, cd_faixa_renda,
                                 cd_escolaridade_pai, cd_escolaridade_mae)
    """)
    saida = contar(con, "SELECT count(*) FROM fato_desempenho_enem")
    reg.registrar("carga", "fato_desempenho_enem: staging + chaves substitutas "
                  "(município sem correspondência -> -1)", entrada=entrada, saida=saida)


def carregar_fato_infraestrutura(con, reg) -> None:
    entrada = contar(con, "SELECT count(*) FROM stg_censo")
    con.execute(f"""
        INSERT INTO fato_infraestrutura
        SELECT s.ano,
               COALESCE(l.sk_localidade, -1),
               {SQL_SK_REDE},
               s.co_entidade,
               s.in_biblioteca, s.in_lab_informatica, s.in_lab_ciencias, s.in_quadra, s.in_internet,
               s.iie, s.qt_mat_med, s.qt_doc_med
        FROM stg_censo s
        LEFT JOIN dim_localidade l ON l.co_municipio_ibge = s.co_municipio
    """)
    saida = contar(con, "SELECT count(*) FROM fato_infraestrutura")
    reg.registrar("carga", "fato_infraestrutura: staging + chaves substitutas",
                  entrada=entrada, saida=saida)


def carregar_fato_municipio(con, anos: list[int], reg) -> None:
    lista_anos = ", ".join(map(str, anos))
    con.execute(f"""
        INSERT INTO fato_municipio
        SELECT p.ano, l.sk_localidade,
               p.pib_mil_reais, p.pib_mil_reais_real, p.populacao,
               p.pib_per_capita_real, p.fonte_populacao
        FROM read_csv('{ARQ_PIB.as_posix()}', header=true) p
        JOIN dim_localidade l ON l.co_municipio_ibge = p.co_municipio
        WHERE p.ano IN ({lista_anos})
    """)
    saida = contar(con, "SELECT count(*) FROM fato_municipio")
    reg.registrar("carga", "fato_municipio: PIB, população e PIB per capita real por município/ano",
                  saida=saida)


def carregar_tudo(con, anos: list[int], reg) -> None:
    carregar_dim_tempo(con, anos, reg)
    carregar_dim_localidade(con, reg)
    carregar_dim_rede(con, reg)
    carregar_dim_perfil(con, reg)
    carregar_fato_desempenho(con, reg)
    carregar_fato_infraestrutura(con, reg)
    carregar_fato_municipio(con, anos, reg)
