"""
Validações do DW, executadas ao fim de cada carga. Cada resultado vai para a
tabela meta_validacoes e para o log. Um ERRO faz o run_etl.py terminar com falha.
"""

from utils_etl import contar, fmt, log

# (nome, SQL que conta os casos problemáticos, gravidade se > 0)
VALIDACOES = [
    # Unicidade do grão
    ("fato_desempenho_enem: inscrição única por ano",
     "SELECT count(*) - count(DISTINCT (sk_tempo, nu_inscricao)) FROM fato_desempenho_enem", "ERRO"),
    ("fato_infraestrutura: escola única por ano",
     "SELECT count(*) - count(DISTINCT (sk_tempo, co_entidade)) FROM fato_infraestrutura", "ERRO"),
    ("fato_municipio: município único por ano",
     "SELECT count(*) - count(DISTINCT (sk_tempo, sk_localidade)) FROM fato_municipio", "ERRO"),

    # Domínio das medidas
    # A redação vai de 0 a 1000. As provas objetivas usam a escala TRI, que não tem
    # teto rígido: notas legítimas acima de 1000 existem (ex.: matemática 2015, máx. 1008,3).
    ("ENEM: nota negativa ou redação fora de 0-1000",
     """SELECT count(*) FROM fato_desempenho_enem
        WHERE least(nota_cn, nota_ch, nota_lc, nota_mt, nota_redacao) < 0
           OR nota_redacao > 1000""", "ERRO"),
    ("ENEM: nota objetiva acima de 1000 (possível na escala TRI)",
     """SELECT count(*) FROM fato_desempenho_enem
        WHERE greatest(nota_cn, nota_ch, nota_lc, nota_mt) > 1000""", "AVISO"),
    ("ENEM: presente nas 4 provas sem nota média",
     "SELECT count(*) FROM fato_desempenho_enem WHERE in_presente_4_provas = 1 AND nota_media IS NULL",
     "AVISO"),
    ("ENEM: ausente com nota média",
     "SELECT count(*) FROM fato_desempenho_enem WHERE in_presente_4_provas = 0 AND nota_media IS NOT NULL",
     "ERRO"),
    ("Infraestrutura: iie entre 0 e 1",
     "SELECT count(*) FROM fato_infraestrutura WHERE iie NOT BETWEEN 0 AND 1", "ERRO"),
    ("Município: PIB per capita real positivo",
     "SELECT count(*) FROM fato_municipio WHERE pib_per_capita_real IS NULL OR pib_per_capita_real <= 0",
     "AVISO"),
    ("Município: população preenchida",
     "SELECT count(*) FROM fato_municipio WHERE populacao IS NULL OR populacao <= 0", "AVISO"),

    # Integridade (registros que caíram no -1 "Não informado")
    ("ENEM: município da escola fora da dim_localidade",
     "SELECT count(*) FROM fato_desempenho_enem WHERE sk_localidade = -1", "AVISO"),
    ("ENEM: rede (dependência/localização) não informada",
     "SELECT count(*) FROM fato_desempenho_enem WHERE sk_rede = -1", "AVISO"),
    ("Censo: município da escola fora da dim_localidade",
     "SELECT count(*) FROM fato_infraestrutura WHERE sk_localidade = -1", "AVISO"),

    # Integração entre as fatos
    ("Integração: inscritos ENEM sem escola de EM no Censo (mesmo município, rede e ano)",
     """SELECT count(*) FROM fato_desempenho_enem e
        WHERE NOT EXISTS (SELECT 1 FROM fato_infraestrutura i
                          WHERE i.sk_tempo = e.sk_tempo AND i.sk_localidade = e.sk_localidade
                            AND i.sk_rede = e.sk_rede)""", "AVISO"),
    ("Integração: inscritos ENEM sem PIB do município no ano",
     """SELECT count(*) FROM fato_desempenho_enem e
        WHERE NOT EXISTS (SELECT 1 FROM fato_municipio m
                          WHERE m.sk_tempo = e.sk_tempo AND m.sk_localidade = e.sk_localidade)""",
     "AVISO"),
]

# Faixas de plausibilidade por ano (pegam erros de leitura grosseiros)
FAIXAS_POR_ANO = [
    ("ENEM: inscritos no grão por ano", "fato_desempenho_enem", 300_000, 2_500_000),
    ("Censo: escolas de EM por ano", "fato_infraestrutura", 20_000, 40_000),
    ("PIB: municípios por ano", "fato_municipio", 5_500, 5_600),
]


def validar(con, id_execucao: str) -> int:
    """Roda todas as validações e devolve o número de ERROs."""
    log.info("=== Validações ===")
    resultados = []

    for nome, sql, gravidade in VALIDACOES:
        n = contar(con, sql)
        if n == 0:
            resultados.append((nome, "OK", "0 casos"))
            continue
        base = sql.split("FROM")[1].split()[0]
        total = contar(con, f"SELECT count(*) FROM {base}")
        resultados.append((nome, gravidade, f"{fmt(n)} casos ({n / max(total, 1):.2%} de {base})"))

    for nome, tabela, minimo, maximo in FAIXAS_POR_ANO:
        por_ano = con.execute(f"SELECT sk_tempo, count(*) FROM {tabela} GROUP BY 1 ORDER BY 1").fetchall()
        fora = [f"{ano}: {fmt(n)}" for ano, n in por_ano if not minimo <= n <= maximo]
        detalhe = "; ".join(f"{a}: {fmt(n)}" for a, n in por_ano)
        if fora:
            resultados.append((nome, "AVISO", f"fora de {fmt(minimo)}-{fmt(maximo)} em {', '.join(fora)}"))
        else:
            resultados.append((nome, "OK", detalhe))

    erros = 0
    for nome, resultado, detalhe in resultados:
        con.execute("INSERT INTO meta_validacoes VALUES (?, ?, ?, ?)", [id_execucao, nome, resultado, detalhe])
        nivel = {"OK": log.info, "AVISO": log.warning, "ERRO": log.error}[resultado]
        nivel(f"{resultado:<5} {nome}: {detalhe}")
        erros += resultado == "ERRO"
    return erros
