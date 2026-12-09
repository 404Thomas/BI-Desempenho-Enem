"""
Pipeline completo do ETL (Etapa 2): microdados -> staging -> DW em DuckDB -> CSVs para o Tableau.

Pré-requisitos (extração, rodados antes e uma única vez):
  python etl/baixar_microdados.py        # ENEM e Censo em dados/raw/
  python etl/extrair_pib_municipal.py    # dados/processed/pib_municipal.csv

Uso:
  python etl/run_etl.py                      # 2014-2023, recria o DW do zero
  python etl/run_etl.py --anos 2023          # teste rápido com um ano
  python etl/run_etl.py --sem-exportar       # não gera os CSVs do Tableau

É reexecutável: cada execução apaga dw/bi_enem.duckdb e reconstrói tudo
(carga total). O log fica em dw/logs/ultima_execucao.log e nas tabelas
meta_log_etl e meta_validacoes do próprio DW.
"""

import argparse
import sys
import time

import duckdb

from carregar_dw import ARQ_PIB, carregar_tudo
from exportar_tableau import exportar
from transformar_censo import arquivo_censo, transformar_censo
from transformar_enem import arquivo_enem, transformar_enem
from utils_etl import ARQ_DW, ARQ_LOG, DIR_DW, RAIZ, RegistroETL, configurar_log, log
from validar_dw import validar


def conferir_entradas(anos: list[int]) -> None:
    """Para antes de começar se faltar algum arquivo, dizendo como obtê-lo."""
    faltando = [p for ano in anos for p in (arquivo_enem(ano), arquivo_censo(ano)) if not p.exists()]
    if not ARQ_PIB.exists():
        faltando.append(ARQ_PIB)
    if faltando:
        lista = "\n  ".join(str(p.relative_to(RAIZ)) for p in faltando)
        sys.exit(f"Arquivos de entrada ausentes:\n  {lista}\n"
                 "Rode etl/baixar_microdados.py e etl/extrair_pib_municipal.py antes.")


def main():
    p = argparse.ArgumentParser(description="Executa o ETL completo e (re)cria o DW em DuckDB.")
    p.add_argument("--anos", type=int, nargs="+", default=list(range(2014, 2024)))
    p.add_argument("--sem-exportar", action="store_true", help="não gera os CSVs em dados/exports/")
    p.add_argument("--estrela", action="store_true",
                   help="também exporta as tabelas da estrela em dados/exports/estrela/ (a fato do ENEM tem ~13 mi linhas)")
    p.add_argument("--manter-staging", action="store_true",
                   help="mantém stg_enem e stg_censo no DW (útil para depurar)")
    args = p.parse_args()
    anos = sorted(set(args.anos))

    configurar_log()
    conferir_entradas(anos)
    inicio = time.time()

    # Carga total: o DW é recriado do zero a cada execução
    ARQ_DW.unlink(missing_ok=True)
    con = duckdb.connect(str(ARQ_DW))
    con.execute("SET preserve_insertion_order = false")  # menos memória nas leituras grandes
    con.execute((DIR_DW / "criar_dw.sql").read_text(encoding="utf-8"))

    reg = RegistroETL(con)
    log.info(f"Execução {reg.id_execucao} | anos {anos[0]}-{anos[-1]} | DW em {ARQ_DW.relative_to(RAIZ)}")

    try:
        for ano in anos:
            t = time.time()
            transformar_enem(con, ano, reg)
            transformar_censo(con, ano, reg)
            log.info(f"Ano {ano} processado em {time.time() - t:,.0f} s")

        carregar_tudo(con, anos, reg)
        erros = validar(con, reg.id_execucao)

        if not args.manter_staging:
            con.execute("DROP TABLE stg_enem; DROP TABLE stg_censo")
        if not args.sem_exportar:
            exportar(con, reg, estrela=args.estrela)
    except (ValueError, duckdb.Error) as erro:
        log.error(f"ETL interrompido: {erro}")
        con.close()
        sys.exit(1)

    con.execute("CHECKPOINT")
    con.close()
    log.info(f"Concluído em {(time.time() - inicio) / 60:,.1f} min. Log: {ARQ_LOG.relative_to(RAIZ)}")
    if erros:
        sys.exit(f"{erros} validação(ões) com ERRO. Veja o log antes de usar o DW.")


if __name__ == "__main__":
    main()
