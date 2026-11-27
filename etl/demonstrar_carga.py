"""
Demonstração da carga do DW: lê o banco já carregado e mostra, no terminal e em
docs/etapa2/carga_resultado.md, o que a última execução do ETL produziu.

  1. a execução (id, início, fim, duração);
  2. o volume carregado em cada tabela do modelo estrela;
  3. o funil de linhas do ENEM e do Censo por ano (bruto -> filtros -> fato);
  4. o resultado das validações;
  5. consultas de exemplo no modelo estrela, provando que fatos e dimensões se ligam.

Uso (depois de python etl/run_etl.py):
  python etl/demonstrar_carga.py
"""

import sys
import textwrap

import duckdb

from utils_etl import ARQ_DW, RAIZ, fmt

ARQ_SAIDA = RAIZ / "docs" / "etapa2" / "carga_resultado.md"

TABELAS = ["dim_tempo", "dim_localidade", "dim_rede", "dim_perfil",
           "fato_desempenho_enem", "fato_infraestrutura", "fato_municipio"]

CONSULTAS = [
    ("Nota média e taxa de presença por região (último ano)", """
        SELECT l.no_regiao AS regiao,
               count(*) AS inscritos,
               round(100 * avg(f.in_presente_4_provas), 1) AS pct_presenca,
               round(avg(f.nota_media), 1) AS nota_media
        FROM fato_desempenho_enem f
        JOIN dim_localidade l USING (sk_localidade)
        WHERE f.sk_tempo = (SELECT max(sk_tempo) FROM dim_tempo)
        GROUP BY 1 ORDER BY nota_media DESC"""),
    ("Nota média por tipo de rede e período", """
        SELECT t.periodo, r.tipo_rede,
               round(avg(f.nota_media), 1) AS nota_media,
               round(100 * avg(f.in_presente_4_provas), 1) AS pct_presenca
        FROM fato_desempenho_enem f
        JOIN dim_tempo t USING (sk_tempo)
        JOIN dim_rede r USING (sk_rede)
        WHERE r.sk_rede <> -1
        GROUP BY 1, 2 ORDER BY min(t.ano), 2"""),
    ("Três fatos integradas: infraestrutura e PIB por UF (último ano)", """
        WITH ano AS (SELECT max(sk_tempo) AS a FROM dim_tempo),
        enem AS (SELECT sk_localidade, avg(nota_media) AS nota FROM fato_desempenho_enem, ano
                 WHERE sk_tempo = a GROUP BY 1),
        infra AS (SELECT sk_localidade, avg(iie) AS iie FROM fato_infraestrutura, ano
                  WHERE sk_tempo = a GROUP BY 1),
        pib AS (SELECT sk_localidade, pib_real, populacao FROM fato_municipio, ano WHERE sk_tempo = a)
        SELECT l.sg_uf AS uf,
               round(avg(enem.nota), 1) AS nota_media_municipios,
               round(avg(infra.iie), 2) AS iie_medio,
               round(sum(pib.pib_real) * 1000 / sum(pib.populacao), 0) AS pib_per_capita_real
        FROM dim_localidade l
        JOIN enem USING (sk_localidade)
        LEFT JOIN infra USING (sk_localidade)
        LEFT JOIN pib USING (sk_localidade)
        GROUP BY 1 ORDER BY nota_media_municipios DESC LIMIT 10"""),
]


def tabela_md(cabecalho, linhas) -> str:
    def cel(v):
        if v is None:
            return ""
        if isinstance(v, int):
            return fmt(v)
        if isinstance(v, float):
            s = f"{v:,.2f}".rstrip("0").rstrip(".")
            return s.replace(",", "X").replace(".", ",").replace("X", ".")
        return str(v)
    saida = ["| " + " | ".join(cabecalho) + " |", "|" + "---|" * len(cabecalho)]
    saida += ["| " + " | ".join(cel(v) for v in linha) + " |" for linha in linhas]
    return "\n".join(saida)


def consulta(con, sql):
    cur = con.execute(sql)
    return [d[0] for d in cur.description], cur.fetchall()


def main():
    if not ARQ_DW.exists():
        sys.exit(f"{ARQ_DW.relative_to(RAIZ)} não existe. Rode python etl/run_etl.py antes.")
    con = duckdb.connect(str(ARQ_DW), read_only=True)
    partes = ["# Resultado da carga do DW\n",
              "> Gerado por `python etl/demonstrar_carga.py` a partir de `dw/bi_enem.duckdb`. "
              "O processo está descrito em [carga_dw.md](carga_dw.md).\n"]

    id_exec, inicio, fim, anos = con.execute("""
        SELECT any_value(id_execucao), min(registrado_em), max(registrado_em),
               string_agg(DISTINCT ano::VARCHAR, ', ' ORDER BY ano::VARCHAR)
        FROM meta_log_etl""").fetchone()
    partes.append("## 1. Execução\n")
    partes.append(tabela_md(["Atributo", "Valor"], [
        ["Execução", id_exec], ["Início", f"{inicio:%d/%m/%Y %H:%M:%S}"], ["Fim", f"{fim:%d/%m/%Y %H:%M:%S}"],
        ["Duração", f"{(fim - inicio).total_seconds() / 60:.1f} min"], ["Anos carregados", anos]]) + "\n")

    contagens = [[f"`{t}`", "fato" if t.startswith("fato") else "dimensão",
                  con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]] for t in TABELAS]
    partes.append("## 2. Volume carregado por tabela\n")
    partes.append(tabela_md(["Tabela", "Tipo", "Linhas"], contagens) + "\n")

    cab, linhas = consulta(con, """
        WITH l AS (SELECT * FROM meta_log_etl WHERE ano IS NOT NULL)
        SELECT ano::VARCHAR AS ano,
               max(linhas_entrada) FILTER (WHERE etapa = 'extração ENEM')  AS enem_bruto,
               min(linhas_saida)   FILTER (WHERE etapa = 'filtro ENEM')    AS enem_na_fato,
               max(linhas_saida)   FILTER (WHERE etapa = 'cálculo ENEM')   AS enem_presentes_4_provas,
               max(linhas_entrada) FILTER (WHERE etapa = 'extração Censo') AS censo_bruto,
               max(linhas_saida)   FILTER (WHERE etapa = 'filtro Censo')   AS censo_na_fato
        FROM l GROUP BY ano ORDER BY ano""")
    partes.append("## 3. Funil de linhas por ano (de `meta_log_etl`)\n")
    partes.append(tabela_md(["Ano", "ENEM bruto", "ENEM na fato", "Presentes nas 4 provas",
                             "Censo bruto", "Censo na fato"], linhas) + "\n")

    _, val = consulta(con, "SELECT resultado, validacao, detalhe FROM meta_validacoes")
    resumo = {r: sum(1 for v in val if v[0] == r) for r in ("OK", "AVISO", "ERRO")}
    partes.append("## 4. Validações (de `meta_validacoes`)\n")
    partes.append(f"{resumo['OK']} OK, {resumo['AVISO']} aviso(s), {resumo['ERRO']} erro(s).\n")
    partes.append(tabela_md(["Resultado", "Validação", "Detalhe"], val) + "\n")

    partes.append("## 5. Consultas no modelo estrela\n")
    for titulo, sql in CONSULTAS:
        cab, linhas = consulta(con, sql)
        partes.append(f"### {titulo}\n\n```sql\n{textwrap.dedent(sql).strip()}\n```\n")
        partes.append(tabela_md(cab, linhas) + "\n")
    con.close()

    texto = "\n".join(partes)
    print(texto)
    ARQ_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    ARQ_SAIDA.write_text(texto, encoding="utf-8")
    print(f"\nGravado em {ARQ_SAIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
