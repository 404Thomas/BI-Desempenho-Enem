"""
Download dos microdados do INEP (ENEM e Censo Escolar) para a camada raw do projeto.

Para cada base e ano:
  1. baixa o .zip oficial do INEP (com barra de progresso e retentativas);
  2. extrai só o CSV principal (e o dicionário de dados, quando houver);
  3. confere se o CSV tem as colunas esperadas;
  4. registra o download em dados/raw/manifesto_downloads.csv (URL, tamanho, SHA-256).

Saída:
  dados/raw/enem/MICRODADOS_ENEM_<ano>.csv
  dados/raw/censo/microdados_ed_basica_<ano>.csv
  dados/raw/<base>/dicionarios/<ano>/...        (dicionários de dados do INEP)
  dados/raw/manifesto_downloads.csv

É reexecutável: anos cujo CSV já existe são pulados (use --forcar para baixar de novo).

Espaço em disco: cada ano do ENEM ocupa de 1,5 a 3 GB descompactado (2014-2016 são
os maiores) e cada ano do Censo cerca de 0,3 GB. O .zip é apagado após a extração,
a menos que se use --manter-zip.

Uso:
  pip install requests
  python etl/baixar_microdados.py                        # ENEM e Censo, 2014-2023
  python etl/baixar_microdados.py --bases censo --inicio 2019 --fim 2023
  python etl/baixar_microdados.py --bases enem --anos 2014 2023
"""

import argparse
import csv
import hashlib
import re
import shutil
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent  # raiz do repositório
DIR_RAW = RAIZ / "dados" / "raw"
MANIFESTO = DIR_RAW / "manifesto_downloads.csv"

# Configuração de cada base. "padrao_csv" localiza o arquivo principal dentro do zip,
# pois a estrutura de pastas interna muda de um ano para outro.
BASES = {
    "enem": {
        "url": "https://download.inep.gov.br/microdados/microdados_enem_{ano}.zip",
        "padrao_csv": r"MICRODADOS_ENEM_\d{4}\.csv$",
        "nome_saida": "MICRODADOS_ENEM_{ano}.csv",
        "colunas_obrigatorias": ["NU_INSCRICAO", "NU_ANO", "NU_NOTA_MT", "TP_PRESENCA_MT"],
    },
    "censo": {
        "url": "https://download.inep.gov.br/dados_abertos/microdados_censo_escolar_{ano}.zip",
        "padrao_csv": r"microdados_ed_basica_\d{4}\.csv$",
        "nome_saida": "microdados_ed_basica_{ano}.csv",
        "colunas_obrigatorias": ["NU_ANO_CENSO", "CO_ENTIDADE", "CO_MUNICIPIO", "TP_DEPENDENCIA"],
    },
}
PADRAO_DICIONARIO = r"dicion[aá]rio.*\.(xlsx|xls|ods|pdf)$"

TAM_BLOCO = 1024 * 1024  # 1 MB


# --------------------------------------------------------------------------- #
# Download
# --------------------------------------------------------------------------- #
def baixar(url: str, destino: Path, verificar_ssl: bool, tentativas: int = 4) -> str:
    """
    Baixa `url` para `destino` em streaming e devolve o SHA-256 do arquivo.
    Grava primeiro em <destino>.part e só renomeia no fim, para nunca deixar
    um zip incompleto com o nome definitivo.
    """
    parcial = destino.with_suffix(destino.suffix + ".part")
    for i in range(1, tentativas + 1):
        try:
            with requests.get(url, stream=True, timeout=120, verify=verificar_ssl) as resp:
                resp.raise_for_status()
                total = int(resp.headers.get("Content-Length", 0))
                sha = hashlib.sha256()
                baixado, inicio = 0, time.time()
                with open(parcial, "wb") as f:
                    for bloco in resp.iter_content(TAM_BLOCO):
                        f.write(bloco)
                        sha.update(bloco)
                        baixado += len(bloco)
                        mostrar_progresso(baixado, total, inicio)
                print()
            if total and baixado != total:
                raise IOError(f"download incompleto: {baixado} de {total} bytes")
            parcial.replace(destino)
            return sha.hexdigest()
        except (requests.RequestException, IOError) as erro:
            print(f"\n  [tentativa {i}/{tentativas}] falhou: {erro}")
            parcial.unlink(missing_ok=True)
            if isinstance(erro, requests.exceptions.SSLError) and verificar_ssl:
                print("  Dica: o servidor do INEP às vezes tem problema de certificado. "
                      "Se persistir, rode de novo com --sem-verificar-ssl.")
            if i == tentativas:
                raise
            time.sleep(10 * i)


def mostrar_progresso(baixado: int, total: int, inicio: float) -> None:
    mb = baixado / 1024 ** 2
    velocidade = mb / max(time.time() - inicio, 1e-6)
    if total:
        pct = 100 * baixado / total
        texto = f"  {mb:,.0f} / {total / 1024 ** 2:,.0f} MB ({pct:5.1f}%) {velocidade:5.1f} MB/s"
    else:
        texto = f"  {mb:,.0f} MB {velocidade:5.1f} MB/s"
    print("\r" + texto, end="", flush=True)


# --------------------------------------------------------------------------- #
# Extração do zip
# --------------------------------------------------------------------------- #
def extrair(zip_path: Path, cfg: dict, ano: int, dir_base: Path) -> Path:
    """Extrai o CSV principal e os dicionários. Devolve o caminho do CSV."""
    with zipfile.ZipFile(zip_path) as zf:
        nomes = zf.namelist()

        candidatos = [n for n in nomes if re.search(cfg["padrao_csv"], n, re.IGNORECASE)]
        if not candidatos:
            csvs = [n for n in nomes if n.lower().endswith(".csv")]
            raise FileNotFoundError(
                f"CSV principal não encontrado no zip. CSVs presentes: {csvs[:10]}")
        # Se houver mais de um (raro), fica com o maior
        principal = max(candidatos, key=lambda n: zf.getinfo(n).file_size)

        saida = dir_base / cfg["nome_saida"].format(ano=ano)
        print(f"  extraindo {principal} -> {saida.relative_to(RAIZ)}")
        with zf.open(principal) as origem, open(saida, "wb") as destino:
            shutil.copyfileobj(origem, destino, TAM_BLOCO)

        dicionarios = [n for n in nomes
                       if re.search(PADRAO_DICIONARIO, n, re.IGNORECASE) and not n.endswith("/")]
        if dicionarios:
            dir_dic = dir_base / "dicionarios" / str(ano)
            dir_dic.mkdir(parents=True, exist_ok=True)
            for n in dicionarios:
                with zf.open(n) as origem, open(dir_dic / Path(n).name, "wb") as destino:
                    shutil.copyfileobj(origem, destino)
            print(f"  {len(dicionarios)} dicionário(s) em {dir_dic.relative_to(RAIZ)}")
    return saida


# --------------------------------------------------------------------------- #
# Validação
# --------------------------------------------------------------------------- #
def ler_cabecalho(caminho: Path) -> list[str]:
    """Os CSVs do INEP usam ';' e latin-1 (alguns anos vêm em UTF-8)."""
    with open(caminho, "rb") as f:
        linha = f.readline()
    for enc in ("utf-8-sig", "latin-1"):
        try:
            texto = linha.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    return [c.strip().strip('"').upper() for c in texto.strip().split(";")]


def validar(caminho: Path, cfg: dict) -> int:
    """Confere colunas obrigatórias e devolve o número de colunas do arquivo."""
    colunas = ler_cabecalho(caminho)
    faltando = [c for c in cfg["colunas_obrigatorias"] if c not in colunas]
    if len(colunas) < 2:
        raise ValueError(f"{caminho.name}: cabeçalho não parece separado por ';'")
    if faltando:
        raise ValueError(f"{caminho.name}: colunas obrigatórias ausentes: {faltando}")
    tamanho_mb = caminho.stat().st_size / 1024 ** 2
    print(f"  OK: {len(colunas)} colunas, {tamanho_mb:,.0f} MB")
    return len(colunas)


def registrar(linha: dict) -> None:
    novo = not MANIFESTO.exists()
    with open(MANIFESTO, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linha))
        if novo:
            w.writeheader()
        w.writerow(linha)


# --------------------------------------------------------------------------- #
def processar(base: str, ano: int, args) -> str:
    cfg = BASES[base]
    dir_base = DIR_RAW / base
    dir_base.mkdir(parents=True, exist_ok=True)
    csv_final = dir_base / cfg["nome_saida"].format(ano=ano)

    if csv_final.exists() and not args.forcar:
        print(f"[{base} {ano}] já existe ({csv_final.relative_to(RAIZ)}), pulando.")
        return "pulado"

    url = cfg["url"].format(ano=ano)
    zip_path = dir_base / f"{base}_{ano}.zip"
    print(f"[{base} {ano}] {url}")

    sha = ""
    if zip_path.exists() and not args.forcar:
        print(f"  usando zip já baixado: {zip_path.name}")
    else:
        sha = baixar(url, zip_path, verificar_ssl=not args.sem_verificar_ssl)

    try:
        csv_final = extrair(zip_path, cfg, ano, dir_base)
        n_colunas = validar(csv_final, cfg)
    except (zipfile.BadZipFile, FileNotFoundError, ValueError) as erro:
        print(f"  ERRO: {erro}")
        if isinstance(erro, zipfile.BadZipFile):
            print("  O zip parece corrompido e foi apagado; rode de novo para baixar outra vez.")
            zip_path.unlink(missing_ok=True)
        return "erro"

    registrar({
        "base": base,
        "ano": ano,
        "url": url,
        "arquivo": csv_final.relative_to(RAIZ).as_posix(),
        "bytes_csv": csv_final.stat().st_size,
        "n_colunas": n_colunas,
        "sha256_zip": sha,
        "baixado_em": datetime.now().isoformat(timespec="seconds"),
    })

    if not args.manter_zip:
        zip_path.unlink(missing_ok=True)
    return "ok"


def main():
    p = argparse.ArgumentParser(description="Baixa os microdados do ENEM e do Censo Escolar (INEP).")
    p.add_argument("--bases", nargs="+", choices=list(BASES), default=list(BASES))
    p.add_argument("--inicio", type=int, default=2014)
    p.add_argument("--fim", type=int, default=2023)
    p.add_argument("--anos", type=int, nargs="+",
                   help="lista explícita de anos (substitui --inicio/--fim)")
    p.add_argument("--forcar", action="store_true", help="baixa de novo mesmo se o CSV já existir")
    p.add_argument("--manter-zip", action="store_true", help="não apaga o .zip após extrair")
    p.add_argument("--sem-verificar-ssl", action="store_true",
                   help="ignora erro de certificado do servidor do INEP")
    args = p.parse_args()

    if args.sem_verificar_ssl:
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    anos = args.anos or list(range(args.inicio, args.fim + 1))
    DIR_RAW.mkdir(parents=True, exist_ok=True)

    resultado = {}
    for base in args.bases:
        for ano in anos:
            try:
                resultado[(base, ano)] = processar(base, ano, args)
            except requests.RequestException as erro:
                print(f"  ERRO de download: {erro}")
                resultado[(base, ano)] = "erro"
            except KeyboardInterrupt:
                sys.exit("\nInterrompido. Rode de novo: o que já foi extraído será pulado.")

    print("\n=== Resumo ===")
    for (base, ano), status in resultado.items():
        print(f"  {base:<6} {ano}: {status}")
    erros = [k for k, v in resultado.items() if v == "erro"]
    if erros:
        sys.exit(f"{len(erros)} item(ns) com erro. Rode de novo para tentar só esses.")


if __name__ == "__main__":
    main()
