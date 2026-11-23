"""
Transformação do Censo Escolar (tabela de escolas) para a área de staging (stg_censo).

Regras: uma linha por escola que, no ano,
  1. está em atividade (TP_SITUACAO_FUNCIONAMENTO = 1);
  2. oferece ensino médio (IN_MED = 1; se a coluna não existir, QT_MAT_MED > 0).
O índice de infraestrutura (iie) é a média dos 5 itens disponíveis na série toda.
"""

from mapeamentos import COLUNAS_CENSO
from utils_etl import DIR_RAW, contar, fonte_csv, log, projecao, resolver_colunas

DDL_STAGING = """
CREATE TABLE IF NOT EXISTS stg_censo (
    ano INTEGER, co_entidade BIGINT, co_municipio INTEGER,
    tp_dependencia INTEGER, tp_localizacao INTEGER,
    in_biblioteca SMALLINT, in_lab_informatica SMALLINT, in_lab_ciencias SMALLINT,
    in_quadra SMALLINT, in_internet SMALLINT, iie DOUBLE,
    qt_mat_med INTEGER, qt_doc_med INTEGER
)
"""

ITENS_IIE = ["in_biblioteca", "in_lab_informatica", "in_lab_ciencias", "in_quadra", "in_internet"]


def arquivo_censo(ano: int):
    return DIR_RAW / "censo" / f"microdados_ed_basica_{ano}.csv"


def transformar_censo(con, ano: int, reg) -> None:
    caminho = arquivo_censo(ano)
    fonte = fonte_csv(caminho)
    cols = resolver_colunas(con, fonte, COLUNAS_CENSO, caminho.name)
    if cols["in_med"] is None and cols["qt_mat_med"] is None:
        raise ValueError(f"{caminho.name}: sem IN_MED nem QT_MAT_MED, não há como identificar o ensino médio.")
    for opcional in ("qt_mat_med", "qt_doc_med"):
        if cols[opcional] is None:
            log.warning(f"Censo {ano}: coluna {opcional} ausente, ficará nula.")

    con.execute(f"CREATE OR REPLACE TEMP TABLE tmp_censo AS SELECT {projecao(cols)} FROM {fonte}")
    total = contar(con, "SELECT count(*) FROM tmp_censo")
    reg.registrar("extração Censo", f"leitura de {caminho.name}", ano, entrada=total, saida=total)

    filtro_em = ("TRY_CAST(in_med AS INTEGER) = 1" if cols["in_med"]
                 else "TRY_CAST(qt_mat_med AS INTEGER) > 0")
    itens = ", ".join(f"TRY_CAST({c} AS SMALLINT)" for c in ITENS_IIE)

    con.execute(DDL_STAGING)
    con.execute(f"""
        INSERT INTO stg_censo
        SELECT {ano},
               TRY_CAST(co_entidade AS BIGINT),
               TRY_CAST(co_municipio AS INTEGER),
               TRY_CAST(tp_dependencia AS INTEGER),
               TRY_CAST(tp_localizacao AS INTEGER),
               {itens},
               list_avg([{itens}]),   -- iie: ignora itens nulos
               TRY_CAST(qt_mat_med AS INTEGER),
               TRY_CAST(qt_doc_med AS INTEGER)
        FROM tmp_censo
        WHERE TRY_CAST(tp_situacao AS INTEGER) = 1
          AND {filtro_em}
    """)
    saida = contar(con, f"SELECT count(*) FROM stg_censo WHERE ano = {ano}")
    reg.registrar("filtro Censo",
                  f"mantém escolas em atividade com ensino médio "
                  f"({'IN_MED = 1' if cols['in_med'] else 'QT_MAT_MED > 0'}) "
                  "e calcula o iie", ano, entrada=total, saida=saida)

    sem_item = contar(con, f"""SELECT count(*) FROM stg_censo WHERE ano = {ano}
                               AND ({' OR '.join(c + ' IS NULL' for c in ITENS_IIE)})""")
    if sem_item:
        log.warning(f"Censo {ano}: {sem_item:,} escolas com algum item de infraestrutura nulo "
                    "(o iie usa só os itens informados).")
    con.execute("DROP TABLE tmp_censo")
