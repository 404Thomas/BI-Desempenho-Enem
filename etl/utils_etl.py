"""
Funções de apoio do ETL: caminhos, log de transformações e leitura dos CSVs do INEP.
"""

import logging
import uuid
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent  # raiz do repositório
DIR_RAW = RAIZ / "dados" / "raw"
DIR_PROC = RAIZ / "dados" / "processed"
DIR_EXPORT = RAIZ / "dados" / "exports"
DIR_DW = RAIZ / "dw"
ARQ_DW = DIR_DW / "bi_enem.duckdb"
ARQ_LOG = DIR_DW / "logs" / "ultima_execucao.log"

log = logging.getLogger("etl")


def configurar_log() -> None:
    """Log no terminal e em dw/logs/ultima_execucao.log (sobrescrito a cada execução)."""
    ARQ_LOG.parent.mkdir(parents=True, exist_ok=True)
    formato = logging.Formatter("%(asctime)s %(levelname)-5s %(message)s", "%H:%M:%S")
    log.setLevel(logging.INFO)
    log.handlers.clear()
    for handler in (logging.StreamHandler(), logging.FileHandler(ARQ_LOG, "w", encoding="utf-8")):
        handler.setFormatter(formato)
        log.addHandler(handler)


class RegistroETL:
    """Grava cada transformação na tabela meta_log_etl (e no log de texto)."""

    def __init__(self, con):
        self.con = con
        self.id_execucao = datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
        self.ordem = 0

    def registrar(self, etapa: str, descricao: str, ano: int | None = None,
                  entrada: int | None = None, saida: int | None = None) -> None:
        self.ordem += 1
        self.con.execute(
            "INSERT INTO meta_log_etl VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [self.id_execucao, self.ordem, etapa, ano, entrada, saida, descricao, datetime.now()])
        partes = [f"[{etapa}{' ' + str(ano) if ano else ''}]", descricao]
        if entrada is not None or saida is not None:
            partes.append(f"(entrada: {fmt(entrada)} | saída: {fmt(saida)})")
        log.info(" ".join(partes))


def fmt(n) -> str:
    return "-" if n is None else f"{n:,}".replace(",", ".")


# --------------------------------------------------------------------------- #
# Leitura dos CSVs do INEP com DuckDB
# --------------------------------------------------------------------------- #
def detectar_encoding(caminho: Path) -> str:
    """Os CSVs do INEP vêm em latin-1 ou UTF-8 conforme o ano."""
    with open(caminho, "rb") as f:
        amostra = f.read(4 * 1024 * 1024)
    try:
        amostra.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError as erro:
        # Um caractere UTF-8 cortado no fim da amostra não conta como erro
        if erro.start >= len(amostra) - 3:
            return "utf-8"
        return "latin-1"


def fonte_csv(caminho: Path) -> str:
    """Trecho SQL que lê o CSV inteiro como texto (os tipos são convertidos depois)."""
    caminho_sql = caminho.as_posix().replace("'", "''")
    return (f"read_csv('{caminho_sql}', delim=';', header=true, all_varchar=true, "
            f"encoding='{detectar_encoding(caminho)}', quote='\"')")


def resolver_colunas(con, fonte: str, mapa: list, arquivo: str) -> dict:
    """
    Associa cada coluna canônica ao nome real no arquivo.
    Devolve {nome_canônico: nome_no_arquivo ou None}. Para se faltar uma obrigatória.
    """
    existentes = {}
    for linha in con.execute(f"DESCRIBE SELECT * FROM {fonte}").fetchall():
        nome = linha[0]
        existentes[nome.strip().lstrip("﻿").upper()] = nome

    resolvidas, faltando = {}, []
    for canonico, candidatos, obrigatoria in mapa:
        real = next((existentes[c] for c in candidatos if c in existentes), None)
        resolvidas[canonico] = real
        if real is None and obrigatoria:
            faltando.append(f"{canonico} (procurado como {' ou '.join(candidatos)})")
    if faltando:
        raise ValueError(
            f"{arquivo}: colunas obrigatórias não encontradas: {'; '.join(faltando)}.\n"
            "Confira o dicionário de dados desse ano e acrescente o nome em etl/mapeamentos.py.")
    return resolvidas


def projecao(resolvidas: dict) -> str:
    """SELECT que renomeia as colunas para os nomes canônicos (ausentes viram NULL)."""
    partes = []
    for canonico, real in resolvidas.items():
        if real is None:
            partes.append(f"NULL::VARCHAR AS {canonico}")
        else:
            partes.append(f'NULLIF(TRIM("{real}"), \'\') AS {canonico}')
    return ",\n       ".join(partes)


def case_rotulo(coluna: str, rotulos: dict, padrao: str) -> str:
    """Gera um CASE SQL que troca códigos por rótulos."""
    quando = " ".join(
        f"WHEN '{str(cod)}' THEN '{rot.replace(chr(39), chr(39) * 2)}'" for cod, rot in rotulos.items())
    return f"CASE {coluna} {quando} ELSE '{padrao}' END"


def contar(con, sql: str) -> int:
    return con.execute(sql).fetchone()[0]
