"""
Transformação dos microdados do ENEM para a área de staging (tabela stg_enem).

Regras (uma linha por inscrito que atende a todas):
  1. concluinte do ensino médio no ano da prova (TP_ST_CONCLUSAO = 2);
  2. com o município da escola informado (CO_MUNICIPIO_ESC não nulo).

Ausentes continuam na tabela, com as notas nulas e in_presente_* = 0,
o que permite calcular a taxa de presença. A nota média só é calculada para
quem esteve presente nas 4 provas objetivas.
"""

from mapeamentos import COLUNAS_ENEM, DOMINIO_QUESTIONARIO
from utils_etl import DIR_RAW, contar, fonte_csv, log, projecao, resolver_colunas

DDL_STAGING = """
CREATE TABLE IF NOT EXISTS stg_enem (
    ano INTEGER, nu_inscricao VARCHAR, co_municipio INTEGER,
    tp_dependencia INTEGER, tp_localizacao INTEGER,
    in_presente_cn SMALLINT, in_presente_ch SMALLINT,
    in_presente_lc SMALLINT, in_presente_mt SMALLINT, in_presente_4_provas SMALLINT,
    nota_cn DOUBLE, nota_ch DOUBLE, nota_lc DOUBLE, nota_mt DOUBLE,
    nota_redacao DOUBLE, nota_media DOUBLE,
    cd_sexo VARCHAR, cd_cor_raca VARCHAR, cd_faixa_etaria VARCHAR,
    cd_faixa_renda VARCHAR, cd_escolaridade_pai VARCHAR, cd_escolaridade_mae VARCHAR
)
"""

# Faixa etária a partir da idade, para layouts que não têm TP_FAIXA_ETARIA
SQL_FAIXA_POR_IDADE = """
CASE
    WHEN TRY_CAST(idade AS INTEGER) IS NULL THEN NULL
    WHEN TRY_CAST(idade AS INTEGER) < 17 THEN '1'
    WHEN TRY_CAST(idade AS INTEGER) <= 25 THEN CAST(TRY_CAST(idade AS INTEGER) - 15 AS VARCHAR)
    WHEN TRY_CAST(idade AS INTEGER) > 70 THEN '20'
    ELSE CAST(11 + (TRY_CAST(idade AS INTEGER) - 26) // 5 AS VARCHAR)
END"""


def arquivo_enem(ano: int):
    return DIR_RAW / "enem" / f"MICRODADOS_ENEM_{ano}.csv"


def presenca(col: str) -> str:
    # 1 = presente; 0 = faltou; 2 = eliminado (tratado como não presente)
    return f"CASE WHEN TRY_CAST({col} AS INTEGER) = 1 THEN 1 ELSE 0 END"


def nota(col: str) -> str:
    return f"TRY_CAST(REPLACE({col}, ',', '.') AS DOUBLE)"


def transformar_enem(con, ano: int, reg) -> None:
    caminho = arquivo_enem(ano)
    fonte = fonte_csv(caminho)
    cols = resolver_colunas(con, fonte, COLUNAS_ENEM, caminho.name)
    ausentes = [c for c, real in cols.items() if real is None and c != "idade"]
    if "faixa_etaria" in ausentes and cols["idade"]:
        ausentes.remove("faixa_etaria")
        log.info(f"ENEM {ano}: sem TP_FAIXA_ETARIA; a faixa etária será derivada de {cols['idade']}.")
    if ausentes:
        log.warning(f"ENEM {ano}: colunas opcionais ausentes, ficarão como 'Não informado': {ausentes}")

    # 1) Lê só as colunas usadas (uma única leitura do arquivo grande)
    con.execute(f"CREATE OR REPLACE TEMP TABLE tmp_enem AS SELECT {projecao(cols)} FROM {fonte}")
    total = contar(con, "SELECT count(*) FROM tmp_enem")
    reg.registrar("extração ENEM", f"leitura de {caminho.name}", ano, entrada=total, saida=total)

    concluintes = contar(con, "SELECT count(*) FROM tmp_enem WHERE TRY_CAST(st_conclusao AS INTEGER) = 2")
    reg.registrar("filtro ENEM", "mantém concluintes do ensino médio (TP_ST_CONCLUSAO = 2)",
                  ano, entrada=total, saida=concluintes)

    faixa = "faixa_etaria" if cols["faixa_etaria"] else SQL_FAIXA_POR_IDADE

    # 2) Filtra, converte tipos e padroniza códigos
    con.execute(DDL_STAGING)
    con.execute(f"""
        INSERT INTO stg_enem
        SELECT
            {ano},
            nu_inscricao,
            TRY_CAST(co_municipio_esc AS INTEGER),
            TRY_CAST(tp_dependencia AS INTEGER),
            TRY_CAST(tp_localizacao AS INTEGER),
            {presenca('presenca_cn')}, {presenca('presenca_ch')},
            {presenca('presenca_lc')}, {presenca('presenca_mt')},
            CASE WHEN {presenca('presenca_cn')} + {presenca('presenca_ch')}
                    + {presenca('presenca_lc')} + {presenca('presenca_mt')} = 4 THEN 1 ELSE 0 END,
            {nota('nota_cn')}, {nota('nota_ch')}, {nota('nota_lc')}, {nota('nota_mt')},
            {nota('nota_redacao')},
            NULL,  -- nota_media, calculada abaixo
            COALESCE(UPPER(sexo), 'NI'),
            COALESCE(cor_raca, 'NI'),
            COALESCE({faixa}, 'NI'),
            COALESCE(UPPER(faixa_renda), 'NI'),
            COALESCE(UPPER(escolaridade_pai), 'NI'),
            COALESCE(UPPER(escolaridade_mae), 'NI')
        FROM tmp_enem
        WHERE TRY_CAST(st_conclusao AS INTEGER) = 2
          AND co_municipio_esc IS NOT NULL
    """)
    no_grao = contar(con, f"SELECT count(*) FROM stg_enem WHERE ano = {ano}")
    reg.registrar("filtro ENEM", "mantém quem tem o município da escola informado (grão da fato)",
                  ano, entrada=concluintes, saida=no_grao)

    con.execute(f"""
        UPDATE stg_enem
        SET nota_media = list_avg([nota_cn, nota_ch, nota_lc, nota_mt, nota_redacao])
        WHERE ano = {ano} AND in_presente_4_provas = 1
    """)
    presentes = contar(con, f"SELECT count(*) FROM stg_enem WHERE ano = {ano} AND in_presente_4_provas = 1")
    reg.registrar("cálculo ENEM",
                  f"nota_media = média das 5 notas para presentes nas 4 provas "
                  f"(taxa de presença {presentes / max(no_grao, 1):.1%})",
                  ano, entrada=no_grao, saida=presentes)

    # 3) Confere se as respostas do questionário estão no domínio esperado
    for campo, dominio in DOMINIO_QUESTIONARIO.items():
        col = "cd_" + campo
        valores = "', '".join(sorted(dominio | {"NI"}))
        fora = contar(con, f"SELECT count(*) FROM stg_enem WHERE ano = {ano} AND {col} NOT IN ('{valores}')")
        if fora:
            log.warning(f"ENEM {ano}: {fora:,} valores fora do domínio esperado em {campo}. "
                        "A numeração do questionário pode ser outra neste ano: confira o dicionário.")

    con.execute("DROP TABLE tmp_enem")
